"""Validate and replay the evidence under one llm-docs root."""

import argparse
import ast
import functools
import hashlib
import json
import os
import re
import runpy
import shutil
import subprocess
import sys
import tempfile
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from html.parser import HTMLParser
from pathlib import Path, PurePosixPath
from urllib.error import HTTPError, URLError
from urllib.parse import unquote, urlsplit
from urllib.request import Request, urlopen

from lsp_symbols import selected_symbols, symbol_lines
from symbols import DEFAULT_LSP, PARSER_BACKENDS, analyze, matches, symbol_tree

HERE = Path(__file__).resolve().parent
REGION = re.compile(
    r"^<!-- llm-docs: ([\w.-]+) -->\n(.*?)^<!-- /llm-docs -->$", re.M | re.S
)
SPEC = re.compile(r"\d\d_.+\.md$")
EDITORIAL = {"00_index.md", "90_lessons.md"}
HASH = re.compile(r"[0-9a-f]{40}|[0-9a-f]{64}")


def _unique_fields(pairs):
    fields = {}
    for key, value in pairs:
        if key in fields:
            raise ValueError(f"duplicate JSON key {key!r}")
        fields[key] = value
    return fields


def run(argv, *, data=None, timeout=60):
    call = subprocess.run(
        argv, input=data, capture_output=True, timeout=timeout, check=False
    )
    if call.returncode:
        raise ValueError(
            f"{Path(argv[0]).name}: {call.stderr.decode(errors='replace').strip()}"
        )
    return call.stdout


def git(repo, *args, data=None):
    return run(["git", "-C", str(repo), *args], data=data)


def path_key(path):
    if not isinstance(path, str) or "\0" in path or "\\" in path:
        raise ValueError(f"invalid repository path {path!r}")
    key = PurePosixPath(path)
    if key.is_absolute() or ".." in key.parts:
        raise ValueError(f"invalid repository path {path!r}")
    return str(key)


def prefixes(paths):
    if not isinstance(paths, list) or not paths:
        raise ValueError("paths must be a nonempty list")
    return tuple(map(path_key, paths))


def inside(path, paths):
    while True:
        if path in paths or "." in paths:
            return True
        path, slash, _ = path.rpartition("/")
        if not slash:
            return False


@functools.lru_cache(maxsize=None)
def tree(repo, revision):
    result = {}
    for entry in git(repo, "ls-tree", "-rz", "--full-tree", revision).split(b"\0")[:-1]:
        info, name = entry.split(b"\t", 1)
        mode, _, oid = info.split()
        result[os.fsdecode(name)] = (mode, oid)
    return result


def module(root, item, *, against_head=False, drift_only=False):
    name, spec = item
    repo = Path(
        os.fsdecode(
            git((root / spec["repo"]).resolve(), "rev-parse", "--show-toplevel").rstrip(
                b"\n"
            )
        )
    )
    revision = (
        git(
            repo,
            "rev-parse",
            "--verify",
            "--end-of-options",
            ("HEAD" if against_head else spec["revision"]) + "^{commit}",
        )
        .decode()
        .strip()
    )
    reviewed = spec["reviewed"]
    if not isinstance(reviewed, str) or not HASH.fullmatch(reviewed):
        raise ValueError(f"{name}: reviewed must be a full Git commit ID")
    if not isinstance(spec.get("exclude", {}), dict):
        raise ValueError(f"{name}: exclude must map paths to reasons")
    paths = set(prefixes(spec["paths"]))
    excluded = {
        path_key(path)
        for path, reason in spec.get("exclude", {}).items()
        if isinstance(reason, str) and reason.strip()
    }
    if len(excluded) != len(spec.get("exclude", {})) or any(
        not inside(path, paths) for path in excluded
    ):
        raise ValueError(f"{name}: exclusions need a reason and must be in scope")
    if drift_only:
        return name, repo, revision, reviewed, {}, {}, set(), paths, excluded
    current = tree(repo, revision)
    baseline = current if revision == reviewed else tree(repo, reviewed)
    tracked = {
        path for path in current if inside(path, paths) and not inside(path, excluded)
    }
    if not tracked and not any(inside(path, paths) for path in baseline):
        raise ValueError(f"{name}: no tracked paths in scope")
    return name, repo, revision, reviewed, current, baseline, tracked, paths, excluded


def blobs(repo, ids):
    ids = sorted(ids)
    pack = run(
        ["git", "-C", str(repo), "cat-file", "--batch"], data=b"\n".join(ids) + b"\n"
    )
    offset = 0
    result = {}
    for expected in ids:
        end = pack.index(b"\n", offset)
        oid, kind, size = pack[offset:end].split()
        if oid != expected or kind != b"blob":
            raise ValueError(f"unexpected Git object {oid!r}")
        offset = end + int(size) + 2
        result[expected] = pack[end + 1 : offset - 1]
    return repo, result


def changes(data):
    name, repo, rev, base, _, _, _, paths, excluded = data
    if rev == base:
        return []
    parts = iter(
        git(
            repo,
            "--literal-pathspecs",
            "diff",
            "--name-status",
            "--no-ext-diff",
            "-z",
            "-M",
            base,
            rev,
            "--",
            *sorted(paths),
        ).split(b"\0")[:-1]
    )
    result = []
    for code in parts:
        path = os.fsdecode(next(parts))
        if code.startswith(b"R"):
            target = os.fsdecode(next(parts))
            if not (inside(path, excluded) and inside(target, excluded)):
                result.append((path, target, f"{name}: renamed {path} -> {target}"))
        elif not inside(path, excluded):
            label = {b"A": "added", b"D": "deleted"}.get(code, "changed")
            result.append((path, path, f"{name}: {label} {path}"))
    return result


