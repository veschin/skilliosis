#!/usr/bin/env python3
"""Inventory a Git worktree without reading ignored or bulky local trees."""

import argparse
import json
import os
import runpy
import shutil
import stat
import subprocess
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from itertools import combinations, takewhile
from pathlib import Path
from typing import Iterator, NamedTuple

PRUNED = {
    "node_modules": "dependencies",
    ".venv": "dependencies",
    "__pycache__": "cache",
    ".mypy_cache": "cache",
    ".pytest_cache": "cache",
    ".ruff_cache": "cache",
    ".next": "build-output-name",
    "build": "build-output-name",
    "dist": "build-output-name",
}

HISTORY_WINDOWS = (30, 90, 365)
AUTHOR_KINDS = ("development", "automation", "unknown")


class File(NamedTuple):
    path: str
    tracked: bool
    type: str
    kind: str
    bytes: int | None = None
    lines: int | None = None


def git(root: Path, *args: str, data: bytes | None = None, absent: int = -1) -> bytes:
    result = subprocess.run(
        ["git", "-C", str(root), *args], input=data, capture_output=True, check=False
    )
    if result.returncode not in (0, absent):
        raise ValueError(os.fsdecode(result.stderr).strip() or f"git {args[0]} failed")
    return result.stdout


def git_fields(root: Path, *args: str) -> Iterator[bytes]:
    with subprocess.Popen(
        ["git", "-C", str(root), *args], stdout=subprocess.PIPE
    ) as process:
        assert process.stdout is not None
        tail = b""
        while chunk := os.read(process.stdout.fileno(), 65536):
            parts = (tail + chunk).split(b"\0")
            tail = parts.pop()
            yield from parts
        if process.wait():
            raise ValueError(f"git {args[0]} failed")
        if tail:
            raise ValueError(f"git {args[0]} returned an incomplete history record")


def tracked_entries(root: Path) -> tuple[set[str], set[str]]:
    tracked, submodules = set(), set()
    for record in git(root, "ls-files", "--stage", "-z").split(b"\0"):
        if record:
            metadata, path = record.split(b"\t", 1)
            name = os.fsdecode(path)
            tracked.add(name)
            if metadata.startswith(b"160000 "):
                submodules.add(name)
    return tracked, submodules


def local_entries(
    root: Path, tracked: set[str], submodules: set[str]
) -> tuple[set[str], dict[str, str]]:
    files: set[str] = set()
    skipped: dict[str, str] = {}
    pending = [""]
    while pending:
        candidates: dict[str, bool] = {}
        for parent in pending:
            try:
                with os.scandir(root / parent) as children:
                    entries = list(children)
                if parent and any(entry.name == ".git" for entry in entries):
                    skipped[parent] = "nested-repository"
                    continue
                for entry in entries:
                    path = f"{parent}/{entry.name}" if parent else entry.name
                    if entry.name == ".git":
                        skipped[path] = "git-metadata"
                    elif path in submodules:
                        skipped[path] = "submodule"
                    else:
                        is_dir = entry.is_dir(follow_symlinks=False)
                        if is_dir and entry.name in PRUNED:
                            skipped[path] = PRUNED[entry.name]
                        elif is_dir or path not in tracked:
                            candidates[path + ("/" if is_dir else "")] = is_dir
            except OSError:
                skipped[parent or "."] = "unreadable-directory"
        pending = []
        if not candidates:
            continue
        data = b"\0".join(map(os.fsencode, candidates)) + b"\0"
        matches = git(
            root, "check-ignore", "--stdin", "--no-index", "-z", data=data, absent=1
        )
        ignored = set(os.fsdecode(matches).split("\0"))
        for path, is_dir in candidates.items():
            name = path.rstrip("/") if is_dir else path
            if path in ignored:
                skipped[name] = "git-ignored"
            elif is_dir:
                pending.append(name)
            else:
                files.add(name)
    return files, skipped


def inspect_file(
    root: Path,
    name: str,
    tracked: bool,
    submodule: bool,
    safe_parents: dict[Path, bool],
    max_file: int,
    remaining: int,
) -> tuple[File, int]:
    path = root / name
    entry = File(name, tracked, path.suffix.lower() or "(no extension)", "unreadable")
    if submodule:
        return entry._replace(kind="submodule"), 0
    try:
        if path.parent not in safe_parents:
            safe_parents[path.parent] = path.parent.resolve() == path.parent
        if not safe_parents[path.parent]:
            return entry._replace(kind="symlink-parent"), 0
        meta = path.lstat()
        if stat.S_ISLNK(meta.st_mode):
            return entry._replace(kind="symlink"), 0
        if not stat.S_ISREG(meta.st_mode):
            return entry._replace(kind="non-regular"), 0
        size = meta.st_size
        entry = entry._replace(bytes=size)
        if size > max_file:
            return entry._replace(kind="too-large"), 0
        if size > remaining:
            return entry._replace(kind="read-budget"), 0
        with path.open("rb") as handle:
            content = handle.read(size)
    except (FileNotFoundError, NotADirectoryError):
        return entry._replace(kind="missing"), 0
    except (OSError, RuntimeError):
        return entry, 0
    read = len(content)
    if read != size:
        return entry._replace(kind="changed-during-read"), read
    if b"\x00" not in content:
        try:
            content.decode("utf-8")
        except UnicodeDecodeError:
            pass
        else:
            lines = content.count(b"\n") + bool(content and not content.endswith(b"\n"))
            return entry._replace(kind="text", lines=lines), read
    return entry._replace(kind="binary"), read


