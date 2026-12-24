#!/usr/bin/env python3
"""Validate and manage rdd workspaces: TZ.md, TODO.md, tasks/, scenarios/."""

import argparse
import fcntl
import json
import os
import re
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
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
MARK_STATUS = {v: k for k, v in STATUS_MARK.items()}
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
)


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
    path: Path
    body: str
    text: str


def require(condition: object, message: str) -> None:
    if not condition:
        raise ValueError(message)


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
    require(not CHECKBOX.search(text), "TZ.md contains a task checkbox")
    fr = set(FR_LINE.findall(text))
    nfr = set(NFR_TABLE.findall(text)) | set(NFR_LINE.findall(text))
    require(fr, "TZ.md has no FR requirements")
    require(nfr, "TZ.md has no NFR requirements")
    return fr | nfr


def parse_task(path: Path) -> Task:
    text = path.read_text(encoding="utf-8")
    require(text.startswith("---\n"), f"{path}: missing frontmatter")
    end = text.find("\n---\n", 4)
    require(end != -1, f"{path}: unclosed frontmatter")
    block, body = text[4:end], text[end + 5 :]
    meta: dict[str, object] = {}
    for raw in block.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        key, sep, value = line.partition(":")
        require(sep, f"{path}: malformed frontmatter line: {line!r}")
        key, value = key.strip(), value.strip()
        if value.startswith("["):
            try:
                meta[key] = json.loads(value)
            except json.JSONDecodeError as exc:
                raise ValueError(f"{path}: bad list for {key}: {exc}") from exc
        elif value.startswith('"'):
            try:
                meta[key] = json.loads(value)
            except json.JSONDecodeError as exc:
                raise ValueError(f"{path}: bad string for {key}: {exc}") from exc
        elif value.startswith("'"):
            meta[key] = value[1:-1]
        else:
            meta[key] = value
    for field in REQUIRED_FIELDS:
        require(field in meta, f"{path}: missing {field}")
    require(meta["status"] in STATUS_MARK, f"{path}: bad status {meta['status']!r}")
    for field in ("depends_on", "tz", "scenarios", "contracts"):
        require(isinstance(meta[field], list), f"{path}: {field} must be a list")
    for field in ("id", "title", "priority", "gate_out"):
        require(isinstance(meta[field], str) and meta[field], f"{path}: invalid {field}")
    require(re.fullmatch(r"G\d+", meta["gate_out"]), f"{path}: bad gate_out")
    for gate in meta["depends_on"]:
        require(
            isinstance(gate, str) and re.fullmatch(r"G\d+", gate),
            f"{path}: bad dependency {gate!r}",
        )
    for heading in ("Outcome", "Subtasks", "Verification evidence"):
        require(
            re.search(rf"^## {re.escape(heading)}\s*$", body, re.M),
            f"{path}: missing section {heading}",
        )
    require(re.search(r"^## Exit gate\b", body, re.M), f"{path}: missing section Exit gate")
    bad = body.find("Bad path")
    good = body.find("Happy path")
    require(bad != -1 and good != -1 and bad < good, f"{path}: bad/happy paths missing or out of order")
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
        path=path,
        body=body,
        text=text,
    )


def parse_todo(text: str) -> dict[str, dict[str, object]]:
    entries: dict[str, dict[str, object]] = {}
    for line in text.splitlines():
        if not re.match(r"^\s*- \[", line):
            continue
        match = TASK_LINE.match(line)
        require(match, f"TODO.md: malformed task line: {line}")
        mark, tid, title, path, deps, gate, _ = match.groups()
        require(tid not in entries, f"TODO.md: duplicate task {tid}")
        needs = [] if deps == "no deps" else [item.strip() for item in deps.split(",")]
        entries[tid] = {
            "mark": mark,
            "title": title,
            "path": path,
            "needs": needs,
            "gate": gate,
            "scenarios": _,
        }
    require(entries, "TODO.md has no tasks")
    return entries


def section(text: str, heading: str) -> str:
    match = re.search(rf"^## {re.escape(heading)}\s*$", text, re.M)
    require(match, f"missing section {heading}")
    start = match.end()
    nxt = re.search(r"^## ", text[start:], re.M)
    end = start + nxt.start() if nxt else len(text)
    return text[start:end].strip()


