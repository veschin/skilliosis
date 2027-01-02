#!/usr/bin/env python3
# portable-ignore-file: validator and harness-wiring doctor must inspect harness paths by design.
"""skills-check / validate-skills.py - cross-harness Agent Skills validator and doctor.

Enforces the strict intersection of Antigravity (agy), OMP, OpenCode, Codex CLI,
Claude Code, and Pi (Agent Skills Spec v1) plus zero-hardcode portability rules.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

try:
    import yaml  # type: ignore
except ImportError:  # pragma: no cover
    yaml = None

SLUG_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
ALLOWED_FM_KEYS = frozenset(
    {
        "name",
        "description",
        "license",
        "compatibility",
        "metadata",
        "allowed-tools",
        "disable-model-invocation",
        "argument-hint",
    }
)
FORBIDDEN_DIR_NAMES = frozenset({".git"})
SKIP_CACHE_DIRS = frozenset({"__pycache__", ".ruff_cache", ".pytest_cache", "node_modules"})
FORBIDDEN_FILE_NAMES = frozenset({".DS_Store"})

BINARY_EXTS = frozenset(
    {
        ".sqlite",
        ".db",
        ".png",
        ".jpg",
        ".jpeg",
        ".gif",
        ".webp",
        ".bmp",
        ".ico",
        ".pdf",
        ".docx",
        ".xlsx",
        ".pptx",
        ".zip",
        ".gz",
        ".bz2",
        ".xz",
        ".zst",
        ".tar",
        ".wasm",
        ".woff",
        ".woff2",
        ".ttf",
        ".otf",
        ".mp3",
        ".mp4",
        ".wav",
        ".webm",
        ".blend",
        ".blend1",
        ".pyc",
        ".pyo",
        ".so",
        ".dll",
        ".dylib",
        ".o",
        ".a",
        ".exe",
        ".bin",
    }
)
MAX_SCAN_BYTES = 5 * 1024 * 1024

HOME_HARDCODE_RE = re.compile(
    r"(?:"
    r"(?<![A-Za-z0-9_.-])/(?:home/(?!linuxbrew(?:/|\b))|Users/)[A-Za-z0-9._-]+(?=/|\b)"
    r"|[A-Za-z]:[/\\]Users[/\\][A-Za-z0-9._-]+(?=[/\\]|\b)"
    r"|(?<![A-Za-z0-9_.-])~[a-z_][a-z0-9._-]+/"
    r")"
)
HARNESS_SKILL_PATH_RE = re.compile(
    r"(?:"
    r"(?<![A-Za-z0-9_.-])\.omp/agent/(?:managed-skills|skills)(?=/|\b)"
    r"|(?<![A-Za-z0-9_.-])\.gemini/(?:config/)?skills(?=/|\b)"
    r"|(?<![A-Za-z0-9_.-])\.claude/skills(?=/|\b)"
    r"|(?<![A-Za-z0-9_.-])\.pi/agent/skills(?=/|\b)"
    r"|(?<![A-Za-z0-9_.-])\.config/opencode/skills(?=/|\b)"
    r"|(?<![A-Za-z0-9_.-])\.codex/skills(?=/|\b)"
    r"|(?:\$CODEX_HOME|\$\{CODEX_HOME[^}]*\})/skills(?=/|\b)"
    r"|(?:\$XDG_CONFIG_HOME|\$\{XDG_CONFIG_HOME[^}]*\})/opencode/skills(?=/|\b)"
    r")"
)
SKILL_URI_RE = re.compile(r"\bskill://[A-Za-z0-9_./-]+")

# Structured escape-valve tags requiring a non-empty reason (no bare substring match)
IGNORE_LINE_RE = re.compile(
    r"(?:<!--\s*portable-ignore:\s*\S[^>]*-->|(?:#|//)\s*portable-ignore:\s*\S.+)"
)
IGNORE_FILE_RE = re.compile(
    r"^\s*(?:<!--\s*portable-ignore-file:\s*\S[^>]*-->|(?:#|//)\s*portable-ignore-file:\s*\S.+)\s*$"
)


@dataclass(frozen=True)
class Finding:
    severity: str  # "error" | "warn"
    rule: str
    skill: str
    path: str
    line: int
    message: str


def default_store(home: Path, *, explicit_home: bool = False) -> Path:
    if not explicit_home and os.environ.get("SKILLS_STORE"):
        return Path(os.environ["SKILLS_STORE"]).expanduser()
    return home / ".agents" / "skills"


def _parse_yaml_fallback(fm_text: str) -> dict[str, Any]:
    """Minimal strict frontmatter parser if PyYAML is unavailable."""
    data: dict[str, Any] = {}
    lines = fm_text.splitlines()
    i = 0
    while i < len(lines):
        raw = lines[i]
        if not raw.strip() or raw.lstrip().startswith("#"):
            i += 1
            continue
        if raw[0].isspace():
            raise ValueError(f"Unexpected indentation on frontmatter line {i + 1}")
        if ":" not in raw:
            raise ValueError(f"Missing ':' on frontmatter line {i + 1}")
        key, val = raw.split(":", 1)
        key = key.strip()
        val = val.strip()
        if val in (">", ">-", "|", "|-"):
            is_literal = val.startswith("|")
            block: list[str] = []
            i += 1
            while i < len(lines) and (not lines[i].strip() or lines[i][0].isspace()):
                block.append(lines[i].strip())
                i += 1
            sep = "\n" if is_literal else " "
            data[key] = sep.join(p for p in block if p).strip()
            continue
        if val == "":
            nested: dict[str, str] = {}
            i += 1
            while i < len(lines) and (not lines[i].strip() or lines[i][0].isspace()):
                sub = lines[i].strip()
                if sub and not sub.startswith("#"):
                    if ":" not in sub:
                        raise ValueError(f"Invalid nested mapping on frontmatter line {i + 1}")
                    sk, sv = sub.split(":", 1)
                    nested[sk.strip()] = sv.strip().strip("\"'")
                i += 1
            data[key] = nested
            continue
        if val[0] in ('"', "'"):
            q = val[0]
            if len(val) < 2 or val[-1] != q:
                raise ValueError(f"Unclosed {q} quote in YAML value for '{key}'")
            inner = val[1:-1]
            if q == '"':
                inner = inner.replace('\\"', '"').replace("\\\\", "\\")
            data[key] = inner
        else:
            if ": " in val or val.endswith(":"):
                raise ValueError(f"Unquoted colon in YAML value for '{key}'")
            if val[0] in ("@", "*", "&", "!", "%", "`", "[", "{", "#", ",", "?", "-", ">", "|"):
                raise ValueError(f"Unquoted YAML indicator char {val[0]!r} in value for '{key}'")
            if val.lower() in ("true", "false"):
                data[key] = val.lower() == "true"
            else:
                data[key] = val
        i += 1
    return data


def parse_frontmatter(text: str, *, use_fallback: bool = False) -> tuple[dict[str, Any] | None, str | None]:
    if not text.startswith("---\n") and not text.startswith("---\r\n"):
        return None, "SKILL.md must begin with '---' YAML frontmatter delimiter"
    lines = text.splitlines()
    end_idx = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            end_idx = idx
            break
    if end_idx is None:
        return None, "Missing closing '---' YAML frontmatter delimiter"
    fm_text = "\n".join(lines[1:end_idx])
    try:
        if yaml is not None and not use_fallback:
            parsed = yaml.safe_load(fm_text)
        else:
            parsed = _parse_yaml_fallback(fm_text)
    except Exception as exc:
        return None, f"Invalid YAML frontmatter: {exc}"
    if not isinstance(parsed, dict):
        return None, "YAML frontmatter must be a key-value mapping"
    return parsed, None


def validate_frontmatter(
    skill_md: Path,
    skill_name: str,
    *,
    is_top_level: bool,
    findings: list[Finding],
    seen_names: dict[str, Path] | None = None,
) -> None:
    try:
        text = skill_md.read_text(encoding="utf-8")
    except OSError as exc:
        findings.append(Finding("error", "READ_ERROR", skill_name, str(skill_md), 0, str(exc)))
        return

    fm, err = parse_frontmatter(text)
    if err is not None or fm is None:
        findings.append(
            Finding("error", "FM_YAML", skill_name, str(skill_md), 1, err or "Invalid frontmatter")
        )
        return

    for key in fm.keys():
        if key not in ALLOWED_FM_KEYS:
            findings.append(
                Finding(
                    "error",
                    "FM_KEYS",
                    skill_name,
                    str(skill_md),
                    1,
                    f"Non-standard frontmatter key {key!r} (allowed: {sorted(ALLOWED_FM_KEYS)})",
                )
            )

    name = fm.get("name")
    if not isinstance(name, str) or not name.strip():
        findings.append(Finding("error", "FM_NAME", skill_name, str(skill_md), 1, "Missing required 'name'"))
    else:
        n = name.strip()
        if len(n) > 64:
            findings.append(
                Finding("error", "FM_NAME", skill_name, str(skill_md), 1, f"'name' exceeds 64 chars ({len(n)})")
            )
        if not SLUG_RE.match(n):
            findings.append(
                Finding(
                    "error",
                    "FM_NAME",
                    skill_name,
                    str(skill_md),
                    1,
                    f"Invalid 'name' {n!r} (must match ^[a-z0-9]+(-[a-z0-9]+)*$)",
                )
            )
        if is_top_level and n != skill_md.parent.name:
            findings.append(
                Finding(
                    "error",
                    "FM_NAME",
                    skill_name,
                    str(skill_md),
                    1,
                    f"'name' {n!r} does not match directory name {skill_md.parent.name!r}",
                )
            )
        if seen_names is not None:
            prev = seen_names.get(n)
            if prev is not None and prev != skill_md:
                findings.append(
                    Finding(
                        "error",
                        "FM_DUPLICATE_NAME",
                        skill_name,
                        str(skill_md),
                        1,
                        f"Duplicate skill name {n!r} collides with {prev} (silently shadows in OpenCode / duplicates in Codex)",
                    )
                )
            else:
                seen_names[n] = skill_md

    desc = fm.get("description")
    if not isinstance(desc, str) or not desc.strip():
        findings.append(
            Finding("error", "FM_DESC", skill_name, str(skill_md), 1, "Missing required 'description'")
        )
    elif len(desc) > 1024:
        findings.append(
            Finding(
                "error",
                "FM_DESC",
                skill_name,
                str(skill_md),
                1,
                f"'description' exceeds 1024 chars ({len(desc)}) — Codex CLI silently drops it",
            )
        )

    if "license" in fm and not isinstance(fm["license"], str):
        findings.append(Finding("error", "FM_TYPE", skill_name, str(skill_md), 1, "'license' must be a string"))
    if "compatibility" in fm:
        comp = fm["compatibility"]
        if not isinstance(comp, str) or len(comp) > 500:
            findings.append(
                Finding("error", "FM_TYPE", skill_name, str(skill_md), 1, "'compatibility' must be a string <= 500 chars")
            )
    if "metadata" in fm:
        meta = fm["metadata"]
        if not isinstance(meta, dict) or not all(
            isinstance(k, str) and isinstance(v, str) for k, v in meta.items()
        ):
            findings.append(
                Finding("error", "FM_TYPE", skill_name, str(skill_md), 1, "'metadata' must be a string->string map")
            )
    if "allowed-tools" in fm and not isinstance(fm["allowed-tools"], str):
        findings.append(
            Finding("error", "FM_TYPE", skill_name, str(skill_md), 1, "'allowed-tools' must be a string")
        )
    if "disable-model-invocation" in fm and not isinstance(fm["disable-model-invocation"], bool):
        findings.append(
            Finding(
                "error",
                "FM_TYPE",
                skill_name,
                str(skill_md),
                1,
                "'disable-model-invocation' must be a boolean",
            )
        )
    if "argument-hint" in fm and not isinstance(fm["argument-hint"], str):
        findings.append(
            Finding("error", "FM_TYPE", skill_name, str(skill_md), 1, "'argument-hint' must be a string")
        )


def is_text_candidate(path: Path) -> bool:
    if path.suffix.lower() in BINARY_EXTS:
        return False
    try:
        if path.stat().st_size > MAX_SCAN_BYTES:
            return False
    except OSError:
        return False
    return True


def _has_file_ignore_directive(lines: list[str]) -> bool:
    """Check lines 1..5 strictly OUTSIDE YAML frontmatter for standalone portable-ignore-file comment."""
    in_fm = False
    for idx, line in enumerate(lines[:5]):
        stripped = line.strip()
        if idx == 0 and stripped == "---":
            in_fm = True
            continue
        if in_fm:
            if stripped == "---":
                in_fm = False
            continue
        if IGNORE_FILE_RE.match(line):
            return True
    return False


def scan_portability(file_path: Path, skill_name: str, findings: list[Finding]) -> None:
    if not is_text_candidate(file_path):
        return
    try:
        raw = file_path.read_bytes()
    except OSError as exc:
        findings.append(Finding("error", "READ_ERROR", skill_name, str(file_path), 0, str(exc)))
        return
    if b"\x00" in raw[:4096]:
        return
    text = raw.decode("utf-8", errors="replace")
    lines = text.splitlines()
    if _has_file_ignore_directive(lines):
        return

    for lineno, line in enumerate(lines, 1):
        if IGNORE_LINE_RE.search(line):
            continue
        m_home = HOME_HARDCODE_RE.search(line)
        if m_home:
            findings.append(
                Finding(
                    "error",
                    "PORTABLE_HOME",
                    skill_name,
                    str(file_path),
                    lineno,
                    f"Hardcoded user home path {m_home.group(0)!r} (use $HOME or Path.home())",
                )
            )
        m_harness = HARNESS_SKILL_PATH_RE.search(line)
        if m_harness:
            findings.append(
                Finding(
                    "error",
                    "PORTABLE_HARNESS_PATH",
                    skill_name,
                    str(file_path),
                    lineno,
                    f"Hardcoded harness skill path {m_harness.group(0)!r} (use $SKILL_ROOT or $HOME/.agents/skills)",
                )
            )
        m_uri = SKILL_URI_RE.search(line)
        if m_uri:
            findings.append(
                Finding(
                    "error",
                    "PORTABLE_SKILL_URI",
                    skill_name,
                    str(file_path),
                    lineno,
                    f"Harness-specific URI {m_uri.group(0)!r} (refer to skill by name or $SKILLS_ROOT/<name>)",
                )
            )


def _check_symlink_contained(link: Path, root_resolved: Path, skill_name: str, findings: list[Finding]) -> bool:
    """Return True if symlink is broken or escapes root_resolved (finding recorded)."""
    if not link.exists():
        findings.append(Finding("error", "BROKEN_SYMLINK", skill_name, str(link), 0, f"Broken symlink: {link}"))
        return True
    try:
        target = link.resolve()
        target.relative_to(root_resolved)
    except ValueError:
        findings.append(
            Finding(
                "error",
                "SYMLINK_ESCAPE",
                skill_name,
                str(link),
                0,
                f"Symlink {link} resolves outside skill root ({target})",
            )
        )
        return True
    except OSError as exc:
        findings.append(Finding("error", "BROKEN_SYMLINK", skill_name, str(link), 0, str(exc)))
        return True
    return False


def validate_skill_dir(skill_dir: Path, findings: list[Finding], seen_names: dict[str, Path]) -> None:
    skill_name = skill_dir.name
    root_resolved = skill_dir.resolve()
    top_md = skill_dir / "SKILL.md"
    if not top_md.is_file():
        findings.append(
            Finding(
                "error",
                "DIR_DEPTH",
                skill_name,
                str(skill_dir),
                0,
                "Top-level directory inside skills store is missing SKILL.md (depth-2 nesting or non-skill dir breaks agy/omp)",
            )
        )
        return

    validate_frontmatter(top_md, skill_name, is_top_level=True, findings=findings, seen_names=seen_names)

    for dirpath, dirnames, filenames in os.walk(skill_dir, followlinks=False):
        dp = Path(dirpath)
        for dname in list(dirnames):
            dpath = dp / dname
            if dname in SKIP_CACHE_DIRS:
                dirnames.remove(dname)
                continue
            if dname in FORBIDDEN_DIR_NAMES:
                findings.append(
                    Finding(
                        "error",
                        "FORBIDDEN_ARTIFACT",
                        skill_name,
                        str(dpath),
                        0,
                        f"Forbidden directory {dname!r} inside published skill",
                    )
                )
                dirnames.remove(dname)
            elif dpath.is_symlink():
                _check_symlink_contained(dpath, root_resolved, skill_name, findings)
                dirnames.remove(dname)

        for fname in sorted(filenames):
            fpath = dp / fname
            if fname in FORBIDDEN_FILE_NAMES or fname.endswith(".pyc"):
                findings.append(
                    Finding(
                        "error",
                        "FORBIDDEN_ARTIFACT",
                        skill_name,
                        str(fpath),
                        0,
                        f"Forbidden artifact file {fname!r} inside published skill",
                    )
                )
                continue
            if fpath.is_symlink():
                if _check_symlink_contained(fpath, root_resolved, skill_name, findings):
                    continue
            if fname == "SKILL.md" and fpath != top_md:
                validate_frontmatter(fpath, skill_name, is_top_level=False, findings=findings, seen_names=seen_names)
            scan_portability(fpath, skill_name, findings)


def validate_store(store: Path, only_skills: list[str] | None = None) -> tuple[list[str], list[Finding]]:
    findings: list[Finding] = []
    checked: list[str] = []
    seen_names: dict[str, Path] = {}
    if not store.is_dir():
        findings.append(Finding("error", "STORE_MISSING", "", str(store), 0, f"Store directory not found: {store}"))
        return checked, findings

    entries = sorted(store.iterdir(), key=lambda p: p.name)
    if only_skills:
        wanted = set(only_skills)
        found_names = {e.name for e in entries}
        for missing in sorted(wanted - found_names):
            findings.append(
                Finding("error", "SKILL_MISSING", missing, str(store / missing), 0, f"Skill {missing!r} not found in store")
            )
        entries = [e for e in entries if e.name in wanted]

    for entry in entries:
        if entry.name.startswith("."):
            continue
        if entry.is_symlink() and not entry.exists():
            findings.append(Finding("error", "BROKEN_SYMLINK", entry.name, str(entry), 0, "Broken top-level symlink"))
            continue
        if not entry.is_dir():
            continue
        checked.append(entry.name)
        validate_skill_dir(entry, findings, seen_names)

    return checked, findings


def _read_omp_ignored_skills(home: Path, *, use_fallback: bool = False) -> set[str]:
    cfg = home / ".omp" / "agent" / "config.yml"
    if not cfg.is_file():
        return set()
    text = cfg.read_text(encoding="utf-8", errors="replace")
    if yaml is not None and not use_fallback:
        try:
            parsed = yaml.safe_load(text) or {}
            ignored = ((parsed.get("skills") or {}).get("ignoredSkills")) or []
            return {str(x) for x in ignored}
        except Exception:
            pass
    # Zero-dependency fallback parser for YAML list under skills: -> ignoredSkills:
    in_skills = False
    in_ignored = False
    items: set[str] = set()
    for raw in text.splitlines():
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        indent = len(raw) - len(raw.lstrip())
        s = raw.strip()
        if indent == 0:
            in_skills = s == "skills:"
            in_ignored = False
            continue
        if in_skills and indent == 2:
            if s.startswith("ignoredSkills:"):
                rest = s.split(":", 1)[1].strip()
                in_ignored = True
                if rest.startswith("[") and rest.endswith("]"):
                    for part in rest[1:-1].split(","):
                        p = part.strip().strip("\"'")
                        if p:
                            items.add(p)
                    in_ignored = False
            else:
                in_ignored = False
            continue
        if in_ignored and s.startswith("- "):
            val = s[2:].strip().strip("\"'")
            if val:
                items.add(val)
    return items


def _parse_codex_prompt_skills(raw_out: str, home: Path) -> tuple[dict[str, list[str]], set[str]]:
    """Parse Codex debug prompt-input JSON; returns (user_skill_paths_by_name, system_skill_names)."""
    data = json.loads(raw_out)
    roots: dict[str, Path] = {}
    root_re = re.compile(r"^-\s*`(r\d+)`\s*=\s*`([^`]+)`")
    entry_re = re.compile(r"^-\s+([^:]+):.*\((?:file:\s*)([^)]+)\)\s*$")
    sys_root = (home / ".codex" / "skills" / ".system").resolve()

    user_skills: dict[str, list[str]] = {}
    sys_skills: set[str] = set()
    for msg in data:
        for c in msg.get("content", []):
            t = c.get("text", "")
            if "<skills_instructions>" not in t:
                continue
            for ln in t.splitlines():
                rm = root_re.match(ln.strip())
                if rm:
                    roots[rm.group(1)] = Path(rm.group(2)).resolve()
                    continue
                em = entry_re.match(ln.strip())
                if not em:
                    continue
                sname = em.group(1).strip()
                raw_loc = em.group(2).strip()
                resolved: Path | None = None
                if "/" in raw_loc and raw_loc.split("/", 1)[0] in roots:
                    alias, rel = raw_loc.split("/", 1)
                    resolved = (roots[alias] / rel).resolve()
                else:
                    resolved = Path(raw_loc).resolve()
                try:
                    resolved.relative_to(sys_root)
                    sys_skills.add(sname)
                    continue
                except ValueError:
                    pass
                user_skills.setdefault(sname, []).append(str(resolved))
    return user_skills, sys_skills


def run_live_probes(store: Path, home: Path, expected_skills: set[str], findings: list[Finding]) -> dict[str, Any]:
    results: dict[str, Any] = {}
    store_resolved = store.resolve()
    env = os.environ.copy()
    env["HOME"] = str(home)
    env["XDG_CONFIG_HOME"] = str(home / ".config")
    env["CODEX_HOME"] = str(home / ".codex")
    probed_any = False

    # 1. OpenCode (redirect stdout to TemporaryFile to avoid Bun 64 KiB pipe truncation)
    if shutil.which("opencode"):
        probed_any = True
        try:
            with tempfile.TemporaryFile() as out_f:
                r = subprocess.run(
                    ["opencode", "debug", "skill"],
                    env=env,
                    cwd=str(home),
                    stdout=out_f,
                    stderr=subprocess.PIPE,
                    timeout=30,
                )
                out_f.seek(0)
                raw_out = out_f.read().decode("utf-8", errors="replace")
            if r.returncode != 0:
                err_txt = r.stderr.decode("utf-8", errors="replace")[:200]
                findings.append(Finding("error", "LIVE_OPENCODE", "", "opencode", 0, f"exit {r.returncode}: {err_txt}"))
                results["opencode"] = {"ok": False, "rc": r.returncode}
            else:
                items = json.loads(raw_out)
                by_name = {
                    x["name"]: str(Path(x["location"]).resolve())
                    for x in items
                    if x.get("location") and x["location"] != "<built-in>"
                }
                missing = sorted(expected_skills - set(by_name.keys()))
                shadowed: list[str] = []
                for name in sorted(expected_skills & set(by_name.keys())):
                    want = str((store_resolved / name / "SKILL.md").resolve())
                    if by_name[name] != want:
                        shadowed.append(f"{name} -> {by_name[name]} (expected {want})")
                ok = not missing and not shadowed
                results["opencode"] = {"ok": ok, "loaded": len(by_name), "missing": missing, "shadowed": shadowed}
                if missing:
                    findings.append(
                        Finding("error", "LIVE_OPENCODE", "", "opencode", 0, f"Missing skills in opencode: {missing}")
                    )
                for sh in shadowed:
                    findings.append(
                        Finding("error", "LIVE_OPENCODE_SHADOW", "", "opencode", 0, f"Shadowed skill in opencode: {sh}")
                    )
        except Exception as exc:
            findings.append(Finding("error", "LIVE_OPENCODE", "", "opencode", 0, str(exc)))
            results["opencode"] = {"ok": False, "error": str(exc)}

    # 2. Codex CLI
    if shutil.which("codex"):
        probed_any = True
        try:
            with tempfile.TemporaryFile() as out_f:
                r = subprocess.run(
                    ["codex", "debug", "prompt-input"],
                    env=env,
                    cwd=str(home),
                    stdout=out_f,
                    stderr=subprocess.PIPE,
                    timeout=30,
                )
                out_f.seek(0)
                raw_out = out_f.read().decode("utf-8", errors="replace")
            if r.returncode != 0:
                err_txt = r.stderr.decode("utf-8", errors="replace")[:200]
                findings.append(Finding("error", "LIVE_CODEX", "", "codex", 0, f"exit {r.returncode}: {err_txt}"))
                results["codex"] = {"ok": False, "rc": r.returncode}
            else:
                user_skills, sys_skills = _parse_codex_prompt_skills(raw_out, home)
                missing = sorted(expected_skills - set(user_skills.keys()))
                dups = {k: v for k, v in user_skills.items() if len(v) > 1}
                ok = not missing and not dups
                results["codex"] = {
                    "ok": ok,
                    "loaded": len(user_skills),
                    "system_builtin": len(sys_skills),
                    "missing": missing,
                    "duplicates": sorted(dups.keys()),
                }
                if missing:
                    findings.append(
                        Finding("error", "LIVE_CODEX", "", "codex", 0, f"Missing skills in codex: {missing}")
                    )
                for k, locs in sorted(dups.items()):
                    findings.append(
                        Finding("error", "LIVE_CODEX_DUP", k, "codex", 0, f"Duplicate skill {k!r} in codex: {locs}")
                    )
        except Exception as exc:
            findings.append(Finding("error", "LIVE_CODEX", "", "codex", 0, str(exc)))
            results["codex"] = {"ok": False, "error": str(exc)}

    # 3. OMP (RPC mode)
    if shutil.which("omp"):
        probed_any = True
        try:
            p = subprocess.Popen(
                ["omp", "--mode", "rpc", "--no-session"],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                env=env,
                cwd=str(home),
                text=True,
            )
            out, err = p.communicate('{"type":"get_commands"}\n', timeout=25)
            found: set[str] = set()
            for ln in out.splitlines():
                try:
                    obj = json.loads(ln)
                except Exception:
                    continue
                if obj.get("type") == "available_commands_update":
                    for cmd in obj.get("commands", []):
                        if cmd.get("source") == "skill" or str(cmd.get("name", "")).startswith("skill:"):
                            n = str(cmd["name"])
                            found.add(n[6:] if n.startswith("skill:") else n)
            ignored = _read_omp_ignored_skills(home)
            expected_omp = expected_skills - ignored
            missing = sorted(expected_omp - found)
            ok = p.returncode == 0 and not missing
            results["omp"] = {
                "ok": ok,
                "rc": p.returncode,
                "loaded": len(found),
                "ignored": len(expected_skills & ignored),
                "missing": missing,
            }
            if p.returncode != 0:
                findings.append(
                    Finding("error", "LIVE_OMP", "", "omp", 0, f"omp --mode rpc exited {p.returncode}: {err[:200]}")
                )
            if missing:
                findings.append(
                    Finding("error", "LIVE_OMP", "", "omp", 0, f"Missing non-ignored skills in omp: {missing}")
                )
        except Exception as exc:
            findings.append(Finding("error", "LIVE_OMP", "", "omp", 0, str(exc)))
            results["omp"] = {"ok": False, "error": str(exc)}

    # Explicitly document agy status (no non-LLM skill-list subcommand)
    if shutil.which("agy"):
        results["agy"] = {
            "ok": None,
            "note": "no non-LLM skill-list CLI flag; native ~/.agents/skills discovery active",
        }

    if not probed_any:
        findings.append(
            Finding("error", "LIVE_NO_HARNESS", "", "PATH", 0, "No live-probeable harness CLI (opencode, codex, omp) found on PATH")
        )

    return results


def _find_shadow_skills(sdir: Path, *, skip_top: set[str] | None = None) -> tuple[list[Path], list[Path]]:
    """Return (shadow_skill_dirs, broken_symlinks) inside a shadow harness root."""
    skip = skip_top or set()
    found_skills: list[Path] = []
    broken: list[Path] = []
    for child in sorted(sdir.iterdir()):
        if child.name in skip:
            continue
        if child.is_symlink() and not child.exists():
            broken.append(child)
            continue
        if child.name.startswith("."):
            continue
        if not child.is_dir():
            continue
        # Top-level SKILL.md is always a shadow skill; skip non-skill standalone git repos on deeper scan
        if (child / "SKILL.md").is_file():
            found_skills.append(child)
            continue
        if (child / ".git").exists():
            continue
        # Recursive check for any nested SKILL.md under this top-level child (skip dot-dirs & caches)
        for dp, dns, fns in os.walk(child, followlinks=False):
            dns[:] = [d for d in dns if d not in SKIP_CACHE_DIRS and not d.startswith(".")]
            if "SKILL.md" in fns:
                found_skills.append(Path(dp))
                break
    return found_skills, broken


def run_doctor(store: Path, home: Path, *, live: bool = False) -> tuple[dict[str, Any], list[Finding]]:
    checked, findings = validate_store(store)
    store_resolved = store.resolve() if store.exists() else store

    shadow_dirs: list[tuple[str, Path, set[str]]] = [
        ("agy_config", home / ".gemini" / "config" / "skills", set()),
        ("agy_legacy", home / ".gemini" / "skills", set()),
        ("omp_managed", home / ".omp" / "agent" / "managed-skills", set()),
        ("omp_user", home / ".omp" / "agent" / "skills", set()),
        ("omp_legacy", home / ".omp" / "skills", set()),
        ("opencode", home / ".config" / "opencode" / "skills", set()),
        ("pi", home / ".pi" / "agent" / "skills", set()),
        ("codex", home / ".codex" / "skills", {".system"}),
    ]
    shadows: list[str] = []
    for label, sdir, skip_top in shadow_dirs:
        if not sdir.exists() and not sdir.is_symlink():
            continue
        if sdir.is_symlink():
            try:
                if sdir.resolve() == store_resolved:
                    continue
            except OSError:
                pass
            findings.append(
                Finding("error", "SHADOW_SYMLINK", "", str(sdir), 0, f"Unexpected symlink in {label}: {sdir}")
            )
            continue
        skill_hits, broken_hits = _find_shadow_skills(sdir, skip_top=skip_top)
        for bh in broken_hits:
            findings.append(
                Finding("error", "SHADOW_BROKEN_SYMLINK", bh.name, str(bh), 0, f"Broken symlink in shadow dir {label}: {bh}")
            )
        for sh in skill_hits:
            rel = sh.relative_to(sdir)
            shadows.append(f"{label}:{rel}")
            findings.append(
                Finding(
                    "error",
                    "SHADOW_SKILL",
                    sh.name,
                    str(sh),
                    0,
                    f"Shadow skill in {label} ({sh}) can override or diverge from canonical store {store}",
                )
            )

    claude_skills = home / ".claude" / "skills"
    claude_bridge_ok = False
    if claude_skills.is_symlink():
        try:
            if claude_skills.resolve() == store_resolved:
                claude_bridge_ok = True
            else:
                findings.append(
                    Finding(
                        "error",
                        "CLAUDE_BRIDGE",
                        "",
                        str(claude_skills),
                        0,
                        f"~/.claude/skills points to {claude_skills.resolve()}, expected {store_resolved}",
                    )
                )
        except OSError as exc:
            findings.append(Finding("error", "CLAUDE_BRIDGE", "", str(claude_skills), 0, str(exc)))
    else:
        findings.append(
            Finding(
                "error",
                "CLAUDE_BRIDGE",
                "",
                str(claude_skills),
                0,
                f"~/.claude/skills is not a symlink to {store}",
            )
        )

    # External consumer config audit (harness skill paths + hardcoded home paths)
    external_files: list[Path] = [
        home / ".gemini" / "config" / "GEMINI.md",
        home / ".omp" / "agent" / "config.yml",
        home / ".omp" / "agent" / "AGENTS.md",
        home / ".claude" / "CLAUDE.md",
        home / ".codex" / "AGENTS.md",
        home / ".config" / "opencode" / "AGENTS.md",
        home / ".pi" / "agent" / "AGENTS.md",
    ]
    omp_agent = home / ".omp" / "agent"
    if (omp_agent / "agents").is_dir():
        external_files.extend(sorted((omp_agent / "agents").glob("*.md")))
    if omp_agent.is_dir():
        external_files.extend(sorted(omp_agent.glob("*-system-prompt.md")))

    for ef in external_files:
        if not ef.is_file():
            continue
        for lineno, ln in enumerate(ef.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            if IGNORE_LINE_RE.search(ln):
                continue
            m = HARNESS_SKILL_PATH_RE.search(ln)
            if m:
                findings.append(
                    Finding(
                        "error",
                        "CONSUMER_STALE_PATH",
                        "",
                        str(ef),
                        lineno,
                        f"External config references old harness skill path {m.group(0)!r}",
                    )
                )
            mh = HOME_HARDCODE_RE.search(ln)
            if mh:
                findings.append(
                    Finding(
                        "error",
                        "CONSUMER_HARDCODED_HOME",
                        "",
                        str(ef),
                        lineno,
                        f"External config hardcodes user home path {mh.group(0)!r}",
                    )
                )

    hook_path = store / ".git" / "hooks" / "pre-commit"
    hook_ok = hook_path.is_file() and os.access(hook_path, os.X_OK)
    if (store / ".git").exists() and not hook_ok:
        findings.append(
            Finding(
                "warn",
                "HOOK_MISSING",
                "",
                str(hook_path),
                0,
                "Git pre-commit validation hook not installed (run: skills-check install-hook)",
            )
        )

    live_results: dict[str, Any] = {}
    if live:
        live_results = run_live_probes(store, home, set(checked), findings)

    summary = {
        "store": str(store),
        "skills_checked": len(checked),
        "shadows": shadows,
        "claude_bridge_ok": claude_bridge_ok,
        "git_hook_ok": hook_ok,
        "live": live_results,
        "errors": sum(1 for f in findings if f.severity == "error"),
        "warnings": sum(1 for f in findings if f.severity == "warn"),
    }
    return summary, findings


def install_hook(store: Path) -> int:
    git_dir = store / ".git"
    if not git_dir.is_dir():
        print(f"error: {store} is not a git repository (run git init first)", file=sys.stderr)
        return 2
    hook = git_dir / "hooks" / "pre-commit"
    hook.parent.mkdir(parents=True, exist_ok=True)
    hook.write_text(
        "#!/usr/bin/env bash\n"
        "set -euo pipefail\n"
        'REPO_ROOT="$(git rev-parse --show-toplevel)"\n'
        'VALIDATOR="$REPO_ROOT/write-a-skill/scripts/validate-skills.py"\n'
        'if [[ -f "$VALIDATOR" ]]; then\n'
        '  exec python3 -B "$VALIDATOR" validate --store "$REPO_ROOT"\n'
        "fi\n"
        'exec skills-check validate --store "$REPO_ROOT"\n',
        encoding="utf-8",
    )
    hook.chmod(hook.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    print(f"Installed portable executable pre-commit hook at {hook}")
    return 0


def print_findings(findings: list[Finding]) -> None:
    for f in findings:
        loc = f"{f.path}:{f.line}" if f.line else f.path
        print(f"[{f.severity.upper()}] {f.rule} ({f.skill or 'global'}) {loc}: {f.message}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="skills-check",
        description="Cross-harness Agent Skills validator and shadow doctor.",
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_val = sub.add_parser("validate", help="Validate skill frontmatter, depth, artifacts, and portability")
    p_val.add_argument("--store", type=Path, default=None, help="Skills store root (default: $HOME/.agents/skills)")
    p_val.add_argument("--skill", action="append", default=None, help="Validate only named skill(s) (repeatable)")
    p_val.add_argument("--json", action="store_true", help="Emit JSON output")

    p_doc = sub.add_parser("doctor", help="Audit canonical store, shadow dirs, claude symlink, configs, and live harnesses")
    p_doc.add_argument("--store", type=Path, default=None, help="Skills store root (default: $HOME/.agents/skills)")
    p_doc.add_argument("--home", type=Path, default=None, help="Override HOME for isolated testing")
    p_doc.add_argument("--live", action="store_true", help="Run live discovery probes against installed harnesses")
    p_doc.add_argument("--json", action="store_true", help="Emit JSON output")

    p_hook = sub.add_parser("install-hook", help="Install portable git pre-commit validation hook in the skills store")
    p_hook.add_argument("--store", type=Path, default=None, help="Skills store root (default: $HOME/.agents/skills)")

    args = parser.parse_args(argv)
    explicit_home = getattr(args, "home", None) is not None
    home = (args.home if explicit_home else Path.home()).resolve()
    store = (args.store if args.store else default_store(home, explicit_home=explicit_home)).expanduser()

    if args.cmd == "install-hook":
        return install_hook(store)

    if args.cmd == "validate":
        checked, findings = validate_store(store, args.skill)
        errors = sum(1 for f in findings if f.severity == "error")
        if args.json:
            print(
                json.dumps(
                    {
                        "store": str(store),
                        "skills_checked": len(checked),
                        "errors": errors,
                        "findings": [asdict(f) for f in findings],
                    },
                    indent=2,
                    ensure_ascii=False,
                )
            )
        else:
            print_findings(findings)
            status = "PASS" if errors == 0 else "FAIL"
            print(f"{status}: checked {len(checked)} skill(s), {errors} error(s).")
        return 0 if errors == 0 else 1

    if args.cmd == "doctor":
        summary, findings = run_doctor(store, home, live=args.live)
        if args.json:
            print(
                json.dumps(
                    {"summary": summary, "findings": [asdict(f) for f in findings]},
                    indent=2,
                    ensure_ascii=False,
                )
            )
        else:
            print_findings(findings)
            status = "PASS" if summary["errors"] == 0 else "FAIL"
            print(
                f"{status}: store={summary['store']} skills={summary['skills_checked']} "
                f"shadows={len(summary['shadows'])} claude_bridge={summary['claude_bridge_ok']} "
                f"errors={summary['errors']} warnings={summary['warnings']}"
            )
            if summary["live"]:
                print(f"LIVE: {json.dumps(summary['live'], ensure_ascii=False)}")
        return 0 if summary["errors"] == 0 else 1

    return 2


if __name__ == "__main__":
    sys.exit(main())