def add(group: dict[str, int], entry: File) -> None:
    group["files"] += 1
    group["tracked"] += entry.tracked
    group["bytes"] += entry.bytes or 0
    group["files_with_lines"] += entry.lines is not None
    group["lines"] += entry.lines or 0


def counts() -> dict[str, int]:
    return dict.fromkeys(("files", "tracked", "bytes", "files_with_lines", "lines"), 0)


def area_for(path: str, areas: set[str]) -> str:
    prefix = path
    while prefix:
        if prefix in areas:
            return prefix
        prefix = prefix.rpartition("/")[0]
    head, slash, _ = path.partition("/")
    return head + slash if slash else "(root)"


def commit_counts(counts: Counter[str]) -> dict[str, int]:
    return {kind: counts[kind] for kind in AUTHOR_KINDS}


def utc_date(timestamp: int) -> str:
    return datetime.fromtimestamp(timestamp, timezone.utc).isoformat()


def history_report(
    root: Path,
    head: str | None,
    files: list[dict],
    areas: set[str],
    identities: dict[str, str],
    max_commits: int,
) -> dict[str, object]:
    shallow = git(root, "rev-parse", "--is-shallow-repository").strip() == b"true"
    now = int(datetime.now(timezone.utc).timestamp())
    cutoffs = {days: now - days * 86400 for days in HISTORY_WINDOWS}
    tracked = {row["path"] for row in files if row["tracked"]}
    last: dict[str, tuple[int, dict[str, str]]] = {}
    last_development: dict[str, tuple[int, dict[str, str]]] = {}
    activity: dict[str, dict[int, Counter[str]]] = defaultdict(
        lambda: {days: Counter() for days in HISTORY_WINDOWS}
    )
    latest_area: dict[str, tuple[int, dict[str, str]]] = {}
    latest_area_development: dict[str, tuple[int, dict[str, str]]] = {}
    pairs: dict[tuple[str, str], Counter[str]] = defaultdict(Counter)
    commits_read = pairs_skipped = 0
    limited = pair_limit = False

    def record(latest, path, timestamp, commit):
        if path not in latest or timestamp > latest[path][0]:
            latest[path] = (timestamp, commit)

    if head:
        # A shallow boundary appears to Git as a root with all its files added.
        # Omit root diffs there rather than attributing those files to the boundary.
        fields = git_fields(
            root,
            "log",
            "--no-merges",
            f"--max-count={max_commits + 1}",
            "--no-renames",
            "--no-ext-diff",
            "--no-textconv",
            "--root",
            "--name-only",
            "-z",
            "--format=format:%x00%H%x00%ct%x00%aE%x00%P%x00",
            head,
            "--",
        )
        for oid in fields:
            if not oid:
                continue
            commits_read += 1
            if commits_read > max_commits:
                limited = True
                # Drain the single lookahead commit so Git can exit normally.
                for _ in fields:
                    pass
                break
            timestamp = int(next(fields))
            email = os.fsdecode(next(fields)).casefold()
            parents = next(fields)
            names = takewhile(bool, fields)
            if shallow and not parents:
                for _ in names:
                    pass
                continue
            kind = identities.get(email, "unknown")
            commit = {"commit": oid.decode(), "date": utc_date(timestamp), "kind": kind}
            touched = set()
            for index, name in enumerate(names):
                # Git prefixes the first path with a separator newline.
                path = os.fsdecode(name.removeprefix(b"\n") if index == 0 else name)
                touched.add(area_for(path, areas))
                if path in tracked:
                    record(last, path, timestamp, commit)
                    if kind == "development":
                        record(last_development, path, timestamp, commit)
            for area in touched:
                record(latest_area, area, timestamp, commit)
                if kind == "development":
                    record(latest_area_development, area, timestamp, commit)
                for days, cutoff in cutoffs.items():
                    if cutoff <= timestamp <= now:
                        activity[area][days][kind] += 1
            if cutoffs[90] <= timestamp <= now and not pair_limit:
                if len(touched) > 16:
                    pairs_skipped += 1
                    continue
                for pair in combinations(sorted(touched), 2):
                    pairs[pair][kind] += 1
                    if len(pairs) > 4096:
                        pair_limit = True
                        pairs.clear()
                        break

    for row in files:
        path = row["path"]
        row["last_commit"] = last[path][1] if path in last else None
        row["last_development_commit"] = (
            last_development[path][1] if path in last_development else None
        )
    return {
        "status": (
            "unborn"
            if not head
            else "limited"
            if limited
            else "shallow"
            if shallow
            else "complete"
        ),
        "shallow": shallow,
        "commits_scanned": min(commits_read, max_commits),
        "max_commits": max_commits,
        "co_changes_skipped_commits": pairs_skipped,
        "co_changes_pair_limit_hit": pair_limit,
        "as_of": utc_date(now),
        "areas": {
            area: {
                "commits": {
                    days: commit_counts(counts)
                    for days, counts in activity[area].items()
                },
                "last_commit": entry[1],
                "last_development_commit": (
                    latest_area_development[area][1]
                    if area in latest_area_development
                    else None
                ),
            }
            for area, entry in latest_area.items()
        },
        "co_changes_90d": [
            {"areas": pair, "commits": commit_counts(counts)}
            for pair, counts in sorted(pairs.items())
            if sum(counts.values()) >= 2
        ],
    }


