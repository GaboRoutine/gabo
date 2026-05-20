"""Persist articles and their vectors for retrieval and incremental updates.

Real implementation will use PostgreSQL + pgvector. This stub keeps
everything in process memory so the API and scheduler can be wired up.
"""

from gabo.store.vector_db import Store

__all__ = ["Store"]
