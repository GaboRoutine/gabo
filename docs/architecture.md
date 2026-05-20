# Architecture

Gabo is planned as a **modular monolith**: a single deployable Python application split into well-bounded modules with clean interfaces. This document describes the target structure, the rationale, the build order to get there, and the conventions that keep the modules decoupled.

---

## Current State

The code is now a proper package: `pyproject.toml` at the root and `gabo/` holding every module. `embeddings/` is the only slice with real logic (embedder, reducer, plotter, CLI) — the rest (`ingestion`, `clustering`, `store`, `api`, `scheduler`) exist as stubs that wire the pipeline shape together but don't yet do the real work. Packaging means `import gabo.<module>` is the single stable import path; the CLI no longer mutates `sys.path`.

The gap between this document and the code is intentional: shape the destination on paper, then ship vertical slices toward it. See [Build Order](#build-order) for the sequencing.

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

## Target Module Breakdown

```
gabo/
├── ingestion/      # fetch and parse RSS feeds
├── embeddings/     # encode text → vectors  (partial today)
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
Encodes article text into dense vectors. Partial today: two pluggable backends behind the `EmbeddingModel` abstract base class are in place, but the module also currently hosts dim-reduction (`reduce.py`), plotting (`plot.py`), and a visualization CLI (`cli.py`, runnable via `python -m gabo.embeddings.cli`). Reduction and plotting aren't embedding concerns and will move out to a sibling `visualization/` slice (or to the API); the CLI is a standalone embed→reduce→plot demo, distinct from the top-level `run.py` pipeline orchestrator. They live here for now because there is no other home yet — but the module's public surface, once trimmed, is just `encode(texts) -> np.ndarray`.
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
| Frontend | Static HTML/JS (separate repo: [`fluxio`](../../fluxio)) | "Static and passive" per the design spec; fetches `/feed` and `/digest` from the FastAPI backend |
| Containerization | Docker Compose | Backend + Postgres in one compose file |
| Packaging | `pyproject.toml` + `gabo/` package | One install path, console scripts, dev-deps extras |

---

## Packaging and Shared Types

Two foundational pieces had to land before any new module could ship. Both are now in place:

1. **Package layout.** ✅ The loose `embeddings/` scripts are now a proper Python package: `gabo/embeddings/__init__.py`, a top-level `pyproject.toml`, and `[tool.setuptools.packages.find]` discovering `gabo*`. This removed the old `sys.path` mutation in the CLI and gives every module a single, stable import path. Without it, the "no cross-module imports of internals" rule below would be unenforceable — there would be no module boundaries to violate. (A `gabo` console script under `[project.scripts]` is still TODO.)

2. **Shared types.** ✅ The article shape now lives in `gabo/types.py` as an `Article` dataclass (`title`, `description`, optional `source`, `date`, `url`, `id`). The old `list[dict]` plumbing broke loudly on missing keys and would have gotten worse the moment `ingestion/` emitted more fields. Every later module (`store`, `clustering`, `api`) reads or writes `Article`, so a typed shape was cheaper to introduce now than to retrofit.

These were prerequisites for the [Build Order](#build-order) below, not parallel tracks.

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
│   │   ├── plot.py
│   │   └── cli.py              # embed→reduce→plot visualization CLI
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
├── pyproject.toml              # package metadata, deps, [project.scripts]
├── docker-compose.yml
└── docs/
    └── architecture.md
```

Frontend lives in a separate repository ([`fluxio`](../../fluxio)) and consumes the FastAPI endpoints. v0 ships as a single static HTML file with React-via-CDN — no build step, no toolchain. The decision to keep it that way (vs. introducing Vite/Next.js) is recorded in the fluxio README; the trigger to revisit is documented there.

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

## Build Order

Six modules from one is a big jump. Slices ship in this order to avoid the doc drifting further ahead of the code:

1. **Packaging + types.** ✅ Landed: `pyproject.toml`, the `gabo/` package, and `gabo/types.py` with `Article`/`Cluster` are in place, and `embeddings/` has moved under the package. No new behavior — pure structural prep, but every later step assumes it.
2. **`ingestion/`.** Replace static `examples.json` with `feedparser`-backed RSS fetching. Emits `list[Article]`. Smallest module that proves the boundary rules work end-to-end.
3. **`store/`.** Postgres + `pgvector` via Docker Compose. `upsert(articles, vectors)` + `search(vector, k)`. First slice with persistent state — also where the modular monolith starts paying for itself, because there is finally something worth keeping between runs.
4. **`api/`.** FastAPI exposing `/feed`, `/search`. Read-only over the store. Cheap once the store exists; pointless before.
5. **`clustering/`.** HDBSCAN + label generation, writing cluster metadata back to the store. Becomes interesting once there are enough persisted articles to cluster meaningfully.
6. **`scheduler/`.** APScheduler cron jobs for ingestion and re-clustering. Last because it only buys value once the rest of the pipeline is stable enough to leave running unattended.

Clustering, API, and scheduler all come after the store — there is nothing meaningful to serve, cluster, or schedule until articles live in pgvector. Resisting the urge to build the API first is the main discipline this order enforces.

---

## When to Revisit

The monolith is the right answer until one of these triggers:

- More than one user hits the API concurrently and the embedding step blocks request latency
- Embedding throughput becomes the bottleneck and needs horizontal scaling
- A module needs to be exposed as a standalone public API (e.g. selling embeddings as a service)

At that point, the embedding module is the first candidate for extraction — it has the clearest interface and the highest resource demand.
