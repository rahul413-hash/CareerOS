"""
SQLite FTS5 Storage for CareerOS Curated ATS Knowledge Base.

Provides full-text indexing, BM25 retrieval support, and idempotent
seeding from backend/data/ats_knowledge_base.json.
"""

from __future__ import annotations

import json
import os
import sqlite3
from typing import Any

# Paths relative to backend root
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
BACKEND_DIR = os.path.abspath(os.path.join(CURRENT_DIR, ".."))
DEFAULT_DATA_PATH = os.path.join(BACKEND_DIR, "data", "ats_knowledge_base.json")
DEFAULT_DB_PATH = os.path.join(BACKEND_DIR, "data", "careeros_rag.db")


def get_rag_connection(db_path: str | None = None) -> sqlite3.Connection:
    """
    Establish a connection to the SQLite database with row access enabled.
    """
    path = db_path or DEFAULT_DB_PATH
    if path != ":memory:":
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    return conn


def init_rag_db(
    db_path: str | None = None,
    json_path: str | None = None,
    force_reseed: bool = False,
) -> sqlite3.Connection:
    """
    Initialize SQLite FTS5 tables and seed knowledge base if empty or forced.
    """
    conn = get_rag_connection(db_path)
    cursor = conn.cursor()

    # 1. Relational metadata table
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS kb_chunks (
            chunk_id TEXT PRIMARY KEY,
            category TEXT NOT NULL,
            target_ats TEXT NOT NULL,
            title TEXT NOT NULL,
            content TEXT NOT NULL,
            tags TEXT NOT NULL
        );
        """
    )

    # 2. Virtual FTS5 table with Porter stemming for full-text BM25 search
    cursor.execute(
        """
        CREATE VIRTUAL TABLE IF NOT EXISTS kb_chunks_fts USING fts5(
            chunk_id UNINDEXED,
            title,
            content,
            tags,
            category,
            target_ats,
            tokenize='porter unicode61'
        );
        """
    )
    conn.commit()

    # 3. Seed knowledge chunks if table is empty or force_reseed is True
    cursor.execute("SELECT COUNT(*) AS count FROM kb_chunks;")
    count_row = cursor.fetchone()
    count = count_row["count"] if count_row else 0

    if count == 0 or force_reseed:
        seed_knowledge_base(conn, json_path=json_path)

    return conn


def seed_knowledge_base(
    conn: sqlite3.Connection,
    json_path: str | None = None,
) -> int:
    """
    Seed or refresh knowledge chunks from the curated JSON file into SQLite.
    Returns the number of seeded chunks.
    """
    source_file = json_path or DEFAULT_DATA_PATH
    if not os.path.exists(source_file):
        return 0

    with open(source_file, "r", encoding="utf-8") as f:
        chunks: list[dict[str, Any]] = json.load(f)

    cursor = conn.cursor()

    for item in chunks:
        chunk_id = item["chunk_id"]
        category = item["category"]
        target_ats = item.get("target_ats", "General")
        title = item["title"]
        content = item["content"]
        tags = item.get("tags", "")

        # Upsert relational record
        cursor.execute(
            """
            INSERT OR REPLACE INTO kb_chunks (chunk_id, category, target_ats, title, content, tags)
            VALUES (?, ?, ?, ?, ?, ?);
            """,
            (chunk_id, category, target_ats, title, content, tags),
        )

        # Remove existing FTS5 entry if present, then re-insert
        cursor.execute("DELETE FROM kb_chunks_fts WHERE chunk_id = ?;", (chunk_id,))
        cursor.execute(
            """
            INSERT INTO kb_chunks_fts (chunk_id, title, content, tags, category, target_ats)
            VALUES (?, ?, ?, ?, ?, ?);
            """,
            (chunk_id, title, content, tags, category, target_ats),
        )

    conn.commit()
    return len(chunks)
