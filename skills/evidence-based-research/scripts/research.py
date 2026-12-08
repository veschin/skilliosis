"""Capture, replay and render a local evidence package."""

import argparse
import csv
import hashlib
import io
import json
import math
import re
import statistics
import subprocess
import sys
import tempfile
import zipfile
from contextlib import redirect_stdout
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

LIMIT = 64 * 1024 * 1024
ID = r"[A-Z][A-Z0-9-]*\d+"
MARK = re.compile(r"(?<!\\)(?:\\\\)*\[(C[A-Z0-9-]*\d+)\]")
PROTOCOL_PROMPT = Path(__file__).resolve().parents[1] / "RESEARCH_PROTOCOL_PROMPT.md"
PROTOCOL_FILES = ("protocol.md", "protocol.json", "protocol-lock.json")
CHECK_EVIDENCE = (
    "procedure",
    "expected_observation",
    "actual_observation",
    "evidence_locator",
)
DISPOSITIONS = {"met", "not met", "not assessed", "not applicable"}
# These checks have no inapplicable branch under the protocol.
REQUIRED_CHECKS = {
    "P0.01",
    "P1.01",
    "P1.02",
    "P1.03",
    "P1.05",
    "P1.14",
    "P2.11",
    "P4.08",
    "P4.18",
    "P7.01",
    "P7.03",
    "P7.04",
    "P7.05",
    "P7.09",
}
OWNER_ACCEPTANCE = "P7.10"
FREEZE_CHECK = "P4.18"
A2_RELEASE_CHECK = "P7.05"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def pairs(items):
    result = {}
    for key, value in items:
        require(key not in result, f"duplicate JSON key: {key}")
        result[key] = value
    return result


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=pairs)


def encode(value):
    return json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(",", ":"))


def save(path, value):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as handle:
        temp = Path(handle.name)
        try:
            handle.write(
                (
                    json.dumps(value, ensure_ascii=False, allow_nan=False, indent=2)
                    + "\n"
                ).encode()
            )
            handle.close()
            temp.replace(path)
        finally:
            temp.unlink(missing_ok=True)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def bounded(path):
    with path.open("rb") as handle:
        data = handle.read(LIMIT + 1)
    require(0 < len(data) <= LIMIT, f"empty or oversized source: {path.name}")
    return data


def convert(raw, fmt):
    if fmt in {"txt", "csv", "json", "md"}:
        return (
            raw.decode("utf-8-sig").replace("\r\n", "\n").replace("\r", "\n").encode()
        )
    if fmt == "pdf":
        command = ["pdftotext", "-layout", "-", "-"]
    else:
        command = ["pandoc", "-f", fmt, "-t", "plain", "--wrap=none", "--sandbox"]
    result = subprocess.run(
        command, input=raw, stdout=subprocess.PIPE, check=True, timeout=30
    )
    require(
        bool(result.stdout.strip()),
        "no extractable text; use an authorized transcription, with the original retained",
    )
    return result.stdout


def capture(args, root):
    location = args.input
    parsed = urlsplit(location)
    remote = parsed.scheme in {"http", "https"}
    resolved = location if remote else ""
    media = ""
    if remote:
        require(
            not parsed.username and not parsed.password, "URL credentials are forbidden"
        )
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "download"
            run = subprocess.run(
                [
                    "curl",
                    "-q",
                    "--fail",
                    "--silent",
                    "--show-error",
                    "--location",
                    "--max-redirs",
                    "5",
                    "--proto",
                    "=https,http",
                    "--proto-redir",
                    "=https,http",
                    "--max-filesize",
                    str(LIMIT),
                    "--max-time",
                    "30",
                    "--output",
                    target,
                    "--write-out",
                    "%{url_effective}\n%{content_type}",
                    "--",
                    location,
                ],
                capture_output=True,
                text=True,
                timeout=35,
                check=False,
            )
            require(
                run.returncode == 0, f"HTTP retrieval failed (curl {run.returncode})"
            )
            resolved, _, media = run.stdout.partition("\n")
            raw = bounded(target)
    else:
        require(not parsed.scheme, "only a local path or HTTP(S) URL is supported")
        raw = bounded(Path(location))
    suffix = (
        Path(urlsplit(resolved).path if remote else location)
        .suffix.lower()
        .removeprefix(".")
    )
    mime = media.split(";")[0]
    fmt = (
        args.format
        or {
            "text/html": "html",
            "application/pdf": "pdf",
            "text/csv": "csv",
            "application/json": "json",
        }.get(mime)
        or (suffix if suffix in FORMATS else ("html" if remote else "txt"))
    )
    plain = convert(raw, fmt)
    require(bool(plain.strip()), "source contains no usable text")
    expected = args.sha256
    require(not expected or expected.lower() == sha(raw), "publisher checksum mismatch")
    raw_name = store_blob(root, raw)
    text_name = store_blob(root, plain) if plain != raw else raw_name
    return {
        "origin": args.origin or (location if remote else Path(location).name),
        "retrieved_from": location if remote else None,
        "final_url": resolved or None,
        "retrieved_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "authority": args.authority,
        "format": fmt,
        "content_type": media or None,
        "publisher_sha256": expected,
        "raw": raw_name,
        "text": text_name,
    }


def store_blob(root, data):
    require(0 < len(data) <= LIMIT, "empty or oversized snapshot")
    name = f"sources/{sha(data)}"
    target = root / name
    require(target.resolve() == target, "snapshot must not be a symlink")
    target.parent.mkdir(exist_ok=True, mode=0o700)
    if target.exists():
        require(blob(root, name) == data, f"snapshot collision: {name}")
    else:
        with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as handle:
            temp = Path(handle.name)
            try:
                handle.write(data)
                handle.close()
                temp.replace(target)
            finally:
                temp.unlink(missing_ok=True)
    return name


