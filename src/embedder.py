import numpy as np

try:
    import faiss  # type: ignore
except Exception:  # noqa: BLE001
    faiss = None

try:
    from sentence_transformers import SentenceTransformer
except Exception:  # noqa: BLE001
    SentenceTransformer = None  # type: ignore[assignment]

MODEL_NAME = "all-MiniLM-L6-v2"
_model: object | None = None


def get_model():
    """Lazily load the sentence-transformer model."""
    if SentenceTransformer is None:
        raise ModuleNotFoundError(
            "sentence_transformers is not installed. "
            "Install with: python -m pip install sentence-transformers"
        )

    global _model
    if _model is None:
        _model = SentenceTransformer(MODEL_NAME)
    return _model


def embed_texts(texts: list[str]) -> np.ndarray:
    """Return L2-normalized embeddings as float32."""
    model = get_model()
    embeddings = model.encode(texts, convert_to_numpy=True, show_progress_bar=False)
    embeddings = embeddings.astype(np.float32)
    norms = np.linalg.norm(embeddings, axis=1, keepdims=True)
    norms = np.where(norms == 0, 1.0, norms)
    return embeddings / norms


def build_faiss_index(embeddings: np.ndarray):
    """Build a FAISS inner-product index when available."""
    if faiss is None:
        return None

    dim = embeddings.shape[1]
    index = faiss.IndexFlatIP(dim)
    index.add(embeddings)
    return index
