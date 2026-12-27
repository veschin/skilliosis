#!/usr/bin/env python3
"""Validate and manage rdd workspaces: TZ.md, TODO.md, tasks/, scenarios/."""

import argparse
import fcntl
import json
import os
import re
import subprocess
import sys
import time
from dataclasses import dataclass
from graphlib import TopologicalSorter
from pathlib import Path
from tempfile import NamedTemporaryFile

TASK_LINE = re.compile(
    r"^- \[([ xX\-!])\] (\d{2,3}) (.+?) -- `(tasks/[^`]+\.md)` -- "
    r"(no deps|G\d+(?:,\s*G\d+)*) -> (G\d+) -- (.+)$"
)
CHECKBOX = re.compile(r"^\s*- \[[ xX\-!]\]", re.M)
FR_LINE = re.compile(r"^- (FR-\d+)\. ", re.M)
NFR_TABLE = re.compile(r"^\|\s*(NFR-\d+)\s*\|", re.M)
NFR_LINE = re.compile(r"^- (NFR-\d+)\. ", re.M)
RANGE = re.compile(r"\b(FR|NFR)-(\d+)\.\.(?:FR|NFR)-?(\d+)\b")
EXPLICIT = re.compile(r"\b(?:FR|NFR)-\d+\b")
STATUS_MARK = {"pending": " ", "active": "-", "done": "x", "blocked": "!"}
LEDGER_TRANSITIONS = {"start": "active", "done": "done", "reopen": "pending", "block": "blocked"}
LEDGER_ACTIONS = set(LEDGER_TRANSITIONS) | {"pass", "review", "card"}
CARD_FIELDS = ("pin", "picture", "result", "changes", "stays", "risks", "assumptions", "acceptance")
REQUIRED_FIELDS = (
    "id",
    "title",
    "priority",
    "status",
    "depends_on",
    "gate_out",
    "tz",
    "scenarios",
    "contracts",
    "files",
)

RULES = {
    "tz_no_tasks": "TZ.md contains no task checkboxes, task definitions or evidence",
    "tz_requirements": "TZ.md declares FR and NFR requirements",
    "todo_format": "TODO.md task lines are well-formed, unique and hold no Gherkin",
    "todo_links_tasks": "TODO.md and tasks/ match",
    "task_frontmatter": "task frontmatter carries required fields and types",
    "task_files": "task file has sections and bad before happy paths",
    "task_paths": "each bad path names its error outcome and invariant",
    "task_basis": "task cites existing TZ requirements",
    "task_refs": "task scenario and contract files exist and are Gherkin",
    "scenario_contract": "scenarios are tagged Gherkin with bad paths first and invariants",
    "failure_scenarios": "every failure mode row has a fix and a negative scenario",
    "gate_unique": "gate_out values are unique",
    "gate_exists": "every dependency gate is produced by a task",
    "todo_mark": "TODO mark matches task status",
    "gate_open": "active and done tasks have open gates",
    "evidence_format": "done task evidence is command | observed result | limits",
    "clean_passes": "done task has two consecutive clean passes",
    "distinct_passes": "the two consecutive clean passes have distinct non-duplicate verification notes",
    "review_accepted": "done task has an accepted review",
    "ledger_state": "task state matches ledger transitions and evidence",
    "disjoint_files": "active tasks own disjoint files",
    "card_pinned": "card.json holds a pinned result card and the ledger pin",
    "open_questions": "questions.md has no open questions",
    "coverage": "every TZ requirement is cited by a task",
    "acyclic": "dependency graph is acyclic",
    "orphan_scenarios": "every scenario file is referenced by a task",
    "orphan_contracts": "every contract file in docs/contracts/ is referenced by a task",
    "epic_retro_cadence": "epics (>= 6 tasks) embed blocking RETRO tasks in the DAG (<= 3 consecutive non-retro tasks)",
    "epic_wave_exit": "epics (>= 6 tasks) end every terminal DAG branch with an explicit wave/final acceptance gate",
    "verify_passed": "if a task declares verify commands in frontmatter, todo.py done executes all of them and requires exit 0",
    "selfcheck_picture": "a report opens with a picture, not prose",
    "selfcheck_audit": "a done report requires the final audit task",
}


@dataclass
class Task:
    id: str
    title: str
    priority: str
    status: str
    depends_on: list[str]
    gate_out: str
    tz: list[str]
    scenarios: list[str]
    contracts: list[str]
    files: list[str]
    verify: list[str]
    path: Path
    body: str
    text: str


def fail(rule: str, message: str) -> None:
    raise ValueError(f"[{rule}] {message}")


def require(condition: object, rule: str, message: str) -> None:
    if not condition:
        fail(rule, message)


def receipt(note: str) -> bool:
    parts = note.split("|", 2)
    return len(parts) == 3 and all(part.strip() for part in parts)