def blob(root, name):
    require(re.fullmatch(r"sources/[a-f0-9]{64}", name), "invalid snapshot path")
    path = root / name
    require(path.resolve() == root / name, "snapshot must not be a symlink")
    data = bounded(path)
    require(sha(data) == path.name, f"snapshot hash mismatch: {path.name}")
    return data


def summary(values, *, allow_empty=False):
    if allow_empty and not values:
        return {
            "n": 0,
            "sum": None,
            "mean": None,
            "median": None,
            "sd_sample": None,
            "min": None,
            "max": None,
        }
    require(
        bool(values) and all(map(math.isfinite, values)),
        "empty or nonfinite observation set",
    )
    return {
        "n": len(values),
        "sum": math.fsum(values),
        "mean": statistics.mean(values),
        "median": statistics.median(values),
        "sd_sample": statistics.stdev(values) if len(values) > 1 else None,
        "min": min(values),
        "max": max(values),
    }


def replay(text, item):
    if item["kind"] == "quote":
        locator = item["locator"]
        require(
            re.fullmatch(r"[1-9]\d*(?:-[1-9]\d*)?", locator),
            "use 1-based inclusive L or L-R",
        )
        start, _, end = locator.partition("-")
        low, high = int(start), int(end or start)
        lines = text.removesuffix("\n").split("\n")
        require(low <= high <= len(lines), "quote selector outside source")
        quote = "\n".join(lines[low - 1 : high])
        require(bool(quote.strip()), "empty quote")
        return quote
    require(item["kind"] == "stats", "unknown evidence kind")
    reader = csv.DictReader(io.StringIO(text))
    columns = reader.fieldnames or []
    require(len(set(columns)) == len(columns), "duplicate CSV columns")
    column, base = item["column"], item["baseline"]
    require(
        column in columns and (base is None or base in columns and base != column),
        "unknown or repeated CSV column",
    )
    pair, baseline_pair = item.get("pair_id"), item.get("baseline_pair_id")
    require(
        baseline_pair is None or pair is not None,
        "--baseline-pair-id requires --pair-id",
    )
    pairs = None
    if pair is not None:
        require(base is not None, "--pair-id requires --baseline")
        require(
            pair in columns
            and pair not in (column, base)
            and (
                baseline_pair is None
                or (
                    baseline_pair in columns
                    and baseline_pair not in (column, base, pair)
                )
            ),
            "unknown or repeated pair ID column",
        )
        pairs = (pair, set())
    policy = item.get("missing", "reject")
    require(policy in {"reject", "omit"}, "unknown missing-data policy")
    omit = policy == "omit"

    def number(cell):
        if not cell.strip():
            require(
                omit,
                "missing observation; declare and use --missing omit to exclude it",
            )
            return None
        try:
            value = float(cell)
        except ValueError as error:
            raise ValueError("invalid observation in numeric CSV column") from error
        require(math.isfinite(value), "nonfinite observation in numeric CSV column")
        return value

    values = []
    baseline = [] if base is not None else None
    total = missing_value = missing_baseline = 0
    for row in reader:
        require(None not in row and None not in row.values(), "irregular CSV row")
        total += 1
        if pairs is not None:
            pair_column, seen = pairs
            pair_key = row[pair_column]
            require(bool(pair_key.strip()), f"missing pair ID at CSV record {total}")
            if baseline_pair is not None:
                other = row[baseline_pair]
                require(bool(other.strip()), f"missing pair ID at CSV record {total}")
                require(pair_key == other, f"mismatched pair IDs at CSV record {total}")
            require(pair_key not in seen, f"duplicate pair ID at CSV record {total}")
            seen.add(pair_key)
        value = number(row[column])
        control = number(row[base]) if base is not None else None
        missing_value += value is None
        missing_baseline += base is not None and control is None
        if value is not None and (baseline is None or control is not None):
            values.append(value)
            if baseline is not None and control is not None:
                baseline.append(control)
    result = {"value": summary(values, allow_empty=omit)}
    if baseline is not None:
        result["baseline"] = summary(baseline, allow_empty=omit)
        result["difference"] = summary(
            [new - old for new, old in zip(values, baseline, strict=True)],
            allow_empty=omit,
        )
    if omit:
        counts = {"total": total, "missing_value": missing_value}
        if baseline is not None:
            counts["missing_baseline"] = missing_baseline
        counts["omitted"] = total - len(values)
        result["observations"] = counts
    return result


def verify(root, ledger, *, plan=None):
    if plan is not None and plan.get("enforce_numeric_rules"):
        verify_numeric_rules(plan["design"], ledger)
    texts = {}
    for key, source in ledger["sources"].items():
        raw = blob(root, source["raw"])
        expected = source["publisher_sha256"]
        require(
            not expected or sha(raw) == expected.lower(),
            f"publisher checksum mismatch: {key}",
        )
        extracted = blob(root, source["text"])
        require(
            convert(raw, source["format"]) == extracted,
            f"extracted text does not match original: {key}",
        )
        texts[key] = extracted.decode()
    for key, item in ledger["evidence"].items():
        field = "quote" if item["kind"] == "quote" else "result"
        require(
            item[field] == replay(texts[item["source"]], item), f"evidence drift: {key}"
        )
    for key, claim in ledger["claims"].items():
        refs = claim["evidence"]
        require(
            bool(refs) and all(ref in ledger["evidence"] for ref in refs),
            f"unbacked claim: {key}",
        )
        if claim["kind"] == "measured":
            require(
                any(
                    (item := ledger["evidence"][ref])["kind"] == "stats"
                    and item["result"]["value"]["n"] > 0
                    for ref in refs
                ),
                f"no measurement: {key}",
            )


