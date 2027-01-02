#!/usr/bin/env python3
# portable-ignore-file: skilliosis manages target harness skill directories by design.
"""skilliosis - lightweight Python skill manager for agent harnesses.

Manages installing, updating, inspecting, and removing skills from skilliosis
into the unified ~/.agents/skills store, OMP, Pi, opencode, Antigravity (agy),
Claude Code, OpenAI Codex, or any custom folder.
Zero third-party dependencies (Python 3.9+ stdlib only). Works both inside a
local clone of skilliosis and standalone (fetching the GitHub tarball).
"""

from __future__ import annotations

import argparse
import contextlib
import hashlib
import json
import os
import re
import shutil
import stat
import sys
import tarfile
import tempfile
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Iterator

DEFAULT_TARBALL_URL = "https://github.com/veschin/skilliosis/archive/refs/heads/main.tar.gz"
SKILL_NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")
IGNORED_COPY_NAMES = {".git", "__pycache__", ".DS_Store"}


@dataclass(frozen=True)
class Harness:
    key: str
    label: str
    personal_dir: str
    project_dir: str
    cli_names: tuple[str, ...]
    probe_dirs: tuple[str, ...]

    def target_dir(self, *, project: bool = False, cwd: Path | None = None) -> Path:
        if project:
            base = cwd if cwd is not None else Path.cwd()
            return base / self.project_dir
        return Path(os.path.expanduser(self.personal_dir))

    def is_detected(self) -> bool:
        personal = Path(os.path.expanduser(self.personal_dir))
        if personal.is_dir():
            return True
        for probe in self.probe_dirs:
            if Path(os.path.expanduser(probe)).is_dir():
                return True
        for cmd in self.cli_names:
            if shutil.which(cmd):
                return True
        return False


HARNESSES: tuple[Harness, ...] = (
    Harness(
        key="agents",
        label="Agents (unified)",
        personal_dir="~/.agents/skills",
        project_dir=".agents/skills",
        cli_names=("dsh",),
        probe_dirs=("~/.agents",),
    ),
    Harness(
        key="omp",
        label="OMP",
        personal_dir="~/.omp/agent/managed-skills",
        project_dir=".omp/skills",
        cli_names=("omp",),
        probe_dirs=("~/.omp/agent", "~/.omp"),
    ),
    Harness(
        key="pi",
        label="Pi",
        personal_dir="~/.pi/agent/skills",
        project_dir=".pi/skills",
        cli_names=("pi",),
        probe_dirs=("~/.pi/agent", "~/.pi"),
    ),
    Harness(
        key="opencode",
        label="opencode",
        personal_dir="~/.config/opencode/skills",
        project_dir=".opencode/skills",
        cli_names=("opencode",),
        probe_dirs=("~/.config/opencode",),
    ),
    Harness(
        key="agy",
        label="Antigravity (agy)",
        personal_dir="~/.gemini/config/skills",
        project_dir=".agents/skills",
        cli_names=("agy",),
        probe_dirs=("~/.gemini/config",),
    ),
    Harness(
        key="claude-code",
        label="Claude Code",
        personal_dir="~/.claude/skills",
        project_dir=".claude/skills",
        cli_names=("claude",),
        probe_dirs=("~/.claude",),
    ),
    Harness(
        key="codex",
        label="OpenAI Codex",
        personal_dir="~/.codex/skills",
        project_dir=".codex/skills",
        cli_names=("codex",),
        probe_dirs=("~/.codex",),
    ),
)

HARNESS_BY_KEY: dict[str, Harness] = {h.key: h for h in HARNESSES}
HARNESS_ALIASES: dict[str, str] = {
    "unified": "agents",
    "dsh": "agents",
    "claude": "claude-code",
    "antigravity": "agy",
    "openai-codex": "codex",
}


class ManagerError(Exception):
    def __init__(self, message: str, exit_code: int = 1) -> None:
        super().__init__(message)
        self.exit_code = exit_code


@dataclass(frozen=True)
class SkillInfo:
    name: str
    path: Path
    description: str


@dataclass(frozen=True)
class ResolvedTarget:
    key: str
    label: str
    path: Path


def validate_skill_name(name: str) -> str:
    if not name or not SKILL_NAME_RE.match(name) or ".." in name:
        raise ManagerError(f"Invalid skill name (path traversal or illegal chars): {name!r}", exit_code=2)
    return name


