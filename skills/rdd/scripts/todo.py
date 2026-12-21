"""Manage MVP checklists in linked TZ.md files. Python 3.10+, Linux, stdlib only."""

import argparse
import fcntl
import hashlib
import os
import re
import sys
from dataclasses import dataclass
from graphlib import TopologicalSorter
from pathlib import Path
from tempfile import NamedTemporaryFile

BEGIN = "<!-- progress:start -->"
END = "<!-- progress:end -->"
ROW = re.compile(
    r"- \[([ x])\] ([\w.-]+) (.+?) Basis: (.+?)\. Owner: ([\w-]+)\. Needs: (.+)\."
)
META = re.compile(r"^  (Active|Blocked|Evidence): *(.*)$", re.M)
CHANGES = {"start": "Active", "block": "Blocked", "done": "Evidence", "reopen": "Open"}


@dataclass
class Task:
    title: str
    owner: str
    needs: set[str]
    state: str
    note: str
    story: str
    raw: str


@dataclass
class Story:
    title: str
    path: Path
    raw: str
    delivered: str
    tasks: list[str]


def require(condition: object, message: str) -> None:
    if not condition:
        raise ValueError(message)


def receipt(note: str) -> bool:
    parts = note.split("|", 2)
    return len(parts) == 3 and all(part.strip() for part in parts)


def load(root: Path) -> dict[Path, str]:
    entry = root / "TZ.md"
    if not entry.is_file():
        entry = root / "docs/llm/TZ.md"
    files: dict[Path, str] = {}
    queue = [entry]
    while queue:
        path = queue.pop(0).resolve()
        require(path.is_relative_to(root), f"TZ outside workspace: {path}")
        if path in files:
            continue
        text = path.read_text(encoding="utf-8")
        files[path] = text
        for link in re.findall(r"\]\(([^)#\n]*TZ\.md)(?:#[^)]*)?\)", text):
            if ":" not in link:
                queue.append(path.parent / link)
    return files


def parse(files: dict[Path, str]) -> tuple[dict[str, Story], dict[str, Task]]:
    stories: dict[str, Story] = {}
    tasks: dict[str, Task] = {}
    for path, text in files.items():
        refs = re.findall(r"^- (N?FR-[\w-]+)\. ", text, re.M)
        require(
            refs and len(refs) == len(set(refs)),
            f"{path}: missing or duplicate requirements",
        )
        covered: set[str] = set()
        count = 0
        for section in re.split(r"(?m)(?=^## )", text):
            match = re.match(r"## (S[\w.-]*)(?: .*)?\n", section)
            if not match or not re.fullmatch(r"S\d[\w.-]*", match[1]):
                continue
            sid = match[1]
            require(sid not in stories, f"Duplicate story {sid}")
            title = re.search(r"^\*\*MVP: (.+)\*\*$", section, re.M)
            if not title:
                raise ValueError(f"{sid}: missing MVP")
            for field in ("Result", "Critical check", "Demonstration", "Boundary"):
                require(
                    re.search(rf"^{field}: \S", section, re.M),
                    f"{sid}: missing {field}",
                )
            demos = re.findall(r"^Delivered: *(.*)$", section, re.M)
            require(
                not demos or (len(demos) == 1 and receipt(demos[0])),
                f"{sid}: invalid demonstration receipt",
            )
            story = Story(title[1], path, section, demos[0] if demos else "", [])
            stories[sid] = story
            for raw in re.split(r"(?m)(?=^- \[)", section)[1:]:
                line, _, body = raw.partition("\n")
                row = ROW.fullmatch(line)
                if not row:
                    raise ValueError(f"{sid}: invalid task: {line}")
                mark, key, action, basis, owner, deps = row.groups()
                require(key not in tasks, f"Duplicate task {key}")
                checks = re.findall(r"^  Accept: (.+)$", body, re.M)
                require(
                    len(checks) == 1
                    and checks[0].strip().lower()
                    not in {"", "tbd", "todo", "done", action.lower()},
                    f"{key}: missing or empty acceptance check",
                )
                for ref in basis.split(", "):
                    require(ref in refs, f"{key}: unknown requirement {ref}")
                    covered.add(ref)
                notes = META.findall(body)
                state, note = notes[0] if notes else ("Open", "")
                require(
                    len(notes) <= 1 and (not notes or note.strip()),
                    f"{key}: conflicting or empty state",
                )
                require(
                    (mark == "x") == (state == "Evidence"),
                    f"{key}: checkbox and evidence disagree",
                )
                require(
                    state != "Evidence" or receipt(note),
                    f"{key}: use snapshot | check | observation",
                )
                needs = set() if deps == "none" else set(deps.split(", "))
                tasks[key] = Task(action, owner, needs, state, note, sid, raw)
                story.tasks.append(key)
                count += 1
            require(story.tasks, f"{sid}: empty story")
        require(
            count and count == len(re.findall(r"^\s*- \[.\] ", text, re.M)),
            f"{path}: unassigned tasks",
        )
        require(
            not set(refs) - covered,
            f"{path}: uncovered requirements {sorted(set(refs) - covered)}",
        )
    TopologicalSorter({k: t.needs for k, t in tasks.items()}).prepare()
    busy: set[str] = set()
    done = {k for k, t in tasks.items() if t.state == "Evidence"}
    for key, task in tasks.items():
        require(
            task.needs <= tasks.keys(),
            f"{key}: unknown dependencies {task.needs - tasks.keys()}",
        )
        if task.state in ("Active", "Evidence"):
            require(
                task.needs <= done, f"{key}: unmet dependencies {task.needs - done}"
            )
        if task.state == "Active":
            require(task.owner not in busy, f"{key}: {task.owner} already active")
            busy.add(task.owner)
        if stories[task.story].delivered:
            require(key in done, f"{task.story}: premature delivery, {key} incomplete")
    return stories, tasks


