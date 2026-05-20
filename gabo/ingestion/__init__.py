"""Fetch and parse RSS feeds into Article objects.

Real implementation will use `feedparser`. This stub returns hardcoded data
so the rest of the pipeline can be wired and exercised end-to-end.
"""

from gabo.ingestion.fetcher import fetch

__all__ = ["fetch"]
