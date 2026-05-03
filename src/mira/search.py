"""Search legs (FTS, vector, hybrid) and Reciprocal Rank Fusion."""
from __future__ import annotations

import fnmatch
from dataclasses import dataclass, field
from typing import Literal

from mira.config import Config
from mira.db import DocBody, documents, open_db, vectors
from mira.embedder import get_embedder


@dataclass
class Hit:
    rank: int
    score: float
    path: str
    kind: str | None
    tags: list[str]
    mtime: float
    snippet: str
    chunk_id: str | None = None


@dataclass
class SearchFilters:
    paths: list[str] = field(default_factory=list)
    kind: str | None = None
    tags: list[str] = field(default_factory=list)
    tag_mode: Literal["any", "all"] = "any"
    since: float | None = None
    until: float | None = None


def _snippet(body: str, max_len: int = 240) -> str:
    body = body.strip()
    if len(body) <= max_len:
        return body
    return body[:max_len].rsplit(" ", 1)[0] + "…"


def _passes_filters(body: DocBody | None, f: SearchFilters | None) -> bool:
    if f is None:
        return True
    if body is None:
        return False
    p = body.path
    if f.paths and not any(fnmatch.fnmatch(p, g) for g in f.paths):
        return False
    if f.kind and body.kind != f.kind:
        return False
    if f.tags:
        dtags = set(body.tags or [])
        if f.tag_mode == "all" and not set(f.tags).issubset(dtags):
            return False
        if f.tag_mode == "any" and not (set(f.tags) & dtags):
            return False
    mt = float(body.mtime or 0.0)
    if f.since is not None and mt < f.since:
        return False
    if f.until is not None and mt > f.until:
        return False
    return True


def search_fts(
    cfg: Config,
    query: str,
    *,
    top_k: int = 10,
    filters: SearchFilters | None = None,
) -> list[Hit]:
    """FTS search over the document body. top_k Hits ranked best first."""
    db = open_db(cfg)
    try:
        results = documents(db).search(query, on=["text"])
        hits: list[Hit] = []
        for sd in results:
            body = sd.document.body
            if not _passes_filters(body, filters):
                continue
            hits.append(
                Hit(
                    rank=len(hits) + 1,
                    score=float(sd.score) if sd.score is not None else 0.0,
                    path=body.path,
                    kind=body.kind,
                    tags=list(body.tags),
                    mtime=body.mtime,
                    snippet=_snippet(body.text),
                )
            )
            if len(hits) >= top_k:
                break
        return hits
    finally:
        db.close()


def search_semantic(
    cfg: Config,
    query: str,
    *,
    top_k: int = 10,
    filters: SearchFilters | None = None,
) -> list[Hit]:
    """Vector search over chunk embeddings; collapse to one Hit per parent document."""
    embedder = get_embedder(cfg.model)
    qvec = embedder.embed_batch([query])[0]
    db = open_db(cfg)
    try:
        docs_coll = documents(db)
        # Over-fetch so we have headroom after both filtering and the doc-level collapse.
        fetch_k = top_k * 8 if filters else top_k * 4
        raw = vectors(db).near(qvec, k=fetch_k)
        seen: dict[str, tuple[float, object, DocBody]] = {}
        for item in raw:
            meta = item.metadata
            if meta is None:
                continue
            doc_id = meta.doc_id
            try:
                d_body = docs_coll.get(doc_id).body
            except Exception:
                continue
            if not _passes_filters(d_body, filters):
                continue
            score = float(item.score)
            if doc_id not in seen or score > seen[doc_id][0]:
                seen[doc_id] = (score, item, d_body)
        ranked = sorted(seen.items(), key=lambda kv: kv[1][0], reverse=True)[:top_k]

        hits: list[Hit] = []
        for rank, (doc_id, (score, item, d_body)) in enumerate(ranked, start=1):
            chunk_text = item.metadata.text if item.metadata else ""
            hits.append(
                Hit(
                    rank=rank,
                    score=score,
                    path=doc_id,
                    kind=d_body.kind,
                    tags=list(d_body.tags),
                    mtime=d_body.mtime,
                    snippet=_snippet(chunk_text),
                    chunk_id=item.id,
                )
            )
        return hits
    finally:
        db.close()


def rrf_merge(lists: list[list[Hit]], *, top_k: int, k: int = 60) -> list[Hit]:
    """Reciprocal Rank Fusion over an arbitrary number of ranked Hit lists.

    Score per path = sum over lists of 1/(k + rank). Snippet/metadata
    is taken from the leg where each path scored highest.
    """
    score_acc: dict[str, float] = {}
    best_hit: dict[str, Hit] = {}
    for hit_list in lists:
        for h in hit_list:
            score_acc[h.path] = score_acc.get(h.path, 0.0) + 1.0 / (k + h.rank)
            if h.path not in best_hit or h.score > best_hit[h.path].score:
                best_hit[h.path] = h
    ordered = sorted(score_acc.items(), key=lambda kv: kv[1], reverse=True)[:top_k]
    out: list[Hit] = []
    for rank, (path, fused_score) in enumerate(ordered, start=1):
        h = best_hit[path]
        out.append(
            Hit(
                rank=rank,
                score=fused_score,
                path=h.path,
                kind=h.kind,
                tags=h.tags,
                mtime=h.mtime,
                snippet=h.snippet,
                chunk_id=h.chunk_id,
            )
        )
    return out


def search_hybrid(
    cfg: Config,
    query: str,
    *,
    top_k: int = 10,
    k_fts: int = 50,
    k_vec: int = 50,
    rrf_k: int = 60,
    filters: SearchFilters | None = None,
) -> list[Hit]:
    fts_hits = search_fts(cfg, query, top_k=k_fts, filters=filters)
    vec_hits = search_semantic(cfg, query, top_k=k_vec, filters=filters)
    return rrf_merge([fts_hits, vec_hits], top_k=top_k, k=rrf_k)
