#!/usr/bin/env python3
"""Planted bad-artifact tests for the rdd tracker (stdlib only)."""

import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
TODO = HERE / "todo.py"
SKILL = HERE.parent / "SKILL.md"
sys.path.insert(0, str(HERE))
import todo  # noqa: E402

TZ = """# Test product

## Purpose

A tiny rdd workspace for tracker tests.

## 3. Functional requirements

- FR-01. Every task produces one observable result.
- FR-02. The tracker validates task files and gates.

## 4. Non-functional requirements

| ID | Requirement |
|---|---|
| NFR-01 | The tracker is deterministic and stdlib only. |

## Fixed contracts

- Tasks live in `tasks/`; Gherkin lives in `scenarios/`; TODO is only an index.
"""

TODO_MD = """# TODO -- test

- [ ] 01 First task -- `tasks/01-first.md` -- no deps -> G1 -- `scenarios/first.feature`
  Bad path: missing requirement reference.
- [ ] 02 Second task -- `tasks/02-second.md` -- G1 -> G2 -- `scenarios/second.feature`
  Bad path: closed gate.
"""

TASK_01 = """---
id: "01"
title: "First task"
priority: P0
status: pending
depends_on: []
gate_out: G1
tz: ["FR-01"]
scenarios: ["scenarios/first.feature"]
contracts: ["docs/contracts/contract.md"]
files: ["src/a.txt"]
value: "Enables validated first slice with zero orphan files"
integration_point: ["src/a.txt"]
verify: ["true"]
---

# 01 -- First task

## Outcome

One observable result.

## Risks & Critique

- Hidden coupling risk checked: task owns only src/a.txt and integrates at src/a.txt.

## Subtasks

### 01.1 Step

- **Bad path -- missing reference.** Given a task without a requirement ID, when the validator runs, then it exits 2; invariant: every task cites a requirement. `[FR-01]`
- **Happy path -- complete task.** Given a task with a requirement ID, when the validator runs, then it exits 0; invariant: the task is ready to start. `[FR-01]`

## Rollback

Remove `src/a.txt` and revert task commit.

## Exit gate G1

The validator exits 0.

## Verification evidence

pending
"""

TASK_02 = TASK_01.replace('id: "01"', 'id: "02"').replace("G1", "G2").replace(
    'depends_on: []', 'depends_on: ["G1"]'
).replace('tz: ["FR-01"]', 'tz: ["FR-02", "NFR-01"]').replace(
    "scenarios/first.feature", "scenarios/second.feature"
).replace('src/a.txt', 'src/b.txt').replace("First task", "Second task")

FEATURE_1 = """Feature: First task

  @P0 @bad
  Scenario: Task missing from index is rejected
    Given a task file exists in tasks/
    When TODO.md has no entry for it
    Then the tracker exits 2
    And invariant: every task file is indexed in TODO.md
"""

FEATURE_2 = """Feature: Second task

  @P0 @happy
  Scenario: Complete task contract
    Given a task file has Basis, Needs, Accept and Fail
    When the validator runs
    Then it exits 0
    And invariant: the task is ready to start
"""

CARD = {
    "pin": {"file": "TZ.md", "revision": "test-rev", "turn": "test-turn"},
    "picture": "tree of tasks",
    "result": "Test workspace validates.",
    "changes": ["fixture files"],
    "stays": ["tracker rules"],
    "poc": "",
    "mvp": "",
    "risks": ["fixture only"],
    "assumptions": ["test data"],
    "acceptance": ["validate exits 0"],
}


def write(root, rel, text):
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def ledger_line(action, tid, status, note, ts=0):
    return json.dumps({"ts": ts, "action": action, "task": tid, "status": status, "note": note})


def make_workspace(root):
    write(root, "TZ.md", TZ)
    write(root, "TODO.md", TODO_MD)
    write(root, "tasks/01-first.md", TASK_01)
    write(root, "tasks/02-second.md", TASK_02)
    write(root, "scenarios/first.feature", FEATURE_1)
    write(root, "scenarios/second.feature", FEATURE_2)
    write(root, "docs/contracts/contract.md", "# Test contract\n")
    write(root, "card.json", json.dumps(CARD, indent=2) + "\n")
    write(root, "ledger.jsonl", ledger_line("card", "", "pinned", "TZ.md | test-rev | test-turn") + "\n")


