import numpy as np
from sklearn.manifold import TSNE


def tsne_reduce(
    embeddings: np.ndarray,
    perplexity: int = 15,
    seed: int = 42,
) -> np.ndarray:
    if perplexity >= len(embeddings):
        raise ValueError(
            f"perplexity ({perplexity}) must be less than n_samples ({len(embeddings)}). "
            f"Try a value below {len(embeddings)}."
        )
    tsne = TSNE(
        n_components=2,
        perplexity=perplexity,
        random_state=seed,
        init="pca",
        learning_rate="auto",
    )
    return tsne.fit_transform(embeddings)


def umap_reduce(
    embeddings: np.ndarray,
    n_neighbors: int = 10,
    min_dist: float = 0.1,
    seed: int = 42,
) -> np.ndarray:
    try:
        from umap import UMAP
    except ImportError as exc:
        raise ImportError(
            "umap-learn is required for UMAP reduction. Install it with: pip install umap-learn"
        ) from exc

    reducer = UMAP(
        n_components=2,
        n_neighbors=n_neighbors,
        min_dist=min_dist,
        random_state=seed,
    )
    return reducer.fit_transform(embeddings)
