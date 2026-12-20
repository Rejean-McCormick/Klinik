"""Lookup the explicitly selected local public reference index."""
from __future__ import annotations

import re
import sqlite3
from contextlib import closing

from .config import load_settings
from .errors import DomainError


def public_lookup(query: str, limit: int, *, source: str | None = None, kind: str | None = None, offset: int = 0) -> list[dict]:
    index = load_settings().public_reference_index
    if index is None or not index.is_file():
        raise DomainError("capability_unavailable", 503, "Aucun index public n’est configuré.")
    tokens = re.findall(r"[^\W_]+", query)
    fts = " AND ".join(f'"{token}"*' for token in tokens[:10])
    if not fts:
        return []
    try:
        with closing(sqlite3.connect(index.resolve().as_uri() + "?mode=ro", uri=True)) as db:
            db.row_factory = sqlite3.Row
            rows = db.execute("""
                SELECT s.source, r.kind, r.code, r.label, s.filename, s.sha256
                FROM (SELECT id FROM record WHERE code = ? COLLATE NOCASE
                      UNION SELECT rowid FROM lookup WHERE lookup MATCH ?) hits
                JOIN record r ON r.id = hits.id JOIN source_file s ON r.file_id = s.id
                WHERE (? IS NULL OR s.source = ?) AND (? IS NULL OR r.kind = ?)
                ORDER BY CASE WHEN r.code = ? COLLATE NOCASE THEN 0 ELSE 1 END, length(r.label), r.id
                LIMIT ? OFFSET ?
            """, (query, fts, source, source, kind, kind, query, limit, offset))
            return [dict(row) for row in rows]
    except sqlite3.Error as exc:
        raise DomainError("capability_unavailable", 503, "L’index public est illisible.") from exc
