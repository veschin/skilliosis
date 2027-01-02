#!/usr/bin/env python3
"""
Unit & planted-bad calibration tests for rdd/bestpractices (v3: 00-cross-cutting + 8 stages + 4 kinds).
Run: python3 -m unittest discover -s $SKILL_ROOT/bestpractices/scripts -p 'test_*.py'
"""
from __future__ import annotations

import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

import yaml

SCRIPT_DIR = Path(__file__).resolve().parent
SKILL_ROOT = SCRIPT_DIR.parent
sys.path.insert(0, str(SCRIPT_DIR))

import build_db
import validate


def make_valid_procedure(pid: str = "sample_proc", stage: str = "01-analysis", category: str = "outcome") -> dict:
    return {
        "id": pid,
        "kind": "procedure",
        "stage": stage,
        "category": category,
        "status": "verified",
        "title_ru": "Тестовая процедура анализа результата",
        "summary_en": "Capture the concrete observable target outcome before technical design.",
        "applies": "A complex request requires aligning on the target result before choosing architecture.",
        "excludes": "Do not apply to one-line typo fixes or standalone reminder tasks.",
        "tags_ru": ["аналитика", "результат", "требования"],
        "tags_en": ["analysis", "outcome", "requirements"],
        "inputs": [
            {"name": "target_outcome", "materiality": "required", "question": "What observable result must exist when done?"}
        ],
        "steps": [
            {"id": "s1", "action": "Document the visible target outcome, constraints, and non-goals without mentioning implementation internals.", "condition": "Request scope is non-trivial."}
        ],
        "return_trigger": "Owner rejects the outcome boundary or later evidence contradicts a pinned constraint.",
        "checks": [
            {"criterion": "Every stated deliverable has an observable acceptance check and zero implementation stack choices leaked into stage 1.", "evidence": "Pinned result card (card.json) reviewed against owner request."}
        ],
        "bad_paths": [
            {"case": "Owner request describes a tool or library instead of a business outcome.", "invariant": "Do not lock stack; clarify the visible outcome and keep stack choice open until design."}
        ],
        "sources": [
            {"ref": "BP-01", "origin": "RDD Result Card & Attention Budget"}
        ],
    }


