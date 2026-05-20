# gabo

Personal agentic RSS intelligence feed — semantic visualization of articles in 2D space.

![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue)

## Overview

Gabo reads a set of RSS articles, encodes them into high-dimensional semantic vectors using transformer models, and projects them into an interactive 2D scatter plot. Hovering over any dot shows the article title and description. Similar articles cluster together, making it easy to spot topic groups and outliers in your feed.

The pipeline is device-aware (CUDA → Apple MPS → CPU), supports two interchangeable embedding backends, and caches embeddings to disk so you can iterate on the visualization without re-encoding.

## Pipeline

```
JSON articles → Embed (sentence_transformers or hf) → Reduce (t-SNE / UMAP) → Plotly scatter
```

1. **Load** — read articles from a JSON file
2. **Embed** — encode `title + description` into dense vectors
3. **Reduce** — compress to 2D with t-SNE or UMAP
4. **Plot** — render an interactive Plotly scatter in the browser

## Project Structure

```
gabo/
├── gabo/                   # the modular monolith package
│   └── embeddings/
│       ├── cli.py          # CLI orchestrator
│       ├── embedder.py     # Embedding backends (SentenceTransformer + HF)
│       ├── reduce.py       # t-SNE and UMAP reducers
│       └── plot.py         # Plotly scatter renderer
├── examples.json           # Sample RSS article data
└── requirements.txt
```

## Setup

**Prerequisites:** Python 3.11+

```bash
git clone https://github.com/yourusername/gabo.git
cd gabo
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

**Environment (optional):** only needed for private HuggingFace models.

```bash
echo "HF_TOKEN=your_token_here" > .env
```

## Usage

**Quickstart** — UMAP with the default model:

```bash
python -m gabo.embeddings.cli --data examples.json
```

**Switch to t-SNE:**

```bash
python -m gabo.embeddings.cli \
  --data examples.json \
  --reducer tsne \
  --perplexity 20
```

**Use the raw HuggingFace backend with embedding cache:**

```bash
python -m gabo.embeddings.cli \
  --data examples.json \
  --backend hf \
  --model sentence-transformers/all-mpnet-base-v2 \
  --cache
```

With `--cache`, embeddings are saved next to the module as `embeddings_<model>.npy` and loaded on subsequent runs, skipping re-encoding entirely.

## CLI Reference

| Argument | Default | Description |
|---|---|---|
| `--data` | `examples.json` | Path to JSON articles file |
| `--model` | `all-MiniLM-L6-v2` | HuggingFace model name |
| `--backend` | `sentence_transformers` | `sentence_transformers` or `hf` |
| `--reducer` | `umap` | `umap` or `tsne` |
| `--n_neighbors` | `10` | UMAP n_neighbors |
| `--min_dist` | `0.1` | UMAP min_dist |
| `--perplexity` | `15` | t-SNE perplexity |
| `--cache` | off | Save/load embeddings from disk |

## Data Format

```json
[
  {
    "title": "The Dawn of Practical Quantum Computing",
    "description": "How recent breakthroughs in error correction are bringing quantum computers into commercial industries."
  }
]
```

Only `title` and `description` are required. The pipeline concatenates them as `"title. description"` before encoding.

## Frontend

The user-facing UI lives in a separate repo: [**fluxio**](../fluxio) — a static, passive client that renders feeds, article details, and daily digests produced by the Gabo backend. It's a single `index.html` with React-via-CDN; no build step. See the [`fluxio` README](../fluxio/README.md) for the design system, data shape, and the architectural reasoning for keeping it static. The contract between the two repos is the JSON `Article` shape defined in [`gabo/types.py`](gabo/types.py).

## Architecture

Gabo's **target** architecture is a modular monolith — a single deployable Python application split into bounded modules (`ingestion`, `embeddings`, `clustering`, `store`, `api`, `scheduler`).

**Today, only the embeddings slice is implemented**, and even that module bundles concerns that will move out: dim reduction, plotting, and the CLI entry point currently live alongside the embedders (`gabo/embeddings/`) because there is no other home yet. The code is now packaged — `pyproject.toml` plus `__init__.py` in every module — so `import gabo.<module>` is the single stable import path and the boundary rules below are enforceable.

The full target structure, build order (packaging → ingestion → store → api → clustering → scheduler), module boundary rules, and deployment plan are documented in [`docs/architecture.md`](docs/architecture.md).

**Key design choices currently in the code:**

- **Pluggable embedders.** `EmbeddingModel` is an abstract base class with a single `encode(texts) -> np.ndarray` method. `SentenceTransformerEmbedder` wraps the managed sentence-transformers API; `HFPoolingEmbedder` uses raw Transformers with manual mean pooling. Swap backends with `--backend`, no code changes.
- **Device awareness.** `HFPoolingEmbedder` auto-selects CUDA → Apple MPS → CPU at init time.
- **Embedding cache.** `--cache` saves a `.npy` file keyed by model name and skips encoding on subsequent runs.
- **Reducer tradeoff.** UMAP is faster and preserves more global structure; t-SNE produces tighter local clusters. UMAP is the default.

## Tech Stack

| Layer | Library |
|---|---|
| Embeddings | `sentence-transformers`, `transformers`, `torch` |
| Dim reduction | `scikit-learn` (t-SNE), `umap-learn` |
| Visualization | `plotly` |
| Data | `numpy`, `pandas` |
| Config | `python-dotenv` |

## Roadmap

- Direct RSS ingestion (replace static JSON with live feed fetching)
- Clustering overlay with labeled topic regions (HDBSCAN)
- Per-cluster topic extraction via LLM summarization
- Vector store persistence (Chroma or FAISS) for incremental updates
- Web UI wrapper around the scatter output

## AI Assistant Skills

Automation skills used while developing Gabo (code review, PR creation, doc updates, etc.) live in a **separate, tool-agnostic repository**. The skills are written once in plain markdown and installed into the right location for whichever AI assistant is in use — Claude Code, GitHub Copilot, Cursor, Windsurf, Codex, and others.

This keeps the Gabo repo focused on the project itself and avoids vendor lock-in to any one AI tool.

> Skills repo: [`gabo-skills`](../gabo-skills) — one canonical markdown source, install script emits Claude Code / Cursor / Copilot / Windsurf / Codex formats. Also registers Anthropic's [`engineering`](https://github.com/anthropics/knowledge-work-plugins) plugin into the project's Claude Code settings.

## License

MIT
