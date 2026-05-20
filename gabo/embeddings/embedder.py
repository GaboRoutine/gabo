import abc
import numpy as np


class EmbeddingModel(abc.ABC):
    @abc.abstractmethod
    def encode(self, texts: list[str]) -> np.ndarray:
        ...


class SentenceTransformerEmbedder(EmbeddingModel):
    def __init__(self, model_name: str) -> None:
        from sentence_transformers import SentenceTransformer
        self.model = SentenceTransformer(model_name)

    def encode(self, texts: list[str]) -> np.ndarray:
        return self.model.encode(texts, show_progress_bar=True, convert_to_numpy=True)


class HFPoolingEmbedder(EmbeddingModel):
    def __init__(self, model_name: str, batch_size: int = 32) -> None:
        import torch
        from transformers import AutoTokenizer, AutoModel

        self.batch_size = batch_size
        self.tokenizer = AutoTokenizer.from_pretrained(model_name)
        self.model = AutoModel.from_pretrained(model_name)

        if torch.cuda.is_available():
            self.device = torch.device("cuda")
        elif torch.backends.mps.is_available():
            self.device = torch.device("mps")
        else:
            self.device = torch.device("cpu")

        self.model.to(self.device)
        self.model.eval()

    def encode(self, texts: list[str]) -> np.ndarray:
        import torch

        batches = []
        for i in range(0, len(texts), self.batch_size):
            batch = texts[i : i + self.batch_size]
            inputs = self.tokenizer(
                batch, padding=True, truncation=True, max_length=512, return_tensors="pt"
            )
            inputs = {k: v.to(self.device) for k, v in inputs.items()}
            with torch.no_grad():
                output = self.model(**inputs)
            embeddings = self._mean_pool(output.last_hidden_state, inputs["attention_mask"])
            batches.append(embeddings)
        return np.concatenate(batches, axis=0)

    def _mean_pool(self, token_embeddings, attention_mask) -> np.ndarray:
        mask_expanded = attention_mask.unsqueeze(-1).expand(token_embeddings.size()).float()
        numerator = (token_embeddings * mask_expanded).sum(dim=1)
        denominator = mask_expanded.sum(dim=1).clamp(min=1e-9)
        return (numerator / denominator).cpu().numpy()


def load_embedder(
    model_name: str,
    backend: str = "sentence_transformers",
    **kwargs,
) -> EmbeddingModel:
    if backend == "sentence_transformers":
        return SentenceTransformerEmbedder(model_name)
    elif backend == "hf":
        return HFPoolingEmbedder(model_name, **kwargs)
    else:
        raise ValueError(f"Unknown backend '{backend}'. Choose 'sentence_transformers' or 'hf'.")