def design_check(design, *, allow_no_alternatives=False):
    require(bool(design["problem"].strip()), "record the problem")
    names = [
        entry["name"]
        for entry in design["alternatives"]
        if entry["name"].strip() and entry["reason"].strip()
    ]
    if not allow_no_alternatives or design["alternatives"] or design["selected"]:
        require(
            len(set(names)) >= 2
            and len(names) == len(set(names)) == len(design["alternatives"]),
            "record distinct alternatives and reasons",
        )
        require(
            bool(design["selected"]) and set(design["selected"]) <= set(names),
            "select known alternatives",
        )
    method = design["method"]
    require(
        method["kind"] in {"experiment", "observational", "review"},
        "invalid method kind",
    )
    require(
        all(method[key].strip() for key in ("procedure", "criteria", "controls")),
        "record procedure, criteria and controls",
    )


def missing_data_rules(design):
    rules = design["method"].get("missing_data", {})
    require(
        isinstance(rules, dict), "method.missing_data must map evidence IDs to policies"
    )
    for key, policy in rules.items():
        require(
            key.startswith("E") and re.fullmatch(ID, key),
            "missing-data rules require evidence IDs",
        )
        require(
            policy in ("reject", "omit"),
            f"{key}: missing-data policy must be reject or omit",
        )
    return rules


def require_missing_rule(rules, key, actual):
    expected = rules.get(key, "reject")
    require(
        actual == expected,
        f"{key}: registered missing-data policy is {expected}, not {actual}",
    )


PAIR_FIELDS = ("column", "baseline", "unit", "pair_id", "baseline_pair_id")


def paired_stats_rules(design):
    rules = design["method"].get("paired_stats", {})
    require(
        isinstance(rules, dict),
        "method.paired_stats must map evidence IDs to comparisons",
    )
    for key, rule in rules.items():
        require(
            key.startswith("E") and re.fullmatch(ID, key),
            "paired statistics require evidence IDs",
        )
        require(
            isinstance(rule, dict)
            and all(field in PAIR_FIELDS for field in rule)
            and all(field in rule for field in PAIR_FIELDS[:-1])
            and all(
                isinstance(value, str) and value.strip() for value in rule.values()
            ),
            f"{key}: invalid paired statistics specification",
        )
        columns = [value for field, value in rule.items() if field != "unit"]
        require(
            len(columns) == len(set(columns)),
            f"{key}: paired statistics require distinct CSV columns",
        )
    return rules


def require_paired_rule(rules, key, item):
    rule = rules.get(key)
    if rule is None:
        require(
            item["baseline"] is None,
            f"{key}: register paired statistics in method.paired_stats before freeze",
        )
        return
    fields = [field for field in PAIR_FIELDS if item.get(field) != rule.get(field)]
    require(not fields, f"{key}: frozen paired statistics differ: {', '.join(fields)}")


def verify_numeric_rules(design, ledger):
    missing = missing_data_rules(design)
    paired = paired_stats_rules(design)
    for key, item in ledger["evidence"].items():
        if item["kind"] == "stats":
            require_missing_rule(missing, key, item.get("missing", "reject"))
            require_paired_rule(paired, key, item)


def report_prose(prose):
    fence = None
    for line in prose.splitlines():
        marker = re.match(r"^ {0,3}(`{3,}|~{3,})(.*)$", line)
        if fence is not None:
            if marker and marker[1].startswith(fence) and not marker[2].strip():
                fence = None
        elif marker:
            fence = marker[1]
        else:
            yield line
    require(fence is None, "unclosed fenced code block")


def check_report_disclosure(text):
    require(
        not re.search(
            r"(?i)\b(?:agent|local|history|session)://|(?:/home/|/Users/|file://|[A-Z]:[\\/]+Users[\\/]+)",
            text,
        ),
        "workspace locator in report",
    )
    require(
        not re.search(
            r"-----BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY-----"
            r"|\b(?:gh[pousr]_[A-Za-z0-9]{36}|github_pat_[A-Za-z0-9_]{82}"
            r"|glpat-[A-Za-z0-9_-]{20,})(?![A-Za-z0-9_-])",
            text,
        ),
        "credential pattern in report; remove it from the deliverable",
    )


def lint_report(prose):
    check_report_disclosure(prose)
    outside = "\n".join(report_prose(prose))
    require(
        not re.search(
            r"(?im)<!--|^\s*(?::{3,}[ \t]*\{|\[TODO\]|TODO\b|\[\^\d+\]:)",
            outside,
        ),
        "unsupported markup, workspace locator or editorial marker",
    )
    require(
        not re.search(
            r"(?i)\b(?:не удалось проверить|не было доказано|как языковая модель|as an ai)\b",
            outside,
        ),
        "editorial status belongs outside the report",
    )
    return re.sub(r"(?<!`)(`+)(?!`).*?(?<!`)\1(?!`)", " ", outside, flags=re.S)


def output_evidence(row):
    if row["kind"] == "stats" and "observations" not in row["result"]:
        # A successfully replayed strict calculation includes every CSV record.
        result = row["result"]
        counts = {"total": result["value"]["n"], "missing_value": 0}
        if row["baseline"] is not None:
            counts["missing_baseline"] = 0
        counts["omitted"] = 0
        row["result"] = {**result, "observations": counts}
    return row


