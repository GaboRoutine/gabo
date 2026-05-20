"""Encode article text into dense vectors.

Two pluggable backends sit behind the `EmbeddingModel` ABC. The public
surface is `load_embedder(...)` plus the model classes; dim-reduction and
plotting (`reduce`, `plot`) and the CLI live alongside for now but are not
embedding concerns — see docs/architecture.md.
"""

from gabo.embeddings.embedder import (
    EmbeddingModel,
    HFPoolingEmbedder,
    SentenceTransformerEmbedder,
    load_embedder,
)

__all__ = [
    "EmbeddingModel",
    "HFPoolingEmbedder",
    "SentenceTransformerEmbedder",
    "load_embedder",
]
