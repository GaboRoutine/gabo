from gabo.types import Article


def fetch(feed_url: str | None = None) -> list[Article]:
    return [
        Article(
            title="Hello from ingestion",
            description=f"Stub article (feed_url={feed_url!r}). Real impl will use feedparser.",
            source="gabo.ingestion",
            url=feed_url,
            id="stub-1",
        )
    ]


if __name__ == "__main__":
    for article in fetch("https://example.com/feed.xml"):
        print(article)
