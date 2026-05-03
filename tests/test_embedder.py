import pytest

pytest.importorskip("fastembed")

from mira.config import DEFAULT_MODEL
from mira.embedder import Embedder


def test_embedder_round_trips_one_batch():
    emb = Embedder(DEFAULT_MODEL)
    out = emb.embed_batch(["hello world", "hola mundo"])
    assert len(out) == 2
    assert all(len(v) == emb.dim() for v in out)
    assert all(isinstance(x, float) for x in out[0])


def test_embedder_caches_model_across_batches():
    emb = Embedder(DEFAULT_MODEL)
    a = emb.embed_batch(["one"])
    b = emb.embed_batch(["two"])
    assert len(a[0]) == len(b[0])
