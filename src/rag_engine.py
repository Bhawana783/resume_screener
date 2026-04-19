import numpy as np
import pandas as pd
from sklearn.metrics.pairwise import cosine_similarity

from .embedder import build_faiss_index, embed_texts


def _safe_k(total_items: int, k: int) -> int:
    return max(1, min(total_items, k))


def retrieve_top_k(df: pd.DataFrame, jd_text: str, k: int = 10) -> pd.DataFrame:
    """
    Retrieve top-K most semantically similar candidates to a JD.

    Uses FAISS when available and falls back to sklearn cosine similarity.
    """
    if df.empty:
        return df.copy()

    resume_texts = df["raw_text"].fillna("").astype(str).tolist()
    all_texts = resume_texts + [jd_text]
    embeddings = embed_texts(all_texts)

    resume_embeddings = embeddings[:-1]
    jd_embedding = embeddings[-1:]
    k = _safe_k(len(df), k)

    index = build_faiss_index(resume_embeddings)
    if index is not None:
        scores, indices = index.search(jd_embedding, k)
        top_k_df = df.iloc[indices[0]].copy()
        top_k_df["semantic_score"] = np.clip(scores[0], 0.0, 1.0)
    else:
        sims = cosine_similarity(jd_embedding, resume_embeddings).flatten()
        top_indices = np.argsort(-sims)[:k]
        top_k_df = df.iloc[top_indices].copy()
        top_k_df["semantic_score"] = np.clip(sims[top_indices], 0.0, 1.0)

    return top_k_df.reset_index(drop=True)