def parse_frontmatter_description(skill_md: Path) -> str:
    try:
        text = skill_md.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return ""
    fm_lines: list[str] = []
    for line in lines[1:]:
        if line.strip() == "---":
            break
        fm_lines.append(line)

    for idx, line in enumerate(fm_lines):
        if line.startswith("description:"):
            raw = line.split(":", 1)[1].strip()
            if raw in (">", ">-", "|", "|-"):
                folded: list[str] = []
                for cont in fm_lines[idx + 1 :]:
                    if cont and not cont[0].isspace():
                        break
                    folded.append(cont.strip())
                return " ".join(part for part in folded if part).strip()
            if len(raw) >= 2 and raw[0] == raw[-1] and raw[0] in ('"', "'"):
                raw = raw[1:-1]
                raw = raw.replace('\\"', '"').replace("\\'", "'")
            return raw.strip()
    return ""


def discover_skills(skills_root: Path) -> dict[str, SkillInfo]:
    if not skills_root.is_dir():
        raise ManagerError(f"Skills directory not found: {skills_root}", exit_code=1)
    found: dict[str, SkillInfo] = {}
    for entry in sorted(skills_root.iterdir(), key=lambda p: p.name):
        if not entry.is_dir():
            continue
        if not SKILL_NAME_RE.match(entry.name):
            continue
        skill_md = entry / "SKILL.md"
        if not skill_md.is_file():
            continue
        found[entry.name] = SkillInfo(
            name=entry.name,
            path=entry,
            description=parse_frontmatter_description(skill_md),
        )
    if not found:
        raise ManagerError(f"No skills (*/SKILL.md) found in: {skills_root}", exit_code=1)
    return found


def directory_digest(root: Path) -> str:
    """Deterministic digest of a skill directory (paths, content, exec bit)."""
    hasher = hashlib.sha256()
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in IGNORED_COPY_NAMES)
        rel_dir = Path(dirpath).relative_to(root)
        for fname in sorted(filenames):
            if fname in IGNORED_COPY_NAMES or fname.endswith(".pyc"):
                continue
            fpath = Path(dirpath) / fname
            if fpath.is_symlink():
                rel = (rel_dir / fname).as_posix()
                hasher.update(f"L:{rel}:{os.readlink(fpath)}\n".encode("utf-8"))
                continue
            if not fpath.is_file():
                continue
            rel = (rel_dir / fname).as_posix()
            mode = fpath.stat().st_mode
            is_exec = "1" if (mode & stat.S_IXUSR) else "0"
            hasher.update(f"F:{rel}:{is_exec}\n".encode("utf-8"))
            with fpath.open("rb") as fh:
                while True:
                    chunk = fh.read(65536)
                    if not chunk:
                        break
                    hasher.update(chunk)
    return hasher.hexdigest()


def _safe_extract_tarball(tar_path: Path, dest_dir: Path) -> Path:
    """Validate every archive member against traversal/symlink escape before extracting."""
    dest_resolved = dest_dir.resolve()
    with tarfile.open(tar_path, "r:*") as tf:
        members = tf.getmembers()
        if not members:
            raise ManagerError("Downloaded archive is empty.", exit_code=1)

        safe_members: list[tarfile.TarInfo] = []
        for m in members:
            raw_name = m.name
            if not raw_name or raw_name.startswith("/") or "\\" in raw_name or re.match(r"^[A-Za-z]:", raw_name):
                raise ManagerError(f"Unsafe path in archive (absolute, drive, or backslash): {raw_name!r}", exit_code=1)
            parts = Path(raw_name).parts
            if any(part == ".." for part in parts):
                raise ManagerError(f"Unsafe path traversal in archive: {raw_name!r}", exit_code=1)
            if m.isdev() or m.isfifo():
                raise ManagerError(f"Unsupported special file in archive: {raw_name!r}", exit_code=1)
            if m.issym() or m.islnk():
                raise ManagerError(f"Symlinks/hardlinks are not permitted in archive: {raw_name!r}", exit_code=1)
            if not (m.isfile() or m.isdir()):
                raise ManagerError(f"Unsupported archive entry type: {raw_name!r}", exit_code=1)
            target_path = (dest_resolved / raw_name).resolve()
            try:
                target_path.relative_to(dest_resolved)
            except ValueError as exc:
                raise ManagerError(f"Path escapes extraction root: {raw_name!r}", exit_code=1) from exc
            safe_members.append(m)

        for m in safe_members:
            if sys.version_info >= (3, 12):
                tf.extract(m, path=dest_dir, filter="data")
            else:
                tf.extract(m, path=dest_dir)

    # Locate extracted skills/ directory (typically <repo-branch>/skills)
    if (dest_dir / "skills").is_dir():
        return dest_dir / "skills"
    for child in sorted(dest_dir.iterdir()):
        if child.is_dir() and (child / "skills").is_dir():
            return child / "skills"
    raise ManagerError("Archive does not contain a skills/ directory.", exit_code=1)


