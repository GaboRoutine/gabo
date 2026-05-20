"""Orchestrator: wires the modules together for a one-shot pipeline run.

Hello-world version. The embedding step is intentionally skipped here — the
existing `embeddings/` folder lives at the repo root today and will be moved
into `gabo/embeddings/` as part of the packaging slice (see
docs/architecture.md → Build Order).
"""

from gabo.clustering import cluster
from gabo.ingestion import fetch
from gabo.store import Store


def main() -> None:
    print("Hello from gabo.run — pipeline:")

    articles = fetch()
    print(f"  ingestion  → {len(articles)} article(s)")

    store = Store()
    n = store.upsert(articles)
    print(f"  store      → upserted {n}")

    clusters = cluster(articles)
    print(f"  clustering → {len(clusters)} cluster(s): {[c.label for c in clusters]}")


if __name__ == "__main__":
    main()