def render(args, ledger):
    def source_for(item):
        source = ledger["sources"][item["source"]]
        origin = source["origin"]
        require(
            not re.search(r"(?i)(?:^/|/home/|/Users/|file://|[A-Z]:\\)", origin),
            "use a public or logical source name",
        )
        check_report_disclosure(origin)
        return origin

    def evidence_for(key):
        item = ledger["evidence"][key]
        if item["kind"] == "quote":
            check_report_disclosure(item["quote"])
        else:
            for field in ("column", "baseline", "unit", "pair_id", "baseline_pair_id"):
                check_report_disclosure(item.get(field) or "")
        return output_evidence({"id": key, "origin": source_for(item), **item})

    if args.format == "llm":
        # Validate all rows before stdout, including for integrity-only studies.
        evidence = {}
        for claim in ledger["claims"].values():
            check_report_disclosure(claim["statement"])
            for ref in claim["evidence"]:
                if ref not in evidence:
                    evidence[ref] = evidence_for(ref)
        for key, claim in ledger["claims"].items():
            print(
                encode(
                    {
                        "id": key,
                        **claim,
                        "evidence": [evidence[ref] for ref in claim["evidence"]],
                    }
                )
            )
        return
    require(args.prose is not None, "human format requires prose Markdown")
    prose = Path(args.prose).read_text(encoding="utf-8")
    used = list(dict.fromkeys(MARK.findall(lint_report(prose))))
    require(
        bool(used) and all(key in ledger["claims"] for key in used),
        "unknown or absent report claims",
    )
    entries = [
        (key, ref, evidence_for(ref))
        for key in used
        for ref in dict.fromkeys(ledger["claims"][key]["evidence"])
    ]
    check_report_disclosure(args.evidence_heading)
    print(prose.rstrip())
    print(f"\n## {args.evidence_heading}\n")
    for key, ref, item in entries:
        if item["kind"] == "quote":
            print(f"- [{key}] {item['origin']}, {item['locator']} ({ref})")
            print(
                "\n"
                + "\n".join("  > " + line for line in item["quote"].split("\n"))
                + "\n"
            )
        else:
            baseline = f"; baseline `{item['baseline']}`" if item["baseline"] else ""
            pairing = ""
            if item.get("pair_id") is not None:
                pairing = f"; pair IDs `{item['pair_id']}`"
                if item.get("baseline_pair_id") is not None:
                    pairing += f" / `{item['baseline_pair_id']}`"
            print(
                f"- [{key}] {item['origin']}; `{item['column']}`{baseline}{pairing}; {item['unit']} ({ref})"
            )
            for group, values in item["result"].items():
                fields = "; ".join(
                    f"{name}={value}"
                    for name, value in values.items()
                    if value is not None
                )
                print(f"  - {group}: {fields}")


FORMATS = ("txt", "md", "csv", "json", "html", "pdf", "docx")


def protocol_rules(prompt):
    rules = {}
    stage = None
    index = 0
    for line in prompt.decode("utf-8").splitlines():
        section = re.match(r"^## ([0-7])\. ", line)
        if section:
            stage, index = section[1], 0
        if stage is not None and line.startswith("- [ ] "):
            index += 1
            rules[f"P{stage}.{index:02}"] = line[6:]
    require(
        REQUIRED_CHECKS | {OWNER_ACCEPTANCE} <= rules.keys(),
        "protocol prompt does not contain the expected sections and gates",
    )
    return rules


def reset_check(row, revision):
    return {
        **row,
        "actual_observation": "",
        "evidence_locator": "",
        "disposition": "not assessed",
        "revision": revision,
        **({"outcome": ""} if "outcome" in row else {}),
    }


def init_protocol(root, prompt, state=None):
    rules = protocol_rules(prompt)
    if state is None:
        state = {
            "revision": 1,
            "checks": {
                rule: [
                    reset_check(
                        {
                            "id": rule,
                            "obligation": obligation,
                            "procedure": "",
                            "expected_observation": "",
                        },
                        1,
                    )
                ]
                for rule, obligation in rules.items()
            },
        }
    (root / "protocol.md").write_bytes(prompt)
    save(root / "protocol.json", state)
    save(root / "protocol-lock.json", {"prompt_sha256": sha(prompt)})


def load_protocol(root):
    if not any((root / name).exists() for name in PROTOCOL_FILES):
        return None
    prompt = (root / "protocol.md").read_bytes()
    state = read_json(root / "protocol.json")
    lock = read_json(root / "protocol-lock.json")
    require(sha(prompt) == lock["prompt_sha256"], "pinned protocol prompt changed")
    rules = protocol_rules(prompt)
    checks = state["checks"]
    missing, extra = rules.keys() - checks.keys(), checks.keys() - rules.keys()
    require(
        not missing and not extra,
        f"missing or unknown protocol rules: {', '.join(sorted(missing | extra))}",
    )
    return prompt, state, lock


def check_protocol_rows(state, stages, *, require_met=False, skip=None):
    for rule, rows in state["checks"].items():
        if rule[1] not in stages or rule in (OWNER_ACCEPTANCE, skip):
            continue
        require(bool(rows), f"{rule}: no check instances")
        seen = set()
        for row in rows:
            label = row["id"]
            require(
                re.fullmatch(re.escape(rule) + r"(?:\.[1-9]\d*)?", label)
                and label not in seen,
                f"{rule}: invalid or repeated check ID {label}",
            )
            seen.add(label)
            status = row["disposition"]
            require(
                all(
                    isinstance(row[key], str) and row[key].strip()
                    for key in ("obligation", *CHECK_EVIDENCE)
                ),
                f"{label}: record obligation, procedure, expected and actual observations, and evidence locator",
            )
            require(status in DISPOSITIONS, f"{label}: invalid disposition")
            if require_met or rule in REQUIRED_CHECKS:
                allowed = (
                    {"met"} if rule in REQUIRED_CHECKS else {"met", "not applicable"}
                )
                require(
                    status in allowed, f"{label}: unresolved protocol gate ({status})"
                )
            require(
                row["revision"] == state["revision"]
                or (rule[1] in "01234" and 1 <= row["revision"] < state["revision"]),
                f"{label}: stale check observation",
            )


