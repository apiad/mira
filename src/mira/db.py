"""BeaverDB wrapper: declares schema, body models, accessors, and the indexer lock."""
from __future__ import annotations

from typing import Optional

from beaver import BeaverDB
from beaver.interfaces import IBeaverDocuments, IBeaverVectors
from pydantic import BaseModel, Field

from mira.config import Config

SCHEMA_VERSION = 1
INDEXER_LOCK = "mira-indexer"

DOCUMENTS = "documents"
CHUNKS = "chunks"
VECTORS = "vectors"
STATE = "state"


class DocBody(BaseModel):
    """Body stored inside the beaver Document for each indexed file."""

    path: str
    text: str = ""
    kind: Optional[str] = None
    tags: list[str] = Field(default_factory=list)
    mtime: float = 0.0
    size: int = 0
    sha256: str = ""
    frontmatter: dict = Field(default_factory=dict)
    chunk_count: int = 0


class ChunkBody(BaseModel):
    """Body stored for each chunk (FTS leg) and as vector metadata (semantic leg)."""

    doc_id: str
    chunk_index: int
    text: str = ""


def open_db(cfg: Config) -> BeaverDB:
    """Open (creating if necessary) the .mira.db at cfg.db_path. Seed the state dict."""
    cfg.db_path.parent.mkdir(parents=True, exist_ok=True)
    db = BeaverDB(str(cfg.db_path))
    state = db.dict(STATE)
    if "schema_version" not in state:
        state["schema_version"] = SCHEMA_VERSION
    state["root"] = str(cfg.root)
    return db


def documents(db: BeaverDB) -> IBeaverDocuments[DocBody]:
    return db.docs(DOCUMENTS, model=DocBody)


def chunks(db: BeaverDB) -> IBeaverDocuments[ChunkBody]:
    return db.docs(CHUNKS, model=ChunkBody)


def vectors(db: BeaverDB) -> IBeaverVectors[ChunkBody]:
    return db.vectors(VECTORS, model=ChunkBody)
