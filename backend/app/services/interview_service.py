import logging
from typing import Dict, Any, List
from app.rag.retriever import retriever

logger = logging.getLogger(__name__)

class InterviewService:
    def generate_interview_prep(self, user_id: str, job_text: str = "", focus_areas: List[str] = None) -> Dict[str, Any]:
        # Retrieve context from uploaded documents (interview experiences, DSA notes, resume, JD)
        retrieved = retriever.retrieve("interview questions DSA CS fundamentals behavioral technical HR project", user_id=user_id, top_k=6)
        
        categories = ["HR questions", "Technical questions", "Project questions", "DSA questions", "CS fundamentals", "Behavioral questions"]
        questions = []

        # Grounding citations if documents present
        citations = []
        if retrieved:
            for r in retrieved[:3]:
                citations.append({
                    "document_id": r.get("document_id", ""),
                    "filename": r.get("filename", "Document"),
                    "page_number": r.get("page_number"),
                    "snippet": r.get("text", "")[:120] + "..."
                })

        cat_data = [
            (
                "HR questions",
                "Tell me about yourself and why you are interested in this position.",
                "Highlight relevant tech stack from your resume, key project milestones, and alignment with company goals."
            ),
            (
                "Technical questions",
                "How does indexing work in databases and how do vector databases like Qdrant differ from relational databases?",
                "Explain B-Trees vs HNSW approximate nearest neighbor search, high-dimensional vector embeddings, and payload filtering."
            ),
            (
                "Project questions",
                "Walk me through the architecture of your most challenging full-stack project.",
                "Detail your frontend setup, backend API structure, state management, security (JWT), and performance bottlenecks solved."
            ),
            (
                "DSA questions",
                "How would you find the longest palindromic substring in O(N^2) or O(N) time?",
                "Discuss Expand Around Center approach (O(N^2) time, O(1) space) and Manacher's Algorithm for linear time complexity."
            ),
            (
                "CS fundamentals",
                "Explain the difference between process and thread, and how CPU concurrency differs from parallelism.",
                "Clarify isolated virtual memory spaces for processes vs shared heap memory across threads in the same process."
            ),
            (
                "Behavioral questions",
                "Describe a situation where you encountered a major technical blocker during a deadline.",
                "Use the STAR method (Situation, Task, Action, Result) focusing on structured debugging, team communication, and resolution."
            )
        ]

        for cat, q_text, ans_guide in cat_data:
            cit = citations[0] if citations else None
            questions.append({
                "category": cat,
                "question": q_text,
                "answer_guidance": ans_guide,
                "source_citation": cit
            })

        prep_tips = [
            "Use the STAR technique (Situation, Task, Action, Result) for behavioral & project questions.",
            "Always speak aloud your thought process during DSA coding rounds.",
            "Review your uploaded resume projects thoroughly; interviewers frequently ask deep architectural questions on them.",
            "Practice explaining high-level system design tradeoffs (SQL vs NoSQL, Caching, Load Balancing)."
        ]

        return {
            "questions": questions,
            "preparation_tips": prep_tips
        }

interview_service = InterviewService()