def invoke(root, *args):
    return subprocess.run(
        [sys.executable, str(TODO), "--root", str(root), *args],
        capture_output=True,
        text=True,
    )


def task_file(root, tid):
    matches = sorted((root / "tasks").glob(f"{tid}-*.md"))
    assert len(matches) == 1, matches
    return matches[0]


def set_status(root, tid, status, mark):
    path = task_file(root, tid)
    text = re.sub(r"^status: .+$", f"status: {status}", path.read_text(encoding="utf-8"), count=1, flags=re.M)
    path.write_text(text, encoding="utf-8")
    todo_path = root / "TODO.md"
    todo_text = re.sub(
        rf"^(- \[)[ xX\-!](\] {tid} )",
        lambda m: f"{m.group(1)}{mark}{m.group(2)}",
        todo_path.read_text(encoding="utf-8"),
        count=1,
        flags=re.M,
    )
    todo_path.write_text(todo_text, encoding="utf-8")


def set_evidence(root, tid, evidence):
    path = task_file(root, tid)
    text = path.read_text(encoding="utf-8")
    head, sep, _ = text.partition("## Verification evidence")
    path.write_text(head + sep + "\n\n" + evidence + "\n", encoding="utf-8")


def append(root, action, tid, status, note):
    with (root / "ledger.jsonl").open("a", encoding="utf-8") as handle:
        handle.write(ledger_line(action, tid, status, note) + "\n")


def complete(root, tid="01", passes=2, accept=True, evidence="python3 scripts/todo.py validate | exit 0 | fixture"):
    set_status(root, tid, "done", "x")
    set_evidence(root, tid, f"- {evidence}")
    append(root, "start", tid, "active", "fixture worker | scope | next")
    for index in range(passes):
        append(root, "pass", tid, "clean", f"clean: run {index + 1}")
    if accept:
        append(root, "review", tid, "accept", "accept: fixture reviewer")
    else:
        append(root, "review", tid, "reject", "reject: fixture reviewer")
    append(root, "done", tid, "done", evidence)


def m_tz_no_tasks(root):
    write(root, "TZ.md", TZ + "\n### Task 07\n\nBuild the deployment pipeline.\n")


def m_tz_requirements(root):
    write(root, "TZ.md", "# Test product\n\nNo requirements here.\n")


def m_todo_format(root):
    write(root, "TODO.md", TODO_MD + "\n- [ ] 99 broken line\n")


def m_todo_links_tasks(root):
    extra = TASK_01.replace('id: "01"', 'id: "03"').replace("G1", "G3")
    write(root, "tasks/03-extra.md", extra)


def m_task_frontmatter(root):
    path = task_file(root, "01")
    path.write_text(path.read_text(encoding="utf-8").replace("priority: P0\n", ""), encoding="utf-8")


def m_task_files(root):
    path = task_file(root, "01")
    path.write_text(path.read_text(encoding="utf-8").replace("Happy path", "Note"), encoding="utf-8")


def m_task_paths(root):
    path = task_file(root, "01")
    path.write_text(path.read_text(encoding="utf-8").replace("invariant:", "note:"), encoding="utf-8")


def m_task_basis(root):
    path = task_file(root, "01")
    path.write_text(path.read_text(encoding="utf-8").replace('tz: ["FR-01"]', 'tz: ["§3"]'), encoding="utf-8")


def m_task_refs(root):
    write(root, "scenarios/first.feature", "")


def m_gate_exists(root):
    path = task_file(root, "01")
    path.write_text(
        path.read_text(encoding="utf-8").replace("depends_on: []", 'depends_on: ["G9"]'),
        encoding="utf-8",
    )
    todo_path = root / "TODO.md"
    todo_path.write_text(
        todo_path.read_text(encoding="utf-8").replace(
            "01 First task -- `tasks/01-first.md` -- no deps -> G1",
            "01 First task -- `tasks/01-first.md` -- G9 -> G1",
        ),
        encoding="utf-8",
    )