@contextlib.contextmanager
def open_skills_source(
    *,
    source_dir: str | None = None,
    remote: bool = False,
    tar_url: str | None = None,
) -> Iterator[tuple[Path, str]]:
    """Yield (skills_root_path, human_source_label)."""
    if source_dir and (remote or tar_url):
        raise ManagerError("Cannot combine --source with --remote or --tar-url.", exit_code=2)

    if source_dir:
        src = Path(os.path.expanduser(source_dir)).resolve()
        if (src / "skills").is_dir():
            yield src / "skills", str(src / "skills")
            return
        if src.is_dir():
            yield src, str(src)
            return
        raise ManagerError(f"Source directory does not exist: {src}", exit_code=2)

    effective_tar_url = tar_url or os.environ.get("SKILLIOSIS_TAR_URL")
    local_skills = Path(__file__).resolve().parent / "skills"
    if not remote and not effective_tar_url and local_skills.is_dir():
        yield local_skills, str(local_skills)
        return

    url = effective_tar_url or DEFAULT_TARBALL_URL
    with tempfile.TemporaryDirectory(prefix="skilliosis-src-") as tmp:
        tmp_path = Path(tmp)
        archive_file = tmp_path / "skilliosis.tar.gz"
        extract_dir = tmp_path / "extracted"
        extract_dir.mkdir()
        try:
            with urllib.request.urlopen(url, timeout=60) as resp, archive_file.open("wb") as out:
                shutil.copyfileobj(resp, out)
        except (urllib.error.URLError, OSError, ValueError) as exc:
            raise ManagerError(f"Failed to fetch archive from {url}: {exc}", exit_code=1) from exc
        try:
            skills_root = _safe_extract_tarball(archive_file, extract_dir)
        except tarfile.TarError as exc:
            raise ManagerError(f"Invalid tarball from {url}: {exc}", exit_code=1) from exc
        yield skills_root, url


def _verify_no_escaping_symlinks(src_dir: Path) -> None:
    root_resolved = src_dir.resolve()
    for dirpath, dirnames, filenames in os.walk(src_dir, followlinks=False):
        dirnames[:] = [d for d in dirnames if d not in IGNORED_COPY_NAMES]
        for entry_name in (*dirnames, *filenames):
            if entry_name in IGNORED_COPY_NAMES or entry_name.endswith(".pyc"):
                continue
            entry_path = Path(dirpath) / entry_name
            if entry_path.is_symlink():
                link_target = os.readlink(entry_path)
                if os.path.isabs(link_target):
                    raise ManagerError(
                        f"Refusing to install skill with absolute symlink: {entry_path} -> {link_target}",
                        exit_code=1,
                    )
                resolved = (entry_path.parent / link_target).resolve()
                try:
                    resolved.relative_to(root_resolved)
                except ValueError as exc:
                    raise ManagerError(
                        f"Refusing to install skill with escaping symlink: {entry_path} -> {link_target}",
                        exit_code=1,
                    ) from exc


def _rmtree_safe(path: Path, *, ignore_errors: bool = False) -> None:
    """Remove a directory tree, clearing read-only attributes on Windows."""
    if not path.exists() and not path.is_symlink():
        return

    def _on_error(func, fpath, _exc):
        try:
            os.chmod(fpath, stat.S_IWRITE | stat.S_IREAD)
            func(fpath)
        except OSError:
            if not ignore_errors:
                raise

    try:
        if sys.version_info >= (3, 12):
            shutil.rmtree(path, onexc=_on_error)
        else:
            shutil.rmtree(path, onerror=_on_error)
    except OSError:
        if not ignore_errors:
            raise