def refs_from_text(text: str) -> set[str]:
    refs = set(EXPLICIT.findall(text))
    for kind, start, end in RANGE.findall(text):
        for number in range(int(start), int(end) + 1):
            refs.add(f"{kind}-{number:02d}")
    return refs


def parse_tz(text: str) -> set[str]:
    box = CHECKBOX.search(text)
    if box:
        line_start = text.rfind("\n", 0, box.start()) + 1
        line_end = text.find("\n", box.end())
        line = text[line_start : line_end if line_end != -1 else len(text)].strip()
        fail("tz_no_tasks", f"TZ.md contains a task checkbox: {line[:120]}")
    for pattern in (
        re.compile(r"^#{1,6}\s+(?:\d+[.)]?\s+)?(?:Task|Tasks|Story|Stories)\b.*$", re.M | re.I),
        re.compile(r"^\s*[-*]\s*\**\s*(?:Task|Story)\b.*$", re.M | re.I),
        re.compile(r"^\s*[-*]\s*\**\s*(?:Tasks|Stories)\s*:\s*\S.*$", re.M),
        re.compile(r"^\s*(?:\*\*)?\s*(?:Task|Tasks|Story|Stories)(?:\s+[A-Za-z0-9#.-]+)?\s*:\s*\S.*$", re.M),
        re.compile(r"^\s*Evidence:\s*.*$", re.M | re.I),
    ):
        match = pattern.search(text)
        if match:
            fail("tz_no_tasks", f"TZ.md contains a task definition or evidence: {match.group(0).strip()[:120]}")
    fr = set(FR_LINE.findall(text))
    nfr = set(NFR_TABLE.findall(text)) | set(NFR_LINE.findall(text))
    require(fr, "tz_requirements", "TZ.md has no FR requirements")
    require(nfr, "tz_requirements", "TZ.md has no NFR requirements")
    return fr | nfr


def parse_task(path: Path) -> Task:
    text = path.read_text(encoding="utf-8")
    require(text.startswith("---\n"), "task_frontmatter", f"{path}: missing frontmatter")
    end = text.find("\n---\n", 4)
    require(end != -1, "task_frontmatter", f"{path}: unclosed frontmatter")
    block, body = text[4:end], text[end + 5 :]
    meta: dict[str, object] = {}
    for raw in block.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        key, sep, value = line.partition(":")
        require(sep, "task_frontmatter", f"{path}: malformed frontmatter line: {line!r}")
        key, value = key.strip(), value.strip()
        if value.startswith("["):
            try:
                meta[key] = json.loads(value)
            except json.JSONDecodeError as exc:
                fail("task_frontmatter", f"{path}: bad list for {key}: {exc}")
        elif value.startswith('"'):
            try:
                meta[key] = json.loads(value)
            except json.JSONDecodeError as exc:
                fail("task_frontmatter", f"{path}: bad string for {key}: {exc}")
        elif value.startswith("'"):
            meta[key] = value[1:-1]
        else:
            meta[key] = value
    for field in REQUIRED_FIELDS:
        require(field in meta, "task_frontmatter", f"{path}: missing {field}")
    require(meta["status"] in STATUS_MARK, "task_frontmatter", f"{path}: bad status {meta['status']!r}")
    for field in ("depends_on", "tz", "scenarios", "contracts", "files"):
        require(isinstance(meta[field], list), "task_frontmatter", f"{path}: {field} must be a list")
    for field in ("id", "title", "priority", "gate_out"):
        require(isinstance(meta[field], str) and meta[field], "task_frontmatter", f"{path}: invalid {field}")
    require(re.fullmatch(r"G\d+", meta["gate_out"]), "task_frontmatter", f"{path}: bad gate_out")
    for gate in meta["depends_on"]:
        require(
            isinstance(gate, str) and re.fullmatch(r"G\d+", gate),
            "task_frontmatter",
            f"{path}: bad dependency {gate!r}",
        )
    for field in ("depends_on", "tz", "scenarios", "contracts", "files"):
        for item in meta[field]:
            require(isinstance(item, str) and item.strip(), "task_frontmatter", f"{path}: empty {field} item")
    verify_cmds: list[str] = []
    if "verify" in meta:
        require(isinstance(meta["verify"], list), "task_frontmatter", f"{path}: verify must be a list")
        for item in meta["verify"]:
            require(isinstance(item, str) and item.strip(), "task_frontmatter", f"{path}: empty verify item")
        verify_cmds = list(meta["verify"])
    require(meta["files"], "task_frontmatter", f"{path}: files must name at least one owned path")
    for heading in ("Outcome", "Subtasks", "Verification evidence"):
        require(
            re.search(rf"^## {re.escape(heading)}\s*$", body, re.M),
            "task_files",
            f"{path}: missing section {heading}",
        )
    require(re.search(r"^## Exit gate\b", body, re.M), "task_files", f"{path}: missing section Exit gate")
    bad = body.find("Bad path")
    good = body.find("Happy path")
    require(bad != -1 and good != -1 and bad < good, "task_files", f"{path}: bad/happy paths missing or out of order")
    for line in body.splitlines():
        if "Bad path" not in line:
            continue
        lower = line.lower()
        require(
            "then " in lower and "invariant:" in lower,
            "task_paths",
            f"{path}: bad path must name an error outcome and an invariant: {line.strip()[:100]}",
        )
    return Task(
        id=meta["id"],
        title=meta["title"],
        priority=meta["priority"],
        status=meta["status"],
        depends_on=list(meta["depends_on"]),
        gate_out=meta["gate_out"],
        tz=list(meta["tz"]),
        scenarios=list(meta["scenarios"]),
        contracts=list(meta["contracts"]),
        files=list(meta["files"]),
        verify=verify_cmds,
        path=path,
        body=body,
        text=text,
    )


