#!/usr/bin/env python3
"""Run one llm-docs command tree under verified Linux cgroup limits."""

import argparse
import os
import sys
from pathlib import Path

SCOPE = "llm-docs-tool.scope"
HELP = "Use Linux cgroup v2 with a running systemd user manager and CPU/memory controllers."


def current_group() -> Path:
    if sys.platform != "linux":
        raise ValueError("this launcher requires Linux")
    membership = Path("/proc/self/cgroup").read_text().splitlines()
    group = next(
        (row.removeprefix("0::") for row in membership if row.startswith("0::")), ""
    )
    if not group:
        raise ValueError("cgroup v2 is unavailable")
    return Path("/sys/fs/cgroup") / group.lstrip("/")


def verify_scope(cpu: int, memory: int | None = None) -> bool:
    control = current_group()
    if control.name != SCOPE:
        return False
    quota, period = (control / "cpu.max").read_text().split()
    ram = (control / "memory.max").read_text().strip()
    swap = (control / "memory.swap.max").read_text().strip()
    if (
        quota == "max"
        or int(quota) * 100 > int(period) * cpu
        or ram == "max"
        or (memory is not None and int(ram) > memory)
        or swap != "0"
    ):
        raise ValueError("CPU, memory or swap limit was not applied")
    return True


def in_scope() -> bool:
    return (
        verify_scope(len(os.sched_getaffinity(0)) * 90)
        if sys.platform == "linux"
        else False
    )


def run_inside(cpu: int, memory: int, command: list[str]) -> None:
    if not verify_scope(cpu, memory):
        raise ValueError("tool is not in the llm-docs resource scope")
    try:
        os.execvp(command[0], command)
    except FileNotFoundError as error:
        raise ValueError(
            f"missing executable: {command[0]}; install it and retry"
        ) from error


def launch(percent: int, command: list[str]) -> None:
    group = current_group()
    root = Path("/sys/fs/cgroup")
    for parent in (group, *group.parents):
        if parent == root:
            break
        for name in ("cpu.max", "memory.max", "memory.high", "memory.swap.max"):
            control = parent / name
            if control.exists() and control.read_text().split()[0] != "max":
                raise ValueError(f"refusing to leave caller cgroup with {name} set")
    cpu = len(os.sched_getaffinity(0)) * percent
    with Path("/proc/meminfo").open() as source:
        kib = next(
            int(line.split()[1]) for line in source if line.startswith("MemAvailable:")
        )
    page = os.sysconf("SC_PAGE_SIZE")
    memory = (kib * 1024 * percent // 100) // page * page
    interpreter = str(Path(sys.executable).resolve())
    script = str(Path(__file__).resolve())
    argv = [
        "systemd-run",
        "--user",
        "--scope",
        "--quiet",
        f"--unit={SCOPE}",
        "-p",
        "AllowedCPUs=" + ",".join(map(str, sorted(os.sched_getaffinity(0)))),
        "-p",
        f"CPUQuota={cpu}%",
        "-p",
        f"MemoryMax={memory}",
        "-p",
        "MemorySwapMax=0",
        "--",
        interpreter,
        "-B",
        script,
        "--inside",
        str(cpu),
        str(memory),
        *command,
    ]
    try:
        os.execvp(argv[0], argv)
    except FileNotFoundError as error:
        raise ValueError("missing systemd-run; install systemd and retry") from error


def ensure_scope(command: list[str]) -> None:
    if not in_scope():
        launch(90, command)


def main() -> int:
    try:
        if sys.argv[1:] == ["--in-scope"]:
            return int(not in_scope())
        if sys.argv[1:2] == ["--inside"]:
            run_inside(int(sys.argv[2]), int(sys.argv[3]), sys.argv[4:])
            return 0
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument(
            "--percent",
            type=int,
            default=90,
            help="resource ceiling, 1-90 (default: 90)",
        )
        parser.add_argument("command", nargs=argparse.REMAINDER)
        args = parser.parse_args()
        command = args.command
        if command[:1] == ["--"]:
            command = command[1:]
        if not command or not 1 <= args.percent <= 90:
            parser.error("supply a command and a resource ceiling from 1 to 90")
        launch(args.percent, command)
    except (OSError, ValueError, StopIteration) as error:
        print(f"run-limited: {error}. {HELP}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