def copy_skill_atomic(src_dir: Path, dest_root: Path, skill_name: str, *, dry_run: bool = False) -> None:
    validate_skill_name(skill_name)
    _verify_no_escaping_symlinks(src_dir)
    if dry_run:
        return
    dest_root.mkdir(parents=True, exist_ok=True)
    target = dest_root / skill_name
    tmp_parent = Path(tempfile.mkdtemp(prefix=f".skilliosis-tmp-{skill_name}-", dir=str(dest_root)))
    staged = tmp_parent / skill_name
    backup: Path | None = None
    try:
        shutil.copytree(
            src_dir,
            staged,
            symlinks=True,
            ignore=shutil.ignore_patterns(".git", "__pycache__", "*.pyc", ".DS_Store"),
        )
        if target.exists() or target.is_symlink():
            backup = Path(tempfile.mkdtemp(prefix=f".skilliosis-bak-{skill_name}-", dir=str(dest_root))) / skill_name
            os.replace(target, backup)
        try:
            os.replace(staged, target)
        except OSError:
            if backup is not None and backup.exists() and not target.exists():
                os.replace(backup, target)
            raise
    finally:
        _rmtree_safe(tmp_parent, ignore_errors=True)
        if backup is not None:
            _rmtree_safe(backup.parent, ignore_errors=True)


def remove_skill_safe(dest_root: Path, skill_name: str, *, dry_run: bool = False) -> bool:
    validate_skill_name(skill_name)
    target = dest_root / skill_name
    if not (target.exists() or target.is_symlink()):
        return False
    # Ensure resolved parent is dest_root so nothing outside dest_root is ever touched
    if target.parent.resolve() != dest_root.resolve():
        raise ManagerError(f"Refusing to remove path outside target root: {target}", exit_code=2)
    if dry_run:
        return True
    if target.is_symlink() or target.is_file():
        target.unlink()
    else:
        _rmtree_safe(target)
    return True


def resolve_targets(
    *,
    raw_targets: list[str] | None,
    dest_dirs: list[str] | None,
    project: bool,
    allow_default_detected: bool = False,
) -> list[ResolvedTarget]:
    resolved: list[ResolvedTarget] = []
    seen_paths: set[str] = set()

    def add_target(key: str, label: str, path: Path) -> None:
        abs_path = os.path.abspath(str(path))
        norm_key = os.path.normcase(os.path.realpath(abs_path))
        if norm_key in seen_paths:
            return
        seen_paths.add(norm_key)
        resolved.append(ResolvedTarget(key=key, label=label, path=Path(abs_path)))

    if raw_targets:
        tokens: list[str] = []
        for item in raw_targets:
            for part in item.split(","):
                tok = part.strip().lower()
                if tok:
                    tokens.append(tok)
        for tok in tokens:
            if tok == "all":
                detected = [h for h in HARNESSES if h.is_detected()]
                if not detected:
                    raise ManagerError(
                        "No harnesses detected for --target all. Specify harness names explicitly "
                        "(agents, omp, pi, opencode, agy, claude-code, codex) or use --dest DIR.",
                        exit_code=2,
                    )
                for h in detected:
                    add_target(h.key, h.label, h.target_dir(project=project))
                continue
            canonical = HARNESS_ALIASES.get(tok, tok)
            harness = HARNESS_BY_KEY.get(canonical)
            if harness is None:
                valid = ", ".join([*(h.key for h in HARNESSES), "all"])
                raise ManagerError(f"Unknown harness target: {tok!r}. Valid targets: {valid}", exit_code=2)
            add_target(harness.key, harness.label, harness.target_dir(project=project))

    if dest_dirs:
        for d in dest_dirs:
            path = Path(os.path.expanduser(d))
            add_target("custom", f"Custom ({d})", path)

    if not resolved and allow_default_detected:
        for h in HARNESSES:
            add_target(h.key, h.label, h.target_dir(project=project))

    return resolved


def validate_requested_skills(names: list[str], catalog: dict[str, SkillInfo]) -> list[str]:
    validated: list[str] = []
    missing: list[str] = []
    seen: set[str] = set()
    for raw in names:
        name = validate_skill_name(raw)
        if name not in catalog:
            missing.append(name)
        elif name not in seen:
            seen.add(name)
            validated.append(name)
    if missing:
        avail = ", ".join(sorted(catalog))
        raise ManagerError(
            f"Unknown skill(s): {', '.join(missing)}. Available: {avail}",
            exit_code=1,
        )
    return validated


