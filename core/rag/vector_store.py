import faiss
import numpy as np
import os
import pickle


class VectorStore:
    """
    FAISS-based vector store with disk persistence.
    """

    def __init__(
        self,
        dim: int,
        index_path: str = "storage/faiss.index",
        data_path: str = "storage/faiss.pkl",
    ):
        self.dim = dim
        self.index_path = index_path
        self.data_path = data_path

        os.makedirs(os.path.dirname(index_path), exist_ok=True)

        if os.path.exists(index_path) and os.path.exists(data_path):
            self.index = faiss.read_index(index_path)
            with open(data_path, "rb") as f:
                self.data = pickle.load(f)
            self._sanitize_loaded_data()
        else:
            self.index = faiss.IndexFlatL2(dim)
            self.data = []

    def add(self, vectors: np.ndarray, metadata: list[dict]):
        self.index.add(vectors)
        self.data.extend(metadata)
        self._persist()

    def search(self, query_vector: np.ndarray, k: int = 10):
        if self.index.ntotal == 0:
            return []

        query_vector = np.asarray(query_vector, dtype=np.float32)
        distances, indices = self.index.search(query_vector, k)

        seen = set()
        results = []

        for dist, i in zip(distances[0], indices[0]):
            if i == -1:
                continue

            if i < len(self.data):
                item_id = id(self.data[i])
                if item_id not in seen:
                    seen.add(item_id)
                    results.append(self.data[i])

        return results


    def _persist(self):
        faiss.write_index(self.index, self.index_path)
        with open(self.data_path, "wb") as f:
            pickle.dump(self.data, f)

    def _sanitize_loaded_data(self):
        """
        Drop malformed/low-quality records from persisted metadata and
        rebuild the index if the metadata length no longer matches ntotal.
        """
        if not isinstance(self.data, list):
            self.data = []
            self.index = faiss.IndexFlatL2(self.dim)
            self._persist()
            return

        cleaned = []
        for item in self.data:
            if not isinstance(item, dict):
                continue
            title = str(item.get("title") or "").strip()
            if not title:
                continue
            price = item.get("price")
            if price is None:
                continue
            cleaned.append(item)

        if len(cleaned) == len(self.data) and self.index.ntotal == len(self.data):
            return

        # We cannot safely recover original vectors for removed entries, so we
        # rebuild an empty index+metadata. Fresh searches will re-index products.
        self.data = []
        self.index = faiss.IndexFlatL2(self.dim)
        self._persist()
