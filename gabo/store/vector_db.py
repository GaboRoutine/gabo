from gabo.types import Article


class Store:
    def __init__(self) -> None:
        self._articles: dict[str, Article] = {}
        self._vectors: dict[str, list[float]] = {}

    def upsert(
        self,
        articles: list[Article],
        vectors: list[list[float]] | None = None,
    ) -> int:
        if vectors is None:
            vectors = [[] for _ in articles]
        if len(vectors) != len(articles):
            raise ValueError(
                f"articles ({len(articles)}) and vectors ({len(vectors)}) length mismatch"
            )
        for article, vector in zip(articles, vectors):
            key = article.id or article.title
            self._articles[key] = article
            self._vectors[key] = list(vector)
        return len(articles)

    def search(self, query_vector: list[float], k: int = 5) -> list[Article]:
        return list(self._articles.values())[:k]

    def __len__(self) -> int:
        return len(self._articles)


if __name__ == "__main__":
    from gabo.ingestion import fetch

    store = Store()
    n = store.upsert(fetch())
    top = store.search(query_vector=[], k=1)
    print(f"Hello from store: upserted {n}; first match: {top[0]!r}")
