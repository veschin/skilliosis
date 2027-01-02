import functools
import gzip
import hashlib
import http.server
import json
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile
import threading
import zipfile
from collections.abc import Callable
from typing import cast

import behave

# Behave's runtime decorators are callable; its annotations omit that contract.
Step = Callable[[str], Callable[[Callable[..., None]], Callable[..., None]]]
given = cast(Step, behave.given)
then = cast(Step, behave.then)
when = cast(Step, behave.when)

CLI = Path(__file__).resolve().parents[2] / "scripts" / "research.py"
SOURCE = b"Introduction\nExact source sentence.\n"
HTML = b"<html><body><p>Primary source excerpt.</p></body></html>"
PROSE = "# Study\n\n## Glossary\n\n- Sample: one observation.\n\n## Introduction\n\nThe original records an exact sentence. [C1]\n"


def run(root, *args):
    return subprocess.run(
        [sys.executable, CLI, "--root", root, *args],
        cwd=root,
        capture_output=True,
        text=True,
        timeout=15,
        check=False,
    )


def call(root, *args):
    result = run(root, *args)
    assert result.returncode == 0, result.stderr
    return result.stdout


@given("a new study without a registered design")
def new_study(context):
    directory = tempfile.TemporaryDirectory()
    context.add_cleanup(directory.cleanup)
    context.root = Path(directory.name)
    call(context.root, "init")


@given("a captured source named S1")
def local_source(context):
    (context.root / "original.txt").write_bytes(SOURCE)
    call(context.root, "source", "S1", "original.txt", "--authority", "primary")


@given("a study comparing a baseline and a candidate under the same conditions")
def design(context):
    new_study(context)
    values = {
        "problem": "Does the candidate reduce latency?",
        "alternatives": [
            {"name": "A", "reason": "baseline"},
            {"name": "B", "reason": "candidate"},
        ],
        "selected": ["A", "B"],
        "method": {
            "kind": "experiment",
            "procedure": "same inputs",
            "criteria": "lower paired median",
            "controls": "pair by input",
        },
    }
    (context.root / "design.json").write_text(json.dumps(values), encoding="utf-8")


def observations(context, rows):
    (context.root / "observations.csv").write_text(
        "pair,A,B\n" + rows, encoding="utf-8"
    )
    call(context.root, "source", "S2", "observations.csv", "--authority", "primary")


@given("matched baseline values 4, 6, 8 and candidate values 5, 6, 2 in milliseconds")
def paired(context):
    observations(context, "1,4,5\n2,6,6\n3,8,2\n")


@given("the candidate value in the second pair is missing")
def missing_pair(context):
    observations(context, "1,4,3\n2,6,\n")


@given("a verified conclusion backed by a registered quotation")
def claim(context):
    design(context)
    local_source(context)
    call(context.root, "quote", "E1", "S1", "2")
    call(
        context.root,
        "claim",
        "C1",
        "The original records an exact sentence.",
        "E1",
        "--kind",
        "observed",
    )
    call(context.root, "check")


@given("a publisher serves an HTML document with a known checksum")
def publisher(context):
    public = context.root / "public"
    public.mkdir()
    (public / "source.html").write_bytes(HTML)
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=public)
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    worker = threading.Thread(target=server.serve_forever, daemon=True)
    worker.start()
    context.add_cleanup(worker.join, 2)
    context.add_cleanup(server.server_close)
    context.add_cleanup(server.shutdown)
    context.url = f"http://127.0.0.1:{server.server_port}/source.html"


@given(
    "the extracted text and quotation were replaced together without changing the original"
)
def replace_extraction(context):
    altered = b"Introduction\nA fabricated sentence.\n"
    path = context.root / "evidence.json"
    ledger = json.loads(path.read_text(encoding="utf-8"))
    key = f"sources/{hashlib.sha256(altered).hexdigest()}"
    (context.root / key).write_bytes(altered)
    ledger["sources"]["S1"]["text"] = key
    ledger["evidence"]["E1"]["quote"] = "A fabricated sentence."
    path.write_text(json.dumps(ledger), encoding="utf-8")


@given("the author has written the Markdown report")
def authored(context):
    (context.root / "report.md").write_text(PROSE, encoding="utf-8")