def parse_todo(text: str) -> dict[str, dict[str, object]]:
    entries: dict[str, dict[str, object]] = {}
    for raw in text.splitlines():
        stripped = raw.strip()
        require(
            not stripped.startswith(("Feature:", "Scenario:")),
            "todo_format",
            "TODO.md holds Gherkin; move it to scenarios/",
        )
    for line in text.splitlines():
        if not re.match(r"^\s*- \[", line):
            continue
        match = TASK_LINE.match(line)
        require(match, "todo_format", f"TODO.md: malformed task line: {line}")
        mark, tid, title, path, deps, gate, scenarios = match.groups()
        require(tid not in entries, "todo_format", f"TODO.md: duplicate task {tid}")
        needs = [] if deps == "no deps" else [item.strip() for item in deps.split(",")]
        entries[tid] = {
            "mark": mark,
            "title": title,
            "path": path,
            "needs": needs,
            "gate": gate,
            "scenarios": scenarios,
        }
    require(entries, "todo_format", "TODO.md has no tasks")
    return entries


def parse_scenarios(text: str) -> list[dict[str, object]]:
    scenarios: list[dict[str, object]] = []
    current: dict[str, object] | None = None
    tags: list[str] = []
    for raw in text.splitlines():
        line = raw.strip()
        if line.startswith("@"):
            tags.extend(line.split())
        elif line.startswith("Scenario:"):
            current = {"title": line[len("Scenario:") :].strip(), "tags": list(tags), "lines": []}
            scenarios.append(current)
            tags = []
        elif line.startswith("Feature:"):
            tags = []
        elif current is not None and line:
            current["lines"].append(line)
    return scenarios


def validate_scenarios(root: Path) -> None:
    for path in sorted((root / "scenarios").glob("*.feature")):
        scenarios = parse_scenarios(path.read_text(encoding="utf-8"))
        require(scenarios, "scenario_contract", f"{path.name}: no Scenario")
        seen_happy = False
        for scenario in scenarios:
            title = str(scenario["title"])
            tags = list(scenario["tags"])
            body = "\n".join(str(line) for line in scenario["lines"])
            if "@bad" in tags and seen_happy:
                fail("scenario_contract", f"{path.name}: bad path after happy path: {title}")
            if "@happy" in tags:
                seen_happy = True
            require(
                "@bad" in tags or "@happy" in tags,
                "scenario_contract",
                f"{path.name}: {title} needs @bad or @happy",
            )
            require(
                any(tag in ("@P0", "@P1") for tag in tags),
                "scenario_contract",
                f"{path.name}: {title} needs @P0 or @P1",
            )
            for keyword in ("Given ", "When ", "Then "):
                require(
                    re.search(rf"^{keyword}", body, re.M),
                    "scenario_contract",
                    f"{path.name}: {title} has no {keyword.strip()} step",
                )
            if "@bad" in tags:
                require(
                    "invariant:" in body,
                    "scenario_contract",
                    f"{path.name}: {title} names no invariant",
                )


def validate_failure_modes(root: Path) -> None:
    skill = root / "SKILL.md"
    if not skill.is_file():
        return
    text = skill.read_text(encoding="utf-8")
    match = re.search(r"^## Failure modes\s*$", text, re.M)
    require(match, "failure_scenarios", "SKILL.md has no Failure modes section")
    start = match.end()
    nxt = re.search(r"^## ", text[start:], re.M)
    end = start + nxt.start() if nxt else len(text)
    rows: list[tuple[str, str]] = []
    for raw in text[start:end].splitlines():
        line = raw.strip()
        if not line.startswith("|"):
            continue
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        if len(cells) < 2 or cells[0].lower() == "symptom" or set(cells[0]) <= {"-", ": "}:
            continue
        rows.append((cells[0], cells[1]))
    require(rows, "failure_scenarios", "Failure modes table has no rows")
    titles: list[str] = []
    for path in sorted((root / "scenarios").glob("*.feature")):
        for scenario in parse_scenarios(path.read_text(encoding="utf-8")):
            titles.append(str(scenario["title"]))
    for symptom, fix in rows:
        require(fix, "failure_scenarios", f"failure mode has no fix: {symptom}")
        require(
            any(symptom in title for title in titles),
            "failure_scenarios",
            f"failure mode has no negative scenario: {symptom}",
        )


