from gabo.ingestion import fetch
from gabo.store import Store


def ingestion_job(store: Store) -> int:
    return store.upsert(fetch())


def run_once() -> None:
    store = Store()
    n = ingestion_job(store)
    print(f"Hello from scheduler: ran ingestion_job once, upserted {n} article(s)")


if __name__ == "__main__":
    run_once()