def inspect_installed(target_dir: Path, catalog: dict[str, SkillInfo]) -> dict[str, str]:
    """Return {skill_name: 'up-to-date' | 'outdated'} for catalog skills present in target_dir."""
    statuses: dict[str, str] = {}
    if not target_dir.is_dir():
        return statuses
    for name, info in catalog.items():
        inst_dir = target_dir / name
        if (inst_dir / "SKILL.md").is_file():
            try:
                same = directory_digest(inst_dir) == directory_digest(info.path)
            except OSError:
                same = False
            statuses[name] = "up-to-date" if same else "outdated"
    return statuses


def cmd_list(args: argparse.Namespace) -> int:
    with open_skills_source(source_dir=args.source, remote=args.remote, tar_url=args.tar_url) as (skills_root, _):
        catalog = discover_skills(skills_root)
        if args.json:
            payload = [{"name": s.name, "description": s.description} for s in catalog.values()]
            print(json.dumps(payload, indent=2, ensure_ascii=False))
            return 0
        width = max(len(name) for name in catalog)
        print(f"Available skills ({len(catalog)}):")
        for s in catalog.values():
            desc = s.description
            if len(desc) > 88:
                desc = desc[:85].rstrip() + "..."
            print(f"  {s.name.ljust(width)}  {desc}")
        return 0


def cmd_status(args: argparse.Namespace) -> int:
    with open_skills_source(source_dir=args.source, remote=args.remote, tar_url=args.tar_url) as (skills_root, _):
        catalog = discover_skills(skills_root)
        targets = resolve_targets(
            raw_targets=args.target,
            dest_dirs=args.dest,
            project=args.project,
            allow_default_detected=True,
        )
        rows = []
        for t in targets:
            harness = HARNESS_BY_KEY.get(t.key)
            detected = harness.is_detected() if harness else t.path.is_dir()
            installed = inspect_installed(t.path, catalog)
            rows.append(
                {
                    "target": t.key,
                    "label": t.label,
                    "detected": detected,
                    "path": str(t.path),
                    "installed": installed,
                }
            )
        if args.json:
            print(json.dumps(rows, indent=2, ensure_ascii=False))
            return 0

        print(f"{'TARGET':<12} {'DETECTED':<9} {'INSTALLED':<16} PATH")
        for r in rows:
            det = "yes" if r["detected"] else "no"
            inst_map: dict[str, str] = r["installed"]
            outdated = sum(1 for v in inst_map.values() if v == "outdated")
            count_str = f"{len(inst_map)}/{len(catalog)}"
            if outdated:
                count_str += f" ({outdated} old)"
            print(f"{r['target']:<12} {det:<9} {count_str:<16} {r['path']}")
            if inst_map:
                items = [f"{k}*" if v == "outdated" else k for k, v in sorted(inst_map.items())]
                print(f"{'':<12} skills: {', '.join(items)}")
        return 0


def cmd_install(args: argparse.Namespace) -> int:
    if args.all and args.skills:
        raise ManagerError("Cannot combine --all with explicit skill names.", exit_code=2)
    if not args.all and not args.skills:
        raise ManagerError("Specify skill name(s) or --all to install.", exit_code=2)
    targets = resolve_targets(raw_targets=args.target, dest_dirs=args.dest, project=args.project)
    if not targets:
        raise ManagerError("Specify --target <agents,omp,pi,opencode,agy,claude-code,codex|all> or --dest DIR.", exit_code=2)

    with open_skills_source(source_dir=args.source, remote=args.remote, tar_url=args.tar_url) as (skills_root, _):
        catalog = discover_skills(skills_root)
        chosen = sorted(catalog) if args.all else validate_requested_skills(args.skills, catalog)
        prefix = "[dry-run] " if args.dry_run else ""
        for t in targets:
            for name in chosen:
                copy_skill_atomic(catalog[name].path, t.path, name, dry_run=args.dry_run)
            print(f"{prefix}Installed {len(chosen)} skill(s) into {t.label} ({t.path}): {', '.join(chosen)}")
    return 0


