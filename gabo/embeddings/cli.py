import argparse
import json
import os
import re

import numpy as np
from dotenv import load_dotenv


def sanitize_model_name(model_name: str) -> str:
    return re.sub(r"[^\w-]", "_", model_name)


def get_cache_path(model_name: str, cache_dir: str) -> str:
    return os.path.join(cache_dir, f"embeddings_{sanitize_model_name(model_name)}.npy")


def load_articles(data_path: str) -> list[dict]:
    if not os.path.exists(data_path):
        raise FileNotFoundError(
            f"Data file not found: {data_path}\n"
            "Use --data to specify the path to your JSON file."
        )
    with open(data_path, encoding="utf-8") as f:
        return json.load(f)


def build_texts(articles: list[dict]) -> list[str]:
    return [f"{a['title']}. {a['description']}" for a in articles]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Embed and visualize RSS articles")
    parser.add_argument("--data", default="examples.json", help="Path to JSON articles file")
    parser.add_argument("--model", default="all-MiniLM-L6-v2", help="HuggingFace model name")
    parser.add_argument(
        "--backend",
        default="sentence_transformers",
        choices=["sentence_transformers", "hf"],
        help="Embedding backend",
    )
    parser.add_argument(
        "--reducer",
        default="umap",
        choices=["tsne", "umap"],
        help="Dimensionality reduction method",
    )
    parser.add_argument(
        "--cache",
        action="store_true",
        help="Save/load embeddings from cache to avoid re-encoding",
    )
    parser.add_argument("--perplexity", type=int, default=15, help="t-SNE perplexity")
    parser.add_argument("--n_neighbors", type=int, default=10, help="UMAP n_neighbors")
    parser.add_argument("--min_dist", type=float, default=0.1, help="UMAP min_dist")
    return parser.parse_args()


def hf_login() -> None:
    load_dotenv()
    token = os.environ.get("HF_TOKEN")
    if token:
        from huggingface_hub import login
        login(token=token, add_to_git_credential=False)


def main() -> None:
    args = parse_args()
    hf_login()

    from gabo.embeddings.embedder import load_embedder
    from gabo.embeddings.reduce import tsne_reduce, umap_reduce
    from gabo.embeddings.plot import scatter

    articles = load_articles(args.data)
    texts = build_texts(articles)
    print(f"Loaded {len(articles)} articles from {args.data}")

    if args.cache:
        cache_dir = os.path.dirname(os.path.abspath(__file__))
        cache_path = get_cache_path(args.model, cache_dir)
        if os.path.exists(cache_path):
            print(f"[cache] Loading embeddings from {cache_path}")
            embeddings = np.load(cache_path)
        else:
            embedder = load_embedder(args.model, backend=args.backend)
            embeddings = embedder.encode(texts)
            np.save(cache_path, embeddings)
            print(f"[cache] Saved embeddings to {cache_path}")
    else:
        embedder = load_embedder(args.model, backend=args.backend)
        embeddings = embedder.encode(texts)

    assert embeddings.shape[0] == len(articles), (
        f"Embedding count mismatch: {embeddings.shape[0]} embeddings for {len(articles)} articles"
    )

    print(f"Embeddings shape: {embeddings.shape}. Running {args.reducer.upper()}...")

    if args.reducer == "tsne":
        coords = tsne_reduce(embeddings, perplexity=args.perplexity)
    else:
        coords = umap_reduce(embeddings, n_neighbors=args.n_neighbors, min_dist=args.min_dist)

    plot_title = f"{args.model} | {args.reducer.upper()} | {len(articles)} articles"
    scatter(coords, articles, title=plot_title)


if __name__ == "__main__":
    main()