class HtmlTargets(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = set()
        self.anchors = set()

    def handle_starttag(self, tag, attrs):
        for key, value in attrs:
            if value and (key == "id" or (key == "name" and tag == "a")):
                self.anchors.add(value)
            elif value and key in {"href", "src"}:
                self.links.add(value)


def markdown(texts, *, quotes=False):
    if not texts:
        return {}
    segments = []
    for path, text in texts.items():
        fence = "~" * max(
            3, 1 + max((len(m[0]) for m in re.finditer(r"~{3,}", text)), default=0)
        )
        tag = "quotes" if quotes else "todo" if path.name == "TODO.md" else None
        attributes = f" {{.{tag}}}" if tag else ""
        segments.append(f"{fence}{attributes}\n{text}\n{fence}\n")
    command = [
        "pandoc",
        "-f",
        "markdown",
        "-t",
        "json",
        "--lua-filter",
        str(HERE / "markdown.lua"),
    ]
    parsed = json.loads(run(command, data="\n".join(segments).encode()))["blocks"]
    if len(parsed) != len(texts):
        raise ValueError("Markdown batch did not return one result per file")
    output = {}
    for path, block in zip(texts, parsed, strict=True):
        links, anchors = set(), set()
        task_issues = []
        cited_blocks = []
        html = HtmlTargets()
        for node in block["c"][1]:
            data, tag = node["c"][1], node["c"][0][1][0]
            if tag == "link":
                links.add(data)
            elif tag == "anchor":
                anchors.add(data)
            elif tag == "task-issue":
                task_issues.append(data)
            elif tag == "quote":
                headings, raw, text = json.loads(data)
                anchor = HtmlTargets()
                anchor.feed(raw)
                cited_blocks.append((headings, anchor.anchors, text))
            else:
                html.feed(data)
        output[path] = (
            links | html.links,
            anchors | html.anchors,
            task_issues,
            cited_blocks,
        )
    return output


def external(url, enabled):
    if not enabled:
        return "external unchecked"
    parts = urlsplit(url)
    if parts.username is not None or parts.password is not None:
        return "external URL embeds credentials"
    try:
        request = Request(url, method="GET" if parts.fragment else "HEAD")
        try:
            response = urlopen(request, timeout=8)
        except HTTPError as exc:
            if exc.code not in {405, 501}:
                raise
            response = urlopen(Request(url, headers={"Range": "bytes=0-0"}), timeout=8)
        with response:
            if parts.fragment:
                if response.headers.get_content_type() not in {
                    "text/html",
                    "application/xhtml+xml",
                }:
                    return "external anchor unchecked (not HTML)"
                parser = HtmlTargets()
                body = response.read(4_000_001)
                if len(body) > 4_000_000:
                    return "external anchor unchecked (response exceeds limit)"
                parser.feed(
                    body.decode(
                        response.headers.get_content_charset() or "utf-8",
                        errors="replace",
                    )
                )
                if unquote(parts.fragment) not in parser.anchors:
                    return "external anchor not found"
    except HTTPError as exc:
        return f"external {'broken' if exc.code in {404, 410} else 'unavailable'} (HTTP {exc.code})"
    except (URLError, OSError, ValueError) as exc:
        return f"external unavailable ({exc})"
    return None


def age_signals(data, days, threshold):
    name, repo, revision, _, _, _, tracked, paths, _ = data
    remaining = set(tracked)
    result = []
    log = git(
        repo,
        "--literal-pathspecs",
        "log",
        "--format=%x00%ct%x00",
        "--name-only",
        "-z",
        revision,
        "--",
        *sorted(paths),
    )
    fields = iter(log.split(b"\0")[:-1])
    stamp = None
    for field in fields:
        if not remaining:
            break
        if not field:
            stamp = int(next(fields))
            next(fields)
            field = next(fields).removeprefix(b"\n")
        path = os.fsdecode(field)
        if path in remaining:
            remaining.remove(path)
            if stamp is not None and stamp < threshold:
                result.append(
                    f"{name}: no change for at least {days} days: {path} (rev {revision}, last commit Unix time {stamp}, cutoff {int(threshold)})"
                )
    return result


def symbol_paths(item, source):
    _, _, _, _, _, baseline, _, paths, excluded = source
    roots = set(prefixes(item["paths"])) if "paths" in item else paths
    if any(not inside(path, paths) for path in roots):
        raise ValueError("symbol paths outside the module")
    return {
        path: oid
        for path, (mode, oid) in baseline.items()
        if mode in {b"100644", b"100755"}
        and inside(path, roots)
        and not inside(path, excluded)
        and matches(item["language"], path)
    }


def quote_input(item, sources):
    name, repo, _, _, _, baseline, _, paths, excluded = sources[item["module"]]
    path = path_key(item["file"])
    if not inside(path, paths) or inside(path, excluded):
        raise ValueError(f"{name}:{path}: citation outside module scope")
    mode, oid = baseline[path]
    if mode not in {b"100644", b"100755"}:
        raise ValueError(f"{name}:{path}: citation target is not a regular file")
    return name, repo, path, oid


def quote(item, sources, contents):
    name, repo, path, oid = quote_input(item, sources)
    if {"lines", "start", "end"} & item.keys():
        raise ValueError("quote expects exact text, not positions")
    fragment = item.get("text")
    if not isinstance(fragment, str) or not fragment.strip() or fragment.endswith("\n"):
        raise ValueError("quote text must be nonempty without a trailing LF")
    text = contents[repo][oid].decode("utf-8").replace("\r\n", "\n")
    # Lookahead also detects overlapping copies of a multiline quote.
    hits = re.finditer(rf"(?m)^(?={re.escape(fragment)}$)", text)
    first = next(hits, None)
    if first is None:
        raise ValueError(f"quote not found: {name}:{path}")
    if next(hits, None) is not None:
        raise ValueError(f"quote is ambiguous: {name}:{path}")
    start = text.count("\n", 0, first.start()) + 1
    end = start + fragment.count("\n")
    return f"{name}@{sources[name][3]}:{path}:{start}-{end}"


def attested_blob(check, sources, contents, trust):
    if trust is None:
        raise ValueError(
            "artifact replay needs a trusted artifact registry (--artifact-trust)"
        )
    name, repo, path, oid = quote_input(check, sources)
    data = contents[repo][oid]
    digest = hashlib.sha256(data).hexdigest()
    registered = trust.get(name, {})
    if not isinstance(registered, dict) or path not in registered:
        raise ValueError(f"{name}:{path}: no human attestation")
    if registered[path] != digest:
        raise ValueError(f"{name}:{path}: artifact bytes differ from attested version")
    return name, path, data, digest


def artifact(check, sources, contents, trust):
    name, path, data, digest = attested_blob(check, sources, contents, trust)
    phrase = check["phrase"]
    if not isinstance(phrase, str) or not phrase.strip() or phrase.strip() != phrase:
        raise ValueError("phrase must be nonempty without surrounding whitespace")
    start = r"(?<!\w)" if re.match(r"\w", phrase[0]) else ""
    end = r"(?!\w)" if re.match(r"\w", phrase[-1]) else ""
    text = data.decode("utf-8")
    hits = re.finditer(f"{start}(?={re.escape(phrase)}{end})", text)
    first = next(hits, None)
    if first is None:
        raise ValueError("phrase not found")
    if next(hits, None) is not None:
        raise ValueError("phrase is ambiguous")
    line = text.count("\n", 0, first.start()) + 1
    return f"{code(f'{name}@{sources[name][3]}:{path}:{line}')} (SHA-256: {code(digest)}).\n\n{fenced(phrase)}"


def behavior_argv(item, checks):
    if checks is None:
        raise ValueError("behavior replay needs a trusted check registry (--checks)")
    argv = checks[item["check"]]
    if (
        not isinstance(argv, list)
        or not argv
        or not all(isinstance(arg, str) for arg in argv)
    ):
        raise ValueError("trusted check must be a nonempty argument list")
    return argv


def behavior_snapshot(repo, reviewed, directory):
    archive = git(repo, "archive", "--format=tar", reviewed)
    run(["tar", "-xf", "-", "-C", directory], data=archive)
    return directory


def behavior(item, reviewed, argv, sandbox, snapshot):
    directory, error = snapshot.result()
    if error is not None:
        raise ValueError(error)
    bindings = []
    for path in ("/usr", "/bin", "/lib", "/lib64"):
        if Path(path).is_symlink():
            bindings += ["--symlink", os.readlink(path), path]
        elif Path(path).is_dir():
            bindings += ["--ro-bind", path, path]
    cmd = [
        sandbox,
        "--unshare-all",
        "--die-with-parent",
        "--new-session",
        "--clearenv",
        *bindings,
        "--setenv",
        "PATH",
        "/usr/bin:/bin",
        "--setenv",
        "HOME",
        "/tmp",
        "--setenv",
        "PYTHONDONTWRITEBYTECODE",
        "1",
        "--dev",
        "/dev",
        "--proc",
        "/proc",
        "--tmpfs",
        "/tmp",
        "--ro-bind",
        directory,
        "/src",
        "--chdir",
        "/src",
        "--",
        *argv,
    ]
    result = subprocess.run(cmd, capture_output=True, timeout=30, check=False)
    if (
        result.returncode != item.get("exit", 0)
        or result.stdout.decode("utf-8") != item["stdout"]
    ):
        raise ValueError(
            f"behavior output differs (exit {result.returncode}): {result.stderr.decode(errors='replace').strip()}"
        )
    digest = hashlib.sha256(
        json.dumps(argv, separators=(",", ":")).encode()
    ).hexdigest()
    return f"Check: {code(item['check'])} at {code(reviewed)} (argv SHA-256: {code(digest)}, exit {result.returncode}).\n\n{fenced(item['stdout'])}"


def code(value):
    fence = "`" * (1 + max((len(m[0]) for m in re.finditer(r"`+", value)), default=0))
    return f"{fence} {value} {fence}"


def fenced(value, language="text"):
    fence = "~" * max(
        3, 1 + max((len(m[0]) for m in re.finditer(r"~{3,}", value)), default=0)
    )
    body = value if value.endswith("\n") else value + "\n"
    return f"{fence}{language}\n{body}{fence}"


def section(key, body):
    return f'<!-- llm-docs: {key} -->\n<a id="evidence-{key}"></a>\n\n{body}\n<!-- /llm-docs -->'


def unregistered_prose(text):
    rest = REGION.sub(lambda m: "\n" * m[0].count("\n"), text)
    rest = re.sub(
        r"\A---\n.*?\n---(?=\n|$)",
        lambda m: "\n" * m[0].count("\n"),
        rest,
        count=1,
        flags=re.S,
    )
    return next(
        (
            number
            for number, line in enumerate(rest.splitlines(), 1)
            if line.strip() and not re.fullmatch(r"#{1,6} \S.*", line)
        ),
        None,
    )


def safe(job, *args):
    try:
        return job(*args), None
    except (
        OSError,
        ValueError,
        KeyError,
        TypeError,
        subprocess.SubprocessError,
        SyntaxError,
    ) as exc:
        return None, str(exc)


def declaration_batch(group, paths, contents):
    repo, _, language = group
    analyzer, declarations = analyze(
        PARSER_BACKENDS[language],
        {path: contents[repo][oid].decode("utf-8") for path, oid in paths.items()},
    )
    rows = defaultdict(list)
    for row in declarations:
        rows[row[2]].append(row)
    return analyzer, rows


def declaration_section(check, data, paths, parsed):
    value, error = parsed.result()
    if error is not None:
        raise ValueError(error)
    assert value is not None
    version, by_path = value
    if check.get("tool", version) != version:
        raise ValueError(f"requires {check['tool']}; found {version}")
    rows = sorted(row for path in paths for row in by_path.get(path, ()))
    return "\n".join(
        [
            f"Analyzer: {code(version)}.",
            "",
            *(
                f"- {code(kind)} {code(name)} - {code(f'{data[0]}@{data[3]}:{path}:{line}')}"
                for kind, name, path, line in rows
            ),
        ]
    )


def replay_block(check, locator, body):
    selector = {key: check[key] for key in sorted(check)}
    return f"{fenced(json.dumps(selector, ensure_ascii=False), 'evidence')}\n\n{code(locator)}\n\n{body}"


def replay_lsp(check, data, path, parsed):
    tree, error = parsed.result()
    if error is not None:
        raise ValueError(error)
    assert tree is not None
    nodes = selected_symbols(tree[path], check.get("symbol"))
    backend = check.get("backend", DEFAULT_LSP)
    rows = list(symbol_lines(nodes, legacy="backend" not in check))
    if not rows:
        raise ValueError(f"{path}: LSP did not return matching declarations")
    if check["kind"] == "symbol":
        rows = rows[:1]
    return replay_block(
        check,
        f"{data[0]}@{data[3]}:{path}",
        f"Analyzer: `{backend}/documentSymbol`.\n\n" + fenced("\n".join(rows)),
    )


def ast_calls(check, sources, contents):
    name, repo, path, oid = quote_input(check, sources)
    text = contents[repo][oid].decode("utf-8")
    functions = [
        node
        for node in ast.parse(text, filename=path).body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        and node.name == check["function"]
    ]
    if len(functions) != 1:
        raise ValueError("expected one matching top-level Python function")
    loops = []
    for loop in functions[0].body:
        if not isinstance(loop, ast.For):
            continue
        targets = (
            loop.target.elts if isinstance(loop.target, ast.Tuple) else [loop.target]
        )
        if not targets or not isinstance(targets[0], ast.Name):
            continue
        first_arg = targets[0].id
        for node in loop.body:
            call = node.value if isinstance(node, (ast.Expr, ast.Assign)) else None
            if (
                isinstance(call, ast.Call)
                and ast.unparse(call.func) == check["call"]
                and call.args
                and isinstance(call.args[0], ast.Name)
                and call.args[0].id == first_arg
            ):
                loops.append((loop, node, len(targets)))
    if len(loops) != 1:
        raise ValueError("expected one matching Python call loop")
    loop, statement, arity = loops[0]
    if not isinstance(loop.iter, (ast.List, ast.Tuple)):
        raise ValueError("AST call loop expects a literal list or tuple")
    values = []
    for item in loop.iter.elts:
        if isinstance(loop.target, ast.Tuple):
            if not isinstance(item, (ast.List, ast.Tuple)) or len(item.elts) != arity:
                raise ValueError("AST call loop expects rows matching the loop target")
            item = item.elts[0]
        if not isinstance(item, ast.Constant) or not isinstance(item.value, str):
            raise ValueError("AST call loop expects literal string arguments")
        values.append(item.value)
    if values != check["values"]:
        raise ValueError(f"AST call values differ: {values!r}")
    iterable = ast.get_source_segment(text, loop.iter)
    registration = ast.get_source_segment(text, statement)
    locator = f"{name}@{sources[name][3]}:{path}:{loop.lineno}-{statement.end_lineno}"
    return replay_block(check, locator, fenced(f"{iterable}\n{registration}", "python"))


def markdown_quote(check, sources, contents, trust):
    name, path, data, _ = attested_blob(check, sources, contents, trust)
    if PurePosixPath(path).suffix.lower() != ".md":
        raise ValueError("Markdown quote expects a Markdown file")
    key = Path(path)
    _, _, _, blocks = markdown({key: data.decode("utf-8")}, quotes=True)[key]
    anchor = check["anchor"]
    matches_ = [(headings, text) for headings, ids, text in blocks if anchor in ids]
    if len(matches_) > 1:
        raise ValueError("Markdown quote anchor is ambiguous")
    if not matches_ or matches_[0][0] != check["headings"]:
        raise ValueError("Markdown quote not found under the selected headings")
    text = matches_[0][1]
    if text != check["text"]:
        raise ValueError("Markdown quote differs")
    return replay_block(
        check, f"{name}@{sources[name][3]}:{path}#{anchor}", fenced(text)
    )


def replay(check, sources, contents, trust):
    match check["kind"]:
        case "ast-call-loop":
            return ast_calls(check, sources, contents)
        case "markdown-quote":
            return markdown_quote(check, sources, contents, trust)
        case "quote":
            return replay_block(
                check, quote(check, sources, contents), fenced(check["text"])
            )
        case "artifact":
            body = artifact(check, sources, contents, trust)
            return f"{fenced(json.dumps(check, sort_keys=True, ensure_ascii=False), 'evidence')}\n\n{body}"
        case "edge":
            anchors = check["anchors"]
            if (
                len(anchors) < 2
                or anchors[0]["module"] != check["from"]
                or anchors[-1]["module"] != check["to"]
            ):
                raise ValueError("source and target must be the first and last anchors")
            points = [quote(item, sources, contents) for item in anchors]
            return "\n\n".join(
                [
                    code(f"{check['from']} -> {check['to']}"),
                    *(
                        f"{code(point)}\n\n{fenced(item['text'])}"
                        for point, item in zip(points, anchors, strict=True)
                    ),
                ]
            )
        case other:
            raise ValueError(f"unknown evidence kind {other!r}")


def chain(check, evidence, valid):
    keys = check["edges"]
    if not isinstance(keys, list) or len(keys) < 2:
        raise ValueError("a path needs at least two edges")
    hops = []
    for key in keys:
        edge = evidence[key]
        if edge["kind"] != "edge" or key not in valid:
            raise ValueError(f"invalid edge {key}")
        if not hops:
            hops.append(edge["from"])
        if edge["from"] != hops[-1]:
            raise ValueError(f"disconnected edge {key}")
        hops.append(edge["to"])
    return f"{code(' -> '.join(hops))}\n\n" + "\n".join(
        f"- {code(key)}" for key in keys
    )


def legacy_structure(texts, root, links):
    issues = []
    index = root / "00_index.md"
    if index not in texts:
        issues.append("00_index.md missing")
    else:
        indexed = {
            (root / unquote(urlsplit(target).path)).resolve()
            for target in links[index][0]
            if not urlsplit(target).scheme
        }
        for doc in texts:
            if doc.parent == root and doc != index and doc not in indexed:
                issues.append(f"{doc.name} not listed in 00_index.md")
    for path, text in texts.items():
        if path.name == "PRD.md" and not re.search(
            r"^Status: (?:DRAFT|FROZEN \d{4}-\d{2}-\d{2})$", text, re.M
        ):
            issues.append(f"{path.relative_to(root)}: invalid PRD status")
        if path.name == "TODO.md":
            issues.extend(
                f"{path.relative_to(root)}: {issue}" for issue in links[path][2]
            )
    return issues


def check_links(texts, root, pool, allow_external, links):
    issues = legacy_structure(texts, root, links)
    outside = {}
    pending = defaultdict(list)
    urls = defaultdict(list)
    for path, (targets, _, _, _) in links.items():
        doc = str(path.relative_to(root))
        for link in targets:
            url = urlsplit(link)
            if url.scheme in {"http", "https"}:
                urls[link].append(doc)
            elif not url.scheme and not url.netloc:
                dest = (path.parent / unquote(url.path)).resolve() if url.path else path
                if not dest.exists():
                    issues.append(f"{doc}: broken link {link}")
                elif url.fragment:
                    if (
                        dest not in links
                        and dest.suffix.lower() == ".md"
                        and dest.is_file()
                    ):
                        if dest not in outside:
                            outside[dest] = dest.read_text(encoding="utf-8")
                    pending[dest].append((doc, link, unquote(url.fragment)))
            elif url.scheme not in {"mailto", "tel"}:
                issues.append(f"{doc}: unsupported link {link}")
    links.update(markdown(outside))
    for dest, targets in pending.items():
        for doc, link, anchor in targets:
            line = re.fullmatch(r"L([1-9]\d*)(?:-L?([1-9]\d*))?", anchor)
            if dest in links and anchor in links[dest][1]:
                continue
            if line and dest.is_file():
                body = texts[dest] if dest in texts else dest.read_bytes()
                length = len(body.splitlines())
                if 1 <= int(line[1]) <= int(line[2] or line[1]) <= length:
                    continue
            issues.append(f"{doc}: broken anchor {link}")
    tasks = {url: pool.submit(external, url, allow_external) for url in urls}
    for url, task in tasks.items():
        reason = task.result()
        if reason:
            issues += [f"{doc}: {reason}: {url}" for doc in urls[url]]
    return issues


def load_registry(path, root, sources, name):
    if path is None:
        return None
    path = path.resolve()
    if path.is_relative_to(root) or any(
        path.is_relative_to(data[1]) for data in sources.values()
    ):
        raise ValueError(
            f"{name} registry must be outside documentation and source repositories"
        )
    registry = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(registry, dict):
        raise ValueError(f"trusted {name} registry must be a JSON object")
    return registry


def drift_issues(sources, documents, pool):
    issues = []
    for data, delta in zip(
        sources.values(), pool.map(changes, sources.values()), strict=True
    ):
        name, _, revision, reviewed, _, _, _, module_paths, excluded = data
        if revision == reviewed:
            continue
        for before, after, message in delta:
            paths = {path for path in (before, after) if not inside(path, excluded)}
            review = []
            after_covered = False
            for doc, spec in documents.items():
                covers = tuple(map(path_key, spec["covers"].get(name, ())))
                covered = any(inside(path, covers) for path in paths)
                after_covered |= inside(after, covers)
                evidence = spec["evidence"]
                affected = set()
                for key, check in evidence.items():
                    kind = check["kind"]
                    if kind == "edge":
                        if any(
                            anchor["module"] == name
                            and path_key(anchor["file"]) in paths
                            for anchor in check["anchors"]
                        ):
                            affected.add(key)
                    elif check.get("module") == name and (
                        kind == "behavior"
                        or ("file" in check and path_key(check["file"]) in paths)
                        or (
                            kind == "symbols"
                            and any(
                                inside(
                                    path,
                                    prefixes(check["paths"])
                                    if "paths" in check
                                    else module_paths,
                                )
                                and matches(check["language"], path)
                                for path in paths
                            )
                        )
                    ):
                        affected.add(key)
                if not covered and not affected:
                    continue
                affected.update(
                    key
                    for key, check in evidence.items()
                    if check["kind"] == "path" and affected.intersection(check["edges"])
                )
                claims = sorted(
                    key
                    for key, claim in spec.get("claims", {}).items()
                    if affected.intersection(claim["evidence"])
                )
                details = []
                if affected:
                    details.append("evidence: " + ", ".join(sorted(affected)))
                if claims:
                    details.append("claims: " + ", ".join(claims))
                review.append(
                    doc + (" [" + "; ".join(details) + "]" if details else "")
                )
            actions = ["review " + "; ".join(sorted(review))] if review else []
            if (
                after in paths
                and not after_covered
                and not message.startswith(f"{name}: deleted ")
            ):
                actions.append("update verify.json coverage or record an exclusion")
            issues.append(
                f"{message}: "
                + ("; ".join(actions) or "check verify.json scope (no document)")
            )
    return issues


def _repository_issues(root, sources):
    repo = Path(os.fsdecode(git(root, "rev-parse", "--show-toplevel").rstrip(b"\n")))
    docs = {root.relative_to(repo).as_posix()}
    if "." in docs:
        raise ValueError("documentation root must be a subdirectory of the repository")
    head = git(repo, "rev-parse", "HEAD").decode().strip()
    current = tree(repo, head)
    remaining = {path for path in current if not inside(path, docs)}
    issues = []
    for data in sources.values():
        name, source_repo, _, reviewed, _, baseline, _, paths, excluded = data
        if source_repo != repo:
            continue
        remaining = {path for path in remaining if not inside(path, paths)}
        if reviewed == head:
            continue
        for path in current.keys() | baseline.keys():
            if (
                inside(path, paths)
                and not inside(path, docs)
                and not inside(path, excluded)
                and current.get(path) != baseline.get(path)
            ):
                issues.append(f"{name}: reviewed source differs at HEAD: {path}")
    issues.extend(
        f"repository-wide: outside declared scope: {path}" for path in remaining
    )
    return issues


def _requires_claims(doc, repository_wide):
    parts = PurePosixPath(doc).parts
    name = parts[-1]
    return name not in EDITORIAL and (
        SPEC.fullmatch(name) is not None
        or (
            repository_wide
            and name not in {"PRD.md", "ROADMAP.md", "TODO.md", "handoff.md"}
            and parts[0] != "devlog"
        )
    )


def _reference_issues(root, texts, links):
    references = {
        path
        for path in texts
        if _requires_claims(path.relative_to(root).as_posix(), True)
    }
    if not references:
        return ["repository-wide: no reference pages"]
    index = root / "00_index.md"
    if index not in texts:
        return []  # The link check already reports the missing index.
    seen = {index}
    pending = [index]
    while pending:
        path = pending.pop()
        for target in links[path][0]:
            url = urlsplit(target)
            if url.scheme or url.netloc or not url.path:
                continue
            dest = (path.parent / unquote(url.path)).resolve()
            if dest in texts and dest not in seen:
                seen.add(dest)
                pending.append(dest)
    return [
        f"{path.relative_to(root)}: not reachable from 00_index.md"
        for path in references - seen
    ]


def _link_tasks(texts, pool, jobs):
    items = list(texts.items())
    # Pandoc parses a batch per process; small projects pay one startup.
    chunks = min(jobs, (len(items) + 63) // 64) or 1
    width = (len(items) + chunks - 1) // chunks or 1
    return [
        pool.submit(markdown, dict(items[i : i + width]))
        for i in range(0, len(items), width)
    ]


def validate(root, config, args, pool, cleanup):
    sources = {
        data[0]: data
        for data in pool.map(
            functools.partial(
                module, root, against_head=args.against_head, drift_only=args.drift_only
            ),
            config["modules"].items(),
        )
    }
    if not sources:
        raise ValueError("declare at least one module in verify.json")
    documents = config["documents"]
    issues = drift_issues(sources, documents, pool)
    if args.drift_only:
        return issues, [], {}
    if args.repository_wide:
        issues += _repository_issues(root, sources)
    texts = {
        path: path.read_text(encoding="utf-8")
        for path in root.rglob("*.md")
        if path.is_file() and not path.is_symlink()
    }
    links_tasks = [] if args.render else _link_tasks(texts, pool, args.jobs)
    leads = []
    needed = defaultdict(set)
    batches = defaultdict(dict)
    lsp_paths = defaultdict(dict)
    lsp_queries = {}
    queries = {}
    covered = defaultdict(set)
    registry = load_registry(args.checks, root, sources, "check")
    trust = load_registry(args.artifact_trust, root, sources, "artifact")
    for doc, spec in documents.items():
        if doc != path_key(doc) or root / doc not in texts:
            issues.append(f"missing document {doc}")
            continue
        for name, paths in spec["covers"].items():
            declared = set(prefixes(paths))
            data = sources[name]
            if any(not inside(path, data[7]) for path in declared):
                issues.append(f"{doc}: cover outside module {name}")
            covered[name].update(declared)
        for key, check in spec["evidence"].items():
            try:
                if not re.fullmatch(r"[\w.-]+", key):
                    raise ValueError("invalid evidence ID")
                if check["kind"] == "symbols":
                    data = sources[check["module"]]
                    paths = symbol_paths(check, data)
                    if not paths:
                        raise ValueError("no eligible source files for symbol query")
                    group = (data[1], data[3], check["language"])
                    queries[doc, key] = (group, paths)
                    batches[group].update(paths)
                    needed[data[1]].update(paths.values())
                elif check["kind"] in {"symbol", "symbol-tree"}:
                    name, repo, path, oid = quote_input(check, sources)
                    if check["kind"] == "symbol" and not check.get("symbol"):
                        raise ValueError("symbol evidence needs a qualified name")
                    group = (repo, sources[name][3], check.get("backend", DEFAULT_LSP))
                    lsp_queries[doc, key] = (group, path)
                    lsp_paths[group][path] = oid
                    needed[repo].add(oid)
                elif check["kind"] in {
                    "quote",
                    "edge",
                    "artifact",
                    "ast-call-loop",
                    "markdown-quote",
                }:
                    for item in (
                        check["anchors"] if check["kind"] == "edge" else [check]
                    ):
                        _, repo, _, oid = quote_input(item, sources)
                        needed[repo].add(oid)
            except (KeyError, TypeError, ValueError) as exc:
                issues.append(f"{doc}:{key}: {exc}")
    contents = dict(
        pool.map(
            lambda item: blobs(*item),
            ((repo, ids) for repo, ids in needed.items() if ids),
        )
    )
    readers = {
        group: pool.submit(safe, declaration_batch, group, paths, contents)
        for group, paths in batches.items()
    }
    lsp_readers = {
        group: pool.submit(
            safe,
            symbol_tree,
            group[2],
            {
                path: contents[group[0]][oid].decode("utf-8")
                for path, oid in paths.items()
            },
        )
        for group, paths in lsp_paths.items()
    }
    per_doc = {}
    jobs = {}
    snapshots = {}
    for doc, spec in documents.items():
        if root / doc not in texts:
            continue
        for key, check in spec["evidence"].items():
            if (doc, key) in queries:
                group, paths = queries[doc, key]
                jobs[doc, key] = pool.submit(
                    safe,
                    declaration_section,
                    check,
                    sources[check["module"]],
                    paths,
                    readers[group],
                )
            elif (doc, key) in lsp_queries:
                group, path = lsp_queries[doc, key]
                jobs[doc, key] = pool.submit(
                    safe,
                    replay_lsp,
                    check,
                    sources[check["module"]],
                    path,
                    lsp_readers[group],
                )
            elif check["kind"] == "behavior":
                try:
                    argv = behavior_argv(check, registry)
                    sandbox = shutil.which("bwrap")
                    if sandbox is None:
                        raise ValueError("isolated behavior replay needs bwrap")
                    _, repo, _, reviewed, *_ = sources[check["module"]]
                except (KeyError, TypeError, ValueError) as exc:
                    issues.append(f"{doc}:{key}: {exc}")
                    continue
                target = (repo, reviewed)
                if target not in snapshots:
                    directory = cleanup.enter_context(
                        tempfile.TemporaryDirectory(prefix="llm-docs-")
                    )
                    snapshots[target] = pool.submit(
                        safe, behavior_snapshot, repo, reviewed, directory
                    )
                jobs[doc, key] = pool.submit(
                    safe, behavior, check, reviewed, argv, sandbox, snapshots[target]
                )
            elif check["kind"] not in {"path", "symbols", "symbol", "symbol-tree"}:
                jobs[doc, key] = pool.submit(
                    safe, replay, check, sources, contents, trust
                )
    if args.older_than is not None:
        threshold = time.time() - args.older_than * 86400
        ages = [
            pool.submit(age_signals, data, args.older_than, threshold)
            for data in sources.values()
        ]
    else:
        ages = []
    for path in texts:
        doc = path.relative_to(root).as_posix()
        if _requires_claims(doc, args.repository_wide) and doc not in documents:
            issues.append(f"{doc}: no coverage/evidence registration")
        for key in re.findall(r"^<!-- llm-docs: ([\w.-]+) -->$", texts[path], re.M):
            spec = documents.get(doc, {})
            if key not in spec.get("evidence", {}) and (
                key not in spec.get("claims", {})
                or spec["claims"][key].get("kind") == "hypothesis"
            ):
                issues.append(f"{doc}:{key}: unknown generated section")
    for name, data in sources.items():
        for path in data[6]:
            if not inside(path, covered[name]):
                issues.append(f"{name}: uncovered {path}")
    for job in ages:
        leads.extend(job.result())
    for doc, spec in documents.items():
        path = root / doc
        if path not in texts:
            continue
        evidence = spec["evidence"]
        sections = {}
        per_doc[doc] = sections
        valid = set()
        for key in sorted(evidence):
            if (doc, key) not in jobs:
                continue
            output, error = jobs[doc, key].result()
            if error is not None:
                issues.append(f"{doc}:{key}: {error}")
            else:
                valid.add(key)
                if output is not None:
                    sections[key] = section(key, output)
        for key, item in sorted(evidence.items()):
            if item["kind"] == "path":
                output, error = safe(chain, item, evidence, valid)
                if error is not None:
                    issues.append(f"{doc}:{key}: {error}")
                else:
                    sections[key] = section(key, output)
        has_fact = False
        for key, claim in sorted(spec.get("claims", {}).items()):
            refs = claim.get("evidence")
            kind = claim.get("kind", "fact")
            text = claim.get("text")
            if (
                key in evidence
                or not re.fullmatch(r"[\w.-]+", key)
                or kind not in {"fact", "hypothesis"}
                or not isinstance(text, str)
                or not text.strip()
                or "\n" in text
                or "\r" in text
                or not isinstance(refs, list)
                or not refs
                or any(
                    not isinstance(ref, str)
                    or ref not in evidence
                    or ref not in sections
                    for ref in refs
                )
            ):
                issues.append(f"{doc}:{key}: claim needs replayed evidence")
            elif kind == "hypothesis":
                leads.append(
                    f"{doc}:{key}: {text}\n" + "\n".join(sections[ref] for ref in refs)
                )
            else:
                citations = ", ".join(f"[{ref}](#evidence-{ref})" for ref in refs)
                sections[key] = section(key, f"{text}\n\nEvidence: {citations}.")
                has_fact = True
        checked_spec = _requires_claims(doc, args.repository_wide)
        if checked_spec and not has_fact:
            issues.append(f"{doc}: no factual claim with replayed evidence")
        generated = defaultdict(list)
        for match_ in REGION.finditer(texts[path]):
            generated[match_[1]].append(match_[0])
        if not args.render:
            if checked_spec:
                line = unregistered_prose(texts[path])
                if line is not None:
                    issues.append(f"{doc}:{line}: prose outside generated claims")
            for key, block in sections.items():
                if generated[key] != [block]:
                    issues.append(
                        f"{doc}:{key}: generated section differs (use --render)"
                    )
    if args.render:
        if issues:
            return issues, leads, per_doc
        for doc, blocks in per_doc.items():
            path = root / doc
            missing = dict(blocks)
            preview = REGION.sub(lambda m: missing.pop(m[1], m[0]), texts[path])
            if missing:
                preview = "\n\n".join([preview.rstrip(), *missing.values()]) + "\n"
            texts[path] = preview
        links_tasks = _link_tasks(texts, pool, args.jobs)
    parsed = {
        path: item for task in links_tasks for path, item in task.result().items()
    }
    issues += check_links(texts, root, pool, args.external_links, parsed)
    if args.repository_wide:
        issues += _reference_issues(root, texts, parsed)
    return issues, leads, per_doc


def positive(value):
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError("must be positive")
    return number


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root", type=Path, help="documentation directory containing verify.json"
    )
    parser.add_argument("--jobs", type=positive, default=min(8, os.cpu_count() or 1))
    parser.add_argument(
        "--render",
        action="store_true",
        help="emit generated sections as JSON without writing files",
    )
    parser.add_argument(
        "--drift-only",
        action="store_true",
        help="report committed source changes and review targets without replaying evidence",
    )
    parser.add_argument(
        "--repository-wide",
        action="store_true",
        help="require scope for tracked paths at HEAD and evidence for all reference pages",
    )
    parser.add_argument(
        "--against-head",
        action="store_true",
        help="compare each module against its local HEAD instead of its configured revision (drift only)",
    )
    parser.add_argument(
        "--external-links",
        action="store_true",
        help="allow HTTP(S) requests for external links",
    )
    parser.add_argument(
        "--checks",
        type=Path,
        help="trusted registry of isolated behavior check arguments",
    )
    parser.add_argument(
        "--artifact-trust",
        type=Path,
        help="operator-owned artifact checksums outside the source repositories",
    )
    parser.add_argument(
        "--older-than",
        type=positive,
        metavar="DAYS",
        help="report old changes as leads only",
    )
    args = parser.parse_args()
    if args.against_head and not args.drift_only:
        parser.error("--against-head requires --drift-only")
    if args.repository_wide and (args.render or args.drift_only):
        parser.error(
            "--repository-wide requires full validation, not --render or --drift-only"
        )
    if args.drift_only and (args.render or args.older_than or args.external_links):
        parser.error(
            "--drift-only cannot be combined with --render, --older-than or --external-links"
        )
    report = sys.stderr if args.render else sys.stdout
    try:
        if shutil.which("git") is None:
            raise ValueError(
                "missing Git; install it from https://git-scm.com/downloads"
            )
        runpy.run_path(str(HERE / "run-limited.py"))["ensure_scope"](
            [sys.executable, "-B", __file__, *sys.argv[1:]]
        )
        if args.root is None:
            repo = Path(
                os.fsdecode(
                    git(Path.cwd(), "rev-parse", "--show-toplevel").rstrip(b"\n")
                )
            )
            args.root = repo / "docs/llm"
        root = args.root.resolve()
        config = json.loads(
            (root / "verify.json").read_text(encoding="utf-8"),
            object_pairs_hook=_unique_fields,
        )
        with ExitStack() as cleanup, ThreadPoolExecutor(max_workers=args.jobs) as pool:
            issues, leads, sections = validate(root, config, args, pool, cleanup)
    except (
        OSError,
        ValueError,
        KeyError,
        TypeError,
        subprocess.SubprocessError,
    ) as exc:
        print(f"ERROR: {exc}", file=report)
        return 1
    for issue in sorted(set(issues)):
        print(f"ERROR: {issue}", file=report)
    for lead in sorted(set(leads)):
        print(f"LEAD: {lead}", file=report)
    if args.drift_only:
        print(
            f"drift: {len(set(issues))} finding(s); evidence replay skipped",
            file=report,
        )
    elif args.render and not issues:
        print(json.dumps(sections, sort_keys=True, ensure_ascii=False, indent=2))
    else:
        print(
            f"validate: {len(set(issues))} error(s), {len(set(leads))} lead(s)",
            file=report,
        )
    return int(bool(issues))


if __name__ == "__main__":
    sys.exit(main())
