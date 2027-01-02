#!/usr/bin/env python3
"""
Deterministic SQLite + FTS5 compiler for rdd/bestpractices YAML datasets (schema v3).
Supports 00-cross-cutting + 8 stages and 4 typed practice kinds (procedure, research_method, probe_oracle, engineering_rule).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sqlite3
import sys
import tempfile
from pathlib import Path
from typing import Any

from validate import CATEGORIES, STAGES, validate_directory

SCHEMA_SQL = """
PRAGMA foreign_keys = ON;

CREATE TABLE metadata (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

CREATE TABLE stages (
    id TEXT PRIMARY KEY,
    stage_order INTEGER NOT NULL UNIQUE,
    title_ru TEXT NOT NULL,
    gate_rule TEXT NOT NULL
);

CREATE TABLE categories (
    stage TEXT NOT NULL REFERENCES stages(id),
    category TEXT NOT NULL,
    title_ru TEXT NOT NULL,
    description_en TEXT NOT NULL,
    PRIMARY KEY (stage, category)
);

CREATE TABLE practices (
    id TEXT PRIMARY KEY,
    kind TEXT NOT NULL,
    stage TEXT NOT NULL,
    category TEXT NOT NULL,
    title_ru TEXT NOT NULL,
    summary_en TEXT NOT NULL,
    applies TEXT NOT NULL,
    excludes TEXT NOT NULL,
    tags_ru TEXT NOT NULL,
    tags_en TEXT NOT NULL,
    status TEXT NOT NULL,
    rel_path TEXT NOT NULL,
    inputs_json TEXT NOT NULL,
    steps_json TEXT NOT NULL,
    kind_payload_json TEXT NOT NULL,
    checks_json TEXT NOT NULL,
    bad_paths_json TEXT NOT NULL,
    rules_json TEXT NOT NULL,
    sources_json TEXT NOT NULL,
    FOREIGN KEY (stage, category) REFERENCES categories(stage, category)
);

CREATE INDEX idx_practices_stage_cat ON practices(stage, category);
CREATE INDEX idx_practices_kind ON practices(kind);
CREATE INDEX idx_practices_status ON practices(status);

-- Positive fields ONLY (NO excludes column!) to avoid false matches on excluded terms.
CREATE VIRTUAL TABLE practices_fts USING fts5(
    id UNINDEXED,
    kind UNINDEXED,
    stage UNINDEXED,
    category UNINDEXED,
    title_ru,
    summary_en,
    applies,
    tags_ru,
    tags_en,
    tokenize='unicode61 remove_diacritics 2'
);
"""

STAGE_GATE_RULES = {
    "00-cross-cutting": "Applies at EVERY stage: run cheap probe PoCs instead of guessing, and run 1-3 blind-spot review passes before closing any stage.",
    "01-analysis": "Run sharp interview without redundant questions; align ONLY on future target result, scope boundaries, constraints, and failure scenarios.",
    "02-research": "Design optimal research methodology first (with cheap scout PoCs before bulk collection), then gather verifiable alternatives and measurements.",
    "03-research-review": "Audit compliance with chosen research methodology and emit facts-only evidence distillate (verbatim quotes/measurements, zero opinions).",
    "04-design": "Anchor every design decision to Stage 1 analysis and Stage 3 research distillate (TZ); attack proposal adversarially before locking contracts.",
    "05-prototyping": "Retire hardest architectural cliffs with deep probes and a calibrated Frozen Judge (reference=0, planted-bad!=0) before scaling.",
    "06-implementation": "Write only spec- or oracle-motivated failing tests first (no filler tests); implement minimal clean code wired into the live entrypoint.",
    "07-review": "Run independent 6-point Zero-Trust review, whole-class defect sweep, and measured performance report; author never self-approves.",
    "08-integration": "Wire into live product, verify consumer blast radius and end-to-end behavior, check hygiene, and audit against pinned result card.",
}


def extract_kind_payload(p: dict[str, Any]) -> dict[str, Any]:
    kind = p["kind"]
    if kind == "procedure":
        return {"return_trigger": p["return_trigger"]}
    if kind == "research_method":
        return {
            "method_selection": p["method_selection"],
            "evidence_rules": p["evidence_rules"],
            "disqualifiers": p["disqualifiers"],
        }
    if kind == "probe_oracle":
        return {
            "hypothesis": p["hypothesis"],
            "calibration": p["calibration"],
            "stop_threshold": p["stop_threshold"],
        }
    return {}


def compute_corpus_hash(practices: list[dict[str, Any]]) -> str:
    canonical = json.dumps(
        sorted(practices, key=lambda x: x["id"]),
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def build_sqlite(practices: list[dict[str, Any]], output_path: Path) -> str:
    corpus_hash = compute_corpus_hash(practices)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=".bestpractices-", suffix=".sqlite", dir=str(output_path.parent))
    os.close(fd)
    tmp_path = Path(tmp_name)

    try:
        con = sqlite3.connect(tmp_path)
        con.executescript(SCHEMA_SQL)

        for sid, (title_ru, order) in sorted(STAGES.items(), key=lambda kv: kv[1][1]):
            con.execute(
                "INSERT INTO stages (id, stage_order, title_ru, gate_rule) VALUES (?, ?, ?, ?)",
                (sid, order, title_ru, STAGE_GATE_RULES[sid]),
            )
            for cat, (cat_ru, cat_en) in sorted(CATEGORIES[sid].items()):
                con.execute(
                    "INSERT INTO categories (stage, category, title_ru, description_en) VALUES (?, ?, ?, ?)",
                    (sid, cat, cat_ru, cat_en),
                )

        for p in sorted(practices, key=lambda x: (x["stage"], x["category"], x["id"])):
            tags_ru_str = ", ".join(p["tags_ru"])
            tags_en_str = ", ".join(p["tags_en"])
            rules = p.get("rules") or []
            kind_payload = extract_kind_payload(p)
            con.execute(
                """
                INSERT INTO practices (
                    id, kind, stage, category, title_ru, summary_en, applies, excludes,
                    tags_ru, tags_en, status, rel_path,
                    inputs_json, steps_json, kind_payload_json, checks_json, bad_paths_json, rules_json, sources_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    p["id"], p["kind"], p["stage"], p["category"], p["title_ru"], p["summary_en"],
                    p["applies"], p["excludes"], tags_ru_str, tags_en_str,
                    p["status"], p["_rel_path"],
                    json.dumps(p["inputs"], ensure_ascii=False),
                    json.dumps(p["steps"], ensure_ascii=False),
                    json.dumps(kind_payload, ensure_ascii=False),
                    json.dumps(p["checks"], ensure_ascii=False),
                    json.dumps(p["bad_paths"], ensure_ascii=False),
                    json.dumps(rules, ensure_ascii=False),
                    json.dumps(p["sources"], ensure_ascii=False),
                ),
            )
            con.execute(
                """
                INSERT INTO practices_fts (id, kind, stage, category, title_ru, summary_en, applies, tags_ru, tags_en)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    p["id"], p["kind"], p["stage"], p["category"], p["title_ru"],
                    p["summary_en"], p["applies"], tags_ru_str, tags_en_str,
                ),
            )

        con.executemany(
            "INSERT INTO metadata (key, value) VALUES (?, ?)",
            [
                ("schema_version", "3"),
                ("corpus_sha256", corpus_hash),
                ("practice_count", str(len(practices))),
            ],
        )
        con.execute("INSERT INTO practices_fts(practices_fts) VALUES('optimize')")
        con.commit()
        con.execute("VACUUM")
        con.close()

        ok, msg = verify_sqlite(practices, tmp_path)
        if not ok:
            raise RuntimeError(f"DB self-check failed before swap: {msg}")

        os.chmod(tmp_path, 0o644)
        os.replace(tmp_path, output_path)
        return corpus_hash
    except Exception:
        if tmp_path.exists():
            tmp_path.unlink()
        raise


def verify_sqlite(practices: list[dict[str, Any]], db_path: Path) -> tuple[bool, str]:
    if not db_path.exists():
        return False, f"SQLite DB missing: {db_path}"
    expected_hash = compute_corpus_hash(practices)
    expected_cats = sum(len(v) for v in CATEGORIES.values())
    con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    try:
        ic = con.execute("PRAGMA integrity_check").fetchone()[0]
        if ic != "ok":
            return False, f"INTEGRITY CHECK FAILED: {ic}"

        row = con.execute("SELECT value FROM metadata WHERE key = 'corpus_sha256'").fetchone()
        if not row or row[0] != expected_hash:
            actual = row[0] if row else "<missing>"
            return False, f"STALE DB: corpus_sha256 mismatch (db={actual[:12]}, yaml={expected_hash[:12]})"

        st_cnt = con.execute("SELECT COUNT(*) FROM stages").fetchone()[0]
        cat_cnt = con.execute("SELECT COUNT(*) FROM categories").fetchone()[0]
        p_cnt = con.execute("SELECT COUNT(*) FROM practices").fetchone()[0]
        fts_cnt = con.execute("SELECT COUNT(*) FROM practices_fts").fetchone()[0]
        if st_cnt != len(STAGES) or cat_cnt != expected_cats or p_cnt != len(practices) or fts_cnt != len(practices):
            return False, (
                f"ROW COUNT MISMATCH: stages={st_cnt}/{len(STAGES)}, "
                f"categories={cat_cnt}/{expected_cats}, practices={p_cnt}/{len(practices)}, fts={fts_cnt}/{len(practices)}"
            )

        fts_cols = {r[1] for r in con.execute("PRAGMA table_info(practices_fts)").fetchall()}
        if "excludes" in fts_cols:
            return False, "SCHEMA VIOLATION: 'excludes' column must not be indexed in practices_fts"

        return True, f"OK: DB in sync ({p_cnt} practices, {cat_cnt} categories, schema v3, sha256={expected_hash[:12]})"
    except sqlite3.DatabaseError as exc:
        return False, f"SQLITE ERROR: {exc}"
    finally:
        con.close()


def main(argv: list[str] | None = None) -> int:
    skill_root = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser(description="Build or verify bestpractices.sqlite from YAML datasets (v3).")
    parser.add_argument("--datasets", type=Path, default=skill_root / "datasets")
    parser.add_argument("--db", type=Path, default=skill_root / "bestpractices.sqlite")
    parser.add_argument("--verify", action="store_true", help="Verify DB matches YAML without rebuilding")
    parser.add_argument("--allow-drafts", action="store_true", help="Include draft YAML files")
    parser.add_argument("--no-stage-coverage", action="store_true", help="Skip stage non-empty check")
    args = parser.parse_args(argv)

    errs, practices = validate_directory(
        args.datasets.resolve(),
        require_all_stages=not args.no_stage_coverage,
        allow_drafts=args.allow_drafts,
    )
    if errs:
        for e in errs:
            print(f"ERROR: {e}", file=sys.stderr)
        return 2

    if args.verify:
        ok, msg = verify_sqlite(practices, args.db.resolve())
        print(msg, file=sys.stdout if ok else sys.stderr)
        return 0 if ok else 1

    corpus_hash = build_sqlite(practices, args.db.resolve())
    size_kb = args.db.resolve().stat().st_size / 1024.0
    print(f"BUILT: {args.db} ({len(practices)} practices, {size_kb:.1f} KB, sha256={corpus_hash[:12]})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