def section(text: str, heading: str) -> str:
    match = re.search(rf"^## {re.escape(heading)}\s*$", text, re.M)
    require(match, "task_files", f"missing section {heading}")
    start = match.end()
    nxt = re.search(r"^## ", text[start:], re.M)
    end = start + nxt.start() if nxt else len(text)
    return text[start:end].strip()


def load_ledger(root: Path) -> list[dict[str, object]]:
    path = root / "ledger.jsonl"
    if not path.is_file():
        return []
    entries: list[dict[str, object]] = []
    for number, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        line = raw.strip()
        if not line:
            continue
        try:
            entry = json.loads(line)
        except json.JSONDecodeError as exc:
            fail("ledger_state", f"ledger.jsonl:{number}: {exc}")
        require(isinstance(entry, dict), "ledger_state", f"ledger.jsonl:{number}: not an object")
        require(
            entry.get("action") in LEDGER_ACTIONS,
            "ledger_state",
            f"ledger.jsonl:{number}: unknown action {entry.get('action')!r}",
        )
        for field in ("task", "status", "note"):
            require(field in entry, "ledger_state", f"ledger.jsonl:{number}: missing {field}")
        entries.append(entry)
    return entries


def lifecycle_entries(ledger: list[dict[str, object]], tid: str) -> list[dict[str, object]]:
    start = -1
    for index, entry in enumerate(ledger):
        if entry.get("task") == tid and entry.get("action") in ("start", "reopen"):
            start = index
    if start == -1:
        return []
    end = len(ledger)
    for index in range(start + 1, len(ledger)):
        entry = ledger[index]
        if entry.get("task") == tid and entry.get("action") == "done":
            end = index
            break
    return [e for e in ledger[start + 1 : end] if e.get("task") == tid]


def validate_ledger_state(tasks: dict[str, Task], ledger: list[dict[str, object]]) -> None:
    for tid, task in sorted(tasks.items()):
        transitions = [e for e in ledger if e.get("task") == tid and e.get("action") in LEDGER_TRANSITIONS]
        if task.status == "pending":
            if transitions:
                last = transitions[-1]
                require(
                    LEDGER_TRANSITIONS[last["action"]] == "pending",
                    "ledger_state",
                    f"{tid}: ledger action {last['action']} conflicts with pending status",
                )
            continue
        require(
            transitions,
            "ledger_state",
            f"{tid}: status {task.status} has no ledger transition (state lives only in chat?)",
        )
        last = transitions[-1]
        expected = LEDGER_TRANSITIONS[last["action"]]
        require(
            task.status == expected,
            "ledger_state",
            f"{tid}: status {task.status} conflicts with ledger action {last['action']}",
        )
        if task.status == "done":
            require(last["action"] == "done", "ledger_state", f"{tid}: done task has no done transition")
            evidence = section(task.body, "Verification evidence")
            require(
                str(last.get("note", "")) in evidence,
                "ledger_state",
                f"{tid}: done evidence does not match the ledger note",
            )


def validate_card(root: Path, ledger: list[dict[str, object]]) -> None:
    path = root / "card.json"
    require(path.is_file(), "card_pinned", "missing card.json")
    try:
        card = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        fail("card_pinned", f"card.json: {exc}")
    require(isinstance(card, dict), "card_pinned", "card.json must be an object")
    for field in CARD_FIELDS:
        require(field in card, "card_pinned", f"card.json: missing {field}")
    pin = card["pin"]
    require(isinstance(pin, dict), "card_pinned", "card.json: pin must be an object")
    for key in ("file", "revision", "turn"):
        require(
            isinstance(pin.get(key), str) and pin[key].strip(),
            "card_pinned",
            f"card.json: pin.{key} is empty",
        )
    require(isinstance(card["picture"], str) and card["picture"].strip(), "card_pinned", "card.json: picture is empty")
    require(isinstance(card["result"], str) and card["result"].strip(), "card_pinned", "card.json: result is empty")
    for field in ("changes", "stays", "risks", "assumptions", "acceptance"):
        require(isinstance(card[field], list), "card_pinned", f"card.json: {field} must be a list")
    pinned = [e for e in ledger if e.get("action") == "card" and e.get("status") == "pinned"]
    require(pinned, "card_pinned", "ledger.jsonl has no pinned card entry")
    expected_pin = f"{pin['file']} | {pin['revision']} | {pin['turn']}"
    require(
        any(str(entry.get("note", "")) == expected_pin for entry in pinned),
        "card_pinned",
        f"ledger card pin does not match card.json: expected {expected_pin!r}",
    )


