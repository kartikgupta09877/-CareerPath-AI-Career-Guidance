import logging
import json
import re
from typing import Dict, Any, List, Optional, TypedDict
from app.core.config import settings
from app.rag.retriever import retriever
from app.rag.reranker import reranker

logger = logging.getLogger(__name__)

# Generic words that carry no topical signal — stripped before measuring whether the
# retrieved context is actually relevant to the question (used ONLY on the offline path).
_STOPWORDS = {
    "what", "is", "are", "the", "a", "an", "and", "or", "in", "on", "at", "of", "to",
    "my", "me", "i", "you", "your", "do", "does", "did", "have", "has", "had", "was",
    "were", "be", "been", "about", "tell", "show", "give", "list", "which", "who",
    "whom", "whose", "can", "could", "would", "should", "please", "know", "according",
    "resume", "cv", "mentioned", "document", "documents", "there", "any", "some",
}


def _norm_token(word: str) -> str:
    """Very small stemmer so 'projects'/'project', 'technologies'/'technology',
    'skills'/'skill' compare equal. Deliberately lightweight (no external deps)."""
    w = word.lower()
    if len(w) > 4 and w.endswith("ies"):
        return w[:-3] + "y"
    for suf in ("ing", "ed", "es", "s"):
        if w.endswith(suf) and len(w) > len(suf) + 2:
            return w[: -len(suf)]
    return w


_STOPWORDS_STEMMED = {_norm_token(w) for w in _STOPWORDS}

# State schema for RAG workflow
class AgentState(TypedDict):
    query: str
    user_id: str
    conversation_history: List[Dict[str, str]]
    document_ids: Optional[List[str]]
    document_type: Optional[str]
    intent: str
    retrieved_chunks: List[Dict[str, Any]]
    reranked_chunks: List[Dict[str, Any]]
    generated_answer: str
    citations: List[Dict[str, Any]]
    is_grounded: bool

def call_llm(prompt: str, system_prompt: str = "") -> str:
    """Helper to query Gemini / OpenAI or structured intelligent fallback."""
    if settings.LLM_API_KEY and settings.LLM_PROVIDER in ["gemini", "google"]:
        try:
            from google import genai
            client = genai.Client(api_key=settings.LLM_API_KEY)
            full_prompt = f"{system_prompt}\n\n{prompt}" if system_prompt else prompt
            response = client.models.generate_content(
                model=settings.LLM_MODEL,
                contents=full_prompt
            )
            if response.text:
                return response.text.strip()
        except Exception as e:
            logger.error(f"Gemini LLM call failed: {e}")

    openai_api_key = settings.OPENAI_API_KEY or settings.LLM_API_KEY
    if openai_api_key and settings.LLM_PROVIDER.lower() == "openai":
        try:
            import httpx
            headers = {"Authorization": f"Bearer {openai_api_key}"}
            payload = {
                "model": settings.LLM_MODEL,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": prompt}
                ],
                "temperature": 0.2,
            }
            resp = httpx.post("https://api.openai.com/v1/chat/completions", json=payload, headers=headers, timeout=20.0)
            if resp.status_code == 200:
                return resp.json()["choices"][0]["message"]["content"].strip()
            logger.error("OpenAI LLM call failed with status %s", resp.status_code)
        except Exception as e:
            logger.error(f"OpenAI LLM call failed: {e}")

    return ""

