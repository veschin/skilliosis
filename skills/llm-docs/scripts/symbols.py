"""Extract named declarations from pinned text without executing source code."""

import argparse
import ast
import json
import platform
import shutil
import subprocess
import sys
from pathlib import Path, PurePosixPath

from lsp_symbols import KINDS, lsp_symbols

_EXTENSIONS = {
    "python": {".py", ".pyi"},
    "ruby": {".rb", ".rake", ".gemspec", ".ru"},
    "typescript": {".ts", ".tsx", ".mts", ".cts", ".js", ".jsx", ".mjs", ".cjs"},
}
_RUBY_FILES = {"Gemfile", "Rakefile"}
PARSER_BACKENDS = {
    "python": "python-ast",
    "ruby": "ruby-ripper",
    "typescript": "typescript-ast",
}
_PARSERS = {backend: language for language, backend in PARSER_BACKENDS.items()}
_SERVERS = {
    "pyright": ("python", ("pyright-langserver", "--stdio")),
    "java-lsp": ("java", ("java-language-server",)),
}
DEFAULT_LSP = "pyright"


def matches(language: str, path: str) -> bool:
    name = PurePosixPath(path)
    return name.suffix in _EXTENSIONS.get(language, ()) or (
        language == "ruby" and name.name in _RUBY_FILES
    )


def _python_symbols(files: dict[str, str]) -> list[tuple[str, str, str, int]]:
    declarations: list[tuple[str, str, str, int]] = []

    def visit(node: ast.AST, scope: str = "", in_class: bool = False) -> None:
        if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            kind = (
                "class"
                if isinstance(node, ast.ClassDef)
                else "method"
                if in_class
                else "function"
            )
            scope = f"{scope}.{node.name}" if scope else node.name
            declarations.append((kind, scope, path, node.lineno))
            in_class = isinstance(node, ast.ClassDef)
        for child in ast.iter_child_nodes(node):
            visit(child, scope, in_class)

    for path, text in sorted(files.items()):
        try:
            tree = ast.parse(text, filename=path)
        except SyntaxError as exc:
            raise ValueError(
                f"{path}:{exc.lineno}: Python syntax error: {exc.msg}"
            ) from exc
        visit(tree)
    return declarations


def _native_symbols(language: str, files: dict[str, str]):
    scripts = Path(__file__).resolve().parent
    if language == "ruby":
        command = ["ruby", str(scripts / "symbols.rb")]
    else:
        command = ["node", str(scripts / "symbols.cjs")]
        tsc = shutil.which("tsc")
        if tsc:
            compiler = Path(tsc).resolve().parent.parent / "lib" / "typescript.js"
            if compiler.is_file():
                command.append(str(compiler))

    try:
        result = subprocess.run(
            command,
            input=json.dumps(files),
            encoding="utf-8",
            capture_output=True,
            check=False,
        )
    except OSError as exc:
        raise ValueError(
            f"{language} parser could not start ({command[0]}): {exc}"
        ) from exc
    if result.returncode:
        detail = result.stderr.strip() or f"exit status {result.returncode}"
        raise ValueError(f"{language} parser: {detail}")
    response = json.loads(result.stdout)
    return f"{language} {response['version']}", response["declarations"]


def symbol_tree(backend, files):
    if backend not in _SERVERS:
        raise ValueError(f"unsupported document-symbol backend: {backend!r}")
    language, command = _SERVERS[backend]
    return lsp_symbols(files, command, language)


def _lsp_rows(file, nodes, prefix=""):
    for node in nodes:
        name = prefix + node["name"]
        location = node["selectionRange"]
        kind = KINDS.get(node["kind"], "symbol")
        yield kind, name, file, location["start"]["line"] + 1
        yield from _lsp_rows(file, node.get("children", ()), name + ".")


def analyze(backend, files):
    """Return analyzer identity and distinct (kind, name, path, line) rows."""
    if (
        not isinstance(files, dict)
        or not files
        or any(not path or not isinstance(text, str) for path, text in files.items())
    ):
        raise ValueError(
            "expected a nonempty JSON object mapping file names to source text"
        )
    if backend in _PARSERS:
        language = _PARSERS[backend]
        if language == "python":
            analyzer = f"python {platform.python_version()}"
            declarations = _python_symbols(files)
        else:
            analyzer, declarations = _native_symbols(language, files)
        rows = sorted({tuple(row) for row in declarations})
    else:
        trees = symbol_tree(backend, files)
        rows = sorted(
            {row for file, nodes in trees.items() for row in _lsp_rows(file, nodes)}
        )
        analyzer = _SERVERS[backend][1][0]
    return analyzer, rows


def collect(backend, files):
    analyzer, rows = analyze(backend, files)
    return {
        "backend": backend,
        "analyzer": analyzer,
        "symbols": [
            {"kind": kind, "name": name, "file": file, "line": line}
            for kind, name, file, line in rows
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--backend", choices=sorted(_PARSERS.keys() | _SERVERS.keys()), required=True
    )
    args = parser.parse_args()
    try:
        files = json.load(sys.stdin)
        print(json.dumps(collect(args.backend, files), ensure_ascii=False))
    except (
        ValueError,
        OSError,
        KeyError,
        TypeError,
        subprocess.SubprocessError,
    ) as error:
        print(f"symbols: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