def validate_questions(root: Path) -> None:
    path = root / "questions.md"
    if not path.is_file():
        return
    open_items = [
        line.strip()
        for line in path.read_text(encoding="utf-8").splitlines()
        if re.match(r"^\s*- \[ \]", line)
    ]
    require(not open_items, "open_questions", f"questions.md has {len(open_items)} open questions")


def validate_disjoint(tasks: dict[str, Task]) -> None:
    active = [(tid, set(task.files)) for tid, task in sorted(tasks.items()) if task.status == "active"]
    for index, (left_id, left_files) in enumerate(active):
        for right_id, right_files in active[index + 1 :]:
            overlap = sorted(left_files & right_files)
            require(
                not overlap,
                "disjoint_files",
                f"active tasks {left_id} and {right_id} share files: {overlap}",
            )


def validate(root: Path) -> tuple[dict[str, Task], dict[str, object]]:
    tz_path = root / "TZ.md"
    require(tz_path.is_file(), "tz_requirements", f"missing {tz_path}")
    requirements = parse_tz(tz_path.read_text(encoding="utf-8"))
    todo_path = root / "TODO.md"
    require(todo_path.is_file(), "todo_format", f"missing {todo_path}")
    entries = parse_todo(todo_path.read_text(encoding="utf-8"))
    task_paths = sorted((root / "tasks").glob("*.md"))
    require(task_paths, "todo_links_tasks", "tasks/ has no task files")
    tasks: dict[str, Task] = {}
    for path in task_paths:
        task = parse_task(path)
        require(task.id not in tasks, "todo_links_tasks", f"duplicate task id {task.id}")
        tasks[task.id] = task
    orphans = sorted(set(tasks) - set(entries))
    missing = sorted(set(entries) - set(tasks))
    require(
        not orphans,
        "todo_links_tasks",
        "orphan task files not indexed in TODO.md: "
        + ", ".join(tasks[tid].path.relative_to(root).as_posix() for tid in orphans),
    )
    require(
        not missing,
        "todo_links_tasks",
        "TODO.md entries without task files: " + ", ".join(str(entries[tid]["path"]) for tid in missing),
    )
    gate_to_task: dict[str, str] = {}
    for tid, task in sorted(tasks.items()):
        entry = entries[tid]
        require(
            entry["path"] == task.path.relative_to(root).as_posix(),
            "todo_links_tasks",
            f"{tid}: TODO path {entry['path']} does not match {task.path.name}",
        )
        require(
            set(entry["needs"]) == set(task.depends_on),
            "todo_links_tasks",
            f"{tid}: TODO/task dependencies differ",
        )
        require(entry["gate"] == task.gate_out, "todo_links_tasks", f"{tid}: TODO/task gate differs")
        gate = task.gate_out
        require(gate not in gate_to_task, "gate_unique", f"duplicate gate_out {gate}: {gate_to_task.get(gate)} and {tid}")
        gate_to_task[gate] = tid
        require(task.path.stem.split("-", 1)[0] == task.id, "task_files", f"{tid}: file name does not start with id")
        for scenario in task.scenarios:
            scenario_path = root / scenario
            require(scenario_path.is_file(), "task_refs", f"{tid}: missing scenario file {scenario}")
            stext = scenario_path.read_text(encoding="utf-8")
            require(stext.strip(), "task_refs", f"{tid}: empty scenario file {scenario}")
            require("Feature:" in stext and "Scenario:" in stext, "task_refs", f"{scenario}: not Gherkin")
        for contract in task.contracts:
            require((root / contract).is_file(), "task_refs", f"{tid}: missing contract {contract}")
        refs = refs_from_text(" ".join(task.tz))
        require(refs, "task_basis", f"{tid}: no FR/NFR reference in tz")
        unknown = refs - requirements
        require(not unknown, "task_basis", f"{tid}: unknown requirements {sorted(unknown)}")
        expected_mark = STATUS_MARK[task.status]
        require(
            str(entry["mark"]).lower() == expected_mark,
            "todo_mark",
            f"{tid}: TODO mark {entry['mark']!r} and task status {task.status} differ",
        )
    for tid, task in sorted(tasks.items()):
        for gate in task.depends_on:
            require(gate in gate_to_task, "gate_exists", f"{tid}: unknown gate {gate}")
    for tid, task in sorted(tasks.items()):
        if task.status in ("active", "done"):
            for gate in task.depends_on:
                producer = gate_to_task[gate]
                require(tasks[producer].status == "done", "gate_open", f"{tid}: gate {gate} is closed")
    validate_scenarios(root)
    validate_failure_modes(root)
    ledger = load_ledger(root)
    for tid, task in sorted(tasks.items()):
        if task.status != "done":
            continue
        evidence = section(task.body, "Verification evidence")
        require(evidence.lower() != "pending" and evidence, "evidence_format", f"{tid}: done without evidence")
        require(
            any(line.count("|") >= 2 for line in evidence.splitlines()),
            "evidence_format",
            f"{tid}: evidence must be command | observed result | limits",
        )
        passes = [e for e in lifecycle_entries(ledger, tid) if e.get("action") == "pass"]
        clean_tail = 0
        for entry in reversed(passes):
            if entry.get("status") == "clean":
                clean_tail += 1
            else:
                break
        require(clean_tail >= 2, "clean_passes", f"{tid}: done requires two consecutive clean passes")
        last_two = [str(e.get("note", "")).strip() for e in passes[-2:]]
        require(
            last_two[0] != last_two[1],
            "distinct_passes",
            f"{tid}: the two consecutive clean passes have identical copy-pasted notes",
        )
        reviews = [e for e in lifecycle_entries(ledger, tid) if e.get("action") == "review"]
        require(
            any(entry.get("status") == "accept" for entry in reviews),
            "review_accepted",
            f"{tid}: done requires an accepted review",
        )
    validate_disjoint(tasks)
    validate_ledger_state(tasks, ledger)
    validate_card(root, ledger)
    validate_questions(root)
    covered: set[str] = set()
    for task in tasks.values():
        covered |= refs_from_text(" ".join(task.tz))
    uncovered = requirements - covered
    require(not uncovered, "coverage", f"uncovered requirements {sorted(uncovered)}")
    graph = {tid: {gate_to_task[gate] for gate in task.depends_on} for tid, task in tasks.items()}
    try:
        TopologicalSorter(graph).prepare()
    except Exception as exc:
        fail("acyclic", f"dependency cycle: {exc}")
    scenario_files = {p.resolve() for p in (root / "scenarios").glob("*.feature")}
    referenced = {(root / scenario).resolve() for task in tasks.values() for scenario in task.scenarios}
    orphan = sorted(str(p) for p in scenario_files - referenced)
    require(not orphan, "orphan_scenarios", f"orphan scenarios {orphan}")
    contracts_dir = root / "docs" / "contracts"
    if contracts_dir.is_dir():
        contract_files = {p.resolve() for p in contracts_dir.glob("*.md")}
        ref_contracts = {(root / contract).resolve() for task in tasks.values() for contract in task.contracts}
        orphan_c = sorted(str(p) for p in contract_files - ref_contracts)
        require(not orphan_c, "orphan_contracts", f"orphan contracts {orphan_c}")
    if len(tasks) >= 6:
        exit_tokens = ("exit", "gate", "cutover", "checkpoint", "acceptance")
        retro_ids = [
            tid
            for tid, task in tasks.items()
            if "retro" in task.path.stem.lower() or "retro" in task.title.lower()
        ]
        def _is_stop(tid: str) -> bool:
            lbl = f"{tasks[tid].path.stem} {tasks[tid].title}".lower()
            return "retro" in lbl or any(tok in lbl for tok in exit_tokens)

        topo_order = list(TopologicalSorter(graph).static_order())
        run_len: dict[str, int] = {}
        for tid in topo_order:
            if tasks[tid].status == "done" or _is_stop(tid):
                run_len[tid] = 0
            else:
                prev_max = max((run_len[gate_to_task[g]] for g in tasks[tid].depends_on), default=0)
                run_len[tid] = prev_max + 1
        open_impl = [tid for tid, t in tasks.items() if t.status != "done" and not _is_stop(tid)]
        max_run = max(run_len.values(), default=0)
        if len(open_impl) >= 4:
            require(
                bool(retro_ids) and max_run <= 3,
                "epic_retro_cadence",
                f"epic has {len(retro_ids)} RETRO task(s) and max consecutive impl chain={max_run} (> 3); add blocking RETRO nodes",
            )
        dependents: dict[str, set[str]] = {tid: set() for tid in tasks}
        for tid, task in tasks.items():
            for gate in task.depends_on:
                dependents[gate_to_task[gate]].add(tid)
        terminals = [tid for tid, deps in sorted(dependents.items()) if not deps]
        for tid in terminals:
            label = f"{tasks[tid].path.stem} {tasks[tid].title}".lower()
            require(
                any(tok in label for tok in exit_tokens),
                "epic_wave_exit",
                f"terminal task {tid} ({tasks[tid].title}) is not an explicit wave/final exit gate",
            )
    return tasks, entries