def inventory(
    root: Path,
    max_file: int,
    max_total: int,
    areas: set[str],
    identities: dict[str, str],
    max_commits: int,
) -> dict[str, object]:
    tracked, submodules = tracked_entries(root)
    local, skipped = local_entries(root, tracked, submodules)
    files = []
    by_type: dict[str, dict[str, int]] = {}
    by_top_level: dict[str, dict[str, int]] = {}
    parents: dict[Path, bool] = {}
    total = counts()
    bytes_read = 0
    for name in (*sorted(tracked), *sorted(local)):
        entry, read = inspect_file(
            root,
            name,
            name in tracked,
            name in submodules,
            parents,
            max_file,
            max_total - bytes_read,
        )
        bytes_read += read
        head, slash, _ = name.partition("/")
        group = head + slash if slash else "(root)"
        if entry.type not in by_type:
            by_type[entry.type] = counts()
        if group not in by_top_level:
            by_top_level[group] = counts()
        add(total, entry)
        add(by_type[entry.type], entry)
        add(by_top_level[group], entry)
        files.append(entry._asdict())
    head = (
        git(root, "rev-parse", "--verify", "-q", "HEAD", absent=1).decode().strip()
        or None
    )
    history = history_report(root, head, files, areas, identities, max_commits)
    return {
        "root": os.fspath(root),
        "head": head,
        "scope": "git index paths and current worktree contents, not a pinned snapshot",
        "max_file_bytes": max_file,
        "max_total_bytes": max_total,
        "bytes_read": bytes_read,
        "total": total,
        "by_type": by_type,
        "by_top_level": by_top_level,
        "files": files,
        "history": history,
        "skipped": [
            {"path": path, "reason": skipped[path]} for path in sorted(skipped)
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", nargs="?", default=".", type=Path)
    parser.add_argument("--max-file-bytes", type=int, default=1024**2)
    parser.add_argument("--max-total-bytes", type=int, default=64 * 1024**2)
    parser.add_argument(
        "--max-history-commits",
        type=int,
        default=5000,
        help="maximum non-merge commits to inspect (default: 5000)",
    )
    parser.add_argument(
        "--area",
        action="append",
        default=[],
        help="repository-relative file or directory to count separately (repeatable)",
    )
    parser.add_argument(
        "--developer-email",
        action="append",
        default=[],
        help="known developer author email after Git mailmap (repeatable)",
    )
    parser.add_argument(
        "--automation-email",
        action="append",
        default=[],
        help="known automation author email after Git mailmap (repeatable)",
    )
    args = parser.parse_args()
    if min(args.max_file_bytes, args.max_total_bytes) < 0:
        parser.error("byte limits must be non-negative")
    if args.max_history_commits < 0:
        parser.error("--max-history-commits must be non-negative")
    areas = {area.rstrip("/") for area in args.area}
    if any(set(area.split("/")) & {"", ".", ".."} for area in areas):
        parser.error("--area requires a repository-relative file or directory")
    developers = {email.casefold() for email in args.developer_email}
    automation = {email.casefold() for email in args.automation_email}
    if developers & automation:
        parser.error("the same email cannot be both development and automation")
    identities = dict.fromkeys(developers, "development") | dict.fromkeys(
        automation, "automation"
    )
    try:
        if shutil.which("git") is None:
            raise ValueError(
                "missing Git; install it from https://git-scm.com/downloads"
            )
        launcher = Path(__file__).with_name("run-limited.py")
        runpy.run_path(str(launcher))["ensure_scope"](
            [sys.executable, "-B", __file__, *sys.argv[1:]]
        )
        root = Path(
            os.fsdecode(
                git(args.repo, "rev-parse", "--show-toplevel").removesuffix(b"\n")
            )
        )
        report = inventory(
            root,
            args.max_file_bytes,
            args.max_total_bytes,
            areas,
            identities,
            args.max_history_commits,
        )
        json.dump(report, sys.stdout, indent=2, sort_keys=True)
        print()
    except (OSError, ValueError) as error:
        print(f"scout-repo: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
