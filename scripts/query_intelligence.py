#!/usr/bin/env python3
"""Query piece passages, concept examples, and pedagogy methods from structured intelligence."""
from __future__ import annotations

try:
    from scripts import intelligence_store as intel
except ImportError:
    import intelligence_store as intel


def query_piece_passage(store_root, composer, work, movement=None, measures=None):
    conn = intel.open_store(store_root)
    piece = conn.execute(
        "SELECT * FROM pieces WHERE composer=? AND work=? AND movement IS ?",
        (composer, work, movement),
    ).fetchone()
    if not piece:
        conn.close()
        return {"piece": None, "passages": [], "claims": [], "analyses": [], "learning_patterns": []}
    start, end = measures if measures else (None, None)
    passages = intel.find_passages(conn, piece["id"], start, end, "printed")
    ids = [p["id"] for p in passages]
    claims = []
    analyses = []
    if ids:
        marks = ",".join("?" * len(ids))
        claims = [dict(r) for r in conn.execute(f"SELECT * FROM claims WHERE passage_id IN ({marks})", ids)]
        analyses = [dict(r) for r in conn.execute(f"SELECT * FROM analyses WHERE passage_id IN ({marks}) ORDER BY id", ids)]
    patterns = [dict(r) for r in conn.execute("SELECT * FROM learning_patterns")]
    conn.close()
    return {"piece": dict(piece), "passages": passages, "claims": claims, "analyses": analyses, "learning_patterns": patterns}


def query_concept_examples(store_root, concept):
    conn = intel.open_store(store_root)
    rows = conn.execute(
        """SELECT c.*,p.measure_start,p.measure_end,w.composer,w.work,w.movement
           FROM concepts k
           JOIN claim_concepts cc ON cc.concept_id=k.id
           JOIN claims c ON c.id=cc.claim_id
           LEFT JOIN passages p ON p.id=c.passage_id
           LEFT JOIN pieces w ON w.id=p.piece_id
           WHERE lower(k.name)=lower(?)""",
        (concept,),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def query_pedagogy_method(store_root, method_name):
    conn = intel.open_store(store_root)
    rows = conn.execute(
        """SELECT c.*,m.name AS method_name,m.description
           FROM pedagogy_methods m
           JOIN claim_methods cm ON cm.method_id=m.id
           JOIN claims c ON c.id=cm.claim_id
           WHERE lower(m.name)=lower(?)""",
        (method_name,),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]