@given("the report refers to evidence only inside fenced code")
def fenced_claim(context):
    (context.root / "report.md").write_text(
        "# Study\n\nUnreferenced prose.\n\n~~~~text\n[C1]\n~~~~\n", encoding="utf-8"
    )


@given("the report includes a workstation path inside fenced code")
def fenced_path(context):
    (context.root / "report.md").write_text(
        PROSE + "\n```sh\ncd /home/author/private\n```\n", encoding="utf-8"  # portable-ignore: leak-guard test fixture
    )


@given("the authored report ends inside an unclosed code example")
def unclosed_example(context):
    (context.root / "report.md").write_text(
        PROSE + "\n```sh\nprintf 'sample\\n'\n", encoding="utf-8"
    )


@given("the selected quotation contains a workstation path")
def quoted_path(context):
    (context.root / "original.txt").write_text(
        "Introduction\nArchive: /home/author/private/measurements.csv\n",  # portable-ignore: leak-guard test fixture
        encoding="utf-8",
    )
    call(context.root, "source", "S1", "original.txt", "--authority", "primary")
    call(context.root, "quote", "E1", "S1", "2")
    call(
        context.root,
        "claim",
        "C1",
        "The source names the archive.",
        "E1",
        "--kind",
        "observed",
    )


@given("the authored paragraph contains an editorial HTML comment")
def inline_comment(context):
    authored(context)
    report = context.root / "report.md"
    text = report.read_text(encoding="utf-8").rstrip()
    report.write_text(text + " <!-- verify before release -->\n", encoding="utf-8")


@given("the report refers to evidence only as inline code")
def inline_claim(context):
    (context.root / "report.md").write_text(
        "# Study\n\nUnreferenced prose with an example ``[C1]``.\n", encoding="utf-8"
    )


@given("the only evidence identifier is escaped as literal Markdown text")
def escaped_claim(context):
    (context.root / "report.md").write_text(
        "# Study\n\nUnreferenced prose with an example \\[C1].\n",
        encoding="utf-8",
    )


@when('the researcher runs "{command}"')
def command(context, command):
    context.result = run(context.root, *shlex.split(command))


@when("the researcher captures the published document with that checksum")
def capture(context):
    context.result = run(
        context.root,
        "source",
        "S3",
        context.url,
        "--authority",
        "primary",
        "--sha256",
        hashlib.sha256(HTML).hexdigest(),
    )


@when("the researcher captures the published document with the wrong checksum")
def wrong_checksum(context):
    context.result = run(
        context.root,
        "source",
        "S3",
        context.url,
        "--authority",
        "primary",
        "--sha256",
        "0" * 64,
    )


@then('the command fails with "{message}"')
def rejects(context, message):
    assert context.result.returncode == 2, context.result
    assert message in context.result.stderr, context.result.stderr


@then("the {group} {key} is not recorded")
def not_recorded(context, group, key):
    ledger = json.loads((context.root / "evidence.json").read_text(encoding="utf-8"))
    plural = {"source": "sources", "claim": "claims", "evidence": "evidence"}
    assert key not in ledger[plural[group]]


@then("no report is printed")
def empty_report(context):
    assert not context.result.stdout


@then(
    "the result records 3 observations, candidate median 5 and paired median difference 0"
)
def paired_result(context):
    assert context.result.returncode == 0, context.result.stderr
    result = json.loads(context.result.stdout)["result"]
    assert (
        result["value"]["n"],
        result["value"]["median"],
        result["difference"]["median"],
    ) == (3, 5, 0)


@then("the archived bytes match the publisher's document")
def archived_bytes(context):
    assert context.result.returncode == 0, context.result.stderr
    snapshot = json.loads(context.result.stdout)
    assert snapshot["retrieved_from"] == context.url
    assert (context.root / snapshot["raw"]).read_bytes() == HTML


@then('quoting its first line returns "{sentence}"')
def external_quote(context, sentence):
    assert json.loads(call(context.root, "quote", "E3", "S3", "1"))["quote"] == sentence


@then("the JSONL record links claim C1 to the exact quotation at line 2")
def machine_report(context):
    assert context.result.returncode == 0, context.result.stderr
    row = json.loads(context.result.stdout)
    evidence = row["evidence"][0]
    assert (row["id"], evidence["id"], evidence["quote"], evidence["locator"]) == (
        "C1",
        "E1",
        "Exact source sentence.",
        "2",
    )