def ready_tasks(tasks: dict[str, Task], entries: dict[str, object]) -> list[str]:
    gate_to_task = {task.gate_out: tid for tid, task in tasks.items()}
    ready = []
    for tid, task in sorted(tasks.items()):
        if task.status != "pending":
            continue
        if all(tasks[gate_to_task[gate]].status == "done" for gate in task.depends_on):
            ready.append(tid)
    return ready


def format_task(task: Task, mark: str) -> str:
    deps = ",".join(task.depends_on) or "none"
    return f"{task.id} [{mark}] {task.title} -> {task.gate_out} needs {deps}"


def update_status(text: str, status: str) -> str:
    updated, count = re.subn(r"^status: .+$", f"status: {status}", text, count=1, flags=re.M)
    require(count == 1, "task_frontmatter", "task status field not found")
    return updated


def update_todo(text: str, tid: str, mark: str) -> str:
    pattern = re.compile(rf"^(- \[)[ xX\-!](\] {re.escape(tid)} )", re.M)
    updated, count = pattern.subn(rf"\g<1>{mark}\g<2>", text)
    require(count == 1, "todo_mark", f"TODO line for {tid} not found")
    return updated


def set_evidence(text: str, note: str) -> str:
    heading = re.search(r"^## Verification evidence\s*$", text, re.M)
    require(heading, "task_files", "Verification evidence section not found")
    start = heading.end()
    nxt = re.search(r"^## ", text[start:], re.M)
    end = start + nxt.start() if nxt else len(text)
    current = text[start:end].strip()
    entry = f"- {note}"
    if current.lower() in ("", "pending"):
        replacement = f"\n\n{entry}\n\n" if nxt else f"\n\n{entry}\n"
    else:
        replacement = f"\n{text[start:end].rstrip()}\n{entry}\n\n"
    return text[:start] + replacement + (text[end:] if nxt else "")


