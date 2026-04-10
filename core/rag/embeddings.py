import os
import numpy as np

try:
    from sentence_transformers import SentenceTransformer
except Exception:  # pragma: no cover
    SentenceTransformer = None


class EmbeddingModel:
    """
    Local embedding model for RAG.
    """

    def __init__(self):
        self.dim = int(os.getenv("EMBEDDING_DIM", "384"))
        self._mode = os.getenv("EMBEDDING_MODE", "sentence_transformers").lower().strip()
        self.model = None

        if self._mode == "sentence_transformers":
            if SentenceTransformer is None:
                raise RuntimeError(
                    "sentence-transformers is not available. "
                    "Install it or set EMBEDDING_MODE=hash."
                )
            self.model = SentenceTransformer("all-MiniLM-L6-v2")

    def embed(self, texts: list[str]):
        if self._mode == "hash":
            # Local-only deterministic fallback (no downloads).
            # Not semantically strong, but keeps RAG functional offline.
            vectors = np.zeros((len(texts), self.dim), dtype=np.float32)
            for i, t in enumerate(texts):
                for token in (t or "").lower().split():
                    h = abs(hash(token)) % self.dim
                    vectors[i, h] += 1.0
            # L2 normalize (avoid div-by-zero)
            norms = np.linalg.norm(vectors, axis=1, keepdims=True)
            norms[norms == 0] = 1.0
            return vectors / norms

        if not self.model:
            raise RuntimeError("Embedding model not initialized.")

        return self.model.encode(texts, convert_to_numpy=True)