def cmd_update(args: argparse.Namespace) -> int:
    targets = resolve_targets(raw_targets=args.target, dest_dirs=args.dest, project=args.project)
    if not targets:
        raise ManagerError("Specify --target <agents,omp,pi,opencode,agy,claude-code,codex|all> or --dest DIR.", exit_code=2)

    with open_skills_source(source_dir=args.source, remote=args.remote, tar_url=args.tar_url) as (skills_root, _):
        catalog = discover_skills(skills_root)
        requested = validate_requested_skills(args.skills, catalog) if args.skills else None
        prefix = "[dry-run] " if args.dry_run else ""
        any_updated = False
        for t in targets:
            installed = inspect_installed(t.path, catalog)
            candidates = (
                [name for name in requested if name in installed]
                if requested is not None
                else sorted(installed)
            )
            updated_here: list[str] = []
            up_to_date_here: list[str] = []
            for name in candidates:
                if installed[name] == "up-to-date":
                    up_to_date_here.append(name)
                    continue
                copy_skill_atomic(catalog[name].path, t.path, name, dry_run=args.dry_run)
                updated_here.append(name)
                any_updated = True
            if updated_here:
                print(f"{prefix}Updated {len(updated_here)} skill(s) in {t.label} ({t.path}): {', '.join(updated_here)}")
            elif up_to_date_here:
                print(f"{prefix}Already up-to-date in {t.label} ({t.path}): {', '.join(up_to_date_here)}")
            else:
                print(f"{prefix}No matching installed skilliosis skills in {t.label} ({t.path}).")
        if requested is not None:
            missing_everywhere = [
                name for name in requested if not any((t.path / name / "SKILL.md").is_file() for t in targets)
            ]
            if missing_everywhere:
                raise ManagerError(
                    f"Skill(s) not installed in selected target(s): {', '.join(missing_everywhere)}. "
                    "Use 'install' instead.",
                    exit_code=1,
                )
    return 0


def cmd_remove(args: argparse.Namespace) -> int:
    if args.all and args.skills:
        raise ManagerError("Cannot combine --all with explicit skill names.", exit_code=2)
    if not args.all and not args.skills:
        raise ManagerError("Specify skill name(s) or --all to remove.", exit_code=2)
    targets = resolve_targets(raw_targets=args.target, dest_dirs=args.dest, project=args.project)
    if not targets:
        raise ManagerError("Specify --target <agents,omp,pi,opencode,agy,claude-code,codex|all> or --dest DIR.", exit_code=2)

    explicit_names: list[str] = []
    if not args.all:
        seen_rm: set[str] = set()
        for raw in args.skills:
            name = validate_skill_name(raw)
            if name not in seen_rm:
                seen_rm.add(name)
                explicit_names.append(name)

    catalog_names: set[str] = set()
    if args.all:
        with open_skills_source(source_dir=args.source, remote=args.remote, tar_url=args.tar_url) as (skills_root, _):
            catalog_names = set(discover_skills(skills_root))

    prefix = "[dry-run] " if args.dry_run else ""
    for t in targets:
        if args.all:
            to_remove = sorted(
                name for name in catalog_names if (t.path / name).exists() or (t.path / name).is_symlink()
            )
        else:
            to_remove = explicit_names
        removed: list[str] = []
        skipped: list[str] = []
        for name in to_remove:
            if remove_skill_safe(t.path, name, dry_run=args.dry_run):
                removed.append(name)
            else:
                skipped.append(name)
        if removed:
            print(f"{prefix}Removed {len(removed)} skill(s) from {t.label} ({t.path}): {', '.join(removed)}")
        if skipped:
            print(f"{prefix}Not installed in {t.label} ({t.path}): {', '.join(skipped)}")
        if not removed and not skipped:
            print(f"{prefix}No installed skilliosis skills found in {t.label} ({t.path}).")
    return 0


def _parse_selection(raw: str, items: list[str]) -> list[str]:
    text = raw.strip()
    if not text or text.lower() in ("q", "quit"):
        return []
    if text.lower() == "all":
        return list(items)
    picked: list[str] = []
    seen: set[str] = set()
    for token in text.replace(" ", ",").split(","):
        tok = token.strip()
        if not tok:
            continue
        if tok.isdigit():
            idx = int(tok) - 1
            if 0 <= idx < len(items):
                val = items[idx]
            else:
                raise ManagerError(f"Selection out of range: {tok}", exit_code=2)
        elif tok in items:
            val = tok
        else:
            canonical = HARNESS_ALIASES.get(tok.lower(), tok)
            if canonical in items:
                val = canonical
            else:
                raise ManagerError(f"Unknown selection: {tok!r}", exit_code=2)
        if val not in seen:
            seen.add(val)
            picked.append(val)
    return picked


