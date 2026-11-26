#!/usr/bin/env python3
"""code-guard: fast strict checks on freshly written code files.

Checks only the analyzers that exist on PATH, and by default only the files
that changed in git (staged, unstaged, untracked).

Exit codes:
  0 - clean
  1 - findings
  2 - no clean verdict: nothing to check (no git, no supported files, every
      file outside the language set) or an analyzer gave no verdict (crashed,
      timed out, unusable output)

Usage:
  guard.py [--fix] [--deep] [--dup] [--all] [--json] [--quiet]
           [--root DIR] [--timeout SEC] [--deep-timeout SEC] [--limit N]
           [paths ...]

Fast tier (tens to a few hundred ms on a normal diff): ruff, shellcheck, shfmt,
gofmt, rustfmt, prettier. Deep tier (--deep, compilers and project-wide checks):
golangci-lint, cargo clippy -D warnings, pyright/basedpyright, tsc --noEmit,
eslint --max-warnings 0. --dup adds a jscpd pass-through when jscpd is installed.
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

EXT_LANG = {
    ".py": "python",
    ".pyi": "python",
    ".sh": "shell",
    ".bash": "shell",
    ".ksh": "shell",
    ".go": "go",
    ".rs": "rust",
    ".ts": "jsts",
    ".tsx": "jsts",
    ".mts": "jsts",
    ".cts": "jsts",
    ".js": "jsts",
    ".jsx": "jsts",
    ".mjs": "jsts",
    ".cjs": "jsts",
}

LANG_ORDER = ["python", "shell", "go", "rust", "jsts"]
MAX_FILES = 20000

PRETTIER_CONFIGS = (
    ".prettierrc",
    ".prettierrc.json",
    ".prettierrc.yml",
    ".prettierrc.yaml",
    ".prettierrc.js",
    ".prettierrc.cjs",
    ".prettierrc.mjs",
    "prettier.config.js",
    "prettier.config.cjs",
    "prettier.config.mjs",
    "prettier.config.ts",
)

ESLINT_CONFIGS = (
    "eslint.config.js",
    "eslint.config.mjs",
    "eslint.config.cjs",
    "eslint.config.ts",
    ".eslintrc",
    ".eslintrc.json",
    ".eslintrc.js",
    ".eslintrc.cjs",
    ".eslintrc.yml",
    ".eslintrc.yaml",
)


def which(name: str) -> str | None:
    return shutil.which(name)


def run(cmd, cwd, timeout, stdin_text=None):
    """Return (rc, stdout, stderr, elapsed_ms). A timeout of 0 or less means no limit, as in
    coreutils timeout(1); subprocess would otherwise expire every call immediately. Values beyond
    a day are clamped: a larger one overflows the platform timer and raises instead of waiting."""
    timeout = timeout if timeout and timeout > 0 else None
    if timeout:
        timeout = min(timeout, 86400)
    t0 = time.monotonic()
    try:
        p = subprocess.run(
            cmd,
            cwd=str(cwd),
            capture_output=True,
            text=True,
            errors="replace",
            timeout=timeout,
            input=stdin_text,
        )
        return p.returncode, p.stdout or "", p.stderr or "", int((time.monotonic() - t0) * 1000)
    except FileNotFoundError:
        return 127, "", f"{cmd[0]}: not found", 0
    except subprocess.TimeoutExpired:
        return 124, "", f"timeout after {timeout}s", int((time.monotonic() - t0) * 1000)


def rel(path, root: Path) -> str:
    """Path relative to root. A relative input is resolved against root, not the process cwd:
    tools that echo back the relative argument they were given must not be read as cwd-relative."""
    try:
        p = Path(path)
        if not p.is_absolute():
            p = root / p
        return str(p.resolve().relative_to(root.resolve()))
    except Exception:
        return str(path)


class Ctx:
    def __init__(self, a):
        self.a = a
        self.root: Path = Path.cwd()
        self.fix = a.fix
        self.deep = a.deep
        self.timeout = a.timeout
        self.deep_timeout = a.deep_timeout
        self.limit = a.limit
        self.findings: list[dict] = []
        self.notes: list[str] = []
        self.applied: list[str] = []
        self.tool_errors: list[dict] = []
        self.ran: set[str] = set()

    def finding(self, lang, tool, file, line, col, code, message, fixable=False):
        self.findings.append(
            {
                "lang": lang,
                "tool": tool,
                "file": rel(file, self.root),
                "line": int(line or 0),
                "col": int(col or 0),
                "code": str(code or ""),
                "message": " ".join(str(message or "").split()),
                "fixable": bool(fixable),
            }
        )

    def note(self, text):
        if text not in self.notes:
            self.notes.append(text)

    def tool_error(self, tool, text):
        lines = [ln.strip() for ln in str(text or "").splitlines() if ln.strip()]
        # the first line is often a banner ("Oops! Something went wrong!") or a warning, while this
        # note is the only explanation of exit 2: prefer the line that names the failure
        first = next((ln for ln in lines if re.search(r"^\s*error\b|error:|\bcause:|level=error", ln, re.I)), "")
        if not first:
            first = lines[0] if lines else ""
        self.tool_errors.append({"tool": tool, "error": first or "failed"})
        self.note(f"{tool}: failed ({first or 'see --json'})")


# ---------------------------------------------------------------- discovery


def git_root(start: Path) -> Path | None:
    rc, out, _, _ = run(["git", "rev-parse", "--show-toplevel"], start, 10)
    if rc == 0 and out.strip():
        return Path(out.strip())
    return None


def git_list(root: Path, *args) -> list[str]:
    """NUL-separated and unquoted: without -z git prints non-ASCII and control characters as
    "caf\303\251.ts" or "a\\nb.py", and neither form resolves to a file on disk."""
    rc, out, _, _ = run(["git", *args, "-z"], root, 15)
    if rc != 0:
        return []
    return [name for name in out.split("\0") if name]


def collect_files(ctx: Ctx, a, start: Path):
    if a.paths:
        files: list[Path] = []
        for raw in a.paths:
            p = Path(raw)
            if p.is_dir():
                # a directory argument must not pull in VCS internals: .git/hooks/*.sample are shell
                # scripts nobody wrote as part of this change, and they polluted the counts
                files.extend(q for q in p.rglob("*") if q.is_file() and ".git" not in q.parts)
            elif p.is_file() or p.is_symlink():
                files.append(p)
        files = [f.resolve() for f in files]
        # the same path can arrive twice (a directory plus a file inside it, overlapping globs),
        # and each tool reports every argument it is given: dedup keeps the counts honest
        files = list(dict.fromkeys(files))
        root = Path(a.root).resolve() if a.root else (git_root(files[0].parent) if files else None)
        ctx.root = root or start
        return files

    root = Path(a.root).resolve() if a.root else git_root(start)
    if root is None:
        return None
    ctx.root = root
    if a.all:
        names = set(git_list(root, "ls-files"))
        names.update(git_list(root, "ls-files", "--others", "--exclude-standard"))
        files = [(root / n) for n in sorted(names)]
    else:
        # a repository without commits has no HEAD to diff against: the index holds the whole
        # change, and staged files are not "others", so they would otherwise be invisible
        base = "HEAD"
        if run(["git", "rev-parse", "--verify", "--quiet", "HEAD"], root, 10)[0] != 0:
            base = "--cached"
        # --relative: git prints diff paths relative to the repository root even when invoked in a
        # subdirectory, and joining those onto a --root subtree produced paths that do not exist
        names = set(git_list(root, "diff", "--name-only", "--relative", "--diff-filter=d", base))
        names.update(git_list(root, "ls-files", "--others", "--exclude-standard"))
        files = [(root / n) for n in sorted(names)]
    # a broken symlink has no content but is still a changed path: dropping it here made the file
    # vanish from the report, so the analyzers are allowed to say what they cannot read
    return [f for f in files if f.exists() or f.is_symlink()][:MAX_FILES]


def supports(path: Path) -> str | None:
    return EXT_LANG.get(path.suffix.lower())


# ---------------------------------------------------------------- python


def check_python(ctx: Ctx, files: list[Path]):
    if not which("ruff"):
        ctx.note("python: ruff not found (install: uv tool install ruff)")
        return
    ctx.ran.add("ruff")
    args = [str(f) for f in files]
    if ctx.fix:
        rc, _, err, _ = run(["ruff", "check", "--fix", "--force-exclude", *args], ctx.root, ctx.timeout)
        rc2, _, _, _ = run(["ruff", "format", *args], ctx.root, ctx.timeout)
        if rc in (0, 1) or rc2 in (0, 1):
            ctx.applied.append("ruff check --fix, ruff format")
    rc, out, err, _ = run(
        ["ruff", "check", "--force-exclude", "--output-format=concise", *args], ctx.root, ctx.timeout
    )
    if rc == 127:
        ctx.tool_error("ruff", err)
        return
    hits = 0
    for line in out.splitlines():
        m = re.match(r"^(.+?):(\d+):(\d+): (\S+) (.*)$", line)
        if m:
            f, ln, col, code, msg = m.groups()
            ctx.finding("python", "ruff", f, ln, col, code, msg, fixable="[*]" in msg)
            hits += 1
        elif line.strip() and rc not in (0, 1):
            ctx.note(f"ruff: {line.strip()}")
    if rc not in (0, 1) and not hits:
        ctx.tool_error("ruff", err or out or f"exit {rc}")
    rc, out, err, _ = run(["ruff", "format", "--check", *args], ctx.root, ctx.timeout)
    fmt = 0
    for line in (out + err).splitlines():
        m = re.match(r"^Would reformat: (.+)$", line.strip())
        if m:
            ctx.finding("python", "ruff-format", m.group(1), 0, 0, "FMT", "would reformat", fixable=True)
            fmt += 1
    if rc not in (0, 1) and not fmt:
        ctx.tool_error("ruff-format", err or out or f"exit {rc}")
    if not ctx.deep:
        return
    checker = which("basedpyright") or which("pyright")
    if not checker:
        ctx.note("python(deep): pyright/basedpyright not found")
        return
    ctx.ran.add(Path(checker).name)
    rc, out, err, _ = run([checker, "--outputjson", *args], ctx.root, ctx.deep_timeout)
    try:
        data = json.loads(out)
    except Exception:
        ctx.tool_error(Path(checker).name, err or out)
        return
    for d in data.get("generalDiagnostics", []):
        rng = (d.get("range") or {}).get("start") or {}
        sev = d.get("severity", "")
        code = d.get("rule") or sev or "type"
        ctx.finding(
            "python", Path(checker).name, d.get("file", ""),
            int(rng.get("line", 0)) + 1, int(rng.get("character", 0)) + 1,
            code, d.get("message", ""),
        )


# ---------------------------------------------------------------- shell


def check_shell(ctx: Ctx, files: list[Path]):
    # relative paths keep shellcheck -f diff applicable with git apply
    args = [rel(f, ctx.root) for f in files]
    if which("shellcheck"):
        ctx.ran.add("shellcheck")
        if ctx.fix:
            rc, diff, _, _ = run(["shellcheck", "-f", "diff", *args], ctx.root, ctx.timeout)
            if diff.strip():
                rcg, _, errg, _ = run(
                    ["git", "apply", "--whitespace=nowarn", "-"], ctx.root, ctx.timeout, stdin_text=diff
                )
                if rcg == 0:
                    ctx.applied.append("shellcheck autofix (git apply)")
                elif "not a git repository" not in errg:
                    ctx.note(f"shellcheck autofix: git apply failed ({errg.strip()[:120]})")
        rc, out, err, _ = run(
            ["shellcheck", "--severity=style", "--enable=all", "--external-sources", "--format=json1", *args],
            ctx.root,
            ctx.timeout,
        )
        if rc == 127:
            ctx.tool_error("shellcheck", err)
        else:
            try:
                data = json.loads(out)
                for c in data.get("comments", []):
                    code = str(c.get("code", ""))
                    if code.isdigit():
                        code = f"SC{code}"
                    ctx.finding(
                        "shell", "shellcheck", c.get("file", ""), c.get("line", 0), c.get("column", 0),
                        code, c.get("message", ""),
                    )
            except Exception:
                # an unparseable report means shellcheck produced no verdict
                if rc != 0 or out.strip():
                    ctx.tool_error("shellcheck", err or out or f"exit {rc}")
    else:
        ctx.note("shell: shellcheck not found (install: pacman -S shellcheck)")
    if which("shfmt"):
        ctx.ran.add("shfmt")
        if ctx.fix:
            run(["shfmt", "-w", *args], ctx.root, ctx.timeout)
            ctx.applied.append("shfmt -w")
        rc, out, err, _ = run(["shfmt", "-l", *args], ctx.root, ctx.timeout)
        for line in out.splitlines():
            if line.strip():
                ctx.finding("shell", "shfmt", line.strip(), 0, 0, "FMT", "needs formatting", fixable=True)
        if rc != 0:
            # shfmt writes "file:line:col: message" to stderr for files it cannot parse
            hits = 0
            for line in err.splitlines():
                m = re.match(r"^(.+?):(\d+):(\d+): (.*)$", line.strip())
                if m:
                    f, ln, col, msg = m.groups()
                    ctx.finding("shell", "shfmt", f, ln, col, "ERR", msg)
                    hits += 1
            if not hits and not out.strip():
                # rc=1 also carries the ordinary "-l" listing, so a non-zero exit alone means nothing:
                # only a run with neither a listing nor a diagnostic produced no verdict
                ctx.tool_error("shfmt", err or f"exit {rc}")


# ---------------------------------------------------------------- go


def go_module_dirs(files: list[Path], root: Path):
    mods: dict[Path, set[Path]] = {}
    for f in files:
        d = f.parent
        while True:
            if (d / "go.mod").exists():
                mods.setdefault(d, set()).add(f.parent)
                break
            if d == root or d.parent == d:
                break
            d = d.parent
    return mods


def check_go(ctx: Ctx, files: list[Path]):
    args = [str(f) for f in files]
    if which("gofmt"):
        ctx.ran.add("gofmt")
        if ctx.fix:
            run(["gofmt", "-w", *args], ctx.root, ctx.timeout)
            ctx.applied.append("gofmt -w")
        rc, out, err, _ = run(["gofmt", "-l", *args], ctx.root, ctx.timeout)
        for line in out.splitlines():
            if line.strip():
                ctx.finding("go", "gofmt", line.strip(), 0, 0, "FMT", "needs formatting", fixable=True)
        if rc != 0:
            # gofmt exits 2 and writes "file:line:col: message" to stderr for files it cannot parse
            hits = 0
            for line in err.splitlines():
                m = re.match(r"^(.+?):(\d+):(\d+): (.*)$", line.strip())
                if m:
                    f, ln, col, msg = m.groups()
                    ctx.finding("go", "gofmt", f, ln, col, "ERR", msg)
                    hits += 1
            if not hits:
                ctx.tool_error("gofmt", err or f"exit {rc}")
    else:
        ctx.note("go: gofmt not found")

    if not ctx.deep:
        return
    if not which("golangci-lint") or not which("go"):
        ctx.note("go(deep): golangci-lint/go not found")
        return
    mods = go_module_dirs(files, ctx.root)
    if not mods:
        ctx.note("go(deep): no go.mod above the changed files, golangci-lint skipped")
        return
    rc, out, _, _ = run(["golangci-lint", "--version"], ctx.root, 15)
    m = re.search(r"has version v?(\d+)", out or "")
    major = int(m.group(1)) if m else 1
    json_flag = ["--output.json.path=stdout"] if major >= 2 else ["--out-format", "json"]
    for mod, pkg_dirs in mods.items():
        patterns = []
        for pd in sorted(pkg_dirs):
            try:
                r = pd.relative_to(mod)
                patterns.append("./..." if str(r) == "." else f"./{r.as_posix()}/...")
            except ValueError:
                patterns.append("./...")
        ctx.ran.add("golangci-lint")
        rc, out, err, _ = run(
            ["golangci-lint", "run", *json_flag, *sorted(set(patterns))], mod, ctx.deep_timeout
        )
        if rc == 127:
            ctx.tool_error("golangci-lint", err)
            continue
        try:
            data = json.loads(out)
        except Exception:
            # empty stdout with a clean exit is the "no issues" report; anything else is a failed run
            if rc != 0:
                ctx.tool_error("golangci-lint", err or out or f"exit {rc}")
            continue
        for it in data.get("Issues") or []:
            pos = it.get("Pos") or {}
            fname = pos.get("Filename", "")
            if fname and not Path(fname).is_absolute():
                # golangci-lint runs with cwd=<module dir> and reports module-relative paths
                fname = str(mod / fname)
            ctx.finding(
                "go", "golangci-lint", fname, pos.get("Line", 0), pos.get("Column", 0),
                it.get("FromLinter", ""), it.get("Text", ""),
            )


# ---------------------------------------------------------------- rust


def rust_edition(path: Path, root: Path) -> str | None:
    d = path.parent
    while True:
        cargo = d / "Cargo.toml"
        if cargo.exists():
            try:
                m = re.search(r'^\s*edition\s*=\s*"(\d{4})"', cargo.read_text(errors="ignore"), re.M)
            except OSError:
                m = None
            return m.group(1) if m else None
        if d == root or d.parent == d:
            return None
        d = d.parent


def check_rust(ctx: Ctx, files: list[Path]):
    if not which("rustfmt"):
        ctx.note("rust: rustfmt not found")
        return
    ctx.ran.add("rustfmt")
    for f in files:
        ed = rust_edition(f, ctx.root)
        base = ["rustfmt", "--quiet"] + (["--edition", ed] if ed else [])
        rc, _, err, _ = run([*base, "--check", str(f)], ctx.root, ctx.timeout)
        if rc == 0:
            continue
        if rc in (124, 127):
            # a timed-out or missing rustfmt is not a formatting difference; trying to write after
            # the check expired would only time out again
            ctx.tool_error("rustfmt", err)
            continue
        if ctx.fix:
            run([*base, str(f)], ctx.root, ctx.timeout)
            ctx.applied.append("rustfmt")
            rc, _, err, _ = run([*base, "--check", str(f)], ctx.root, ctx.timeout)
            if rc == 0:
                continue
        if "error" in err.lower():
            first = next((l for l in err.splitlines() if l.strip()), "rustfmt failed")
            ctx.finding("rust", "rustfmt", f, 0, 0, "ERR", first.strip())
        else:
            ctx.finding("rust", "rustfmt", f, 0, 0, "FMT", "needs formatting", fixable=True)

    if not ctx.deep:
        return
    crate = None
    for f in files:
        d = f.parent
        while True:
            if (d / "Cargo.toml").exists():
                crate = d
                break
            if d == ctx.root or d.parent == d:
                break
            d = d.parent
        if crate:
            break
    if not crate or not which("cargo"):
        ctx.note("rust(deep): no Cargo.toml above the changed files, clippy skipped")
        return
    ctx.ran.add("clippy")
    rc, out, err, _ = run(
        ["cargo", "clippy", "--quiet", "--message-format=short", "--", "-D", "warnings"],
        crate,
        ctx.deep_timeout,
    )
    if rc == 127:
        ctx.tool_error("clippy", err)
        return
    for line in (out + err).splitlines():
        m = re.match(r"^(.+?):(\d+):(\d+): (?:error|warning)(\[[^\]]+\])?: (.*)$", line)
        if m:
            f, ln, col, code, msg = m.groups()
            if not Path(f).is_absolute():
                # cargo runs with cwd=<crate dir> and reports crate-relative paths
                f = str(crate / f)
            ctx.finding("rust", "clippy", f, ln, col, code or "clippy", msg)
    if rc != 0 and not any(x["tool"] == "clippy" for x in ctx.findings):
        ctx.tool_error("clippy", err or out or f"exit {rc}")


# ---------------------------------------------------------------- js/ts


def walk_up(d: Path, root: Path):
    cur = d
    while True:
        yield cur
        if cur == root or cur.parent == cur:
            return
        cur = cur.parent


def has_prettier_config(root: Path, files: list[Path]) -> bool:
    for f in files:
        for d in walk_up(f.parent, root):
            if any((d / n).exists() for n in PRETTIER_CONFIGS):
                return True
            pj = d / "package.json"
            if pj.exists():
                try:
                    if re.search(r'"prettier"\s*:', pj.read_text(errors="ignore")):
                        return True
                except OSError:
                    pass
    return False


def has_eslint_config(root: Path) -> bool:
    if any((root / n).exists() for n in ESLINT_CONFIGS):
        return True
    pj = root / "package.json"
    if pj.exists():
        try:
            if re.search(r'"eslintConfig"\s*:', pj.read_text(errors="ignore")):
                return True
        except OSError:
            pass
    return False


def node_bin(root: Path, name: str) -> str | None:
    p = root / "node_modules" / ".bin" / name
    return str(p) if p.exists() else None


def check_jsts(ctx: Ctx, files: list[Path]):
    args = [str(f) for f in files]
    if which("prettier"):
        if has_prettier_config(ctx.root, files):
            ctx.ran.add("prettier")
            if ctx.fix:
                run(["prettier", "--write", *args], ctx.root, ctx.timeout)
                ctx.applied.append("prettier --write")
            rc, out, err, _ = run(["prettier", "--check", *args], ctx.root, ctx.timeout)
            errors = 0
            for line in (out + err).splitlines():
                # "[warn] file" needs formatting; "[error] file: message" means prettier could not read it
                m = re.match(r"^\[(warn|error)\]\s+(.+)$", line.strip())
                if not m:
                    continue
                level, rest = m.groups()
                if level == "error":
                    path, _, message = rest.partition(":")
                    path, message = path.strip(), message.strip()
                    if message and (Path(path).exists() or (ctx.root / path).exists()):
                        ctx.finding("jsts", "prettier", path, 0, 0, "ERR", message)
                        errors += 1
                    continue
                candidate = rest.strip()
                if candidate.lower().startswith("code style issues"):
                    continue
                if not (Path(candidate).exists() or (ctx.root / candidate).exists()):
                    continue
                ctx.finding("jsts", "prettier", candidate, 0, 0, "FMT", "check failed", fixable=True)
            if rc not in (0, 1) and not errors:
                ctx.tool_error("prettier", err or out or f"exit {rc}")
        else:
            ctx.note("jsts: prettier skipped (no prettier config found)")
    else:
        ctx.note("jsts: prettier not found")

    if not ctx.deep:
        return

    tsc = node_bin(ctx.root, "tsc") or which("tsc")
    if tsc is None and which("npx"):
        tsc_cmd = ["npx", "--no-install", "tsc"]
    elif tsc:
        tsc_cmd = [tsc]
    else:
        tsc_cmd = None
    if tsc_cmd and (ctx.root / "tsconfig.json").exists():
        ctx.ran.add("tsc")
        rc, out, err, _ = run([*tsc_cmd, "--noEmit"], ctx.root, ctx.deep_timeout)
        hits = 0
        load_errors: list[str] = []
        for line in (out + err).splitlines():
            m = re.match(r"^(.+?)\((\d+),(\d+)\): error (TS\d+): (.+)$", line)
            if m:
                f, ln, col, code, msg = m.groups()
                if f.lower().endswith(".json"):
                    # tsc aborted on the project itself (dangling "references", bad rootDir): no
                    # source file was type-checked, so this is no verdict, not a finding
                    load_errors.append(f"{f}:{ln} {code} {msg}")
                    continue
                ctx.finding("jsts", "tsc", f, ln, col, code, msg)
                hits += 1
        if load_errors and not hits:
            ctx.tool_error("tsc", load_errors[0])
        elif load_errors:
            # a broken project config next to real findings: the findings are a verdict, but the
            # config error must not vanish from the report
            extra = f" (+{len(load_errors) - 1} more)" if len(load_errors) > 1 else ""
            ctx.note(f"tsc: {load_errors[0]}{extra}")
        elif rc not in (0,) and hits == 0:
            ctx.tool_error("tsc", err or out or f"exit {rc}")
    elif tsc_cmd:
        ctx.note("jsts: tsconfig.json not found, tsc skipped")
    else:
        ctx.note("jsts(deep): tsc/npx not found")

    eslint = node_bin(ctx.root, "eslint")
    if eslint is None and which("npx"):
        eslint_cmd = ["npx", "--no-install", "eslint"]
    elif eslint:
        eslint_cmd = [eslint]
    else:
        eslint_cmd = None
    if eslint_cmd and has_eslint_config(ctx.root):
        ctx.ran.add("eslint")
        rc, out, err, _ = run(
            [*eslint_cmd, "--format", "json", "--max-warnings", "0", *args], ctx.root, ctx.deep_timeout
        )
        try:
            data = json.loads(out)
        except Exception:
            data = None
        if isinstance(data, list):
            for entry in data:
                for msg in entry.get("messages") or []:
                    ctx.finding(
                        "jsts", "eslint", entry.get("filePath", ""), msg.get("line", 0), msg.get("column", 0),
                        msg.get("ruleId") or "eslint", msg.get("message", ""),
                    )
        elif rc != 0 or out.strip():
            ctx.tool_error("eslint", err or out or f"exit {rc}")
    elif eslint_cmd:
        ctx.note("jsts: no eslint config found, eslint skipped")
    else:
        ctx.note("jsts(deep): eslint/npx not found")


# ---------------------------------------------------------------- duplication


def check_dup(ctx: Ctx, files: list[Path]):
    if not which("jscpd"):
        ctx.note("dup: jscpd not found (install: npm i -g jscpd / cargo install jscpd)")
        return
    ctx.ran.add("jscpd")
    rc, out, err, _ = run(
        ["jscpd", "--reporters", "ai", "--min-lines", "8", *[str(f) for f in files]],
        ctx.root,
        ctx.deep_timeout,
    )
    body = (out + err).strip()
    if rc in (124, 127) or (rc != 0 and not body):
        # a timeout, a vanished binary, or a non-zero exit with no report at all: no verdict
        ctx.tool_error("jscpd", err or f"exit {rc}")
        return
    if not body:
        return
    for line in body.splitlines()[:20]:
        if line.strip():
            ctx.note(f"jscpd: {line.strip()}")


# ---------------------------------------------------------------- render


def render_text(ctx: Ctx, nfiles: int, elapsed_ms: int, start: Path):
    mode = "fix" if ctx.fix else "check"
    if ctx.deep:
        mode += "+deep"
    print(f"code-guard: {nfiles} file(s) | root={ctx.root} | {elapsed_ms}ms | {mode}")
    for s in ctx.applied:
        # a fixer can exit "ok" and still fail to write (read-only file, git apply conflict): the
        # line says what ran, never that it landed - the findings list reports what is left
        print(f"autofix ran: {s}")
    groups: dict[tuple[str, str], list[dict]] = {}
    for f in ctx.findings:
        groups.setdefault((f["lang"], f["tool"]), []).append(f)
    for lang in LANG_ORDER:
        for (lg, tool), items in groups.items():
            if lg != lang:
                continue
            items.sort(key=lambda x: (x["file"], x["line"], x["col"]))
            fixable = sum(1 for x in items if x["fixable"])
            extra = f" ({fixable} fixable)" if fixable else ""
            print(f"[{lg}] {tool}: {len(items)} finding(s){extra}")
            for x in items[: ctx.limit]:
                loc = x["file"]
                if x["line"]:
                    loc += f":{x['line']}"
                    if x["col"]:
                        loc += f":{x['col']}"
                print(f"  {loc} {x['code']} {x['message']}".rstrip())
            if len(items) > ctx.limit:
                print(f"  ... +{len(items) - ctx.limit} more")
    for n in ctx.notes:
        print(f"note: {n}")
    total = len(ctx.findings)
    if total:
        print(f"summary: {total} finding(s)")
    elif ctx.ran and not ctx.tool_errors:
        print("summary: clean")
    else:
        print("summary: no verdict (see notes)")


def render_json(ctx: Ctx, files: list[Path], elapsed_ms: int):
    payload = {
        "root": str(ctx.root),
        "files": [rel(f, ctx.root) for f in files],
        "duration_ms": elapsed_ms,
        "deep": ctx.deep,
        "fix": ctx.fix,
        "findings": ctx.findings,
        "notes": ctx.notes,
        "applied": ctx.applied,
        "tool_errors": ctx.tool_errors,
        "ok": not ctx.findings and not ctx.tool_errors,
    }
    print(json.dumps(payload, ensure_ascii=False, indent=1))


# ---------------------------------------------------------------- main


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="guard.py", description="fast strict checks on freshly written files")
    p.add_argument("paths", nargs="*", help="files or dirs; default: changed files from git")
    p.add_argument("--fix", action="store_true", help="apply safe autofixes before reporting")
    p.add_argument("--deep", action="store_true", help="add compile-based checks (clippy, golangci-lint, tsc, pyright, eslint)")
    p.add_argument("--dup", action="store_true", help="add a jscpd duplication pass when jscpd is installed")
    p.add_argument("--all", action="store_true", help="check all tracked files instead of the git diff")
    p.add_argument("--json", action="store_true", help="machine-readable output")
    p.add_argument("--quiet", action="store_true", help="print nothing, exit code only")
    p.add_argument("--root", help="project root (default: git toplevel)")
    p.add_argument("--timeout", type=int, default=90, help="per fast-tool timeout in seconds (0 or less = no limit)")
    p.add_argument("--deep-timeout", type=int, default=420, help="per deep-tool timeout in seconds (0 or less = no limit)")
    p.add_argument("--limit", type=int, default=25, help="max findings printed per tool")
    a = p.parse_args(argv)
    if a.root and not Path(a.root).is_dir():
        # every analyzer runs with cwd=root: a missing or file-valued root crashes them
        p.error(f"--root is not a directory: {a.root}")

    start = Path.cwd()
    ctx = Ctx(a)
    t0 = time.monotonic()

    files = collect_files(ctx, a, start)
    if files is None:
        if not a.quiet:
            print("code-guard: not a git repository; pass explicit paths or --root", file=sys.stderr)
        return 2

    by_lang: dict[str, list[Path]] = {}
    for f in files:
        lang = supports(f)
        if lang:
            by_lang.setdefault(lang, []).append(f)
    if not by_lang:
        if not a.quiet:
            print(f"code-guard: no supported code files in {len(files)} target(s)", file=sys.stderr)
        return 2

    if "python" in by_lang:
        check_python(ctx, by_lang["python"])
    if "shell" in by_lang:
        check_shell(ctx, by_lang["shell"])
    if "go" in by_lang:
        check_go(ctx, by_lang["go"])
    if "rust" in by_lang:
        check_rust(ctx, by_lang["rust"])
    if "jsts" in by_lang:
        check_jsts(ctx, by_lang["jsts"])
    if a.dup:
        check_dup(ctx, [f for lang_files in by_lang.values() for f in lang_files])

    elapsed = int((time.monotonic() - t0) * 1000)
    checked_files = [f for lang_files in by_lang.values() for f in lang_files]
    if len(files) > len(checked_files):
        # a changed file no analyzer covers must not disappear silently: the exit code only
        # speaks about the files that were checked. Extensions are summarised, names are not,
        # so the line stays bounded and the decisive extension cannot hide behind a cut list.
        labels: dict[str, int] = {}
        dirs: list[str] = []
        for f in files:
            if supports(f) is not None:
                continue
            if f.is_dir():
                # a dirty submodule (or a directory symlink) is a path, not a file
                dirs.append(rel(f, ctx.root))
                continue
            key = f.suffix or f.name
            labels[key] = labels.get(key, 0) + 1
        if labels:
            ranked = sorted(labels.items(), key=lambda kv: (-kv[1], kv[0]))
            shown = ", ".join(f"{k} x{v}" if v > 1 else k for k, v in ranked[:8])
            if len(ranked) > 8:
                shown += f", +{len(ranked) - 8} more"
            ctx.note(f"{sum(labels.values())} file(s) outside the analyzer set: {shown}")
        if dirs:
            shown = ", ".join(dirs[:4]) + (f", +{len(dirs) - 4} more" if len(dirs) > 4 else "")
            ctx.note(f"{len(dirs)} changed submodule/directory path(s), contents not walked: {shown}")

    if a.quiet:
        return 1 if ctx.findings else (0 if ctx.ran and not ctx.tool_errors else 2)
    if a.json:
        render_json(ctx, checked_files, elapsed)
    else:
        render_text(ctx, len(checked_files), elapsed, start)

    if ctx.findings:
        return 1
    if not ctx.ran or ctx.tool_errors:
        # a tool that failed produced no verdict, so the diff is not verified
        if not a.json:
            print("code-guard: nothing verified - no analyzer ran, or a tool failed (see notes)", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
