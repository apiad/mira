"""Indexer orchestrator. Walks the root, fingerprints, upserts documents.

When paths_only=True, the chunk/embedding step is skipped entirely. The
embedding leg lives in Task 10 and is layered on top of this module.
"""
from __future__ import annotations

import logging
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from beaver import BeaverDB
from beaver.queries import q

from mira.chunker import chunk_text
from mira.config import Config
from mira.db import (
    ChunkBody,
    DocBody,
    INDEXER_LOCK,
    STATE,
    chunks,
    documents,
    open_db,
    vectors,
)
from mira.embedder import get_embedder
from mira.parser import parse_file
from mira.walker import iter_indexable_files

log = logging.getLogger("mira.indexer")


@dataclass
class IndexStats:
    files_seen: int = 0
    files_changed: int = 0
    files_deleted: int = 0
    chunks_embedded: int = 0
    skipped: bool = False  # set when another indexer holds the lock


def _doc_id(cfg: Config, path: Path) -> str:
    return str(path.relative_to(cfg.root)).replace("\\", "/")


def _existing_body(docs_coll, doc_id: str) -> DocBody | None:
    try:
        return docs_coll.get(doc_id).body
    except Exception:
        return None


def _fingerprint_matches(existing: DocBody | None, mtime: float, size: int) -> bool:
    if existing is None:
        return False
    return existing.mtime == mtime and existing.size == size


def _upsert_document(docs_coll, cfg: Config, path: Path) -> bool:
    """Upsert one document. Returns True iff content changed (sha256 differs)."""
    parsed = parse_file(path)
    doc_id = _doc_id(cfg, path)
    existing = _existing_body(docs_coll, doc_id)
    if _fingerprint_matches(existing, parsed.mtime, parsed.size):
        return False  # unchanged

    same_content = existing is not None and existing.sha256 == parsed.sha256
    body = DocBody(
        path=doc_id,
        text=parsed.body,
        kind=parsed.kind,
        tags=parsed.tags,
        mtime=parsed.mtime,
        size=parsed.size,
        sha256=parsed.sha256,
        frontmatter=parsed.frontmatter,
        chunk_count=existing.chunk_count if existing else 0,
    )
    docs_coll.index(id=doc_id, body=body)
    return not same_content


def _drop_chunks_for_doc(docs_coll, chunks_coll, vec_store, doc_id: str) -> None:
    try:
        query = chunks_coll.query().where(q("doc_id") == doc_id)
        results = chunks_coll._run(query.execute())
        for sd in results:
            chunks_coll.drop(sd.document.id)
            try:
                vec_store.delete(sd.document.id)
            except Exception:
                pass
    except Exception as e:
        log.debug("drop_chunks failed for %s: %s", doc_id, e)
    # Keep DocBody.chunk_count in sync with the actual chunk store so
    # _embed_pending re-embeds this doc on the next pass.
    body = _existing_body(docs_coll, doc_id)
    if body is not None and body.chunk_count != 0:
        body.chunk_count = 0
        docs_coll.index(id=doc_id, body=body)


def _gc_deleted(docs_coll, chunks_coll, vec_store, seen: set[str]) -> int:
    deleted = 0
    for d in list(docs_coll):
        if d.id not in seen:
            try:
                docs_coll.drop(d.id)
            except Exception:
                pass
            _drop_chunks_for_doc(docs_coll, chunks_coll, vec_store, d.id)
            deleted += 1
    return deleted


def _check_model_match(state, cfg: Config) -> None:
    try:
        saved = state.get("embedding_model")
    except KeyError:
        saved = None
    if saved and saved != cfg.model:
        sys.stderr.write(
            f"mira: configured model '{cfg.model}' differs from indexed model "
            f"'{saved}'. Run `mira reset --yes` and re-index.\n"
        )
        raise SystemExit(2)


def _embed_pending(docs_coll, chunks_coll, vec_store, cfg: Config) -> int:
    """Chunk + embed any document that has no chunks yet. Returns chunks written."""
    embedder = get_embedder(cfg.model)
    total = 0
    for d in list(docs_coll):
        body: DocBody = d.body
        if body.chunk_count > 0:
            continue  # already embedded — fingerprint guard upstream skipped re-chunk
        new_chunks = chunk_text(body.text or "", target_tokens=cfg.chunk_target_tokens)
        if not new_chunks:
            continue
        texts = [c.text for c in new_chunks]
        vectors_out = embedder.embed_batch(texts)
        for c, v in zip(new_chunks, vectors_out):
            chunk_id = f"{d.id}::{c.index}"
            cb = ChunkBody(doc_id=d.id, chunk_index=c.index, text=c.text)
            chunks_coll.index(id=chunk_id, body=cb)
            vec_store.set(chunk_id, v, metadata=cb)
            total += 1
        body.chunk_count = len(new_chunks)
        docs_coll.index(id=d.id, body=body)
    return total


def run_index(cfg: Config, *, paths_only: bool, full: bool) -> IndexStats:
    """Run one indexing pass. paths_only skips the embedding leg entirely."""
    stats = IndexStats()
    db = open_db(cfg)
    try:
        try:
            with db.lock(INDEXER_LOCK, timeout=0.0):
                stats = _run_locked(db, cfg, paths_only=paths_only, full=full)
        except TimeoutError:
            stats.skipped = True
            log.info("mira-indexer lock held; this run is a no-op")
            return stats
    finally:
        db.close()
    return stats


def _run_locked(db: BeaverDB, cfg: Config, *, paths_only: bool, full: bool) -> IndexStats:
    state = db.dict(STATE)
    docs_coll = documents(db)
    chunks_coll = chunks(db)
    vec_store = vectors(db)

    stats = IndexStats()
    seen: set[str] = set()

    for path in iter_indexable_files(cfg):
        stats.files_seen += 1
        doc_id = _doc_id(cfg, path)
        seen.add(doc_id)
        try:
            changed = _upsert_document(docs_coll, cfg, path)
        except Exception as e:
            log.warning("failed to index %s: %s", path, e)
            continue
        if changed or full:
            stats.files_changed += 1
            _drop_chunks_for_doc(docs_coll, chunks_coll, vec_store, doc_id)

    stats.files_deleted = _gc_deleted(docs_coll, chunks_coll, vec_store, seen)

    if not paths_only:
        _check_model_match(state, cfg)
        stats.chunks_embedded = _embed_pending(docs_coll, chunks_coll, vec_store, cfg)
        state["embedding_model"] = cfg.model
        state["embedding_dim"] = get_embedder(cfg.model).dim()

    state["last_run_at"] = datetime.now(timezone.utc).isoformat()
    state["last_run_files_seen"] = stats.files_seen
    state["last_run_files_changed"] = stats.files_changed
    state["last_run_files_deleted"] = stats.files_deleted
    state["last_run_chunks_embedded"] = stats.chunks_embedded
    return stats
