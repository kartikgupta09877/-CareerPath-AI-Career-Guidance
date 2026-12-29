import logging
from typing import List
from app.core.config import settings

logger = logging.getLogger(__name__)

_st_model = None

def get_sentence_transformer_model():
    global _st_model
    if _st_model is None:
        try:
            from sentence_transformers import SentenceTransformer
            logger.info(f"Loading local SentenceTransformer model: {settings.EMBEDDING_MODEL}")
            # Do not block uploads while a machine without model assets waits for an
            # unavailable model hub. Deployments that want first-run downloads can
            # explicitly opt in with ALLOW_MODEL_DOWNLOAD=true.
            _st_model = SentenceTransformer(
                settings.EMBEDDING_MODEL,
                local_files_only=not settings.ALLOW_MODEL_DOWNLOAD,
            )
        except Exception as e:
            logger.error(f"Error loading SentenceTransformer: {e}")
            _st_model = None
    return _st_model

class Embedder:
    def __init__(self):
        self.provider = settings.EMBEDDING_PROVIDER

    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        if not texts:
            return []

        # Default / local sentence-transformers. Respect the configured provider
        # instead of loading model weights for hash- or Gemini-based deployments.
        if self.provider in {"sentence-transformers", "sentence_transformers"}:
            model = get_sentence_transformer_model()
            if model is not None:
                try:
                    embeddings = model.encode(texts, convert_to_numpy=True).tolist()
                    return embeddings
                except Exception as e:
                    logger.error(f"SentenceTransformer encoding error: {e}")

        # Fallback Gemini embeddings if API key exists
        if settings.LLM_API_KEY and settings.EMBEDDING_PROVIDER == "gemini":
            try:
                from google import genai
                client = genai.Client(api_key=settings.LLM_API_KEY)
                res = client.models.embed_content(
                    model="text-embedding-004",
                    contents=texts
                )
                return [e.values for e in res.embeddings]
            except Exception as e:
                logger.error(f"Gemini embedding fallback failed: {e}")

        # Fallback dummy zero-vector or basic hash vector if no model loaded
        logger.warning("Using fallback hash embedding generator")
        def hash_embed(text: str) -> List[float]:
            import hashlib
            vec = [0.0] * 384
            words = text.lower().split()
            for i, word in enumerate(words):
                h = int(hashlib.md5(word.encode()).hexdigest(), 16)
                idx = h % 384
                vec[idx] += 1.0 / (i + 1)
            # normalize
            norm = sum(v * v for v in vec) ** 0.5 or 1.0
            return [v / norm for v in vec]

        return [hash_embed(t) for t in texts]

    def embed_query(self, query: str) -> List[float]:
        res = self.embed_texts([query])
        return res[0] if res else [0.0] * 384

embedder = Embedder()
