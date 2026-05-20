"""Group article vectors into topic clusters and label each cluster.

Real implementation will use HDBSCAN for clustering and KeyBERT or the
Claude API for labels. This stub buckets everything into a single cluster.
"""

from gabo.clustering.cluster import cluster

__all__ = ["cluster"]
