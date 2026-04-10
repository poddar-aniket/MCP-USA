import pickle
import numpy as np
import faiss

from core.rag.vector_store import VectorStore


def test_vector_store_sanitizes_bad_metadata(tmp_path):
    index_path = tmp_path / "faiss.index"
    data_path = tmp_path / "faiss.pkl"

    index = faiss.IndexFlatL2(384)
    index.add(np.zeros((1, 384), dtype=np.float32))
    faiss.write_index(index, str(index_path))

    # Empty title should be dropped by sanitizer.
    with open(data_path, "wb") as f:
        pickle.dump([{"title": "", "price": 10}], f)

    store = VectorStore(dim=384, index_path=str(index_path), data_path=str(data_path))
    assert store.index.ntotal == 0
    assert store.data == []
