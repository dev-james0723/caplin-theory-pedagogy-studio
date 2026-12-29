#!/usr/bin/env python3
"""Unified structured SQLite knowledge graph for Caplin & Theory Pedagogy Studio."""
from __future__ import annotations

import json
import os
import sqlite3
from pathlib import Path

SCHEMA_VERSION = 2


def _root(store_root=None, domain: str | None = None) -> Path:
    if store_root:
        return Path(store_root).expanduser()
    if domain == "caplin":
        return Path(os.environ.get("CAPLIN_TUTOR_STORE", Path.home() / ".local/share/caplin-form-tutor")).expanduser()
    if domain == "pedagogy":
        return Path(os.environ.get("THEORY_PEDAGOGY_STORE", Path.home() / ".local/share/theory-pedagogy-assistant")).expanduser()
    return Path(
        os.environ.get(
            "CAPLIN_PEDAGOGY_STUDIO_STORE",
            Path.home() / ".local/share/caplin-theory-pedagogy-studio",
        )
    ).expanduser()


def ensure_schema(conn: sqlite3.Connection) -> None:
    conn.executescript("""
CREATE TABLE IF NOT EXISTS schema_version(version INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS sources(resource_id TEXT PRIMARY KEY,title TEXT,version INTEGER,source_type TEXT,authority TEXT,status TEXT,sha256 TEXT,source_path TEXT,archived_source TEXT,derived_path TEXT,ingested_at TEXT);
CREATE TABLE IF NOT EXISTS lectures(id INTEGER PRIMARY KEY,source_id TEXT,course_date TEXT,title TEXT NOT NULL,FOREIGN KEY(source_id) REFERENCES sources(resource_id));
CREATE TABLE IF NOT EXISTS lecture_segments(id INTEGER PRIMARY KEY,lecture_id INTEGER NOT NULL,start_seconds REAL,end_seconds REAL,locator TEXT,text TEXT,speaker TEXT,verification TEXT,FOREIGN KEY(lecture_id) REFERENCES lectures(id));
CREATE TABLE IF NOT EXISTS pieces(id INTEGER PRIMARY KEY,composer TEXT NOT NULL,work TEXT NOT NULL,movement TEXT,catalogue TEXT,key TEXT,UNIQUE(composer,work,movement,catalogue));
CREATE TABLE IF NOT EXISTS passages(id INTEGER PRIMARY KEY,piece_id INTEGER NOT NULL,measure_start INTEGER,measure_end INTEGER,numbering TEXT NOT NULL DEFAULT 'printed',note TEXT,real_measure_note TEXT,FOREIGN KEY(piece_id) REFERENCES pieces(id));
CREATE TABLE IF NOT EXISTS concepts(id INTEGER PRIMARY KEY,name TEXT UNIQUE NOT NULL,parent_id INTEGER,FOREIGN KEY(parent_id) REFERENCES concepts(id));
CREATE TABLE IF NOT EXISTS pedagogy_methods(id INTEGER PRIMARY KEY,name TEXT UNIQUE NOT NULL,description TEXT);
CREATE TABLE IF NOT EXISTS claims(id INTEGER PRIMARY KEY,source_id TEXT,lecture_segment_id INTEGER,passage_id INTEGER,text TEXT NOT NULL,authority TEXT,verification TEXT,confidence REAL,locator TEXT,stance TEXT DEFAULT 'support',FOREIGN KEY(source_id) REFERENCES sources(resource_id),FOREIGN KEY(passage_id) REFERENCES passages(id));
CREATE TABLE IF NOT EXISTS claim_concepts(claim_id INTEGER,concept_id INTEGER,PRIMARY KEY(claim_id,concept_id));
CREATE TABLE IF NOT EXISTS claim_methods(claim_id INTEGER,method_id INTEGER,PRIMARY KEY(claim_id,method_id));
CREATE TABLE IF NOT EXISTS evidence_links(id INTEGER PRIMARY KEY,left_claim_id INTEGER NOT NULL,right_claim_id INTEGER NOT NULL,relation TEXT NOT NULL,confidence REAL,status TEXT NOT NULL DEFAULT 'verified',note TEXT,UNIQUE(left_claim_id,right_claim_id,relation));
CREATE TABLE IF NOT EXISTS analyses(id INTEGER PRIMARY KEY,passage_id INTEGER,text TEXT NOT NULL,source_id TEXT,confidence REAL,supersedes_id INTEGER,status TEXT DEFAULT 'current',deciding_evidence TEXT,created_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS corrections(id INTEGER PRIMARY KEY,original_claim_id INTEGER NOT NULL,correcting_claim_id INTEGER NOT NULL,category TEXT NOT NULL,note TEXT,created_at TEXT DEFAULT CURRENT_TIMESTAMP,UNIQUE(original_claim_id,correcting_claim_id,category));
CREATE TABLE IF NOT EXISTS learning_patterns(id INTEGER PRIMARY KEY,category TEXT UNIQUE NOT NULL,occurrence_count INTEGER NOT NULL,confidence REAL,wording TEXT,socratic_check TEXT,last_observed TEXT);
CREATE TABLE IF NOT EXISTS learning_pattern_evidence(pattern_id INTEGER,correction_id INTEGER,PRIMARY KEY(pattern_id,correction_id));
CREATE TABLE IF NOT EXISTS professor_patterns(id INTEGER PRIMARY KEY,category TEXT UNIQUE NOT NULL,support_count INTEGER NOT NULL,wording TEXT);
CREATE TABLE IF NOT EXISTS professor_pattern_evidence(pattern_id INTEGER,claim_id INTEGER,relation TEXT NOT NULL,PRIMARY KEY(pattern_id,claim_id));
""")
    passage_cols = {r[1] for r in conn.execute("PRAGMA table_info(passages)").fetchall()}
    if "note" not in passage_cols:
        conn.execute("ALTER TABLE passages ADD COLUMN note TEXT")
    if "real_measure_note" not in passage_cols:
        conn.execute("ALTER TABLE passages ADD COLUMN real_measure_note TEXT")
    claim_cols = {r[1] for r in conn.execute("PRAGMA table_info(claims)").fetchall()}
    if "lecture_segment_id" not in claim_cols:
        conn.execute("ALTER TABLE claims ADD COLUMN lecture_segment_id INTEGER")

    row = conn.execute("SELECT version FROM schema_version LIMIT 1").fetchone()
    if row is None:
        conn.execute("INSERT INTO schema_version(version) VALUES (?)", (SCHEMA_VERSION,))
    elif row[0] < SCHEMA_VERSION:
        conn.execute("UPDATE schema_version SET version=?", (SCHEMA_VERSION,))
    conn.commit()


