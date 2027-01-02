import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile

CLI = Path(__file__).with_name("research.py")


class ProtocolTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name) / "study"
        self.call("init", "--protocol")
        self.write(
            "design.json",
            {
                "problem": "What is the exact wording in the source?",
                "alternatives": [],
                "selected": [],
                "method": {
                    "kind": "review",
                    "procedure": "Read the archived source",
                    "criteria": "Verbatim quotation",
                    "controls": "Replay against original bytes",
                },
            },
        )
        self.source = self.root / "original.txt"
        self.source.write_text("The reported value is 42.\n")

    def call(self, *args, error=None, exact_error=None):
        result = subprocess.run(
            [sys.executable, CLI, "--root", self.root, *args],
            capture_output=True,
            check=False,
        )
        if exact_error is not None:
            self.assertTrue(
                result.stderr == f"research: {exact_error}\n".encode(),
                "CLI did not emit the exact safe diagnostic",
            )
            error = exact_error
        if error is not None:
            self.assertEqual(result.returncode, 2, result.stderr.decode())
            self.assertIn(error, result.stderr.decode())
            self.assertEqual(result.stdout, b"")
        else:
            self.assertEqual(result.returncode, 0, result.stderr.decode())
        return result.stdout

    def write(self, name, data):
        (self.root / name).write_text(json.dumps(data))

    def read(self, name):
        return json.loads((self.root / name).read_bytes())

    def record(self, stages):
        state = self.read("protocol.json")
        for rule, rows in state["checks"].items():
            if int(rule[1]) not in stages:
                continue
            for row in rows:
                row.update(
                    procedure="Examine the controlled input or its working record",
                    expected_observation=row["expected_observation"]
                    if "criterion_id" in row
                    else "Applicable evidence or reason for omission",
                    actual_observation="Verified against the controlled study",
                    evidence_locator="working record: controlled study",
                    disposition="met"
                    if not rule.startswith("P3.")
                    else "not applicable",
                )
                if "criterion_id" in row:
                    row["outcome"] = "met"
        self.write("protocol.json", state)

    def prepare_report(
        self, *, not_applicable=(), missing_data=None, paired_stats=None
    ):
        self.record(range(5))
        if missing_data is not None or paired_stats is not None:
            design = self.read("design.json")
            if missing_data is not None:
                design["method"]["missing_data"] = missing_data
            if paired_stats is not None:
                design["method"]["paired_stats"] = paired_stats
            self.write("design.json", design)
        if not_applicable:
            state = self.read("protocol.json")
            for rule in not_applicable:
                state["checks"][rule][0]["disposition"] = "not applicable"
            self.write("protocol.json", state)
        self.call("protocol", "freeze")
        self.call("source", "S1", self.source, "--authority", "primary")
        self.call("quote", "E1", "S1", "1")
        self.call("claim", "C1", "The source reports 42.", "E1", "--kind", "observed")
        self.record((5, 6))
        draft = self.root / "report.jsonl"
        draft.write_bytes(self.call("render", "llm"))
        self.call("protocol", "review", draft)
        return draft

    def test_paired_statistics_require_and_replay_observation_ids(self):
        plan = {
            "column": "B",
            "baseline": "A",
            "unit": "ms",
            "pair_id": "candidate_id",
            "baseline_pair_id": "control_id",
        }
        self.prepare_report(paired_stats={"E2": plan})
        data = self.root / "pairs.csv"
        data.write_text("candidate_id,control_id,A,B,C\nx,x,10,6,8\ny,y,3,7,9\n")
        self.call("source", "S2", data, "--authority", "primary")
        args = ("stats", "E2", "S2", "B", "--baseline", "A", "--unit", "ms")
        self.call(
            *args,
            error="E2: frozen paired statistics differ: pair_id, baseline_pair_id",
        )
        self.call(
            *args,
            "--pair-id",
            "candidate_id",
            error="E2: frozen paired statistics differ: baseline_pair_id",
        )
        self.call(
            *args,
            "--pair-id",
            "B",
            "--baseline-pair-id",
            "control_id",
            error="E2: frozen paired statistics differ: pair_id",
        )
        pair_args = ("--pair-id", "candidate_id", "--baseline-pair-id", "control_id")
        self.call(
            *args[:-1],
            "s",
            *pair_args,
            error="E2: frozen paired statistics differ: unit",
        )
        self.call(
            *args[:5],
            "C",
            *args[6:],
            *pair_args,
            error="E2: frozen paired statistics differ: baseline",
        )
        self.call(
            "stats",
            "E2",
            "S2",
            "B",
            "--unit",
            "ms",
            error="E2: frozen paired statistics differ: baseline, pair_id, baseline_pair_id",
        )
        self.call(
            "stats", "E3", *args[2:], *pair_args, error="E3: register paired statistics"
        )
        result = json.loads(
            self.call(
                *args, "--pair-id", "candidate_id", "--baseline-pair-id", "control_id"
            )
        )
        self.assertEqual(result["result"]["difference"]["n"], 2)
        self.assertEqual(result["result"]["difference"]["min"], -4)
        self.assertEqual(result["result"]["difference"]["max"], 4)
        self.call(
            "claim",
            "C2",
            "The paired differences range from -4 to 4 ms.",
            "E2",
            "--kind",
            "measured",
        )
        self.call("check")
        prose = self.root / "notes.md"
        prose.write_text(
            "# Results\n\nThe paired differences range from -4 to 4 ms. [C2]\n"
        )
        self.assertIn(
            b"pair IDs `candidate_id` / `control_id`",
            self.call("render", "human", prose),
        )

    def test_pair_validation_checks_omitted_rows_before_statistics(self):
        self.prepare_report(
            missing_data={"E2": "omit"},
            paired_stats={
                "E2": {
                    "column": "B",
                    "baseline": "A",
                    "unit": "ms",
                    "pair_id": "candidate_id",
                    "baseline_pair_id": "control_id",
                }
            },
        )
        data = self.root / "pairs.csv"
        cases = (
            ("y,z,,5", "mismatched pair IDs"),
            ("x,x,,5", "duplicate pair ID"),
            (" , ,,5", "missing pair ID"),
        )
        for index, (row, error) in enumerate(cases, 2):
            with self.subTest(error=error):
                data.write_text(f"candidate_id,control_id,A,B\nx,x,10,6\n{row}\n")
                source_id = f"S{index}"
                self.call("source", source_id, data, "--authority", "primary")
                self.call(
                    "stats",
                    "E2",
                    source_id,
                    "B",
                    "--baseline",
                    "A",
                    "--unit",
                    "ms",
                    "--pair-id",
                    "candidate_id",
                    "--baseline-pair-id",
                    "control_id",
                    "--missing",
                    "omit",
                    error=error,
                )
        self.assertNotIn("E2", self.read("evidence.json")["evidence"])

    def test_paired_statistics_accept_a_shared_id_and_reject_duplicates(self):
        plan = {"column": "B", "baseline": "A", "unit": "ms", "pair_id": "pair"}
        self.prepare_report(paired_stats={"E2": plan, "E3": plan})
        data = self.root / "pairs.csv"
        data.write_text("pair,A,B\np,2,4\nq,6,6\n")
        self.call("source", "S2", data, "--authority", "primary")
        item = json.loads(
            self.call(
                "stats",
                "E2",
                "S2",
                "B",
                "--baseline",
                "A",
                "--unit",
                "ms",
                "--pair-id",
                "pair",
            )
        )
        self.assertEqual(item["result"]["difference"]["mean"], 1)
        data.write_text("pair,A,B\np,2,4\np,6,6\n")
        self.call("source", "S3", data, "--authority", "primary")
        self.call(
            "stats",
            "E3",
            "S3",
            "B",
            "--baseline",
            "A",
            "--unit",
            "ms",
            "--pair-id",
            "pair",
            error="duplicate pair ID",
        )

    def test_revision_requires_recalculation_if_paired_baseline_changes(self):
        plan = {"column": "B", "baseline": "A", "unit": "ms", "pair_id": "pair"}
        self.prepare_report(paired_stats={"E2": plan})
        data = self.root / "pairs.csv"
        data.write_text("pair,A,B,C\nx,4,8,7\n")
        self.call("source", "S2", data, "--authority", "primary")
        self.call(
            "stats",
            "E2",
            "S2",
            "B",
            "--baseline",
            "A",
            "--unit",
            "ms",
            "--pair-id",
            "pair",
        )
        target = self.root.with_name("revised")
        self.call(
            "protocol",
            "revise",
            target,
            "Change planned baseline",
            "--affected",
            "P4.13",
            "--reuse-evidence",
            "E2",
        )
        self.root = target
        self.record(range(5))
        design = self.read("design.json")
        design["method"]["paired_stats"]["E2"]["baseline"] = "C"
        self.write("design.json", design)
        self.call(
            "protocol", "freeze", error="E2: frozen paired statistics differ: baseline"
        )

    def test_stats_rejects_an_unregistered_missing_policy_after_freeze(self):
        self.prepare_report(missing_data={"E3": "omit"})
        data = self.root / "sample.csv"
        data.write_text('value\n4\n""\n')
        self.call("source", "S2", data, "--authority", "primary")
        self.call(
            "stats",
            "E2",
            "S2",
            "value",
            "--unit",
            "ms",
            "--missing",
            "omit",
            error="E2: registered missing-data policy is reject",
        )
        self.call(
            "stats",
            "E3",
            "S2",
            "value",
            "--unit",
            "ms",
            error="E3: registered missing-data policy is omit",
        )
        result = json.loads(
            self.call("stats", "E3", "S2", "value", "--unit", "ms", "--missing", "omit")
        )
        self.assertEqual(result["result"]["observations"]["omitted"], 1)
        self.assertEqual(result["result"]["value"]["mean"], 4)
        self.call("check")
        self.assertNotIn("E2", self.read("evidence.json")["evidence"])

    def test_revision_requires_recalculation_if_missing_policy_changes(self):
        self.prepare_report(missing_data={"E2": "omit"})
        data = self.root / "sample.csv"
        data.write_text("value\n4\n")
        self.call("source", "S2", data, "--authority", "primary")
        self.call("stats", "E2", "S2", "value", "--unit", "ms", "--missing", "omit")
        target = self.root.with_name("revised")
        self.call(
            "protocol",
            "revise",
            target,
            "Change missing-data policy",
            "--affected",
            "P4.10",
            "--reuse-evidence",
            "E2",
        )
        self.root = target
        self.record(range(5))
        design = self.read("design.json")
        design["method"]["missing_data"] = {"E2": "reject"}
        self.write("design.json", design)
        self.call(
            "protocol", "freeze", error="E2: registered missing-data policy is reject"
        )
        self.assertNotIn("plan_sha256", self.read("protocol-lock.json"))

    def test_freeze_rejects_invalid_missing_data_rules(self):
        self.record(range(5))
        design = self.read("design.json")
        for rules, error in (
            ("omit", "must map evidence IDs"),
            ({"S1": "omit"}, "require evidence IDs"),
            ({"E2": "fill_zero"}, "must be reject or omit"),
        ):
            with self.subTest(rules=rules):
                design["method"]["missing_data"] = rules
                self.write("design.json", design)
                self.call("protocol", "freeze", error=error)
                self.assertNotIn("plan_sha256", self.read("protocol-lock.json"))

    def test_freeze_rejects_missing_rules_and_outcome_collection(self):
        self.call("source", "S1", self.source, "--authority", "primary", error="freeze")
        self.call("protocol", "freeze", error="P0.01")
        self.record(range(5))
        state = self.read("protocol.json")
        del state["checks"]["P4.01"]
        self.write("protocol.json", state)
        self.call("protocol", "freeze", error="P4.01")

    def test_material_method_edit_blocks_followup_operations(self):
        self.record(range(5))
        self.call("protocol", "freeze")
        design = self.read("design.json")
        design["method"]["criteria"] = "A different criterion"
        self.write("design.json", design)
        self.call(
            "source", "S1", self.source, "--authority", "primary", error="changed"
        )
        self.call("protocol", "freeze", error="changed")
        self.assertEqual(
            self.read("protocol-lock.json")["plan"]["design"]["method"]["criteria"],
            "Verbatim quotation",
        )
        corrected = self.root.with_name("corrected")
        self.call(
            "protocol",
            "revise",
            corrected,
            "Review the criterion",
            "--affected",
            "P4.01",
        )
        self.root = corrected
        self.assertEqual(
            self.read("design.json")["method"]["criteria"], "Verbatim quotation"
        )

    def test_removed_protocol_manifest_cannot_downgrade_study(self):
        for manifest in ("protocol.md", "protocol.json", "protocol-lock.json"):
            (self.root / manifest).unlink()
        self.call(
            "source",
            "S1",
            self.source,
            "--authority",
            "primary",
            error="missing protocol",
        )

    def test_release_checks_exact_bytes_and_never_grants_acceptance(self):
        draft = self.prepare_report()
        self.call("protocol", "release", draft, error="P7.01")
        self.record((7,))
        state = self.read("protocol.json")
        state["checks"]["P7.10"][0].update(
            disposition="not assessed", actual_observation="", evidence_locator=""
        )
        self.write("protocol.json", state)
        original = draft.read_bytes()
        draft.write_bytes(original.replace(b"reports 42", b"reports 43"))
        self.call("protocol", "release", draft, error="reviewed artifact")
        draft.write_bytes(original)
        self.assertEqual(self.call("protocol", "release", draft), original)
        self.assertEqual(
            self.read("protocol.json")["checks"]["P7.10"][0]["disposition"],
            "not assessed",
        )
        bundle = self.root / "study.zip"
        self.call("pack", bundle)
        with zipfile.ZipFile(bundle) as archive:
            reports = [
                name for name in archive.namelist() if name.startswith("reports/")
            ]
            self.assertEqual(len(reports), 1)
            self.assertEqual(archive.read(reports[0]), original)
            restored = self.root.with_name("restored")
            archive.extractall(restored)
        prior = self.root
        self.root = restored
        self.assertEqual(
            self.call("protocol", "release", restored / reports[0]), original
        )
        self.root = prior
        self.call("claim", "C2", "A second claim.", "E1", "--kind", "observed")
        self.call("protocol", "release", draft, error="study inputs changed")

    def test_release_refuses_omitted_a2_check(self):
        state = self.read("protocol.json")
        base = state["checks"]["P4.01"][0]
        state["checks"]["P4.01"] = [
            {**base, "id": "P4.01.1", "obligation": "Verify source wording."},
            {**base, "id": "P4.01.2", "obligation": "Verify units."},
        ]
        self.write("protocol.json", state)
        draft = self.prepare_report()
        self.record((7,))
        state = self.read("protocol.json")
        state["checks"]["P7.05"] = [
            row
            for row in state["checks"]["P7.05"]
            if row.get("criterion_id") != "P4.01.2"
        ]
        self.write("protocol.json", state)
        self.call("protocol", "release", draft, error="missing A2 observation: P4.01.2")

    def test_release_keeps_negative_a2_outcome_and_rejects_duplicate_binding(self):
        draft = self.prepare_report()
        self.record((7,))
        state = self.read("protocol.json")
        rows = state["checks"]["P7.05"]
        row = rows[0]
        duplicate = {**row, "id": "P7.05.999"}
        rows.append(duplicate)
        self.write("protocol.json", state)
        self.call("protocol", "release", draft, error="repeated A2 observation")
        rows.pop()
        row["outcome"] = "not applicable"
        self.write("protocol.json", state)
        self.call("protocol", "release", draft, error="record the A2 outcome")
        row.update(
            outcome="not met",
            actual_observation="The source did not establish the units.",
        )
        self.write("protocol.json", state)
        self.assertEqual(self.call("protocol", "release", draft), draft.read_bytes())
        receipts = self.read("protocol-lock.json")["releases"]
        receipt = next(iter(receipts.values()))
        self.assertEqual(receipt["checks"]["P7.05"][0]["outcome"], "not met")

    def test_expanded_a2_review_preserves_other_checks_on_same_draft(self):
        draft = self.prepare_report(not_applicable=("P4.14",))
        self.record((7,))
        state = self.read("protocol.json")
        audit = state["checks"]["P7.01"]
        row = state["checks"]["P7.05"][0]
        state["checks"]["P7.05"] = [
            {
                key: value
                for key, value in row.items()
                if key not in {"criterion_id", "outcome"}
            }
        ]
        self.write("protocol.json", state)
        self.call("protocol", "release", draft, error="expand A2 observations")
        self.call("protocol", "review", draft)
        checks = self.read("protocol.json")["checks"]
        self.assertEqual(checks["P7.01"], audit)
        reviewed = {row["criterion_id"] for row in checks["P7.05"]}
        self.assertIn("P4.01", reviewed)
        self.assertNotIn("P4.14", reviewed)
        self.assertNotIn("P4.18", reviewed)
        self.call("protocol", "release", draft, error="P7.05")

    def test_owner_acceptance_pins_one_released_artifact_in_archive(self):
        first = self.prepare_report()
        message = self.root / "owner.txt"
        message.write_text("I accept the delivered JSONL report.\n")
        command = ("protocol", "accept")
        locator = ("--locator", "owner message 12")
        self.assertNotIn("acceptances", self.read("protocol-lock.json"))
        self.call(
            *command, "a" * 64, message, *locator, error="unknown release receipt"
        )

        self.record((7,))
        self.call("protocol", "release", first)
        lock = self.read("protocol-lock.json")
        self.assertNotIn("acceptances", lock)
        receipt_id = next(iter(lock["releases"]))
        self.call(*command, receipt_id, message, *locator)
        self.call(*command, receipt_id, message, *locator)

        prose = self.root / "prose.md"
        prose.write_text("# Finding\n\nThe source reports 42 [C1].\n")
        second = self.root / "report.md"
        second.write_bytes(self.call("render", "human", prose))
        self.call("protocol", "review", second)
        self.record((7,))
        self.call("protocol", "release", second)

        bundle = self.root / "study.zip"
        self.call("pack", bundle)
        restored = self.root.with_name("restored")
        with zipfile.ZipFile(bundle) as archive:
            archive.extractall(restored)
        self.root = restored
        self.call("check")
        lock = self.read("protocol-lock.json")
        self.assertEqual(len(lock["releases"]), 2)
        self.assertEqual(len(lock["acceptances"]), 1)
        record = next(iter(lock["acceptances"].values()))
        self.assertEqual(record["receipt"], receipt_id)
        self.assertEqual(record["quote"], message.read_text())
        self.assertEqual(record["locator"], "owner message 12")

        record["receipt"] = next(key for key in lock["releases"] if key != receipt_id)
        self.write("protocol-lock.json", lock)
        self.call("check", error="owner acceptance hash mismatch")

    def test_owner_acceptance_rejects_empty_evidence_and_damaged_report(self):
        draft = self.prepare_report()
        self.record((7,))
        self.call("protocol", "release", draft)
        lock = self.read("protocol-lock.json")
        receipt_id, receipt = next(iter(lock["releases"].items()))
        message = self.root / "owner.txt"
        message.write_text(" \n")
        args = ("protocol", "accept", receipt_id, message)
        self.call(*args, "--locator", "owner message 12", error="empty owner message")
        message.write_text("I accept the delivered JSONL report.\n")
        self.call(*args, "--locator", " ", error="empty owner message locator")
        (self.root / "reports" / receipt["artifact"]).write_text("Damaged report")
        self.call(
            *args,
            "--locator",
            "owner message 12",
            error="reviewed report snapshot changed",
        )
        self.assertNotIn("acceptances", self.read("protocol-lock.json"))

    def test_replay_rejects_reproducible_statistics_that_violate_the_plan(self):
        plan = {"column": "B", "baseline": "A", "unit": "ms", "pair_id": "pair"}
        self.prepare_report(paired_stats={"E2": plan})
        data = self.root / "pairs.csv"
        data.write_text("pair,A,B\nx,4,8\ny,2,6\n")
        self.call("source", "S2", data, "--authority", "primary")
        self.call(
            "stats",
            "E2",
            "S2",
            "B",
            "--baseline",
            "A",
            "--unit",
            "ms",
            "--pair-id",
            "pair",
        )
        self.call(
            "claim",
            "C2",
            "The mean paired difference is 4 ms.",
            "E2",
            "--kind",
            "measured",
        )
        draft = self.root / "report.jsonl"
        draft.write_bytes(self.call("render", "llm"))
        self.call("protocol", "review", draft)
        self.record((7,))
        self.call("protocol", "release", draft)
        ledger = self.read("evidence.json")
        ledger["evidence"]["E2"]["unit"] = "s"
        self.write("evidence.json", ledger)
        error = "E2: frozen paired statistics differ: unit"
        self.call("check", error=error)
        self.call("render", "llm", error=error)
        self.call("protocol", "release", draft, error=error)
        self.call("pack", self.root / "off-plan.zip", error=error)
        self.assertFalse((self.root / "off-plan.zip").exists())
        ledger["evidence"]["E2"]["unit"] = "ms"
        self.write("evidence.json", ledger)
        self.call("check")
        lock = self.read("protocol-lock.json")
        receipt = next(iter(lock["releases"].values()))
        snapshot_bytes = (self.root / receipt["study_snapshot"]).read_bytes()
        snapshot = json.loads(snapshot_bytes)
        snapshot[1]["evidence"]["E2"]["unit"] = "s"

        def encode(value):
            return json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode()

        changed = encode(snapshot)
        receipt["study"] = hashlib.sha256(changed).hexdigest()
        receipt["study_snapshot"] = f"sources/{receipt['study']}"
        (self.root / receipt["study_snapshot"]).write_bytes(changed)
        lock["releases"] = {hashlib.sha256(encode(receipt)).hexdigest(): receipt}
        self.write("protocol-lock.json", lock)
        self.call("check", error=error)

    def test_archive_preserves_audit_for_each_released_format(self):
        first = self.prepare_report()
        self.record((7,))
        self.call("protocol", "release", first)
        first_receipts = self.read("protocol-lock.json").get("releases", {})

        prose = self.root / "prose.md"
        prose.write_text("# Finding\n\nThe source reports 42 [C1].\n")
        second = self.root / "report.md"
        second.write_bytes(self.call("render", "human", prose))
        self.call("protocol", "review", second)
        self.record((7,))
        state = self.read("protocol.json")
        state["checks"]["P7.01"][0]["actual_observation"] = "Markdown reviewed"
        self.write("protocol.json", state)
        self.call("protocol", "release", second)
        bundle = self.root / "study.zip"
        self.call("pack", bundle)
        with zipfile.ZipFile(bundle) as archive:
            reports = {
                archive.read(name)
                for name in archive.namelist()
                if name.startswith("reports/")
            }
            self.assertEqual(reports, {first.read_bytes(), second.read_bytes()})
            receipts = json.loads(archive.read("protocol-lock.json"))["releases"]
        self.assertEqual(len(receipts), 2)
        self.assertEqual(len(first_receipts), 1)
        key, receipt = next(iter(first_receipts.items()))
        self.assertEqual(receipts[key], receipt)
        self.assertNotIn("P7.10", receipt["checks"])
        lock = self.read("protocol-lock.json")
        lock["releases"][key]["checks"]["P7.01"][0]["actual_observation"] = "changed"
        self.write("protocol-lock.json", lock)
        self.call("check", error="release receipt hash mismatch")

    def test_check_validates_each_release_audit_even_when_study_snapshot_is_shared(
        self,
    ):
        draft = self.prepare_report()
        self.record((7,))
        self.call("protocol", "release", draft)
        lock = self.read("protocol-lock.json")
        key, receipt = next(iter(lock["releases"].items()))
        message = self.root / "owner.txt"
        message.write_text("I accept the report.\n")
        self.call("check")
        for field, expected in (
            ("missing gate", "release audit has missing or unknown gates"),
            ("missing criterion", "missing A2 observation"),
            ("stale observation", "stale check observation"),
            ("wrong revision", "release audit references a different revision"),
            ("missing snapshot", "release audit requires a pinned study snapshot"),
        ):
            with self.subTest(field=field):
                amended = json.loads(json.dumps(receipt))
                if field == "missing gate":
                    amended["checks"].pop("P7.01")
                elif field == "missing criterion":
                    amended["checks"]["P7.05"].pop()
                elif field == "wrong revision":
                    amended["revision"] += 1
                elif field == "missing snapshot":
                    amended.pop("study_snapshot")
                else:
                    amended["checks"]["P7.01"][0]["revision"] = 0
                data = json.dumps(
                    amended, ensure_ascii=False, separators=(",", ":")
                ).encode()
                amended_id = hashlib.sha256(data).hexdigest()
                lock["releases"] = {key: receipt, amended_id: amended}
                self.write("protocol-lock.json", lock)
                self.call("check", error=expected)
                bundle = self.root / "bad.zip"
                self.call("pack", bundle, error=expected)
                self.assertFalse(bundle.exists())
                self.call(
                    "protocol",
                    "accept",
                    amended_id,
                    message,
                    "--locator",
                    "owner message 12",
                    error=expected,
                )
                self.assertNotIn("acceptances", self.read("protocol-lock.json"))

    def test_archive_replays_release_inputs_after_working_ledger_changes(self):
        draft = self.prepare_report()
        self.record((7,))
        self.call("protocol", "release", draft)
        original_ledger = self.read("evidence.json")

        self.source.write_text("A later source reports 43.\n")
        self.call("source", "S2", self.source, "--authority", "primary")
        self.call("quote", "E2", "S2", "1")
        self.call(
            "claim", "C2", "The later source reports 43.", "E2", "--kind", "observed"
        )
        active = self.read("evidence.json")
        active["claims"].pop("C1")
        active["evidence"].pop("E1")
        active["sources"].pop("S1")
        self.write("evidence.json", active)

        bundle = self.root / "study.zip"
        self.call("pack", bundle)
        restored = self.root.with_name("restored")
        with zipfile.ZipFile(bundle) as archive:
            lock = json.loads(archive.read("protocol-lock.json"))
            receipt = next(iter(lock["releases"].values()))
            snapshot = receipt.get("study_snapshot")
            self.assertIsNotNone(
                snapshot, "release has no replayable evidence snapshot"
            )
            _, released_ledger, _ = json.loads(archive.read(snapshot))
            self.assertEqual(released_ledger, original_ledger)
            archive.extractall(restored)
        self.root = restored
        self.assertEqual(json.loads(self.call("check"))["claims"], 1)

        old_source = original_ledger["sources"]["S1"]["raw"]
        (restored / old_source).write_bytes(b"Corrupted historical source\n")
        self.call("check", error="snapshot hash mismatch")

    def test_receipt_without_study_snapshot_still_checks_report(self):
        draft = self.prepare_report()
        self.record((7,))
        self.call("protocol", "release", draft)
        lock = self.read("protocol-lock.json")
        receipt = next(iter(lock["releases"].values()))
        snapshot = receipt.pop("study_snapshot")
        receipt.pop("audit_schema")
        (self.root / snapshot).unlink()
        encoded = json.dumps(
            receipt, ensure_ascii=False, separators=(",", ":")
        ).encode()
        lock["releases"] = {hashlib.sha256(encoded).hexdigest(): receipt}
        self.write("protocol-lock.json", lock)

        self.call("check")
        (self.root / "reports" / receipt["artifact"]).write_bytes(b"Corrupted report\n")
        self.call("check", error="reviewed report snapshot changed")

    def test_jsonl_rejects_private_quote_without_partial_output(self):
        self.prepare_report()
        self.source.write_text("Evidence is in /home/researcher/private.txt.\n")  # portable-ignore: leak-guard test fixture
        self.call("source", "S2", self.source, "--authority", "primary")
        self.call("quote", "E2", "S2", "1")
        self.call("claim", "C2", "The source names a file.", "E2", "--kind", "observed")
        self.call("render", "llm", error="workspace locator")

    def test_jsonl_rejects_private_claim_without_partial_output(self):
        self.prepare_report()
        self.call(
            "claim",
            "C2",
            r"The report is in C:\Users\researcher\private.txt.",  # portable-ignore: leak-guard test fixture
            "E1",
            "--kind",
            "observed",
        )
        self.call("render", "llm", error="workspace locator")

    def test_render_refuses_credential_patterns_without_leaking_values(self):
        self.prepare_report()
        prose = self.root / "prose.md"
        token = "ghp_" + "Z" * 36
        key_header = "-----BEGIN OPENSSH PRIVATE KEY-----"
        gitlab_token = "glpat-" + "Z" * 20
        fine_grained_token = "github_pat_" + "Z" * 82
        error = "credential pattern in report; remove it from the deliverable"
        for index, content in enumerate(
            (token, key_header, gitlab_token, fine_grained_token)
        ):
            with self.subTest(format="Markdown", case=index):
                prose.write_text(
                    f"# Finding\n\nSource [C1].\n\n```text\n{content}\n```\n"
                )
                self.call("render", "human", prose, exact_error=error)
        self.source.write_text(f"Sample header:\n{token}\n")
        self.call("source", "S2", self.source, "--authority", "primary")
        self.call("quote", "E2", "S2", "2")
        self.call(
            "claim",
            "C2",
            "The source contains an example token.",
            "E2",
            "--kind",
            "observed",
        )
        self.call("render", "llm", exact_error=error)
        prose.write_text(
            "# Finding\n\nSource [C1].\n\n```text\nexport TOKEN=ghp_[REDACTED]\n```\n"
        )
        self.assertIn(b"ghp_[REDACTED]", self.call("render", "human", prose))

    def test_release_refuses_credential_in_older_reviewed_artifact(self):
        draft = self.prepare_report()
        self.record((7,))
        marker = "-----BEGIN PRIVATE KEY-----"
        draft.write_bytes(draft.read_bytes() + marker.encode())
        artifact = hashlib.sha256(draft.read_bytes()).hexdigest()
        (self.root / "reports" / artifact).write_bytes(draft.read_bytes())
        lock = self.read("protocol-lock.json")
        lock["reviewed"]["artifact"] = artifact
        self.write("protocol-lock.json", lock)
        self.call(
            "protocol",
            "release",
            draft,
            exact_error="credential pattern in report; remove it from the deliverable",
        )
        self.assertNotIn("releases", self.read("protocol-lock.json"))

    def test_revision_preserves_prior_record_and_invalidates_affected_evidence(self):
        draft = self.prepare_report()
        previous = (self.root / "protocol.json").read_bytes()
        old_root = self.root
        next_root = self.root.with_name("corrected")
        self.call(
            "protocol",
            "revise",
            next_root,
            "Correct the quotation",
            "--affected",
            "P4.01",
            "--input",
            "S1",
        )
        self.assertEqual((old_root / "protocol.json").read_bytes(), previous)
        self.assertTrue(draft.read_bytes())
        self.root = next_root
        self.call("protocol", "freeze", error="P4.01")
        state = self.read("protocol.json")
        self.assertEqual(state["revision"], 2)
        self.assertEqual(state["checks"]["P1.01"][0]["disposition"], "met")
        self.assertEqual(state["checks"]["P5.01"][0]["disposition"], "not assessed")
        self.assertEqual(self.read("evidence.json")["evidence"], {})
        self.record(range(5))
        self.call("protocol", "freeze")
        self.call("quote", "E1", "S1", "1")
        self.call("protocol", "release", draft, error="review")
        self.call(
            "claim", "C1", "The archived source reports 42.", "E1", "--kind", "observed"
        )
        self.record((5, 6))
        prose = self.root / "prose.md"
        prose.write_text("# Revised finding\n\nThe archived source reports 42 [C1].\n")
        corrected = self.root / "corrected.md"
        corrected.write_bytes(self.call("render", "human", prose))
        self.call("protocol", "review", corrected)
        self.record((7,))
        revised = self.call("protocol", "release", corrected)
        self.assertIn(b"The reported value is 42.", revised)
        self.assertEqual(revised, corrected.read_bytes())
        self.assertEqual((old_root / "protocol.json").read_bytes(), previous)

    def test_revision_archive_preserves_exact_predecessor_records(self):
        self.prepare_report()
        names = {
            "ledger_sha256": "evidence.json",
            "record_sha256": "protocol.json",
            "lock_sha256": "protocol-lock.json",
        }
        documents = {
            key: (self.root / name).read_bytes() for key, name in names.items()
        }
        predecessor = self.root
        target = self.root.with_name("revised")
        self.call(
            "protocol",
            "revise",
            target,
            "Reassess results",
            "--affected",
            "P6.08",
            "--reuse-evidence",
            "E1",
        )
        predecessor.rename(predecessor.with_name("offline"))
        self.root = target
        # Older corrections kept only the immediate predecessor.
        state = self.read("protocol.json")
        state["previous"].pop("history", None)
        self.write("protocol.json", state)
        self.record(range(5))
        self.call("protocol", "freeze")
        self.call("claim", "C1", "The source reports 42.", "E1", "--kind", "observed")
        previous = self.read("protocol.json")["previous"]
        bundle = self.root / "study.zip"
        self.call("pack", bundle)
        restored = self.root.with_name("restored")
        with zipfile.ZipFile(bundle) as archive:
            for key, data in documents.items():
                self.assertEqual(previous[key], hashlib.sha256(data).hexdigest())
                self.assertEqual(archive.read(f"sources/{previous[key]}"), data)
            archive.extractall(restored)
        self.root = restored
        self.call("check")
        record = self.root / "sources" / previous["record_sha256"]
        record.unlink()
        self.call("check", error="missing predecessor snapshot")
        record.write_bytes(b"Changed predecessor record\n")
        output = self.root / "bad.zip"
        self.call("pack", output, error="snapshot hash mismatch")
        self.assertFalse(output.exists())
        record.write_bytes(documents["record_sha256"])
        state = self.read("protocol.json")
        state["previous"]["reason"] = "Rewrite the correction record"
        self.write("protocol.json", state)
        self.call("check", error="frozen method or checklist changed")

    def test_third_revision_checks_history_without_earlier_directories(self):
        self.prepare_report()
        first = self.root
        first_record = (first / "protocol.json").read_bytes()
        digest = hashlib.sha256(first_record).hexdigest()
        second, third = first.with_name("second"), first.with_name("third")
        for target in (second, third):
            self.call(
                "protocol",
                "revise",
                target,
                "Reassess results",
                "--affected",
                "P6.08",
                "--reuse-evidence",
                "E1",
            )
            self.root.rename(self.root.with_name(f"{target.name}-offline"))
            self.root = target
            self.record(range(5))
            self.call("protocol", "freeze")
            self.call(
                "claim", "C1", "The source reports 42.", "E1", "--kind", "observed"
            )
        bundle = third / "study.zip"
        self.call("pack", bundle)
        restored = third.with_name("restored")
        with zipfile.ZipFile(bundle) as archive:
            self.assertEqual(archive.read(f"sources/{digest}"), first_record)
            archive.extractall(restored)
        self.root = restored
        self.call("check")
        record = restored / "sources" / digest
        record.write_bytes(b"Altered first revision\n")
        self.call("check", error="snapshot hash mismatch")
        record.unlink()
        self.call("check", error="missing predecessor snapshot")

    def test_revision_replays_only_selected_evidence_with_its_sources(self):
        draft = self.prepare_report()
        self.record((7,))
        self.call("protocol", "release", draft)
        changed = self.root / "changed.txt"
        changed.write_text("A different claim was challenged.\n")
        self.call("source", "S2", changed, "--authority", "primary")
        self.call("quote", "E2", "S2", "1")
        values = self.root / "values.csv"
        values.write_text("value\n4\n6\n")
        self.call("source", "S3", values, "--authority", "primary")
        self.call("stats", "E3", "S3", "value", "--unit", "ms")
        old_ledger = self.read("evidence.json")
        old_ledger["evidence"]["E2"]["quote"] = "Discarded, unreplayable quotation."
        self.write("evidence.json", old_ledger)
        target = self.root.with_name("revised")
        self.call(
            "protocol",
            "revise",
            target,
            "Reassess the challenged claim",
            "--affected",
            "P6.08",
            "--reuse-evidence",
            "E1",
            "--reuse-evidence",
            "E3",
        )
        self.assertEqual(self.read("evidence.json"), old_ledger)
        self.root = target
        new_ledger = self.read("evidence.json")
        self.assertEqual(set(new_ledger["sources"]), {"S1", "S3"})
        self.assertEqual(
            new_ledger["evidence"],
            {key: old_ledger["evidence"][key] for key in ("E1", "E3")},
        )
        self.assertEqual(new_ledger["claims"], {})
        self.assertNotIn("releases", self.read("protocol-lock.json"))
        state = self.read("protocol.json")
        self.assertEqual(state["previous"]["replayed_evidence"], ["E1", "E3"])
        self.assertEqual(state["checks"]["P6.08"][0]["disposition"], "not assessed")
        self.call(
            "claim",
            "C1",
            "The source reports 42.",
            "E1",
            "--kind",
            "observed",
            error="freeze",
        )
        self.record(range(5))
        self.call("protocol", "freeze")
        self.call("claim", "C1", "The source reports 42.", "E1", "--kind", "observed")
        self.call("claim", "C2", "The sample mean is 5 ms.", "E3", "--kind", "measured")
        self.call("check")

    def test_revision_refuses_unreplayable_selected_evidence(self):
        self.prepare_report()
        target = self.root.with_name("revised")
        args = (
            "protocol",
            "revise",
            target,
            "Recheck the source",
            "--affected",
            "P6.08",
        )
        self.call(*args, "--reuse-evidence", "E9", error="unknown reusable evidence")
        ledger = self.read("evidence.json")
        ledger["evidence"]["E1"]["quote"] = "Altered quotation."
        self.write("evidence.json", ledger)
        self.call(*args, "--reuse-evidence", "E1", error="evidence drift: E1")
        self.assertFalse(target.exists())
        self.assertEqual(self.read("evidence.json"), ledger)


if __name__ == "__main__":
    unittest.main()