def render(files: dict[Path, str], only_ready: bool = False) -> str:
    stories, tasks = parse(files)
    done = {k for k, t in tasks.items() if t.state == "Evidence"}
    busy = {t.owner for t in tasks.values() if t.state == "Active"}
    digest = hashlib.sha256()
    base = next(iter(files)).parent
    for path, text in files.items():
        digest.update(
            os.path.relpath(path, base).encode() + b"\0" + text.encode() + b"\0"
        )
    delivered = sum(bool(s.delivered) for s in stories.values())
    lines = (
        []
        if only_ready
        else [
            f"MVPs demonstrated: {delivered}/{len(stories)}. Tasks with evidence: {len(done)}/{len(tasks)}.",
            f"Source SHA-256: `{digest.hexdigest()}`.",
            "",
        ]
    )
    for sid, story in stories.items():
        remaining = [k for k in story.tasks if k not in done]
        details = []
        for key in remaining:
            task = tasks[key]
            if task.state in ("Active", "Blocked") and not only_ready:
                details.append(f"  - {task.state}: {key} ({task.owner}) - {task.note}")
            elif task.state == "Open" and task.needs <= done and task.owner not in busy:
                details.append(f"  - Ready: {key} ({task.owner}) - {task.title}")
        if not only_ready:
            state = "Waiting for inputs" if remaining else "Awaiting demo"
            if details:
                state = " / ".join(
                    dict.fromkeys(d.split(":", 1)[0].strip(" -") for d in details)
                )
            if story.delivered:
                state = "Demonstrated"
                details.append(f"  - Delivered: {story.delivered}")
            link = os.path.relpath(story.path, base)
            lines.append(
                f"- [{sid}]({link}#{sid.lower()}) **{state}** ({len(story.tasks) - len(remaining)}/{len(story.tasks)}) · {story.title}"
            )
        lines.extend(details)
    return "\n".join(lines)


