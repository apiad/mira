"""Thin fastembed wrapper. Lazy model load; one model per process."""
from __future__ import annotations

from functools import lru_cache
from typing import Iterable


class Embedder:
    """Stateless façade over fastembed's TextEmbedding."""

    def __init__(self, model_id: str):
        self.model_id = model_id
        self._model = None
        self._dim: int | None = None

    def _load(self):
        if self._model is None:
            from fastembed import TextEmbedding  # local import — heavy
            self._model = TextEmbedding(model_name=self.model_id)
            # probe dimension once
            sample = list(self._model.embed(["dim probe"]))
            self._dim = len(sample[0])
        return self._model

    def dim(self) -> int:
        self._load()
        assert self._dim is not None
        return self._dim

    def embed_batch(self, texts: Iterable[str]) -> list[list[float]]:
        model = self._load()
        return [list(map(float, vec)) for vec in model.embed(list(texts))]


@lru_cache(maxsize=4)
def get_embedder(model_id: str) -> Embedder:
    return Embedder(model_id)