def a2_criteria(lock):
    return {
        row["id"]: row
        for rule, rows in lock["plan"]["checks"].items()
        if rule.startswith("P4.") and rule != FREEZE_CHECK
        for row in rows
        if row["disposition"] != "not applicable"
    }


def prepare_a2_review(state, criteria):
    state["checks"][A2_RELEASE_CHECK] = [
        reset_check(
            {
                "id": f"{A2_RELEASE_CHECK}.{index}",
                "criterion_id": key,
                "obligation": row["obligation"],
                "procedure": "Verify this criterion against the exact release candidate.",
                "expected_observation": row["expected_observation"],
                "outcome": "",
            },
            state["revision"],
        )
        for index, (key, row) in enumerate(criteria.items(), 1)
    ]


def verify_a2_review(state, criteria):
    seen = set()
    for row in state["checks"][A2_RELEASE_CHECK]:
        criterion = row.get("criterion_id")
        require(
            criterion is not None, "run protocol review again to expand A2 observations"
        )
        require(criterion in criteria, f"unknown A2 observation: {criterion}")
        require(criterion not in seen, f"repeated A2 observation: {criterion}")
        require(
            row["obligation"] == criteria[criterion]["obligation"]
            and row["expected_observation"]
            == criteria[criterion]["expected_observation"],
            f"A2 review changed the frozen criterion: {criterion}",
        )
        require(
            row.get("outcome") in {"met", "not met", "not assessed"},
            f"record the A2 outcome: {criterion}",
        )
        seen.add(criterion)
    missing = criteria.keys() - seen
    require(not missing, f"missing A2 observation: {', '.join(sorted(missing))}")


PREDECESSOR_RECORDS = {
    "ledger_sha256": "evidence.json",
    "record_sha256": "protocol.json",
    "lock_sha256": "protocol-lock.json",
}


def predecessor_files(root, state, *, copy_to=None):
    files = set()
    while (previous := state.get("previous", {})).get("snapshots"):
        revision = previous["revision"]
        require(
            revision == state["revision"] - 1 and revision >= 1,
            "invalid predecessor revision",
        )
        for key in PREDECESSOR_RECORDS:
            name = f"sources/{previous[key]}"
            next_link = key == "record_sha256" and previous.get("history")
            if name in files and not next_link:
                continue
            try:
                data = blob(root, name)
            except FileNotFoundError as error:
                raise ValueError(
                    f"missing predecessor snapshot for revision {revision}: {key}"
                ) from error
            if copy_to is not None and not (copy_to / name).exists():
                (copy_to / name).write_bytes(data)
            files.add(name)
            if next_link:
                state = json.loads(data, object_pairs_hook=pairs)
                require(
                    state["revision"] == revision,
                    "predecessor record revision mismatch",
                )
        if not previous.get("history"):
            break
    return files


def frozen_plan(root, state, *, enforce_numeric_rules=False):
    plan = {
        **({"enforce_numeric_rules": True} if enforce_numeric_rules else {}),
        "revision": state["revision"],
        "design": read_json(root / "design.json"),
        "checks": {
            key: rows for key, rows in state["checks"].items() if key[1] in "01234"
        },
    }
    if state.get("previous", {}).get("snapshots"):
        plan["previous"] = state["previous"]
    return plan


def require_frozen(root, state, lock):
    require("plan_sha256" in lock, "run protocol freeze before collecting outcomes")
    require(
        lock["plan"]
        == frozen_plan(
            root,
            state,
            enforce_numeric_rules=lock["plan"].get("enforce_numeric_rules", False),
        )
        and lock["plan_sha256"] == sha(encode(lock["plan"]).encode()),
        "frozen method or checklist changed; start a protocol revision",
    )


def study_bytes(state, lock, ledger):
    rows = {key: rows for key, rows in state["checks"].items() if key[1] in "56"}
    return encode([lock["plan_sha256"], ledger, rows]).encode()


def report_path(root, digest):
    require(re.fullmatch(r"[a-f0-9]{64}", digest), "invalid report digest")
    target = root / "reports" / digest
    require(target.resolve() == target, "report snapshot must not be a symlink")
    return target


def verify_report(path, digest):
    require(sha(bounded(path)) == digest, "reviewed report snapshot changed")


def source_files(ledger):
    return {
        source[key] for source in ledger["sources"].values() for key in ("raw", "text")
    }


def release_files(root, protocol, *, receipt_id=None):
    _, state, lock = protocol
    files = set()
    replayed = set()
    checked_plan = False
    receipts = lock.get("releases", {})
    if receipt_id is not None:
        require(receipt_id in receipts, "unknown release receipt")
        receipts = {receipt_id: receipts[receipt_id]}
    else:
        for digest, acceptance in lock.get("acceptances", {}).items():
            require(
                sha(encode(acceptance).encode()) == digest,
                "owner acceptance hash mismatch",
            )
            require(
                acceptance["receipt"] in receipts,
                "owner acceptance has no release receipt",
            )
    for digest, receipt in receipts.items():
        require(
            sha(encode(receipt).encode()) == digest, "release receipt hash mismatch"
        )
        artifact = receipt["artifact"]
        report = f"reports/{artifact}"
        if report not in files:
            verify_report(report_path(root, artifact), artifact)
            files.add(report)
        snapshot = receipt.get("study_snapshot")
        versioned_audit = "audit_schema" in receipt
        if versioned_audit:
            require(receipt["audit_schema"] == 1, "unknown release audit schema")
            require(
                snapshot is not None, "release audit requires a pinned study snapshot"
            )
        if snapshot is None:
            continue
        require(
            snapshot == f"sources/{receipt['study']}",
            "release study snapshot is not bound to the receipt",
        )
        if not checked_plan:
            require(
                sha(encode(lock["plan"]).encode()) == lock["plan_sha256"],
                "release plan snapshot hash mismatch",
            )
            checked_plan = True
        if versioned_audit:
            require(
                receipt["revision"] == lock["plan"]["revision"],
                "release audit references a different revision",
            )
            gates = {
                key
                for key in state["checks"]
                if key.startswith("P7.") and key != OWNER_ACCEPTANCE
            }
            require(
                receipt["checks"].keys() == gates,
                "release audit has missing or unknown gates",
            )
            check_protocol_rows(receipt, "7", require_met=True)
            verify_a2_review(receipt, a2_criteria(lock))
        if snapshot in replayed:
            continue
        plan_digest, released, _ = json.loads(
            blob(root, snapshot), object_pairs_hook=pairs
        )
        require(
            plan_digest == lock["plan_sha256"], "release references a different plan"
        )
        verify(root, released, plan=lock["plan"])
        replayed.add(snapshot)
        files.update(source_files(released))
        files.add(snapshot)
    return files