def validate(root: Path) -> tuple[dict[str, Task], dict[str, object]]:
    tz_path = root / "TZ.md"
    require(tz_path.is_file(), f"missing {tz_path}")
    requirements = parse_tz(tz_path.read_text(encoding="utf-8"))
    todo_path = root / "TODO.md"
    require(todo_path.is_file(), f"missing {todo_path}")
    entries = parse_todo(todo_path.read_text(encoding="utf-8"))
    task_paths = sorted((root / "tasks").glob("*.md"))
    require(task_paths, "tasks/ has no task files")
    tasks: dict[str, Task] = {}
    for path in task_paths:
        task = parse_task(path)
        require(task.id not in tasks, f"duplicate task {task.id}")
        tasks[task.id] = task
    require(set(tasks) == set(entries), f"TODO/tasks mismatch: {sorted(set(tasks) ^ set(entries))}")
    gate_to_task: dict[str, str] = {}
    for tid, task in tasks.items():
        gate = task.gate_out
        require(gate not in gate_to_task, f"duplicate gate_out {gate}")
        gate_to_task[gate] = tid
        entry = entries[tid]
        require(entry["path"] == task.path.relative_to(root).as_posix(), f"{tid}: TODO path mismatch")
        require(set(entry["needs"]) == set(task.depends_on), f"{tid}: TODO/task dependencies differ")
        require(entry["gate"] == task.gate_out, f"{tid}: TODO/task gate differs")
        expected_mark = STATUS_MARK[task.status]
        require(entry["mark"].lower() == expected_mark, f"{tid}: TODO mark and task status differ")
        require(task.path.stem.split("-", 1)[0] == task.id, f"{tid}: file name does not start with id")
        for scenario in task.scenarios:
            scenario_path = root / scenario
            require(scenario_path.is_file(), f"{tid}: missing scenario file {scenario}")
            stext = scenario_path.read_text(encoding="utf-8")
            require("Feature:" in stext and "Scenario:" in stext, f"{scenario}: not Gherkin")
        for contract in task.contracts:
            require((root / contract).is_file(), f"{tid}: missing contract {contract}")
        refs = refs_from_text(" ".join(task.tz))
        require(refs, f"{tid}: no FR/NFR reference in tz")
        missing = refs - requirements
        require(not missing, f"{tid}: unknown requirements {sorted(missing)}")
        if task.status in ("active", "done"):
            for gate in task.depends_on:
                producer = gate_to_task[gate]
                require(tasks[producer].status == "done", f"{tid}: dependency {gate} is not open")
        if task.status == "done":
            evidence = section(task.body, "Verification evidence")
            require(evidence.lower() != "pending" and evidence, f"{tid}: done without evidence")
            require(any(line.count("|") >= 2 for line in evidence.splitlines()), f"{tid}: malformed evidence")
    for gate in gate_to_task:
        for tid, task in tasks.items():
            if gate in task.depends_on:
                require(gate_to_task[gate] != tid, f"{tid}: depends on its own gate")
    covered: set[str] = set()
    for task in tasks.values():
        covered |= refs_from_text(" ".join(task.tz))
    uncovered = requirements - covered
    require(not uncovered, f"uncovered requirements {sorted(uncovered)}")
    graph = {
        tid: {gate_to_task[gate] for gate in task.depends_on}
        for tid, task in tasks.items()
    }
    try:
        TopologicalSorter(graph).prepare()
    except Exception as exc:
        raise ValueError(f"dependency cycle: {exc}") from exc
    scenario_files = {
        p.resolve() for p in (root / "scenarios").glob("*.feature")
    }
    referenced = {
        (root / scenario).resolve()
        for task in tasks.values()
        for scenario in task.scenarios
    }
    require(scenario_files <= referenced, f"orphan scenarios {sorted(str(p) for p in scenario_files - referenced)}")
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
    require(count == 1, "task status field not found")
    return updated


def update_todo(text: str, tid: str, mark: str) -> str:
    pattern = re.compile(rf"^(- \[)[ xX\-!](\] {re.escape(tid)} )", re.M)
    updated, count = pattern.subn(rf"\g<1>{mark}\g<2>", text)
    require(count == 1, f"TODO line for {tid} not found")
    return updated


def set_evidence(text: str, note: str) -> str:
    heading = re.search(r"^## Verification evidence\s*$", text, re.M)
    require(heading, "Verification evidence section not found")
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
        "ts": datetime.now(timezone.utc).isoformat(),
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


def run(root: Path, args: argparse.Namespace) -> int:
    tasks, entries = validate(root)
    if args.command == "validate":
        print("Valid TZ, TODO, task files, scenarios and contracts.")
        return 0
    ready = ready_tasks(tasks, entries)
    if args.command == "status":
        for tid, task in sorted(tasks.items()):
            print(format_task(task, STATUS_MARK[task.status]))
        print(f"Ready: {', '.join(ready) or 'none'}")
        return 0
    if args.command == "next":
        if not ready:
            print("No ready tasks.")
            return 0
        for tid in ready:
            task = tasks[tid]
            print(f"{tid} {task.title} ({task.path.relative_to(root).as_posix()})")
        return 0
    require(args.id and args.note, f"{args.command} requires ID and note")
    task = tasks.get(args.id)
    require(task, f"unknown task {args.id}")
    if args.command == "start":
        require(task.status == "pending", f"{task.id}: task is not pending")
        gate_to_task = {t.gate_out: tid for tid, t in tasks.items()}
        for gate in task.depends_on:
            require(tasks[gate_to_task[gate]].status == "done", f"{task.id}: gate {gate} is closed")
        new_status = "active"
        new_text = update_status(task.text, new_status)
        mark = STATUS_MARK[new_status]
    elif args.command == "block":
        require(task.status in ("pending", "active"), f"{task.id}: task cannot be blocked")
        new_status = "blocked"
        new_text = set_blocker(update_status(task.text, new_status), args.note)
        mark = STATUS_MARK[new_status]
    elif args.command == "done":
        require(task.status == "active", f"{task.id}: start before completion")
        require(receipt(args.note), f"{task.id}: evidence must be command | observed result | limits")
        gate_to_task = {t.gate_out: tid for tid, t in tasks.items()}
        for gate in task.depends_on:
            require(tasks[gate_to_task[gate]].status == "done", f"{task.id}: gate {gate} is closed")
        new_status = "done"
        new_text = update_status(set_evidence(task.text, args.note), new_status)
        mark = STATUS_MARK[new_status]
    elif args.command == "reopen":
        require(task.status == "done", f"{task.id}: only a done task can be reopened")
        new_status = "pending"
        new_text = update_status(task.text, new_status)
        mark = STATUS_MARK[new_status]
    else:
        raise ValueError(f"unknown command {args.command}")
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
        choices=["validate", "status", "next", "start", "block", "done", "reopen"],
    )
    parser.add_argument("id", nargs="?")
    parser.add_argument("note", nargs="?")
    args = parser.parse_args()
    if args.command in {"start", "block", "done", "reopen"}:
        if not args.id or not args.note:
            parser.error("state changes require an ID and a note")
    elif args.id or args.note:
        parser.error("unexpected ID or note")
    root = args.root.resolve()
    fd = os.open(root, os.O_DIRECTORY)
    try:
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