def m_scenario_contract(root):
    path = root / "scenarios/first.feature"
    lines = [line for line in path.read_text(encoding="utf-8").splitlines() if "invariant:" not in line]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def m_failure_scenarios(root):
    write(
        root,
        "SKILL.md",
        "# rdd\n\n## Failure modes\n\n| Symptom | Fix |\n|---|---|\n| Missing card | Show the card |\n",
    )
    write(root, "report.md", "```diff\n+ ok\n```\n")
    return ["selfcheck", str(root / "report.md")]


def m_gate_unique(root):
    for rel in ("tasks/02-second.md", "TODO.md"):
        path = root / rel
        path.write_text(path.read_text(encoding="utf-8").replace("G2", "G1"), encoding="utf-8")


def m_todo_mark(root):
    path = task_file(root, "01")
    text = re.sub(r"^status: .+$", "status: active", path.read_text(encoding="utf-8"), count=1, flags=re.M)
    path.write_text(text, encoding="utf-8")


def m_gate_open(root):
    set_status(root, "02", "active", "-")


def m_evidence_format(root):
    complete(root, "01", evidence="pending")


def m_clean_passes(root):
    complete(root, "01", passes=1)


def m_review_accepted(root):
    complete(root, "01", accept=False)


def m_ledger_state(root):
    set_status(root, "01", "active", "-")


def m_disjoint_files(root):
    todo_path = root / "TODO.md"
    todo_path.write_text(
        todo_path.read_text(encoding="utf-8").replace("G1 -> G2", "no deps -> G2"), encoding="utf-8"
    )
    path = task_file(root, "02")
    text = path.read_text(encoding="utf-8").replace('depends_on: ["G1"]', "depends_on: []").replace(
        'files: ["src/b.txt"]', 'files: ["src/a.txt"]'
    )
    path.write_text(text, encoding="utf-8")
    set_status(root, "01", "active", "-")
    set_status(root, "02", "active", "-")
    append(root, "start", "01", "active", "fixture worker | scope | next")
    append(root, "start", "02", "active", "fixture worker | scope | next")


def m_card_pinned(root):
    (root / "card.json").unlink()


def m_open_questions(root):
    write(root, "questions.md", "# Questions\n\n- [ ] Should X be Y?\n")


def m_coverage(root):
    path = task_file(root, "02")
    path.write_text(
        path.read_text(encoding="utf-8").replace('tz: ["FR-02", "NFR-01"]', 'tz: ["FR-01", "NFR-01"]'),
        encoding="utf-8",
    )


def m_acyclic(root):
    path = task_file(root, "01")
    path.write_text(path.read_text(encoding="utf-8").replace("depends_on: []", 'depends_on: ["G2"]'), encoding="utf-8")
    todo_path = root / "TODO.md"
    todo_path.write_text(
        todo_path.read_text(encoding="utf-8").replace(
            "01 First task -- `tasks/01-first.md` -- no deps -> G1",
            "01 First task -- `tasks/01-first.md` -- G2 -> G1",
        ),
        encoding="utf-8",
    )


def m_orphan_scenarios(root):
    write(
        root,
        "scenarios/extra.feature",
        "Feature: Extra\n\n  @P0 @bad\n  Scenario: Extra scenario fails\n"
        "    Given x\n    When y\n    Then z fails\n    And invariant: extra scenarios are referenced\n",
    )


def m_selfcheck_picture(root):
    write(root, "report.md", "Done: everything is complete.\n")
    return ["selfcheck", str(root / "report.md")]


def m_selfcheck_audit(root):
    complete(root, "01")
    write(root, "report.md", "```diff\n+ task 01 done\n```\n\nDone.\n")
    return ["selfcheck", str(root / "report.md")]


def m_distinct_passes(root):
    complete(root, "01", passes=0)
    append(root, "pass", "01", "clean", "clean: duplicate note")
    append(root, "pass", "01", "clean", "clean: duplicate note")
    # rewrite ledger so duplicate passes precede done
    lines = (root / "ledger.jsonl").read_text(encoding="utf-8").splitlines()
    done_line = [l for l in lines if '"action": "done"' in l][-1]
    other = [l for l in lines if l != done_line]
    (root / "ledger.jsonl").write_text("\n".join(other + [done_line]) + "\n", encoding="utf-8")


