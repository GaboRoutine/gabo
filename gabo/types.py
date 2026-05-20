"""Shared types that cross module boundaries.

These dataclasses are the canonical shapes every module reads or writes.
Keeping them at the package top level (not inside any one module) is what
makes the "no cross-module imports of internals" rule enforceable.
"""

from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class Article:
    title: str
    description: str
    source: str | None = None
    date: datetime | None = None
    url: str | None = None
    id: str | None = None


@dataclass
class Cluster:
    id: int
    label: str
    article_ids: list[str] = field(default_factory=list)
