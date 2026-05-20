"""HTTP API exposing the store and clusters to the frontend.

Real implementation will use FastAPI with `/feed`, `/search`, `/clusters`,
and `/article/{id}` routes. This stub exposes the same surface as plain
Python functions so the contract can be exercised without a web server.
"""

from gabo.api.routes import feed, search

__all__ = ["feed", "search"]
