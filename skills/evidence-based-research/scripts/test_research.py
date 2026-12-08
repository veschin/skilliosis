import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile

CLI = Path(__file__).with_name("research.py")


class ResearchTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.call("init")
        design = self.root / "design.json"
        data = json.loads(design.read_text())
        data.update(
            problem="Which input has lower latency?",
            alternatives=[
                {"name": "A", "reason": "baseline"},
                {"name": "B", "reason": "candidate"},
            ],
            selected=["A", "B"],
            method={
                "kind": "experiment",
                "procedure": "same inputs",
                "criteria": "lower median",
                "controls": "paired inputs",
            },
        )
        design.write_text(json.dumps(data))
        (self.root / "original.txt").write_text("Intro\nExact source sentence.\n")
        self.call(
            "source",
            "S1",
            "original.txt",
            "--origin",
            "fixture.txt",
            "--authority",
            "primary",
        )
        self.call("quote", "E1", "S1", "2")
        (self.root / "observations.csv").write_text("pair,A,B\n1,4,3\n2,6,5\n")
        self.call(
            "source",
            "S2",
            "observations.csv",
            "--origin",
            "lab.csv",
            "--authority",
            "primary",
        )
        self.call("stats", "E2", "S2", "B", "--baseline", "A", "--unit", "ms")
        self.call(
            "claim", "C1", "The observed median is 4 ms.", "E2", "--kind", "measured"
        )
        self.call(
            "claim",
            "C2",
            "The source records the exact sentence.",
            "E1",
            "--kind",
            "observed",
        )

    def call(self, *args, success=True, error=None):
        result = subprocess.run(
            [sys.executable, CLI, "--root", self.root, *args],
            cwd=self.root,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode == 0, success, result.stdout + result.stderr)
        if not success:
            self.assertEqual(result.stdout, "")
        if error is not None:
            self.assertIn(error, result.stderr)
        return result.stdout

    def test_build_and_replay(self):
        self.call("check")
        rows = {
            row["id"]: row
            for line in self.call("render", "llm").splitlines()
            if (row := json.loads(line))
        }
        self.assertEqual(
            rows["C1"]["evidence"][0]["result"]["difference"]["median"], -1
        )
        self.assertEqual(rows["C2"]["evidence"][0]["quote"], "Exact source sentence.")
        self.assertEqual(rows["C2"]["evidence"][0]["locator"], "2")
        (self.root / "prose.md").write_text(
            "# Study\n\n## Глоссарий\n\n## Введение\n\n## Результаты\n\nThe observed median is 4 ms. [C1]\n"
        )
        report = self.call("render", "human", "prose.md")
        self.assertIn("lab.csv", report)
        self.assertNotIn(str(self.root), report)
        archive = self.root / "sources.zip"
        self.call("pack", str(archive))
        with zipfile.ZipFile(archive) as stored:
            self.assertTrue(
                any(
                    stored.read(name) == b"Intro\nExact source sentence.\n"
                    for name in stored.namelist()
                )
            )

    def test_rejects_tampering_and_bad_references(self):
        self.call("quote", "E3", "S1", "99", success=False)
        self.call("claim", "C3", "Unbacked", "E99", "--kind", "observed", success=False)
        (self.root / "prose.md").write_text("# Study\n\nResult [C99]\n")
        self.call("render", "human", "prose.md", success=False)
        manifest = json.loads((self.root / "evidence.json").read_text())
        (self.root / manifest["sources"]["S1"]["raw"]).write_text(
            "Changed\nExact source sentence.\n"
        )
        self.call("check", success=False)

    def test_strict_statistics_report_denominator_without_rewriting_evidence(self):
        (self.root / "zero.csv").write_text("pair,A,B\nx,4,0\ny,2,2\n")
        self.call("source", "S3", "zero.csv", "--authority", "primary")
        single = json.loads(self.call("stats", "E3", "S3", "B", "--unit", "ms"))
        paired = json.loads(
            self.call("stats", "E4", "S3", "B", "--baseline", "A", "--unit", "ms")
        )
        counts = {"total": 2, "missing_value": 0, "omitted": 0}
        self.assertEqual(single["result"]["observations"], counts)
        self.assertEqual(
            paired["result"]["observations"], {**counts, "missing_baseline": 0}
        )
        self.assertEqual(single["result"]["value"]["min"], 0)
        self.assertEqual(paired["result"]["difference"]["n"], 2)
        self.call(
            "claim",
            "C3",
            "The smallest observed value is 0 ms.",
            "E3",
            "--kind",
            "measured",
        )
        ledger_path = self.root / "evidence.json"
        original = ledger_path.read_bytes()
        self.assertNotIn(
            "observations", json.loads(original)["evidence"]["E2"]["result"]
        )
        rendered = [json.loads(row) for row in self.call("render", "llm").splitlines()]
        by_id = {row["id"]: row for row in rendered}
        self.assertEqual(
            by_id["C1"]["evidence"][0]["result"]["observations"],
            paired["result"]["observations"],
        )
        self.assertEqual(by_id["C3"]["evidence"][0]["result"]["observations"], counts)
        (self.root / "prose.md").write_text(
            "# Study\n\nObserved median [C1]. Minimum [C3].\n"
        )
        human = self.call("render", "human", "prose.md")
        self.assertIn(
            "observations: total=2; missing_value=0; missing_baseline=0; omitted=0",
            human,
        )
        self.assertIn("observations: total=2; missing_value=0; omitted=0", human)
        self.call("check")
        self.assertEqual(ledger_path.read_bytes(), original)

    def test_stats_omit_counts_incomplete_pairs_without_losing_zero(self):
        (self.root / "missing.csv").write_text(
            "id,A,B\n1,10,0\n2,200,\n3,,900\n4,,\n5,3,3\n"
        )
        self.call("source", "S3", "missing.csv", "--authority", "primary")
        args = ("stats", "E3", "S3", "B", "--baseline", "A", "--unit", "ms")
        self.call(*args, success=False)
        item = json.loads(self.call(*args, "--missing", "omit"))
        result = item["result"]
        self.assertEqual(
            result["observations"],
            {"total": 5, "missing_value": 2, "missing_baseline": 2, "omitted": 3},
        )
        self.assertEqual(result["value"]["n"], 2)
        self.assertEqual(result["value"]["min"], 0)
        self.assertEqual(result["baseline"]["mean"], 6.5)
        self.assertEqual(result["difference"]["median"], -5)
        self.call("claim", "C3", "Median change: -5 ms.", "E3", "--kind", "measured")
        self.call("check")
        rendered = [json.loads(row) for row in self.call("render", "llm").splitlines()]
        self.assertEqual(rendered[-1]["evidence"][0]["result"], result)
        (self.root / "prose.md").write_text("# Study\n\nMedian change: -5 ms. [C3]\n")
        self.assertIn(
            "observations: total=5; missing_value=2; missing_baseline=2; omitted=3",
            self.call("render", "human", "prose.md"),
        )

    def test_stats_with_zero_usable_values_cannot_support_a_measurement(self):
        (self.root / "missing.csv").write_text('value\n""\n" "\n')
        self.call("source", "S3", "missing.csv", "--authority", "primary")
        item = json.loads(
            self.call("stats", "E3", "S3", "value", "--unit", "ms", "--missing", "omit")
        )
        self.assertEqual(
            item["result"]["observations"],
            {"total": 2, "missing_value": 2, "omitted": 2},
        )
        self.assertEqual(item["result"]["value"]["n"], 0)
        self.assertIsNone(item["result"]["value"]["sum"])
        self.call(
            "claim", "C3", "Average 0 ms.", "E3", "--kind", "measured", success=False
        )
        self.call(
            "claim", "C3", "Both observations were missing.", "E3", "--kind", "observed"
        )
        self.call("check")

    def test_stats_omit_does_not_hide_invalid_values_in_incomplete_pairs(self):
        for index, value in enumerate(("invalid", "nan", "inf"), 3):
            with self.subTest(value=value):
                (self.root / "missing.csv").write_text(f"id,A,B\n1,1,1\n2,,{value}\n")
                source_id = f"S{index}"
                self.call("source", source_id, "missing.csv", "--authority", "primary")
                self.call(
                    "stats",
                    "E3",
                    source_id,
                    "B",
                    "--baseline",
                    "A",
                    "--unit",
                    "ms",
                    "--missing",
                    "omit",
                    success=False,
                    error="invalid observation"
                    if value == "invalid"
                    else "nonfinite observation",
                )


if __name__ == "__main__":
    unittest.main()