def set_blocker(text: str, note: str) -> str:
    heading = re.search(r"^## Blocker\s*$", text, re.M)
    if heading:
        start = heading.end()
        nxt = re.search(r"^## ", text[start:], re.M)
        end = start + nxt.start() if nxt else len(text)
        return text[:start] + f"\n\n{note}\n\n" + text[end:]
    return text.rstrip() + f"\n\n## Blocker\n\n{note}\n"


def append_ledger(root: Path, action: str, tid: str, status: str, note: str) -> None:
    entry = {
        "ts": int(time.time()),
        "action": action,
        "task": tid,
        "status": status,
        "note": note,
    }
    with (root / "ledger.jsonl").open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(entry, ensure_ascii=False) + "\n")


def save(path: Path, text: str) -> None:
    with NamedTemporaryFile("w", encoding="utf-8", dir=path.parent, delete=False) as tmp:
        tmp.write(text)
    result = Path(tmp.name)
    result.chmod(path.stat().st_mode & 0o777)
    result.replace(path)


def selfcheck(tasks: dict[str, Task], report_path: Path) -> int:
    require(report_path.is_file(), "selfcheck_picture", f"report {report_path} not found")
    text = report_path.read_text(encoding="utf-8")
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    first = lines[0] if lines else ""
    picture = first.startswith("```") or first.startswith("|") or first.startswith("<svg") or first.startswith("![")
    require(picture, "selfcheck_picture", "report must open with a picture, not prose")
    total = len(tasks)
    done = sum(1 for task in tasks.values() if task.status == "done")
    claims_done = re.search(r"\b(done|complete|completed|готово|выполнено)\b", text, re.I)
    if claims_done and done < total:
        fail("selfcheck_audit", f"{done} of {total} tasks, audit not started")
    if done < total:
        print(f"{done} of {total} tasks, audit not started")
        return 0
    print(f"Self-check passed: {done} of {total} tasks, report opens with a picture.")
    return 0


