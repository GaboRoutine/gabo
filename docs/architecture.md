# Architecture

Gabo is built as a **modular monolith**: a single deployable Python application split into well-bounded modules with clean interfaces. This document describes the target structure, the rationale, and the conventions that keep th0e modules decoupled.

---

## Rationale

The pipeline is sequential and schedule-driven — not latency-sensitive or high-concurrency. The complexity cost of microservices isn't justified for a personal intelligence feed.

A modular monolith gives us:

- **Single deployment** — one Docker image, one process, one log stream
- **Zero network overhead** between pipeline steps
- **Fast iteration** — no service contracts to maintain while the design is still settling
- **Optionality** — if a module ever needs to scale independently, clean interfaces make extraction a refactor rather than a rewrite

The cost we accept: bottlenecks (most likely embedding) can't be scaled in isolation. This is acceptable until throughput becomes a real constraint.

---

## Module Breakdown

```
gabo/
├── ingestion/      # fetch and parse RSS feeds
├── embeddings/     # encode text → vectors  (exists today)
├── clustering/     # HDBSCAN + topic labels
├── store/          # vector DB client
├── api/            # FastAPI routes
├── scheduler/      # APScheduler jobs
└── run.py          # orchestrator entry point
```

Each module owns its logic and exposes a narrow interface. Nothing reaches into another module's internals.

### `ingestion/`
Pulls RSS feeds, parses them into the canonical article shape (`{title, description, source, date, url}`), and hands them off to the embedding step.
- Library: `feedparser`
- Output: `list[Article]`

### `embeddings/`
Encodes article text into dense vectors. Already exists with two pluggable backends behind the `EmbeddingModel` abstract base class.
- Libraries: `sentence-transformers`, `transformers`, `torch`
- Output: `np.ndarray` of shape `(n_articles, embedding_dim)`

### `clustering/`
Groups vectors into topic clusters and labels each cluster.
- Libraries: `hdbscan` for clustering; `KeyBERT` or Claude API for labelling
- Output: `list[Cluster]` with `id`, `label`, `article_ids`

### `store/`
Persists vectors and metadata for retrieval and incremental updates.
- Backend: PostgreSQL + `pgvector` (SQL queries alongside vector search)
- Interface: `store.upsert(articles, vectors)`, `store.search(query_vector, k)`

### `api/`
Exposes the system over HTTP for the frontend to consume.
- Library: `FastAPI`
- Endpoints: `/feed`, `/search`, `/clusters`, `/article/{id}`

### `scheduler/`
Runs ingestion and embedding on a cron schedule.
- Library: `APScheduler` (single-machine, in-process)

### `run.py`
Thin orchestrator — wires modules together for one-off pipeline runs and exposes the FastAPI app for serving.

---

## Module Boundary Rules

To keep the monolith from degrading into a tangle:

1. **No cross-module imports of internals.** Modules expose a public surface (a single `__init__.py` or top-level function) and consumers only touch that.
2. **Data flows in one direction.** Ingestion → embeddings → clustering → store → api. No reverse edges.
3. **Shared types live at the top level** in a `types.py` or `models.py`, not inside any module.
4. **No module knows how it's deployed.** No FastAPI imports inside `embeddings/`, no scheduler decorators inside `ingestion/`.

These rules are what make future microservice extraction cheap.

---

## Technology Choices

| Concern | Choice | Reason |
|---|---|---|
| Language | Python 3.11+ | ML libraries live here; one language across all modules |
| RSS ingestion | `feedparser` | Mature, handles malformed feeds gracefully |
| Embeddings | `sentence-transformers` + `transformers` | Existing module; covers managed and raw HF backends |
| Clustering | `hdbscan` | Density-based; handles variable cluster sizes and outliers |
| Topic labels | `KeyBERT` or Claude API | KeyBERT for speed; Claude for quality when labels matter |
| Vector store | PostgreSQL + `pgvector` | SQL + vector search in one place; easy to operate |
| Scheduler | `APScheduler` | Single-machine cron without external dependencies |
| API | `FastAPI` | Native async, type hints, OpenAPI for free |
| Frontend | `Next.js` (separate repo) | Talks to FastAPI; not part of the monolith |
| Containerization | Docker Compose | Backend + Postgres in one compose file |

---

## Target File Layout

```
gabo/
├── gabo/                       # the modular monolith package
│   ├── __init__.py
│   ├── types.py                # shared dataclasses: Article, Cluster, etc.
│   ├── ingestion/
│   │   ├── __init__.py
│   │   └── fetcher.py
│   ├── embeddings/             # current module, refactored into the package
│   │   ├── __init__.py
│   │   ├── embedder.py
│   │   ├── reduce.py
│   │   └── plot.py
│   ├── clustering/
│   │   ├── __init__.py
│   │   ├── cluster.py
│   │   └── labeler.py
│   ├── store/
│   │   ├── __init__.py
│   │   └── vector_db.py
│   ├── api/
│   │   ├── __init__.py
│   │   └── routes.py
│   └── scheduler/
│       ├── __init__.py
│       └── jobs.py
├── run.py                      # orchestrator entry point
├── examples.json
├── requirements.txt
├── docker-compose.yml
└── docs/
    └── architecture.md
```

Frontend lives in a separate repository and consumes the FastAPI endpoints.

---

## Deployment

A single Docker Compose file brings up the backend container alongside Postgres with `pgvector`. The container runs `uvicorn` for the API, with `APScheduler` jobs registered at startup for background ingestion.

```yaml
services:
  gabo:
    build: .
    ports: ["8000:8000"]
    depends_on: [db]
  db:
    image: ankane/pgvector
    volumes: [pgdata:/var/lib/postgresql/data]
```

---

## When to Revisit

The monolith is the right answer until one of these triggers:

- More than one user hits the API concurrently and the embedding step blocks request latency
- Embedding throughput becomes the bottleneck and needs horizontal scaling
- A module needs to be exposed as a standalone public API (e.g. selling embeddings as a service)

At that point, the embedding module is the first candidate for extraction — it has the clearest interface and the highest resource demand.