def open_store(store_root=None, domain: str | None = None) -> sqlite3.Connection:
    root = _root(store_root, domain)
    root.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(root / "intelligence.sqlite3")
    conn.row_factory = sqlite3.Row
    ensure_schema(conn)
    return conn


def import_manifest(conn: sqlite3.Connection, store_root=None) -> dict:
    root = _root(store_root)
    path = root / "manifest.jsonl"
    imported = 0
    if not path.exists():
        return {"imported": 0}
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        r = json.loads(line)
        rid = r.get("resource_id")
        if not rid:
            continue
        cur = conn.execute(
            "INSERT OR IGNORE INTO sources(resource_id,title,version,source_type,authority,status,sha256,source_path,archived_source,derived_path,ingested_at) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
            (
                rid,
                r.get("title"),
                r.get("version"),
                r.get("source_type"),
                r.get("authority"),
                r.get("status"),
                r.get("sha256"),
                r.get("source_path"),
                r.get("archived_source"),
                r.get("derived_path"),
                r.get("ingested_at"),
            ),
        )
        imported += cur.rowcount
    conn.commit()
    return {"imported": imported}


def rebuild_index(store_root=None) -> dict:
    root = _root(store_root)
    root.mkdir(parents=True, exist_ok=True)
    db = root / "intelligence.sqlite3"
    conn = open_store(root)
    result = import_manifest(conn, root)
    result["schema_version"] = conn.execute("SELECT version FROM schema_version").fetchone()[0]
    result["database"] = str(db)
    result["mode"] = "non-destructive-sync"
    conn.close()
    return result


def get_or_create_lecture(conn, title, source_id=None, course_date=None):
    row = conn.execute(
        "SELECT id FROM lectures WHERE title=? AND source_id IS ? AND course_date IS ?",
        (title, source_id, course_date),
    ).fetchone()
    if row:
        return row[0]
    cur = conn.execute(
        "INSERT INTO lectures(source_id,course_date,title) VALUES(?,?,?)",
        (source_id, course_date, title),
    )
    conn.commit()
    return cur.lastrowid


def create_lecture_segment(conn, lecture_id, locator, text="", start_seconds=None, end_seconds=None, speaker=None, verification="transcript"):
    cur = conn.execute(
        "INSERT INTO lecture_segments(lecture_id,start_seconds,end_seconds,locator,text,speaker,verification) VALUES(?,?,?,?,?,?,?)",
        (lecture_id, start_seconds, end_seconds, locator, text, speaker, verification),
    )
    conn.commit()
    return cur.lastrowid