def protocol_action(args, root, protocol, ledger):
    prompt, state, lock = protocol
    action = args.action
    state_path = root / "protocol.json"
    lock_path = root / "protocol-lock.json"
    if action == "accept":
        release_files(root, protocol, receipt_id=args.receipt_id)
        quote = bounded(args.message).decode("utf-8")
        require(bool(quote.strip()), "empty owner message")
        require(bool(args.locator.strip()), "empty owner message locator")
        record = {"receipt": args.receipt_id, "quote": quote, "locator": args.locator}
        digest = sha(encode(record).encode())
        acceptances = lock.setdefault("acceptances", {})
        if digest not in acceptances:
            acceptances[digest] = record
            save(lock_path, lock)
        return
    if action == "freeze":
        design = read_json(root / "design.json")
        design_check(design, allow_no_alternatives=True)
        check_protocol_rows(state, "01234", require_met=True, skip=FREEZE_CHECK)
        if "plan_sha256" in lock:
            require_frozen(root, state, lock)
        else:
            verify_numeric_rules(design, ledger)
            predecessor_files(root, state)
            require(len(state["checks"][FREEZE_CHECK]) == 1, "record one freeze check")
            row = state["checks"][FREEZE_CHECK][0]
            row.update(
                procedure="Pin the method and intake checks with protocol freeze.",
                expected_observation="The method and checks are pinned before outcome collection.",
                actual_observation="The plan was sealed before outcome commands were enabled.",
                evidence_locator="protocol-lock.json#plan",
                disposition="met",
                revision=state["revision"],
            )
            check_protocol_rows(state, "4", require_met=True)
            lock["plan"] = frozen_plan(root, state, enforce_numeric_rules=True)
            lock["plan_sha256"] = sha(encode(lock["plan"]).encode())
            save(state_path, state)
            save(lock_path, lock)
        return
    if action == "revise":
        target = args.destination.resolve()
        affected = set(args.affected)
        require(
            not target.exists() and root not in target.parents,
            "revision needs a new, separate directory",
        )
        require(bool(args.reason.strip()), "record the reason for the revision")
        require(affected <= state["checks"].keys(), "unknown affected protocol rule")
        require(
            set(args.input) <= ledger["sources"].keys(), "unknown pinned input source"
        )
        require(
            set(args.reuse_evidence) <= ledger["evidence"].keys(),
            "unknown reusable evidence",
        )
        evidence = {
            key: ledger["evidence"][key] for key in dict.fromkeys(args.reuse_evidence)
        }
        inputs = dict.fromkeys(
            [*args.input, *(item["source"] for item in evidence.values())]
        )
        sources = {key: ledger["sources"][key] for key in inputs}
        revised_ledger = {
            "protocol": True,
            "sources": sources,
            "evidence": evidence,
            "claims": {},
        }
        previous = {
            "revision": state["revision"],
            "reason": args.reason,
            "affected": sorted(affected),
            "replayed_evidence": sorted(evidence),
            "snapshots": True,
            "history": True,
        }
        if "plan" in lock:
            # Start from the recorded revision, not an edited working copy.
            plan = lock["plan"]
            require(
                lock["plan_sha256"] == sha(encode(plan).encode()),
                "frozen plan snapshot changed",
            )
            require(
                plan.get("previous")
                == (
                    state["previous"]
                    if state.get("previous", {}).get("snapshots")
                    else None
                ),
                "frozen predecessor record changed",
            )
            state["checks"].update(plan["checks"])
            design = plan["design"]
        else:
            design = read_json(root / "design.json")
        with tempfile.TemporaryDirectory(dir=target.parent) as temp:
            working = Path(temp) / "study"
            working.mkdir(mode=0o700)
            (working / "sources").mkdir(mode=0o700)
            for name in source_files(revised_ledger):
                (working / name).write_bytes(blob(root, name))
            predecessor_files(root, state, copy_to=working)
            save(working / "design.json", design)
            verify(working, revised_ledger, plan=lock.get("plan"))
            save(working / "evidence.json", revised_ledger)
            for key, name in PREDECESSOR_RECORDS.items():
                stored = store_blob(working, bounded(root / name))
                previous[key] = Path(stored).name
            state["revision"] += 1
            for key, rows in state["checks"].items():
                if key in affected or key[1] in "567":
                    state["checks"][key] = [
                        reset_check(row, state["revision"]) for row in rows
                    ]
            state["previous"] = previous
            init_protocol(working, prompt, state)
            working.rename(target)
        return
    require_frozen(root, state, lock)
    if action == "release":
        require("reviewed" in lock, "review the rendered artifact before release")
    check_protocol_rows(state, "56")
    verify(root, ledger, plan=lock["plan"])
    artifact = bounded(args.artifact)
    study = study_bytes(state, lock, ledger)
    stamp = {"artifact": sha(artifact), "study": sha(study)}
    criteria = a2_criteria(lock)
    if action == "review":
        require(
            lock.get("rendered") == stamp,
            "render the current study and review those exact bytes",
        )
        if lock.get("reviewed") != stamp:
            snapshot = report_path(root, stamp["artifact"])
            snapshot.parent.mkdir(exist_ok=True, mode=0o700)
            if snapshot.exists():
                verify_report(snapshot, stamp["artifact"])
            else:
                with snapshot.open("xb") as output:
                    output.write(artifact)
            for key, rows in state["checks"].items():
                if key[1] == "7":
                    state["checks"][key] = [
                        reset_check(row, state["revision"]) for row in rows
                    ]
            prepare_a2_review(state, criteria)
            save(state_path, state)
            lock["reviewed"] = stamp
            save(lock_path, lock)
        elif not any(
            "criterion_id" in row for row in state["checks"][A2_RELEASE_CHECK]
        ):
            prepare_a2_review(state, criteria)
            save(state_path, state)
        return
    require(
        lock["reviewed"]["study"] == stamp["study"],
        "study inputs changed since review; render and review again",
    )
    require(
        lock["reviewed"]["artifact"] == stamp["artifact"],
        "reviewed artifact bytes differ; review the new rendering",
    )
    check_protocol_rows(state, "7", require_met=True)
    verify_a2_review(state, criteria)
    # Apply the current disclosure guard even to drafts rendered by older versions.
    check_report_disclosure(artifact.decode("utf-8"))
    verify_report(report_path(root, stamp["artifact"]), stamp["artifact"])
    receipt = {
        **stamp,
        "audit_schema": 1,
        "study_snapshot": store_blob(root, study),
        "revision": state["revision"],
        "checks": {
            key: rows
            for key, rows in state["checks"].items()
            if key[1] == "7" and key != OWNER_ACCEPTANCE
        },
    }
    receipts = lock.setdefault("releases", {})
    digest = sha(encode(receipt).encode())
    if digest not in receipts:
        receipts[digest] = receipt
        save(lock_path, lock)
    sys.stdout.buffer.write(artifact)


