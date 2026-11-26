"""Collect LSP document symbols in an isolated temporary workspace."""

import asyncio
import json
import os
import re
import signal
import tempfile
from pathlib import Path

KINDS = {
    5: "class",
    6: "method",
    7: "property",
    8: "field",
    9: "constructor",
    10: "enum",
    11: "interface",
    12: "function",
    13: "variable",
    14: "constant",
    22: "enum-member",
    23: "struct",
    26: "type-parameter",
}


def document_tree(symbols):
    if not symbols or "location" not in symbols[0]:
        return symbols

    def position(point):
        return point["line"], point["character"]

    roots = []
    open_nodes = []
    ranges = []
    for symbol in symbols:
        span = symbol["location"]["range"]
        ranges.append((position(span["start"]), position(span["end"]), symbol))
    for start, end, symbol in sorted(
        ranges, key=lambda row: (row[0], -row[1][0], -row[1][1])
    ):
        while open_nodes and not (
            open_nodes[-1][0] <= start and end <= open_nodes[-1][1]
        ):
            open_nodes.pop()
        node = {
            "name": symbol["name"],
            "kind": symbol["kind"],
            "selectionRange": symbol["location"]["range"],
            "children": [],
        }
        owner = symbol.get("containerName")
        parent = next(
            (
                entry
                for entry in reversed(open_nodes)
                if owner and entry[2]["name"] == owner and entry[:2] != (start, end)
            ),
            None,
        )
        (parent[2]["children"] if parent else roots).append(node)
        open_nodes.append((start, end, node))
    return roots


async def ask_symbols(root, files, command, language):
    server = await asyncio.create_subprocess_exec(
        *command,
        cwd=root,
        start_new_session=True,
        stdin=asyncio.subprocess.PIPE,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.DEVNULL,
    )
    reader, writer = server.stdout, server.stdin
    assert reader is not None and writer is not None

    async def send(**message):
        body = json.dumps({"jsonrpc": "2.0", **message}).encode()
        writer.write(f"Content-Length: {len(body)}\r\n\r\n".encode() + body)
        await writer.drain()

    async def request(number, method, params):
        await send(id=number, method=method, params=params)
        while True:
            raw = await reader.readuntil(b"\r\n\r\n")
            headers = dict(line.split(b":", 1) for line in raw.strip().split(b"\r\n"))
            frame = await reader.readexactly(int(headers[b"Content-Length"]))
            reply = json.loads(frame)
            if "method" in reply and "id" in reply:
                await send(
                    id=reply["id"],
                    error={"code": -32601, "message": "Unsupported client request"},
                )
            elif "method" not in reply and reply.get("id") == number:
                if "error" in reply:
                    raise ValueError(f"LSP {method}: {reply['error']['message']}")
                return reply["result"]

    try:
        metadata = await request(
            1,
            "initialize",
            {
                "rootUri": root.as_uri(),
                "capabilities": {
                    "textDocument": {
                        "documentSymbol": {"hierarchicalDocumentSymbolSupport": True}
                    }
                },
            },
        )
        if not metadata["capabilities"].get("documentSymbolProvider"):
            raise ValueError(f"{command[0]} does not advertise documentSymbol")
        await send(method="initialized", params={})
        rows = {}
        for number, (file, text) in enumerate(files.items(), 2):
            suffix = ".py" if language == "python" else ".java"
            if not file.endswith(suffix) and not (
                language == "python"
                and re.fullmatch(
                    r"#![^\n]*\bpython[0-9.]*[ \t]*", text.split("\n", 1)[0]
                )
            ):
                raise ValueError(f"{file}: LSP evidence requires {language} source")
            staged = root / str(number) / Path(Path(file).name).with_suffix(suffix)
            staged.parent.mkdir()
            staged.write_text(text, encoding="utf-8")
            uri = staged.as_uri()
            await send(
                method="textDocument/didOpen",
                params={
                    "textDocument": {
                        "uri": uri,
                        "languageId": language,
                        "version": 1,
                        "text": text,
                    }
                },
            )
            rows[file] = document_tree(
                await request(
                    number,
                    "textDocument/documentSymbol",
                    {"textDocument": {"uri": uri}},
                )
                or []
            )
        return rows
    finally:
        if server.returncode is None:
            try:
                os.killpg(server.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
        await server.wait()


def lsp_symbols(files, command, language):
    # The server sees pinned sources, never workspace settings or dirty files.
    with tempfile.TemporaryDirectory(prefix="llm-docs-lsp-") as directory:
        try:
            return asyncio.run(
                asyncio.wait_for(
                    ask_symbols(Path(directory), files, command, language), timeout=20
                )
            )
        except (asyncio.IncompleteReadError, TimeoutError, OSError) as error:
            raise ValueError(
                f"{command[0]} documentSymbol failed: {error or 'timeout'}"
            ) from error


def selected_symbols(items, symbol):
    if symbol is None:
        return items
    hits = []
    if not isinstance(symbol, str) or not symbol:
        raise ValueError("symbol must be a qualified name")
    for name in symbol.split("."):
        hits = [node for node in items if node["name"] == name]
        if len(hits) != 1:
            reason = "ambiguous" if hits else "not found"
            raise ValueError(f"symbol {reason}: {symbol}")
        items = hits[0].get("children", [])
    return hits


def symbol_lines(nodes, indent="", *, legacy=False):
    for node in nodes:
        if node["kind"] not in KINDS or (legacy and node["kind"] not in {5, 6, 9, 12}):
            continue
        declaration = node["selectionRange"]["start"]["line"] + 1
        yield f"{indent}{KINDS[node['kind']]} {node['name']} :{declaration}"
        yield from symbol_lines(node.get("children", []), indent + "  ", legacy=legacy)
