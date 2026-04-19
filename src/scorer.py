import numpy as np
import pandas as pd
from sklearn.preprocessing import MinMaxScaler

WEIGHTS = {
    "semantic_score": 0.45,
    "keyword_score": 0.25,
    "experience_score": 0.20,
    "education_score": 0.10,
}



def _normalize_columns(df: pd.DataFrame, score_cols: list[str]) -> pd.DataFrame:
    scaler = MinMaxScaler()
    values = df[score_cols].fillna(0.0).to_numpy(dtype=float)

    if len(df) == 1:
        # Keep single-candidate scoring stable.
        return pd.DataFrame(np.ones_like(values), columns=score_cols)

    normed = scaler.fit_transform(values)
    return pd.DataFrame(normed, columns=score_cols)


def compute_final_scores(df: pd.DataFrame) -> pd.DataFrame:
    """Compute weighted composite score and rank."""
    if df.empty:
        return df.copy()

    score_cols = list(WEIGHTS.keys())
    missing_cols = [col for col in score_cols if col not in df.columns]
    if missing_cols:
        raise ValueError(f"Missing score columns: {missing_cols}")

    normed_df = _normalize_columns(df, score_cols)
    weight_vec = np.array(list(WEIGHTS.values()), dtype=float)

    scored = df.copy()
    scored["final_score"] = np.round(normed_df.to_numpy() @ weight_vec * 100, 2)
    scored["rank"] = scored["final_score"].rank(ascending=False, method="first").astype(int)

    return scored.sort_values("final_score", ascending=False).reset_index(drop=True)


def add_tier_labels(df: pd.DataFrame) -> pd.DataFrame:
    """Classify candidates into human-readable recommendation tiers."""
    if df.empty:
        return df.copy()

    labeled = df.copy()
    conditions = [
        labeled["final_score"] >= 75,
        labeled["final_score"] >= 50,
        labeled["final_score"] >= 25,
    ]
    choices = ["Strong Match", "Moderate Match", "Weak Match"]
    labeled["tier"] = np.select(conditions, choices, default="Not Suitable")

    return labeled