def m_orphan_contracts(root):
    write(root, "docs/contracts/unused.md", "# Unlinked contract\n")


def _make_six_task_epic(root, include_retro=True, terminal_exit=True):
    todo_lines = ["# TODO -- epic\n"]
    prev_gate = None
    for idx in range(1, 7):
        tid = f"{idx:02d}"
        gate = f"G{idx}"
        slug = f"step{idx}"
        title = f"Step {idx}"
        if idx == 3 and include_retro:
            slug = "retro-1"
            title = "RETRO-1 audit"
        if idx == 6 and terminal_exit:
            slug = "wave-exit"
            title = "WAVE-EXIT gate"
        dep_list = f'["{prev_gate}"]' if prev_gate else "[]"
        dep_todo = prev_gate if prev_gate else "no deps"
        sc = f"scenarios/s{tid}.feature"
        tz_ref = '["FR-01"]' if idx == 1 else '["FR-02", "NFR-01"]'
        task_txt = (
            TASK_01.replace('id: "01"', f'id: "{tid}"')
            .replace("First task", title)
            .replace("depends_on: []", f"depends_on: {dep_list}")
            .replace("gate_out: G1", f"gate_out: {gate}")
            .replace("## Exit gate G1", f"## Exit gate {gate}")
            .replace('tz: ["FR-01"]', f"tz: {tz_ref}")
            .replace("scenarios/first.feature", sc)
            .replace('files: ["src/a.txt"]', f'files: ["src/f{tid}.txt"]')
        )
        write(root, f"tasks/{tid}-{slug}.md", task_txt)
        write(root, sc, FEATURE_1)
        todo_lines.append(f"- [ ] {tid} {title} -- `tasks/{tid}-{slug}.md` -- {dep_todo} -> {gate} -- `{sc}`")
        prev_gate = gate
    # Remove default 01/02 files & features so no orphans exist
    for p in list((root / "tasks").glob("*.md")):
        if p.name in ("01-first.md", "02-second.md"):
            p.unlink()
    for p in list((root / "scenarios").glob("*.feature")):
        if p.name in ("first.feature", "second.feature"):
            p.unlink()
    write(root, "TODO.md", "\n".join(todo_lines) + "\n")


def m_epic_retro_cadence(root):
    _make_six_task_epic(root, include_retro=False, terminal_exit=True)


def m_epic_wave_exit(root):
    _make_six_task_epic(root, include_retro=True, terminal_exit=False)


def m_verify_passed(root):
    path = task_file(root, "01")
    txt = path.read_text(encoding="utf-8").replace('verify: ["true"]\n', 'verify: ["false"]\n')
    path.write_text(txt, encoding="utf-8")
    assert invoke(root, "start", "01", "worker | scope | next").returncode == 0
    assert invoke(root, "pass", "01", "clean: run 1").returncode == 0
    assert invoke(root, "pass", "01", "clean: run 2").returncode == 0
    assert invoke(root, "review", "01", "accept: ok").returncode == 0
    return ["done", "01", "false | claimed ok | none"]


def m_task_value(root):
    path = task_file(root, "01")
    lines = [ln for ln in path.read_text(encoding="utf-8").splitlines() if not ln.startswith("value:")]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def m_task_integration(root):
    path = task_file(root, "01")
    lines = [ln for ln in path.read_text(encoding="utf-8").splitlines() if not ln.startswith("integration_point:")]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def m_task_critique_rollback(root):
    path = task_file(root, "01")
    txt = path.read_text(encoding="utf-8").replace("## Rollback", "## Notes")
    path.write_text(txt, encoding="utf-8")


def m_task_verify_required(root):
    path = task_file(root, "01")
    lines = [ln for ln in path.read_text(encoding="utf-8").splitlines() if not ln.startswith("verify:")]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


TOML_PROBE = """id = "01"
kind = "probe"
read_only = true
title = "Scout live surface and calibrate fitness suite"
priority = "P0"
status = "pending"
depends_on = []
gate_out = "G1"

tz = ["FR-01"]
contracts = ["docs/contracts/contract.md"]
files = ["bin/fitness.py"]
value = "Maps live links and calibrates GUARD/TARGET before any mutation"
integration_point = ["bin/fitness.py"]
critique = ["Risk of false-green checks -> calibrate with --planted-bad"]
verify = ["true"]
"""

