"""Semantic + visual shot embeddings, clustering, and redundancy detection."""

import numpy as np
from sklearn.cluster import KMeans
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


def build_shot_embeddings_and_clusters(shot_records: list[dict]) -> tuple[list[list[float]], list[int], list[bool]]:
    """Compute normalized multimodal embeddings, KMeans cluster IDs, and redundancy flags."""
    n = len(shot_records)
    if n == 0:
        return [], [], []
    if n == 1:
        return [[1.0, 0.0, 0.0, 0.0]], [0], [False]

    texts = [
        f"{r.get('subject', '')} {r.get('caption', '')} {' '.join(r.get('tags', []))} {r.get('transcript', '')} {r.get('emotion', '')}"
        for r in shot_records
    ]

    vectorizer = TfidfVectorizer(max_features=32, stop_words="english")
    try:
        text_matrix = vectorizer.fit_transform(texts).toarray()
    except ValueError:
        text_matrix = np.zeros((n, 4), dtype=np.float32)

    # Numeric visual/audio signature vector
    numeric_feats = np.array(
        [
            [
                float(r.get("quality_score", 50.0)) / 100.0,
                float(r.get("blur_score", 50.0)) / 100.0,
                float(r.get("exposure_score", 50.0)) / 100.0,
                min(1.0, float(r.get("faces_count", 0)) / 3.0),
                min(1.0, float(r.get("bpm", 90.0)) / 180.0),
                1.0 if r.get("shot_type") == "wide" else (0.5 if r.get("shot_type") == "medium" else 0.0),
            ]
            for r in shot_records
        ],
        dtype=np.float32,
    )

    combined = np.hstack([text_matrix.astype(np.float32), numeric_feats * 0.65])
    norms = np.linalg.norm(combined, axis=1, keepdims=True)
    norms[norms == 0] = 1.0
    normalized = combined / norms

    n_clusters = min(max(1, n // 2), 5)
    if n_clusters > 1:
        kmeans = KMeans(n_clusters=n_clusters, n_init="auto", random_state=42)
        clusters = [int(c) for c in kmeans.fit_predict(normalized)]
    else:
        clusters = [0] * n

    sim_matrix = cosine_similarity(normalized)
    redundant_flags = [False] * n
    for i in range(n):
        for j in range(i):
            if sim_matrix[i, j] >= 0.94 and shot_records[i].get("shot_type") == shot_records[j].get("shot_type"):
                # Flag the lower-quality shot as redundant
                q_i = float(shot_records[i].get("quality_score", 0.0))
                q_j = float(shot_records[j].get("quality_score", 0.0))
                if q_i <= q_j:
                    redundant_flags[i] = True
                else:
                    redundant_flags[j] = True

    embeddings = [vec.round(4).tolist() for vec in normalized]
    return embeddings, clusters, redundant_flags