class TestPlantedBadValidatorV3(unittest.TestCase):
    def _write_card(self, root: Path, data: dict, rel: str | None = None) -> Path:
        p = root / (rel or f"{data['stage']}/{data['category']}/{data['id']}.yaml")
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False), encoding="utf-8")
        return p

    def test_valid_procedure_passes(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            fp = self._write_card(root, make_valid_procedure())
            errs, parsed = validate.validate_practice_file(fp, root)
            self.assertEqual(errs, [])
            self.assertIsNotNone(parsed)

    def test_planted_bad_procedure_missing_return_trigger_fails(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            bad = make_valid_procedure()
            del bad["return_trigger"]
            fp = self._write_card(root, bad)
            errs, _ = validate.validate_practice_file(fp, root)
            self.assertTrue(any("return_trigger" in e for e in errs))

    def test_planted_bad_research_method_missing_contract_fails(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            bad = make_valid_procedure(pid="bad_rm", stage="02-research", category="options")
            bad["kind"] = "research_method"
            del bad["return_trigger"]
            fp = self._write_card(root, bad)
            errs, _ = validate.validate_practice_file(fp, root)
            self.assertTrue(any("method_selection" in e for e in errs))
            self.assertTrue(any("evidence_rules" in e for e in errs))
            self.assertTrue(any("disqualifiers" in e for e in errs))

    def test_planted_bad_probe_oracle_missing_calibration_fails(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            bad = make_valid_procedure(pid="bad_probe", stage="00-cross-cutting", category="poc")
            bad["kind"] = "probe_oracle"
            del bad["return_trigger"]
            fp = self._write_card(root, bad)
            errs, _ = validate.validate_practice_file(fp, root)
            self.assertTrue(any("hypothesis" in e for e in errs))
            self.assertTrue(any("calibration" in e for e in errs))
            self.assertTrue(any("stop_threshold" in e for e in errs))

    def test_planted_bad_engineering_rule_missing_rules_fails(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            bad = make_valid_procedure(pid="bad_eng", stage="06-implementation", category="service")
            bad["kind"] = "engineering_rule"
            del bad["return_trigger"]
            fp = self._write_card(root, bad)
            errs, _ = validate.validate_practice_file(fp, root)
            self.assertTrue(any("requires non-empty 'rules'" in e for e in errs))

    def test_planted_bad_vague_check_fails(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            bad = make_valid_procedure()
            bad["checks"] = [{"criterion": "Looks good.", "evidence": "Manual check passed ok"}]
            fp = self._write_card(root, bad)
            errs, _ = validate.validate_practice_file(fp, root)
            self.assertTrue(errs)

    def test_planted_bad_duplicate_criterion_as_evidence_fails(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            bad = make_valid_procedure()
            same = "Every stated deliverable has an observable acceptance check."
            bad["checks"] = [{"criterion": same, "evidence": same}]
            fp = self._write_card(root, bad)
            errs, _ = validate.validate_practice_file(fp, root)
            self.assertTrue(any("must not duplicate" in e for e in errs))

    def test_planted_bad_stray_yml_file_fails(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            self._write_card(root, make_valid_procedure())
            stray = root / "01-analysis/outcome/stray.yml"
            stray.write_text("id: stray\n", encoding="utf-8")
            errs, _ = validate.validate_directory(root, require_all_stages=False)
            self.assertTrue(any("stray non-.yaml" in e for e in errs))

    def test_planted_bad_draft_rejected_by_default(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            bad = make_valid_procedure()
            bad["status"] = "draft"
            self._write_card(root, bad)
            errs, _ = validate.validate_directory(root, require_all_stages=False, allow_drafts=False)
            self.assertTrue(any("draft" in e for e in errs))

    def test_templates_directory_contains_all_four_kinds(self):
        tpl_dir = SKILL_ROOT / "templates"
        for k in sorted(validate.ALLOWED_KINDS):
            p = tpl_dir / f"{k}.yaml"
            self.assertTrue(p.is_file(), f"Missing template for kind={k}: {p}")
            data = yaml.safe_load(p.read_text(encoding="utf-8"))
            self.assertEqual(data.get("kind"), k)


class TestLiveCatalogAndSQLiteV3(unittest.TestCase):
    def test_live_datasets_validate_and_db_in_sync(self):
        datasets = SKILL_ROOT / "datasets"
        db = SKILL_ROOT / "bestpractices.sqlite"
        errs, practices = validate.validate_directory(datasets, require_all_stages=True, allow_drafts=False)
        self.assertEqual(errs, [], f"Live dataset validation failed: {errs}")
        self.assertGreaterEqual(len(practices), 24)
        ok, msg = build_db.verify_sqlite(practices, db)
        self.assertTrue(ok, msg)

    def test_planted_bad_stale_db_detected_by_verify(self):
        datasets = SKILL_ROOT / "datasets"
        _, practices = validate.validate_directory(datasets, require_all_stages=True, allow_drafts=False)
        with tempfile.TemporaryDirectory() as td:
            fake_db = Path(td) / "stale.sqlite"
            build_db.build_sqlite(practices, fake_db)
            con = sqlite3.connect(fake_db)
            con.execute("UPDATE metadata SET value = 'deadbeef' WHERE key = 'corpus_sha256'")
            con.commit()
            con.close()
            ok, msg = build_db.verify_sqlite(practices, fake_db)
            self.assertFalse(ok)
            self.assertIn("STALE DB", msg)

    def test_cross_cutting_layer_and_no_dead_tables(self):
        db = SKILL_ROOT / "bestpractices.sqlite"
        con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
        try:
            tables = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
            for required in ("stages", "categories", "practices", "practices_fts", "metadata"):
                self.assertIn(required, tables)
            cc = con.execute("SELECT id FROM practices WHERE stage = '00-cross-cutting' AND status = 'verified'").fetchall()
            cc_ids = {r[0] for r in cc}
            self.assertIn("risk_retiring_probe_poc", cc_ids)
            rows = con.execute("SELECT id FROM practices_fts WHERE practices_fts MATCH 'reminder'").fetchall()
            self.assertNotIn("scheduled_job", {r[0] for r in rows})
        finally:
            con.close()

    def test_quoted_hyphenated_fts5_queries_work(self):
        db = SKILL_ROOT / "bestpractices.sqlite"
        con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
        try:
            cases = [
                ("02-research", '"dry-run"', "deterministic_dry_run_profile"),
                ("06-implementation", '"тест-план"', "test_design_artifact"),
                ("07-review", '"zero-trust" OR "zero trust"', "zero_trust_six_point_review"),
            ]
            for stage, query, expected_id in cases:
                rows = con.execute(
                    "SELECT id FROM practices_fts WHERE stage = ? AND practices_fts MATCH ?",
                    (stage, query),
                ).fetchall()
                self.assertIn(expected_id, {r[0] for r in rows}, f"Quoted query ({stage}, {query}) missed {expected_id}")
        finally:
            con.close()

    def test_readonly_mode_blocks_writes(self):
        db = SKILL_ROOT / "bestpractices.sqlite"
        con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
        try:
            with self.assertRaises(sqlite3.OperationalError):
                con.execute("DELETE FROM practices")
        finally:
            con.close()


if __name__ == "__main__":
    unittest.main()