@then("the report preserves the authored Markdown and adds the quoted evidence")
def report_text(context):
    assert context.result.returncode == 0, context.result.stderr
    assert context.result.stdout.startswith(PROSE)
    assert "original.txt, 2 (E1)" in context.result.stdout
    assert "> Exact source sentence." in context.result.stdout


@then("Pandoc parses the report with the glossary before the introduction")
def pandoc_report(context):
    document = json.loads(
        subprocess.check_output(
            ["pandoc", "-f", "markdown", "-t", "json"],
            input=context.result.stdout,
            text=True,
            timeout=15,
        )
    )
    headings = [
        row["c"][2][0]["c"] for row in document["blocks"] if row["t"] == "Header"
    ]
    assert headings[:3] == ["Study", "Glossary", "Introduction"]


@then("the restored archive passes replay in a fresh directory")
def restore(context):
    assert context.result.returncode == 0, context.result.stderr
    with tempfile.TemporaryDirectory() as restored:
        with zipfile.ZipFile(context.root / "evidence.zip") as archive:
            archive.extractall(restored)
        counts = json.loads(call(Path(restored), "check"))
        assert counts == {"sources": 1, "evidence": 1, "claims": 1}
        assert not (Path(restored) / "original.txt").exists()


@given("a registered comparison of raw and gzip sizes for three identical input pairs")
def compression_design(context):
    new_study(context)
    values = {
        "problem": "Does gzip reduce the byte size of three text inputs?",
        "alternatives": [
            {"name": "raw", "reason": "uncompressed baseline"},
            {"name": "gzip", "reason": "compressed candidate"},
        ],
        "selected": ["raw", "gzip"],
        "method": {
            "kind": "experiment",
            "procedure": "Measure raw and gzip sizes in bytes for 8, 64 and 128 repetitions of the same line.",
            "criteria": "Negative median of gzip size minus raw size.",
            "controls": "Same input bytes per pair, gzip level 6 and mtime 0; include all three pairs.",
        },
    }
    (context.root / "design.json").write_text(json.dumps(values), encoding="utf-8")


@when("the researcher measures the inputs and submits the measured sizes")
def measure_compression(context):
    pairs = []
    deltas = []
    for repetitions in (8, 64, 128):
        source = b"Controlled text sample.\n" * repetitions
        compressed = gzip.compress(source, compresslevel=6, mtime=0)
        assert gzip.decompress(compressed) == source
        pairs.append(f"{repetitions},{len(source)},{len(compressed)}\n")
        deltas.append(len(compressed) - len(source))
    context.expected = sorted(deltas)[1]
    observations(context, "".join(pairs))
    call(context.root, "stats", "E2", "S2", "B", "--baseline", "A", "--unit", "bytes")
    statement = f"The median difference across three matched inputs is {context.expected} bytes."
    call(context.root, "claim", "C1", statement, "E2", "--kind", "measured")
    (context.root / "report.md").write_text(
        "# Compression trial\n\n## Method\n\nRaw and gzip sizes on the same inputs.\n"
        f"\n## Results\n\n{statement} [C1]\n",
        encoding="utf-8",
    )
    context.result = run(context.root, "render", "human", "report.md")


@then("the Markdown reports the independently calculated median difference")
def measured_report(context):
    assert context.result.returncode == 0, context.result.stderr
    assert context.expected < 0
    assert f"is {context.expected} bytes. [C1]" in context.result.stdout
    assert f"median={context.expected}" in next(
        line for line in context.result.stdout.splitlines() if "difference:" in line
    )


@then("the evidence archive replays the same measured result in a fresh directory")
def restored_measurement(context):
    call(context.root, "pack", "evidence.zip")
    with tempfile.TemporaryDirectory() as restored:
        with zipfile.ZipFile(context.root / "evidence.zip") as archive:
            archive.extractall(restored)
        row = json.loads(call(Path(restored), "render", "llm"))
        evidence = row["evidence"][0]
        assert (evidence["result"]["value"]["n"], evidence["unit"]) == (3, "bytes")
        assert evidence["result"]["difference"]["median"] == context.expected