def run(root: Path, args: argparse.Namespace) -> int:
    tasks, entries = validate(root)
    if args.command == "validate":
        print("Valid TZ, TODO, task files, scenarios, contracts, card and ledger.")
        return 0
    if args.command == "audit-links":
        missing_done = 0
        for tid, task in sorted(tasks.items()):
            concrete = [f for f in task.files if not any(ch in f for ch in "*?[]") and not f.endswith("/")]
            missing = [f for f in concrete if not (root / f).exists()]
            if task.status == "done" and missing:
                missing_done += len(missing)
            flag = f" MISSING_FILES={missing}" if missing else ""
            print(
                f"{tid} [{STATUS_MARK[task.status]}] tz={','.join(task.tz)} "
                f"scenarios={len(task.scenarios)} contracts={len(task.contracts)} files={len(task.files)}{flag}"
            )
        print(f"Audit-links summary: tasks={len(tasks)} missing_files_on_done={missing_done}")
        return 0 if missing_done == 0 else 2
    ready = ready_tasks(tasks, entries)
    if args.command == "status":
        for tid, task in sorted(tasks.items()):
            print(format_task(task, STATUS_MARK[task.status]))
        print(f"Ready: {', '.join(ready) or 'none'}")
        return 0
    if args.command == "next":
        gate_to_task = {task.gate_out: tid for tid, task in tasks.items()}
        for tid in ready:
            task = tasks[tid]
            print(f"{tid} {task.title} ({task.path.relative_to(root).as_posix()})")
        for tid, task in sorted(tasks.items()):
            if task.status != "pending":
                continue
            for gate in task.depends_on:
                producer = gate_to_task[gate]
                if tasks[producer].status != "done":
                    print(f"{tid} waits for closed gate {gate}")
        if not ready:
            print("No ready tasks.")
        return 0
    if args.command == "selfcheck":
        return selfcheck(tasks, Path(args.id))
    if args.command in ("pass", "review"):
        require(args.id and args.note, "ledger_state", f"{args.command} requires ID and note")
        task = tasks.get(args.id)
        require(task, "ledger_state", f"unknown task {args.id}")
        require(task.status == "active", "ledger_state", f"{task.id}: {args.command} requires an active task")
        lower = args.note.lower()
        if args.command == "pass":
            status = "clean" if lower.startswith("clean") else "findings"
        else:
            require(
                lower.startswith("accept") or lower.startswith("reject"),
                "ledger_state",
                f"{task.id}: review note must start with accept or reject",
            )
            status = "accept" if lower.startswith("accept") else "reject"
        if args.dry_run:
            print(f"Would record {args.command} {task.id}: {status}.")
            return 0
        append_ledger(root, args.command, task.id, status, args.note)
        print(f"{task.id} {args.command} recorded: {status}")
        return 0
    require(args.id and args.note, "ledger_state", f"{args.command} requires ID and note")
    task = tasks.get(args.id)
    require(task, "ledger_state", f"unknown task {args.id}")
    if args.command == "start":
        require(task.status == "pending", "ledger_state", f"{task.id}: task is not pending")
        gate_to_task = {t.gate_out: tid for tid, t in tasks.items()}
        for gate in task.depends_on:
            require(tasks[gate_to_task[gate]].status == "done", "gate_open", f"{task.id}: gate {gate} is closed")
        new_status = "active"
        new_text = update_status(task.text, new_status)
        mark = STATUS_MARK[new_status]
    elif args.command == "block":
        require(task.status in ("pending", "active"), "ledger_state", f"{task.id}: task cannot be blocked")
        new_status = "blocked"
        new_text = set_blocker(update_status(task.text, new_status), args.note)
        mark = STATUS_MARK[new_status]
    elif args.command == "done":
        require(task.status == "active", "ledger_state", f"{task.id}: start before completion")
        require(receipt(args.note), "evidence_format", f"{task.id}: evidence must be command | observed result | limits")
        gate_to_task = {t.gate_out: tid for tid, t in tasks.items()}
        for gate in task.depends_on:
            require(tasks[gate_to_task[gate]].status == "done", "gate_open", f"{task.id}: gate {gate} is closed")
        if task.verify and not args.dry_run:
            for cmd in task.verify:
                proc = subprocess.run(cmd, shell=True, cwd=root, capture_output=True, text=True)
                require(
                    proc.returncode == 0,
                    "verify_passed",
                    f"{task.id}: verify command failed (rc={proc.returncode}): {cmd} :: {(proc.stderr or proc.stdout).strip()[:200]}",
                )
        new_status = "done"
        new_text = update_status(set_evidence(task.text, args.note), new_status)
        mark = STATUS_MARK[new_status]
    elif args.command == "reopen":
        require(task.status == "done", "ledger_state", f"{task.id}: only a done task can be reopened")
        new_status = "pending"
        new_text = update_status(task.text, new_status)
        mark = STATUS_MARK[new_status]
    else:
        fail("ledger_state", f"unknown command {args.command}")
    todo = (root / "TODO.md").read_text(encoding="utf-8")
    new_todo = update_todo(todo, task.id, mark)
    if args.dry_run:
        print(f"Would set {task.id} to {new_status}.")
        return 0
    save(task.path, new_text)
    save(root / "TODO.md", new_todo)
    append_ledger(root, args.command, task.id, new_status, args.note)
    print(f"{task.id} -> {new_status}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd(), help="workspace containing TZ.md and TODO.md")
    parser.add_argument("--dry-run", action="store_true", help="preview without changing files")
    parser.add_argument(
        "command",
        choices=["validate", "audit-links", "status", "next", "start", "block", "done", "reopen", "pass", "review", "selfcheck"],
    )
    parser.add_argument("id", nargs="?")
    parser.add_argument("note", nargs="?")
    args = parser.parse_args()
    if args.command in {"start", "block", "done", "reopen", "pass", "review"}:
        if not args.id or not args.note:
            parser.error("state changes require an ID and a note")
    elif args.command == "selfcheck":
        if not args.id or args.note:
            parser.error("selfcheck requires REPORT and no note")
    elif args.id or args.note:
        parser.error("unexpected ID or note")
    root = args.root.resolve()
    is_write = args.command in {"start", "block", "done", "reopen", "pass", "review"}
    fd = os.open(root, os.O_DIRECTORY)
    try:
        if is_write:
            fcntl.flock(fd, fcntl.LOCK_EX)
        return run(root, args)
    finally:
        os.close(fd)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (KeyError, OSError, ValueError) as exc:
        print(f"Invalid project state: {exc}", file=sys.stderr)
        sys.exit(2)
