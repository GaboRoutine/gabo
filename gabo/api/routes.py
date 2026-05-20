from gabo.ingestion import fetch
from gabo.store import Store
from gabo.types import Article

_store: Store | None = None


def _get_store() -> Store:
    global _store
    if _store is None:
        _store = Store()
        _store.upsert(fetch())
    return _store


def _to_dict(article: Article) -> dict:
    return {
        "id": article.id,
        "title": article.title,
        "description": article.description,
        "source": article.source,
        "url": article.url,
    }


def feed() -> list[dict]:
    return [_to_dict(a) for a in _get_store().search(query_vector=[], k=100)]


def search(q: str, k: int = 5) -> list[dict]:
    return [_to_dict(a) for a in _get_store().search(query_vector=[], k=k)]


if __name__ == "__main__":
    import json

    print("GET /feed →")
    print(json.dumps(feed(), indent=2))
    print("\nGET /search?q=hello →")
    print(json.dumps(search("hello"), indent=2))