class RAGAgentWorkflow:
    def __init__(self):
        self.compiled_graph = None
        self._init_graph()

    def _init_graph(self):
        try:
            from langgraph.graph import StateGraph, END
            graph = StateGraph(AgentState)
            graph.add_node("determine_intent", self.node_determine_intent)
            graph.add_node("retrieve_documents", self.node_retrieve_documents)
            graph.add_node("rerank_chunks", self.node_rerank_chunks)
            graph.add_node("generate_answer", self.node_generate_answer)
            graph.add_node("verify_grounding", self.node_verify_grounding)

            graph.set_entry_point("determine_intent")
            graph.add_edge("determine_intent", "retrieve_documents")
            graph.add_edge("retrieve_documents", "rerank_chunks")
            graph.add_edge("rerank_chunks", "generate_answer")
            graph.add_edge("generate_answer", "verify_grounding")
            graph.add_edge("verify_grounding", END)
            self.compiled_graph = graph.compile()
        except Exception as e:
            logger.warning(f"LangGraph compile warning ({e}). Using native state graph runner.")
            self.compiled_graph = None

    def node_determine_intent(self, state: AgentState) -> Dict[str, Any]:
        query = state["query"].lower()
        if any(w in query for w in ["resume", "experience", "education", "my skill", "cv", "projects"]):
            intent = "RESUME_SEARCH"
        elif any(w in query for w in ["job", "jd", "role", "requirement", "responsibility", "hiring"]):
            intent = "JOB_SEARCH"
        elif any(w in query for w in ["interview", "question", "dsa", "cs fundamental", "hr", "behavioral"]):
            intent = "INTERVIEW_SEARCH"
        elif any(w in query for w in ["compare", "gap", "suitability", "roadmap", "match"]):
            intent = "MULTIPLE_SOURCES"
        else:
            intent = "GENERAL_KNOWLEDGE"
        return {"intent": intent}

    def node_retrieve_documents(self, state: AgentState) -> Dict[str, Any]:
        query = state["query"]
        user_id = state["user_id"]
        doc_type = state.get("document_type")
        doc_ids = state.get("document_ids")

        chunks = retriever.retrieve(
            query=query,
            user_id=user_id,
            document_ids=doc_ids,
            document_type=doc_type,
            top_k=8
        )
        return {"retrieved_chunks": chunks}

    def node_rerank_chunks(self, state: AgentState) -> Dict[str, Any]:
        query = state["query"]
        retrieved = state.get("retrieved_chunks", [])
        reranked = reranker.rerank(query, retrieved, top_k=4)
        return {"reranked_chunks": reranked}

    def node_generate_answer(self, state: AgentState) -> Dict[str, Any]:
        query = state["query"]
        chunks = state.get("reranked_chunks", [])
        history = state.get("conversation_history", [])

        # Grounding rule #1 (kept): with NO retrieved chunks there is nothing to ground on.
        # Retrieval already enforced user_id + document_id isolation upstream, so an empty
        # list means the answer genuinely isn't in the user's selected document(s).
        if not chunks:
            return {
                "generated_answer": "I couldn't find this information in your uploaded documents.",
                "citations": [],
                "is_grounded": False
            }

        # Build the context + citations STRICTLY from the retrieved chunks. Nothing else is
        # ever shown to the model, so the answer can only come from the user's own documents.
        context_str = ""
        citations = []
        for idx, chunk in enumerate(chunks):
            source_label = chunk.get("source") or f"{chunk.get('filename')} — Page {chunk.get('page_number', 1)}"
            context_str += f"\n--- DOCUMENT SOURCE [{idx+1}]: {source_label} ---\n{chunk.get('text')}\n"

            chunk_txt = chunk.get("text", "")
            citations.append({
                "document_id": chunk.get("document_id", ""),
                "filename": chunk.get("filename", "Document"),
                "page_number": chunk.get("page_number"),
                "chunk_id": chunk.get("chunk_id"),
                "snippet": chunk_txt[:180] + "..." if len(chunk_txt) > 180 else chunk_txt,
                "score": chunk.get("_rerank_score")
            })

        history_str = ""
        if history:
            history_str = "Conversation Context:\n" + "\n".join(
                [f"{h.get('sender', 'user').capitalize()}: {h.get('text', '')}" for h in history[-4:]]
            ) + "\n\n"

        system_prompt = (
            "You are CareerRAG, an expert AI Placement & Career Assistant.\n"
            "STRICT RULES:\n"
            "1. Answer the user's query based ONLY on the provided DOCUMENT SOURCES.\n"
            "2. If the user's query asks for factual information about their resume, job requirements, or documents, and it cannot be derived from the provided context, answer exactly: 'I couldn't find this information in your uploaded documents.'\n"
            "3. Include markdown styling, bullet points, and code snippets where appropriate.\n"
            "4. At the end of your response, list the sources used under a '### Sources' header in format: 'Source: [filename] — Page [page_number]'."
        )

        user_prompt = f"{history_str}User Question: {query}\n\nRetrieved Context:\n{context_str}\n\nProvide a comprehensive, clear answer with citations:"
        llm_answer = call_llm(user_prompt, system_prompt)

        # Path A — Gemini/OpenAI answered. The model is the grounding judge: it was told to
        # reply with the exact fallback sentence when the context doesn't contain the answer.
        # We honour that verdict and, when it declines, return NO citations (we don't cite
        # sources the answer didn't actually use). This replaces the old brittle pre-filter
        # that rejected valid questions (e.g. "technologies" vs "Skills") before the LLM ran.
        if llm_answer:
            if "couldn't find this information" in llm_answer.lower():
                return {
                    "generated_answer": "I couldn't find this information in your uploaded documents.",
                    "citations": [],
                    "is_grounded": False
                }
            return {
                "generated_answer": llm_answer,
                "citations": citations,
                "is_grounded": True
            }

        # Path B — no LLM available (offline / no key). Here we cannot ask a model to judge
        # relevance, so we apply a lightweight guard: answer extractively only if the context
        # is plausibly on-topic (stemmed keyword overlap OR a non-trivial similarity score),
        # otherwise fall back. This tolerates plurals/synonyms (fixing the false negatives)
        # while still returning the fallback for genuinely-absent info like "What is my salary?".
        if self._chunks_are_relevant(query, chunks):
            return {
                "generated_answer": self._synthesize_fallback_answer(query, chunks),
                "citations": citations,
                "is_grounded": True
            }
        return {
            "generated_answer": "I couldn't find this information in your uploaded documents.",
            "citations": [],
            "is_grounded": False
        }

    def node_verify_grounding(self, state: AgentState) -> Dict[str, Any]:
        answer = state.get("generated_answer", "")
        chunks = state.get("reranked_chunks", [])

        if not chunks or "couldn't find this information" in answer.lower():
            return {"is_grounded": False}

        if "### Sources" not in answer and "Source:" not in answer:
            source_lines = []
            for c in state.get("citations", []):
                pg = f" — Page {c['page_number']}" if c.get('page_number') else ""
                source_lines.append(f"- **Source**: {c['filename']}{pg}")
            if source_lines:
                answer += "\n\n### Sources\n" + "\n".join(source_lines)

        return {"generated_answer": answer, "is_grounded": True}

    def _chunks_are_relevant(self, query: str, chunks: List[Dict[str, Any]]) -> bool:
        """Offline-only guard: are the retrieved chunks plausibly about the question?

        True when the (stemmed) question shares a content word with the context, OR when the
        raw vector similarity is non-trivial. Document/user isolation is already guaranteed
        upstream, so this only decides answer-vs-fallback — never *whose* data is used.
        """
        q_tokens = {_norm_token(t) for t in re.findall(r'\w+', query.lower())} - _STOPWORDS_STEMMED
        if not q_tokens:
            return True  # generic ask (e.g. "summarize this") — allow synthesis from context
        ctx_tokens = {
            _norm_token(t)
            for t in re.findall(r'\w+', " ".join(c.get("text", "") for c in chunks).lower())
        }
        if q_tokens & ctx_tokens:
            return True
        top_vec = max((float(c.get("_score", 0.0)) for c in chunks), default=0.0)
        return top_vec >= 0.15

    def _synthesize_fallback_answer(self, query: str, chunks: List[Dict[str, Any]]) -> str:
        """Extractive, question-aware answer for the offline path (no LLM available).

        Picks sentences from the retrieved chunks that overlap the question, so the answer
        actually addresses what was asked instead of just echoing the first lines.
        """
        q_tokens = {_norm_token(t) for t in re.findall(r'\w+', query.lower())} - _STOPWORDS_STEMMED
        source_labels = set()
        scored_sentences = []  # (overlap_count, order_index, sentence)
        order = 0
        for c in chunks:
            txt = c.get("text", "")
            page = c.get("page_number")
            fname = c.get("filename", "Document")
            source_labels.add(f"{fname} — Page {page}" if page else fname)
            for s in re.split(r'(?<=[.!?])\s+|\n+', txt):
                s = s.strip()
                if len(s) < 12:
                    continue
                s_tokens = {_norm_token(t) for t in re.findall(r'\w+', s.lower())}
                scored_sentences.append((len(q_tokens & s_tokens), order, s))
                order += 1

        if not scored_sentences:
            return "I couldn't find this information in your uploaded documents."

        matches = [t for t in scored_sentences if t[0] > 0]
        chosen = matches if matches else scored_sentences
        # Highest overlap first; stable by original order for ties.
        chosen = sorted(chosen, key=lambda t: (-t[0], t[1]))[:5]
        chosen = [s for _, _, s in sorted(chosen, key=lambda t: t[1])]

        answer_body = "\n".join(f"- {s.rstrip('.')}." for s in chosen)
        sources_body = "\n".join([f"- **Source**: {src}" for src in source_labels])
        return f"Based on your uploaded documents:\n\n{answer_body}\n\n### Sources\n{sources_body}"

    def run(
        self,
        query: str,
        user_id: str,
        conversation_history: Optional[List[Dict[str, str]]] = None,
        document_ids: Optional[List[str]] = None,
        document_type: Optional[str] = None
    ) -> Dict[str, Any]:
        initial_state: AgentState = {
            "query": query,
            "user_id": user_id,
            "conversation_history": conversation_history or [],
            "document_ids": document_ids,
            "document_type": document_type,
            "intent": "UNKNOWN",
            "retrieved_chunks": [],
            "reranked_chunks": [],
            "generated_answer": "",
            "citations": [],
            "is_grounded": False
        }

        if self.compiled_graph:
            return self.compiled_graph.invoke(initial_state)

        state = dict(initial_state)
        state.update(self.node_determine_intent(state))
        state.update(self.node_retrieve_documents(state))
        state.update(self.node_rerank_chunks(state))
        state.update(self.node_generate_answer(state))
        state.update(self.node_verify_grounding(state))
        return state

rag_agent_workflow = RAGAgentWorkflow()