TOML_IMPL = """id = "02"
kind = "impl"
title = "Implement vertical slice wired into entrypoint"
priority = "P0"
status = "pending"
depends_on = ["G1"]
gate_out = "G2"

tz = ["FR-02", "NFR-01"]
contracts = ["docs/contracts/contract.md"]
files = ["src/slice.py"]
value = "Delivers integrated end-to-end behavior with zero GUARD regression"
integration_point = ["src/main.py"]
critique = ["Risk of breaking existing path -> verify GUARD before and after"]
verify = ["true"]

[fitness]
guard = ["true"]
target = ["true"]
bench_metric = "latency_ms <= 10"

[[fail_cases]]
case = "Invalid input payload"
invariant = "No partial write and GUARD stays 100% PASS"
check = "true"

[rollback]
procedure = "git revert commit"
auto_rollback_sec = 0
"""

TOML_GATE = """id = "03"
kind = "gate"
gate_kind = "wave_exit"
title = "Wave 1 exit acceptance gate"
priority = "P0"
status = "pending"
depends_on = ["G2"]
gate_out = "G3"

tz = ["FR-02"]
contracts = ["docs/contracts/contract.md"]
files = ["TZ.md"]
value = "Confirms working MVP before detailing next wave"
integration_point = ["bin/fitness.py"]
critique = ["Block next wave if any GUARD fails"]
verify = ["true"]
"""


def m_task_kind(root):
    (root / "tasks/01-first.md").unlink()
    (root / "tasks/02-second.md").unlink()
    write(root, "tasks/01-probe.toml", TOML_PROBE.replace('kind = "probe"', 'kind = "analysis"'))
    write(root, "tasks/02-impl.toml", TOML_IMPL)
    write(root, "TODO.md", "- [ ] 01 Probe -- `tasks/01-probe.toml` -- no deps -> G1 -- inline fail_cases\n- [ ] 02 Impl -- `tasks/02-impl.toml` -- G1 -> G2 -- inline fail_cases\n")


BAD_ARTIFACTS = {
    "tz_no_tasks": m_tz_no_tasks,
    "gate_exists": m_gate_exists,
    "scenario_contract": m_scenario_contract,
    "failure_scenarios": m_failure_scenarios,
    "tz_requirements": m_tz_requirements,
    "todo_format": m_todo_format,
    "todo_links_tasks": m_todo_links_tasks,
    "task_frontmatter": m_task_frontmatter,
    "task_files": m_task_files,
    "task_paths": m_task_paths,
    "task_basis": m_task_basis,
    "task_refs": m_task_refs,
    "task_value": m_task_value,
    "task_integration": m_task_integration,
    "task_critique_rollback": m_task_critique_rollback,
    "task_verify_required": m_task_verify_required,
    "task_kind": m_task_kind,
    "gate_unique": m_gate_unique,
    "todo_mark": m_todo_mark,
    "gate_open": m_gate_open,
    "evidence_format": m_evidence_format,
    "clean_passes": m_clean_passes,
    "distinct_passes": m_distinct_passes,
    "review_accepted": m_review_accepted,
    "ledger_state": m_ledger_state,
    "disjoint_files": m_disjoint_files,
    "card_pinned": m_card_pinned,
    "open_questions": m_open_questions,
    "coverage": m_coverage,
    "acyclic": m_acyclic,
    "orphan_scenarios": m_orphan_scenarios,
    "orphan_contracts": m_orphan_contracts,
    "epic_retro_cadence": m_epic_retro_cadence,
    "epic_wave_exit": m_epic_wave_exit,
    "verify_passed": m_verify_passed,
    "selfcheck_picture": m_selfcheck_picture,
    "selfcheck_audit": m_selfcheck_audit,
}