def parser():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--root", type=Path, default=Path("."))
    cmds = cli.add_subparsers(dest="command", required=True)
    init = cmds.add_parser("init")
    init.add_argument(
        "--protocol", action="store_true", help="initialize the full research protocol"
    )
    protocol = cmds.add_parser(
        "protocol", help="freeze, review, release, accept or revise a protocol study"
    )
    actions = protocol.add_subparsers(dest="action", required=True)
    actions.add_parser("freeze", help="pin the checked plan before collecting outcomes")
    for action in ("review", "release"):
        sub = actions.add_parser(action, help=f"{action} the exact rendered artifact")
        sub.add_argument("artifact", type=Path)
    accept = actions.add_parser(
        "accept", help="record an explicit owner message for a release receipt"
    )
    accept.add_argument("receipt_id", help="key in protocol-lock.json releases")
    accept.add_argument(
        "message", type=Path, help="local UTF-8 file containing the exact owner quote"
    )
    accept.add_argument(
        "--locator", required=True, help="reference to the original owner message"
    )
    revise = actions.add_parser(
        "revise", help="create a clean revision without changing this study"
    )
    revise.add_argument("destination", type=Path)
    revise.add_argument("reason")
    revise.add_argument(
        "--affected",
        action="append",
        required=True,
        help="affected checklist rule ID; repeat as needed",
    )
    revise.add_argument(
        "--input",
        action="append",
        default=[],
        help="pinned source ID to reuse; repeat as needed",
    )
    revise.add_argument(
        "--reuse-evidence",
        action="append",
        default=[],
        metavar="ID",
        help="replay an unaffected quote or calculation from its pinned source; repeat as needed",
    )
    src = cmds.add_parser(
        "source", help="capture a local file or a public HTTP(S) document"
    )
    src.add_argument("id")
    src.add_argument("input")
    src.add_argument("--origin")
    src.add_argument("--format", choices=FORMATS)
    src.add_argument(
        "--authority",
        required=True,
        choices=("primary", "secondary", "reference", "community"),
    )
    src.add_argument("--sha256", help="independently obtained publisher checksum")
    src.add_argument(
        "--planning",
        action="store_true",
        help="capture discovery or planning inputs before freeze, not outcomes",
    )
    for name in ("quote", "stats"):
        sub = cmds.add_parser(name)
        sub.add_argument("id")
        sub.add_argument("source")
        if name == "quote":
            sub.add_argument("locator")
        else:
            sub.add_argument("column")
            sub.add_argument("--baseline")
            sub.add_argument(
                "--pair-id",
                metavar="COLUMN",
                help="unique pair ID column; required for paired protocol statistics",
            )
            sub.add_argument(
                "--baseline-pair-id",
                metavar="COLUMN",
                help="independent baseline ID column to match row by row",
            )
            sub.add_argument("--unit", required=True)
            sub.add_argument(
                "--missing",
                choices=("reject", "omit"),
                default="reject",
                help="reject blank cells (default), or omit incomplete rows and report counts",
            )
    claim = cmds.add_parser("claim")
    claim.add_argument("id")
    claim.add_argument("statement")
    claim.add_argument("refs", nargs="+")
    claim.add_argument(
        "--kind",
        required=True,
        choices=("observed", "measured", "derived", "inference"),
    )
    cmds.add_parser("check")
    out = cmds.add_parser("render")
    out.add_argument("format", choices=("llm", "human"))
    out.add_argument("prose", nargs="?")
    out.add_argument("--evidence-heading", default="Доказательства")
    pack = cmds.add_parser(
        "pack", help="write a local ZIP; never publishes or deletes snapshots"
    )
    pack.add_argument("output", type=Path)
    return cli