def get_or_create_piece(conn, composer, work, movement=None, catalogue=None, key=None):
    vals = (composer.strip(), work.strip(), movement, catalogue)
    row = conn.execute(
        "SELECT id FROM pieces WHERE composer=? AND work=? AND movement IS ? AND catalogue IS ?",
        vals,
    ).fetchone()
    if row:
        return row[0]
    cur = conn.execute(
        "INSERT INTO pieces(composer,work,movement,catalogue,key) VALUES(?,?,?,?,?)",
        vals + (key,),
    )
    conn.commit()
    return cur.lastrowid


def create_passage(conn, piece_id, measure_start=None, measure_end=None, numbering="printed", note=None, real_measure_note=None):
    effective_note = note if note is not None else real_measure_note
    effective_rm = real_measure_note if real_measure_note is not None else note
    cur = conn.execute(
        "INSERT INTO passages(piece_id,measure_start,measure_end,numbering,note,real_measure_note) VALUES(?,?,?,?,?,?)",
        (piece_id, measure_start, measure_end, numbering, effective_note, effective_rm),
    )
    conn.commit()
    return cur.lastrowid


def find_passages(conn, piece_id, measure_start=None, measure_end=None, numbering="printed"):
    sql = "SELECT * FROM passages WHERE piece_id=? AND numbering=?"
    args = [piece_id, numbering]
    if measure_start is not None and measure_end is not None:
        sql += " AND (measure_start IS NULL OR measure_end IS NULL OR (measure_start<=? AND measure_end>=?))"
        args += [measure_end, measure_start]
    return [dict(r) for r in conn.execute(sql, args).fetchall()]


def get_or_create_concept(conn, name, parent_name=None):
    parent_id = get_or_create_concept(conn, parent_name) if parent_name else None
    row = conn.execute("SELECT id FROM concepts WHERE name=?", (name,)).fetchone()
    if row:
        return row[0]
    cur = conn.execute("INSERT INTO concepts(name,parent_id) VALUES(?,?)", (name, parent_id))
    conn.commit()
    return cur.lastrowid


def get_or_create_method(conn, name, description=None):
    row = conn.execute("SELECT id FROM pedagogy_methods WHERE name=?", (name,)).fetchone()
    if row:
        return row[0]
    cur = conn.execute("INSERT INTO pedagogy_methods(name,description) VALUES(?,?)", (name, description))
    conn.commit()
    return cur.lastrowid


def link_claim(
    conn,
    text,
    source_id=None,
    lecture_segment_id=None,
    passage_id=None,
    authority=None,
    verification=None,
    confidence=None,
    locator=None,
    concept_ids=(),
    method_ids=(),
    stance="support",
):
    cur = conn.execute(
        "INSERT INTO claims(source_id,lecture_segment_id,passage_id,text,authority,verification,confidence,locator,stance) VALUES(?,?,?,?,?,?,?,?,?)",
        (source_id, lecture_segment_id, passage_id, text, authority, verification, confidence, locator, stance),
    )
    cid = cur.lastrowid
    for concept_id in concept_ids:
        conn.execute("INSERT OR IGNORE INTO claim_concepts(claim_id,concept_id) VALUES(?,?)", (cid, concept_id))
    for method_id in method_ids:
        conn.execute("INSERT OR IGNORE INTO claim_methods(claim_id,method_id) VALUES(?,?)", (cid, method_id))
    conn.commit()
    return cid


def link_evidence(conn, left_claim_id, right_claim_id, relation, confidence=None, status="verified", note=None):
    cur = conn.execute(
        "INSERT OR IGNORE INTO evidence_links(left_claim_id,right_claim_id,relation,confidence,status,note) VALUES(?,?,?,?,?,?)",
        (left_claim_id, right_claim_id, relation, confidence, status, note),
    )
    conn.commit()
    if cur.lastrowid:
        return cur.lastrowid
    row = conn.execute(
        "SELECT id FROM evidence_links WHERE left_claim_id=? AND right_claim_id=? AND relation=?",
        (left_claim_id, right_claim_id, relation),
    ).fetchone()
    return row[0]


def add_analysis(conn, passage_id, text, source_id=None, confidence=None, supersedes_id=None, status="current", deciding_evidence=None):
    cur = conn.execute(
        "INSERT INTO analyses(passage_id,text,source_id,confidence,supersedes_id,status,deciding_evidence) VALUES(?,?,?,?,?,?,?)",
        (passage_id, text, source_id, confidence, supersedes_id, status, deciding_evidence),
    )
    conn.commit()
    return cur.lastrowid


def analysis_history(conn, passage_id):
    return [dict(r) for r in conn.execute("SELECT * FROM analyses WHERE passage_id=? ORDER BY id", (passage_id,)).fetchall()]