def run_interactive(args: argparse.Namespace) -> int:
    if not sys.stdin.isatty():
        raise ManagerError(
            "Interactive mode requires a TTY. Pass a subcommand (list, status, install, update, remove) "
            "or run with --help.",
            exit_code=2,
        )

    with open_skills_source(source_dir=args.source, remote=args.remote, tar_url=args.tar_url) as (skills_root, src_label):
        catalog = discover_skills(skills_root)
        print(f"skilliosis manager (source: {src_label}, {len(catalog)} skills)\n")

        print("Target harnesses:")
        harness_keys: list[str] = []
        for idx, h in enumerate(HARNESSES, start=1):
            tdir = h.target_dir(project=args.project)
            inst = inspect_installed(tdir, catalog)
            badge = "[detected]" if h.is_detected() else "          "
            print(f"  [{idx}] {h.key:<12} {badge} ({len(inst):>2}/{len(catalog)})  {tdir}")
            harness_keys.append(h.key)
        custom_idx = len(HARNESSES) + 1
        print(f"  [{custom_idx}] custom       Custom directory path")

        raw_t = input(f"\nSelect target(s) [1-{custom_idx}, comma-separated, 'all' for detected, q to quit]: ").strip()
        if not raw_t or raw_t.lower() in ("q", "quit"):
            return 0

        targets: list[ResolvedTarget] = []
        if raw_t.lower() == "all":
            targets = resolve_targets(raw_targets=["all"], dest_dirs=None, project=args.project)
        else:
            selected_keys: list[str] = []
            custom_paths: list[str] = []
            for token in raw_t.replace(" ", ",").split(","):
                tok = token.strip()
                if not tok:
                    continue
                if tok == str(custom_idx) or tok.lower() == "custom":
                    cpath = input("Custom directory path: ").strip()
                    if not cpath:
                        raise ManagerError("No custom directory path given.", exit_code=2)
                    custom_paths.append(cpath)
                elif tok.isdigit() and 1 <= int(tok) <= len(harness_keys):
                    selected_keys.append(harness_keys[int(tok) - 1])
                else:
                    selected_keys.append(tok)
            targets = resolve_targets(
                raw_targets=selected_keys or None,
                dest_dirs=custom_paths or None,
                project=args.project,
            )

        if not targets:
            return 0

        raw_act = input("Action [1=install, 2=update, 3=remove, q=quit] (default 1): ").strip().lower()
        if raw_act in ("q", "quit"):
            return 0
        action_map = {"": "install", "1": "install", "install": "install", "2": "update", "update": "update", "3": "remove", "remove": "remove"}
        action = action_map.get(raw_act)
        if action is None:
            raise ManagerError(f"Unknown action: {raw_act!r}", exit_code=2)

        prefix = "[dry-run] " if args.dry_run else ""
        if action == "update":
            for t in targets:
                inst = inspect_installed(t.path, catalog)
                updated = [k for k, v in sorted(inst.items()) if v == "outdated"]
                for name in updated:
                    copy_skill_atomic(catalog[name].path, t.path, name, dry_run=args.dry_run)
                if updated:
                    print(f"{prefix}Updated {len(updated)} skill(s) in {t.label} ({t.path}): {', '.join(updated)}")
                else:
                    print(f"{prefix}Already up-to-date in {t.label} ({t.path}).")
            return 0

        skill_names = sorted(catalog)
        print("\nSkills:")
        for idx, name in enumerate(skill_names, start=1):
            desc = catalog[name].description
            if len(desc) > 68:
                desc = desc[:65].rstrip() + "..."
            print(f"  [{idx:>2}] {name:<24} {desc}")

        raw_s = input(f"\nSelect skill(s) to {action} [1-{len(skill_names)}, names, 'all', q to quit]: ").strip()
        chosen = _parse_selection(raw_s, skill_names)
        if not chosen:
            return 0

        for t in targets:
            if action == "install":
                for name in chosen:
                    copy_skill_atomic(catalog[name].path, t.path, name, dry_run=args.dry_run)
                print(f"{prefix}Installed {len(chosen)} skill(s) into {t.label} ({t.path}): {', '.join(chosen)}")
            else:
                removed = [name for name in chosen if remove_skill_safe(t.path, name, dry_run=args.dry_run)]
                print(f"{prefix}Removed {len(removed)} skill(s) from {t.label} ({t.path}): {', '.join(removed) or '(none)'}")
    return 0