class Fixture(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / "workspace"
        self.root.mkdir()
        make_workspace(self.root)

    def tearDown(self):
        self.tmp.cleanup()


class TestValidWorkspace(Fixture):
    def test_valid_fixture_validates(self):
        result = invoke(self.root, "validate")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Valid TZ, TODO", result.stdout)

    def test_validate_is_deterministic(self):
        first = invoke(self.root, "validate")
        second = invoke(self.root, "validate")
        self.assertEqual(first.returncode, 0, first.stderr)
        self.assertEqual(second.returncode, 0, second.stderr)
        self.assertEqual(first.stdout, second.stdout)

    def test_complete_contract_task_is_ready(self):
        result = invoke(self.root, "next")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("01 First task", result.stdout)
        self.assertNotIn("02 Second task (", result.stdout)
        self.assertIn("02 waits for closed gate G1", result.stdout)

    def test_start_closed_gate_is_rejected(self):
        result = invoke(self.root, "start", "02", "worker | scope | next")
        self.assertEqual(result.returncode, 2)
        self.assertIn("gate G1 is closed", result.stderr)

    def test_rules_and_bad_artifacts_match(self):
        self.assertEqual(set(todo.RULES), set(BAD_ARTIFACTS))

    def test_missing_or_empty_scenario_keeps_task_open(self):
        (self.root / "scenarios/first.feature").unlink()
        result = invoke(self.root, "validate")
        self.assertEqual(result.returncode, 2)
        self.assertIn("[task_refs]", result.stderr)
        self.assertIn("status: pending", task_file(self.root, "01").read_text(encoding="utf-8"))

    def test_tz_error_names_task_and_file(self):
        write(self.root, "TZ.md", TZ + "\n- [ ] sample task inside TZ\n")
        result = invoke(self.root, "validate")
        self.assertEqual(result.returncode, 2)
        self.assertIn("TZ.md", result.stderr)
        self.assertIn("sample task inside TZ", result.stderr)

    def test_tz_task_definition_rejected(self):
        cases = (
            "\n### Task 07\n\n- Build the deployment pipeline.\n",
            "\n## 11. Tasks\n\n- Build the deployment pipeline.\n",
            "\nTask 07: build the deployment pipeline.\n",
            "\n- Task: build the deployment pipeline.\n",
        )
        for extra in cases:
            with self.subTest(extra=extra):
                write(self.root, "TZ.md", TZ + extra)
                result = invoke(self.root, "validate")
                self.assertEqual(result.returncode, 2, extra)
                self.assertIn("[tz_no_tasks]", result.stderr)
                self.assertIn("TZ.md", result.stderr)

    def test_card_pin_mismatch_rejected(self):
        path = self.root / "card.json"
        card = json.loads(path.read_text(encoding="utf-8"))
        card["pin"]["revision"] = "totally-different"
        path.write_text(json.dumps(card, indent=2), encoding="utf-8")
        result = invoke(self.root, "validate")
        self.assertEqual(result.returncode, 2)
        self.assertIn("[card_pinned]", result.stderr)

    def test_todo_gherkin_rejected(self):
        write(self.root, "TODO.md", TODO_MD + "\nScenario: embedded gherkin\n")
        result = invoke(self.root, "validate")
        self.assertEqual(result.returncode, 2)
        self.assertIn("[todo_format]", result.stderr)

    def test_orphan_error_names_file(self):
        write(self.root, "tasks/03-extra.md", TASK_01.replace('id: "01"', 'id: "03"').replace("G1", "G3"))
        result = invoke(self.root, "validate")
        self.assertEqual(result.returncode, 2)
        self.assertIn("tasks/03-extra.md", result.stderr)

    def test_selfcheck_passes_after_audit(self):
        complete(root=self.root, tid="01")
        complete(root=self.root, tid="02")
        report = self.root / "report.md"
        write(self.root, "report.md", "```diff\n+ all tasks done\n```\n\nResult: done.\n")
        result = invoke(self.root, "selfcheck", str(report))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Self-check passed", result.stdout)

    def test_audit_links_detects_missing_done_file(self):
        complete(self.root, "01")
        bad = invoke(self.root, "audit-links")
        self.assertEqual(bad.returncode, 2)
        self.assertIn("MISSING_FILES=['src/a.txt']", bad.stdout)
        self.assertIn("MISSING_LINKS=['src/a.txt']", bad.stdout)
        write(self.root, "src/a.txt", "live\n")
        good = invoke(self.root, "audit-links")
        self.assertEqual(good.returncode, 0, good.stdout + good.stderr)
        self.assertIn("missing_files_on_done=0", good.stdout)
        self.assertIn("missing_links_on_done=0", good.stdout)

    def test_audit_links_detects_missing_integration_point_independently(self):
        path = task_file(self.root, "01")
        txt = path.read_text(encoding="utf-8").replace(
            'integration_point: ["src/a.txt"]',
            'integration_point: ["cmd/main.py --wire-a"]',
        )
        path.write_text(txt, encoding="utf-8")
        write(self.root, "src/a.txt", "live\n")
        complete(self.root, "01")
        bad = invoke(self.root, "audit-links")
        self.assertEqual(bad.returncode, 2)
        self.assertIn("missing_files_on_done=0", bad.stdout)
        self.assertIn("MISSING_LINKS=['cmd/main.py']", bad.stdout)
        write(self.root, "cmd/main.py", "import a\n")
        good = invoke(self.root, "audit-links")
        self.assertEqual(good.returncode, 0, good.stdout + good.stderr)
        self.assertIn("missing_links_on_done=0", good.stdout)

    def test_legacy_done_task_without_v2_fields_remains_valid(self):
        complete(self.root, "01")
        path = task_file(self.root, "01")
        lines = [
            ln
            for ln in path.read_text(encoding="utf-8").splitlines()
            if not ln.startswith(("value:", "integration_point:", "verify:"))
        ]
        txt = "\n".join(lines).replace("## Risks & Critique", "## Legacy notes").replace("## Rollback", "## Legacy rollback")
        path.write_text(txt + "\n", encoding="utf-8")
        res = invoke(self.root, "validate")
        self.assertEqual(res.returncode, 0, res.stderr)

    def test_migration_rules_in_skill_order(self):
        text = SKILL.read_text(encoding="utf-8")
        steps = [
            "Step 2 - TZ audit or reconstruction",
            "Step 3 - function audit (loop) until convergence",
            "Step 4 - pin TZ and build ideal TODO",
        ]
        positions = [text.find(step) for step in steps]
        self.assertTrue(all(position != -1 for position in positions), positions)
        self.assertEqual(positions, sorted(positions))
        self.assertIn("not with code", text)
        self.assertIn("zero unknown, zero orphan, zero contradiction", text)
        self.assertIn("Do not build TODO or change product behavior while any unknown, orphan or contradiction remains", text)


class TestRules(Fixture):
    pass


class TestTomlV3Workspace(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / "toml_ws"
        self.root.mkdir()
        write(self.root, "TZ.md", TZ)
        write(self.root, "docs/contracts/contract.md", "# Contract\n")
        write(self.root, "card.json", json.dumps(CARD, indent=2) + "\n")
        write(self.root, "ledger.jsonl", ledger_line("card", "", "pinned", "TZ.md | test-rev | test-turn") + "\n")
        write(self.root, "tasks/01-probe.toml", TOML_PROBE)
        write(self.root, "tasks/02-impl.toml", TOML_IMPL)
        write(self.root, "tasks/03-wave-exit.toml", TOML_GATE)
        (self.root / "scenarios").mkdir(exist_ok=True)

    def tearDown(self):
        self.tmp.cleanup()

    def test_render_and_validate_toml_workspace(self):
        ren = invoke(self.root, "render")
        self.assertEqual(ren.returncode, 0, ren.stderr)
        val = invoke(self.root, "validate")
        self.assertEqual(val.returncode, 0, val.stdout + val.stderr)
        self.assertIn("tasks/01-probe.toml", (self.root / "TODO.md").read_text(encoding="utf-8"))

    def test_toml_full_lifecycle_fitness_and_audit_links(self):
        self.assertEqual(invoke(self.root, "render").returncode, 0)
        write(self.root, "bin/fitness.py", "# fitness\n")
        write(self.root, "src/slice.py", "# slice\n")
        write(self.root, "src/main.py", "# main\n")
        # Complete 01 probe
        self.assertEqual(invoke(self.root, "start", "01", "worker | probe | next").returncode, 0)
        self.assertEqual(invoke(self.root, "pass", "01", "clean: pass 1").returncode, 0)
        self.assertEqual(invoke(self.root, "pass", "01", "clean: pass 2").returncode, 0)
        self.assertEqual(invoke(self.root, "review", "01", "accept: ok").returncode, 0)
        self.assertEqual(invoke(self.root, "done", "01", "true | probe ok | none").returncode, 0)
        # Complete 02 impl
        self.assertEqual(invoke(self.root, "start", "02", "worker | impl | next").returncode, 0)
        self.assertEqual(invoke(self.root, "pass", "02", "clean: pass 1").returncode, 0)
        self.assertEqual(invoke(self.root, "pass", "02", "clean: pass 2").returncode, 0)
        self.assertEqual(invoke(self.root, "review", "02", "accept: ok").returncode, 0)
        self.assertEqual(invoke(self.root, "done", "02", "true | impl ok | none").returncode, 0)
        self.assertEqual(invoke(self.root, "validate").returncode, 0)
        al = invoke(self.root, "audit-links")
        self.assertEqual(al.returncode, 0, al.stdout + al.stderr)
        self.assertIn("missing_files_on_done=0 missing_links_on_done=0", al.stdout)

    def test_toml_impl_blocks_done_when_guard_fitness_fails(self):
        self.assertEqual(invoke(self.root, "render").returncode, 0)
        self.assertEqual(invoke(self.root, "start", "01", "w | p | n").returncode, 0)
        self.assertEqual(invoke(self.root, "pass", "01", "clean: 1").returncode, 0)
        self.assertEqual(invoke(self.root, "pass", "01", "clean: 2").returncode, 0)
        self.assertEqual(invoke(self.root, "review", "01", "accept: ok").returncode, 0)
        self.assertEqual(invoke(self.root, "done", "01", "true | ok | none").returncode, 0)
        # Make GUARD fail on 02
        write(self.root, "tasks/02-impl.toml", TOML_IMPL.replace('guard = ["true"]', 'guard = ["false"]'))
        self.assertEqual(invoke(self.root, "start", "02", "w | i | n").returncode, 0)
        self.assertEqual(invoke(self.root, "pass", "02", "clean: 1").returncode, 0)
        self.assertEqual(invoke(self.root, "pass", "02", "clean: 2").returncode, 0)
        self.assertEqual(invoke(self.root, "review", "02", "accept: ok").returncode, 0)
        res = invoke(self.root, "done", "02", "true | claimed ok | none")
        self.assertEqual(res.returncode, 2)
        self.assertIn("[verify_passed]", res.stderr)

    def test_toml_kind_specific_contracts_enforced(self):
        self.assertEqual(invoke(self.root, "render").returncode, 0)
        # probe without read_only = true
        write(self.root, "tasks/01-probe.toml", TOML_PROBE.replace("read_only = true", "read_only = false"))
        r1 = invoke(self.root, "validate")
        self.assertEqual(r1.returncode, 2)
        self.assertIn("[task_kind]", r1.stderr)
        write(self.root, "tasks/01-probe.toml", TOML_PROBE)
        # impl without [rollback]
        write(self.root, "tasks/02-impl.toml", TOML_IMPL.split("[rollback]")[0])
        r2 = invoke(self.root, "validate")
        self.assertEqual(r2.returncode, 2)
        self.assertIn("[task_critique_rollback]", r2.stderr)
        write(self.root, "tasks/02-impl.toml", TOML_IMPL)
        # gate without valid gate_kind
        write(self.root, "tasks/03-wave-exit.toml", TOML_GATE.replace('gate_kind = "wave_exit"', 'gate_kind = "other"'))
        r3 = invoke(self.root, "validate")
        self.assertEqual(r3.returncode, 2)
        self.assertIn("[task_kind]", r3.stderr)


def _make_rule_test(rule, mutate):
    def test(self):
        args = mutate(self.root) or ["validate"]
        result = invoke(self.root, *args)
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertIn(f"[{rule}]", result.stderr)

    return test


for _rule, _mutate in BAD_ARTIFACTS.items():
    setattr(TestRules, f"test_bad_artifact_{_rule}", _make_rule_test(_rule, _mutate))


if __name__ == "__main__":
    unittest.main(verbosity=2)