def execute(args):
    root = args.root.resolve()
    ledger_path = root / "evidence.json"
    design_path = root / "design.json"
    command = args.command
    if command == "init":
        root.mkdir(parents=True, exist_ok=True, mode=0o700)
        require(
            not any(
                (root / name).exists()
                for name in ("evidence.json", "design.json", *PROTOCOL_FILES)
            ),
            "research already initialized",
        )
        initial_ledger: dict[str, object] = {
            "sources": {},
            "evidence": {},
            "claims": {},
        }
        if args.protocol:
            init_protocol(root, PROTOCOL_PROMPT.read_bytes())
            initial_ledger["protocol"] = True
        save(ledger_path, initial_ledger)
        save(
            design_path,
            {
                "problem": "",
                "alternatives": [],
                "selected": [],
                "method": {"kind": "", "procedure": "", "criteria": "", "controls": ""},
            },
        )
        return
    ledger = read_json(ledger_path)
    protocol = load_protocol(root)
    require(
        not ledger.get("protocol") or protocol is not None, "missing protocol manifests"
    )
    if command == "protocol":
        require(protocol is not None, "initialize a study with init --protocol")
        if protocol is not None:
            protocol_action(args, root, protocol, ledger)
        return
    if protocol is not None and command != "pack":
        _, state, lock = protocol
        if command != "source" or not args.planning or "plan_sha256" in lock:
            require_frozen(root, state, lock)
    if command in {"check", "render", "pack"}:
        plan = protocol[2].get("plan") if protocol is not None else None
        if (
            command == "pack"
            and protocol is not None
            and plan
            and plan.get("enforce_numeric_rules")
        ):
            require_frozen(root, protocol[1], protocol[2])
        verify(root, ledger, plan=plan)
        if command in {"check", "render"}:
            design_check(
                read_json(design_path), allow_no_alternatives=protocol is not None
            )
            require(bool(ledger["claims"]), "no supported claims")
        if command == "check":
            if protocol is not None:
                release_files(root, protocol)
                predecessor_files(root, protocol[1])
            print(
                encode(
                    {key: len(ledger[key]) for key in ("sources", "evidence", "claims")}
                )
            )
        elif command == "render":
            if protocol is None:
                render(args, ledger)
            else:
                _, state, lock = protocol
                with io.StringIO() as preview:
                    with redirect_stdout(preview):
                        render(args, ledger)
                    artifact = preview.getvalue().encode()
                require(len(artifact) <= LIMIT, "rendered artifact is oversized")
                lock["rendered"] = {
                    "artifact": sha(artifact),
                    "study": sha(study_bytes(state, lock, ledger)),
                }
                save(root / "protocol-lock.json", lock)
                sys.stdout.buffer.write(artifact)
        else:
            files = {"evidence.json", "design.json"} | source_files(ledger)
            if protocol is not None:
                files.update(PROTOCOL_FILES)
                files.update(predecessor_files(root, protocol[1]))
                _, _, lock = protocol
                files.update(release_files(root, protocol))
                if "reviewed" in lock:
                    digest = lock["reviewed"]["artifact"]
                    report = f"reports/{digest}"
                    if report not in files:
                        verify_report(report_path(root, digest), digest)
                        files.add(report)
            output = args.output.resolve()
            with zipfile.ZipFile(
                output, "x", compression=zipfile.ZIP_DEFLATED
            ) as bundle:
                for name in sorted(files):
                    bundle.write(root / name, name)
        return
    group, prefix = {
        "source": ("sources", "S"),
        "quote": ("evidence", "E"),
        "stats": ("evidence", "E"),
        "claim": ("claims", "C"),
    }[command]
    require(
        args.id.startswith(prefix) and re.fullmatch(ID, args.id),
        f"expected a {prefix} identifier",
    )
    require(args.id not in ledger[group], f"identifier already exists: {args.id}")
    if command == "source":
        item = capture(args, root)
    elif command == "claim":
        require(bool(args.statement.strip()), "empty claim")
        item = {"kind": args.kind, "statement": args.statement, "evidence": args.refs}
        ledger[group][args.id] = item
        verify(root, ledger, plan=protocol[2]["plan"] if protocol is not None else None)
    else:
        design_check(read_json(design_path), allow_no_alternatives=protocol is not None)
        source = ledger["sources"][args.source]
        text = blob(root, source["text"]).decode()
        item = {"kind": command, "source": args.source}
        if command == "quote":
            item["locator"] = args.locator
            item["quote"] = replay(text, item)
        else:
            require(bool(args.unit.strip()), "empty unit")
            item.update(column=args.column, baseline=args.baseline, unit=args.unit)
            if args.pair_id is not None:
                item["pair_id"] = args.pair_id
            if args.baseline_pair_id is not None:
                item["baseline_pair_id"] = args.baseline_pair_id
            if args.missing != "reject":
                item["missing"] = args.missing
            if protocol is not None:
                design = protocol[2]["plan"]["design"]
                require_missing_rule(missing_data_rules(design), args.id, args.missing)
                require_paired_rule(paired_stats_rules(design), args.id, item)
            item["result"] = replay(text, item)
    ledger[group][args.id] = item
    save(ledger_path, ledger)
    row = {"id": args.id, **item}
    print(encode(output_evidence(row) if command == "stats" else row))


def main():
    try:
        execute(parser().parse_args())
    except (
        ValueError,
        KeyError,
        OSError,
        subprocess.SubprocessError,
        OverflowError,
    ) as error:
        print(f"research: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