def _add_common_flags(parser: argparse.ArgumentParser, *, suppress_defaults: bool = False) -> None:
    default_none = argparse.SUPPRESS if suppress_defaults else None
    default_false = argparse.SUPPRESS if suppress_defaults else False
    parser.add_argument("--source", default=default_none, help="Local skilliosis repo or skills/ directory")
    parser.add_argument("--remote", action="store_true", default=default_false, help="Fetch skills from remote GitHub tarball")
    parser.add_argument("--tar-url", default=default_none, help="Override tarball URL (or set SKILLIOSIS_TAR_URL)")
    parser.add_argument("--project", action="store_true", default=default_false, help="Use project-local skill directories")
    parser.add_argument("--dry-run", action="store_true", default=default_false, help="Show planned changes without touching files")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="skilliosis.py",
        description="Manage skilliosis skills across the unified ~/.agents/skills store, OMP, Pi, opencode, Antigravity (agy), Claude Code, and OpenAI Codex.",
    )
    _add_common_flags(parser, suppress_defaults=False)

    sub = parser.add_subparsers(dest="command")

    p_list = sub.add_parser("list", help="List available skills in skilliosis")
    _add_common_flags(p_list, suppress_defaults=True)
    p_list.add_argument("--json", action="store_true", help="Output JSON")
    p_list.set_defaults(func=cmd_list)

    p_status = sub.add_parser("status", help="Show harness detection and installed skill status")
    _add_common_flags(p_status, suppress_defaults=True)
    p_status.add_argument("-t", "--target", action="append", help="Harness target(s): agents,omp,pi,opencode,agy,claude-code,codex,all")
    p_status.add_argument("--dest", action="append", help="Custom destination directory (repeatable)")
    p_status.add_argument("--json", action="store_true", help="Output JSON")
    p_status.set_defaults(func=cmd_status)

    p_install = sub.add_parser("install", help="Install skill(s) into target harness(es)")
    _add_common_flags(p_install, suppress_defaults=True)
    p_install.add_argument("skills", nargs="*", help="Skill name(s) to install")
    p_install.add_argument("--all", action="store_true", help="Install all available skills")
    p_install.add_argument("-t", "--target", action="append", help="Harness target(s): agents,omp,pi,opencode,agy,claude-code,codex,all")
    p_install.add_argument("--dest", action="append", help="Custom destination directory (repeatable)")
    p_install.set_defaults(func=cmd_install)

    p_update = sub.add_parser("update", help="Update already-installed skilliosis skills")
    _add_common_flags(p_update, suppress_defaults=True)
    p_update.add_argument("skills", nargs="*", help="Specific skill name(s) to update (default: all installed)")
    p_update.add_argument("-t", "--target", action="append", help="Harness target(s): agents,omp,pi,opencode,agy,claude-code,codex,all")
    p_update.add_argument("--dest", action="append", help="Custom destination directory (repeatable)")
    p_update.set_defaults(func=cmd_update)

    p_remove = sub.add_parser("remove", help="Remove skill(s) from target harness(es)")
    _add_common_flags(p_remove, suppress_defaults=True)
    p_remove.add_argument("skills", nargs="*", help="Skill name(s) to remove")
    p_remove.add_argument("--all", action="store_true", help="Remove all installed skilliosis catalog skills")
    p_remove.add_argument("-t", "--target", action="append", help="Harness target(s): agents,omp,pi,opencode,agy,claude-code,codex,all")
    p_remove.add_argument("--dest", action="append", help="Custom destination directory (repeatable)")
    p_remove.set_defaults(func=cmd_remove)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        if args.command is None:
            return run_interactive(args)
        return int(args.func(args))
    except ManagerError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return exc.exit_code
    except (KeyboardInterrupt, EOFError):
        print("\nCancelled.", file=sys.stderr)
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