def change(files: dict[Path, str], op: str, key: str, note: str) -> None:
    stories, tasks = parse(files)
    require(
        note.strip()
        and len(note.splitlines()) == 1
        and "\n" not in note
        and "\r" not in note,
        "Expected a single-line note",
    )
    if op == "deliver":
        story = stories[key]
        require(
            not story.delivered and receipt(note),
            "Use output | observed benefit | limits and decision for a new delivery",
        )
        old = story.raw
        new = old.replace("- [x] ", f"Delivered: {note}\n\n- [x] ", 1)
        require(old != new, f"{key}: incomplete story")
    else:
        task = tasks[key]
        story = stories[task.story]
        require(
            op != "done" or task.state == "Active", f"{key}: start before completion"
        )
        require(
            (op == "reopen") == (task.state == "Evidence"),
            f"{key}: only completed tasks can be reopened",
        )
        require(op != "start" or task.state != "Active", f"{key}: already active")
        old = task.raw
        new = META.sub(lambda m: "  History: " + m[1] + ": " + m[2], old).rstrip()
        new = new.replace("- [x]", "- [ ]", 1) if op == "reopen" else new
        if op == "done":
            new = new.replace("- [ ]", "- [x]", 1)
        field = "History" if op == "reopen" else CHANGES[op]
        new += f"\n  {field}: {note}" + old[len(old.rstrip()) :]
        if op == "reopen" and story.delivered:
            files[story.path] = files[story.path].replace(
                story.raw, story.raw.replace("Delivered: ", "Previous delivery: ", 1), 1
            )
    files[story.path] = files[story.path].replace(old, new, 1)


def refresh(old: str, block: str) -> str:
    if BEGIN not in old and END not in old:
        old = old.rstrip() + f"\n\n{BEGIN}\n{END}\n"
    require(
        old.count(BEGIN) == old.count(END) == 1 and old.index(BEGIN) < old.index(END),
        "Invalid index markers",
    )
    return (
        old[: old.index(BEGIN)]
        + f"{BEGIN}\n\n{block}\n\n{END}"
        + old[old.index(END) + len(END) :]
    )


def save(path: Path, text: str) -> None:
    with NamedTemporaryFile(
        "w", encoding="utf-8", dir=path.parent, delete=False
    ) as tmp:
        tmp.write(text)
    result = Path(tmp.name)
    result.chmod(path.stat().st_mode & 0o777 if path.exists() else 0o644)
    result.replace(path)


def run(root: Path, args: argparse.Namespace) -> int:
    files = load(root)
    index = next(iter(files)).with_name("00_index.md")
    old = index.read_text(encoding="utf-8") if index.exists() else ""
    block = render(files)
    new = refresh(old, block)
    if old != new and args.command != "sync":
        print("STALE index: inspect TZ changes and run sync.", file=sys.stderr)
        return 1
    if args.command == "next":
        print(
            render(files, True)
            or "No ready tasks. See status for holds or demonstrations."
        )
        return 0
    before = files.copy()
    if args.command in CHANGES or args.command == "deliver":
        change(files, args.command, args.id, args.note)
        block = render(files)
        new = refresh(old, block)
    if new != old and not args.dry_run:
        for path, text in files.items():
            if text != before[path]:
                require(
                    path.read_text(encoding="utf-8") == before[path],
                    f"Concurrent edit: {path}",
                )
                save(path, text)
        save(index, new)
    print(block if args.command != "validate" else "Valid checklist and current index.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root",
        type=Path,
        default=Path.cwd(),
        help="workspace containing TZ.md or docs/llm/TZ.md",
    )
    parser.add_argument(
        "--dry-run", action="store_true", help="preview without changing files"
    )
    parser.add_argument(
        "command", choices=["validate", "status", "next", "sync", *CHANGES, "deliver"]
    )
    parser.add_argument("id", nargs="?")
    parser.add_argument(
        "note", nargs="?", help="reason, next action, or quoted three-part receipt"
    )
    args = parser.parse_args()
    if args.command in CHANGES or args.command == "deliver":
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
