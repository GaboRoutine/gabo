from gabo.types import Article, Cluster


def cluster(articles: list[Article]) -> list[Cluster]:
    if not articles:
        return []
    return [
        Cluster(
            id=0,
            label="all",
            article_ids=[a.id or str(i) for i, a in enumerate(articles)],
        )
    ]


if __name__ == "__main__":
    from gabo.ingestion import fetch

    for c in cluster(fetch()):
        print(c)
