#!/usr/bin/env python3
"""Validate a v3 web-research ledger and optional synthesis without mutating them."""

from __future__ import annotations

import json
import re
import sys
from datetime import date
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

URL_RE = re.compile(r"https?://[^\s)\]>]+")
MODES = {"standard", "deep"}
QUERY_METHODS = {"search", "direct"}
QUERY_STATUSES = {"useful", "empty", "irrelevant"}
SOURCE_TYPES = {"primary", "secondary", "reference", "community"}
CONFIDENCE = {"high", "medium", "low"}
VERDICTS = {"done", "need_more"}


def blank_summary() -> dict[str, Any]:
    return {
        "ok": False,
        "valid": False,
        "ready_to_synthesize": False,
        "synthesis_checked": False,
        "version": None,
        "mode": None,
        "verdict": None,
        "questions_total": None,
        "questions_covered": None,
        "queries_total": None,
        "sources_total": None,
        "claims_total": None,
        "material_claims_total": None,
        "material_claims_supported": None,
        "open_gaps": None,
        "errors": [],
    }


def nonempty_string(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def valid_date(value: Any, nullable: bool = False) -> bool:
    if value is None:
        return nullable
    if not nonempty_string(value):
        return False
    try:
        date.fromisoformat(value)
    except ValueError:
        return False
    return True


def valid_url(value: Any) -> bool:
    if not nonempty_string(value):
        return False
    parsed = urlparse(value)
    return parsed.scheme in {"http", "https"} and bool(parsed.netloc)


def unique_index(items: Any, path: str, errors: list[str]) -> dict[str, dict[str, Any]]:
    if not isinstance(items, list):
        errors.append(f"{path}: required array")
        return {}
    index: dict[str, dict[str, Any]] = {}
    for position, item in enumerate(items):
        item_path = f"{path}[{position}]"
        if not isinstance(item, dict):
            errors.append(f"{item_path}: required object")
            continue
        item_id = item.get("id")
        if not nonempty_string(item_id):
            errors.append(f"{item_path}.id: required non-empty string")
            continue
        if item_id in index:
            errors.append(f"{item_path}.id: duplicate id {item_id!r}")
            continue
        index[item_id] = item
    return index


def validate(ledger_path: Path, synthesis_path: Path | None) -> dict[str, Any]:
    summary = blank_summary()
    errors: list[str] = summary["errors"]

    if not ledger_path.is_file():
        errors.append(f"ledger: file not found: {ledger_path}")
        return summary

    try:
        ledger = json.loads(ledger_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        errors.append(f"ledger: unreadable JSON: {exc}")
        return summary
    if not isinstance(ledger, dict):
        errors.append("ledger: root must be an object")
        return summary

    version = ledger.get("version")
    summary["version"] = version if isinstance(version, int) else None
    if version != 3:
        errors.append("version: must equal 3")

    task = ledger.get("task")
    if not isinstance(task, dict):
        errors.append("task: required object")
        task = {}
    for field in ("query", "success_criteria"):
        if not nonempty_string(task.get(field)):
            errors.append(f"task.{field}: required non-empty string")
    mode = task.get("mode")
    summary["mode"] = mode if isinstance(mode, str) else None
    if mode not in MODES:
        errors.append(f"task.mode: must be one of {sorted(MODES)}")
    if not valid_date(task.get("as_of")):
        errors.append("task.as_of: required ISO date YYYY-MM-DD")

    questions = ledger.get("questions")
    question_index = unique_index(questions, "questions", errors)
    summary["questions_total"] = len(questions) if isinstance(questions, list) else None
    if isinstance(questions, list) and not questions:
        errors.append("questions: must contain at least one question")
    essential_questions: set[str] = set()
    for question_id, question in question_index.items():
        if not nonempty_string(question.get("text")):
            errors.append(f"questions[{question_id}].text: required non-empty string")
        if not isinstance(question.get("essential"), bool):
            errors.append(f"questions[{question_id}].essential: required boolean")
        elif question["essential"]:
            essential_questions.add(question_id)
    if question_index and not essential_questions:
        errors.append("questions: at least one question must be essential")

    queries = ledger.get("queries")
    query_index = unique_index(queries, "queries", errors)
    summary["queries_total"] = len(queries) if isinstance(queries, list) else None
    useful_queries: set[str] = set()
    useful_questions: set[str] = set()
    for query_id, query in query_index.items():
        question_id = query.get("question_id")
        if question_id not in question_index:
            errors.append(f"queries[{query_id}].question_id: unknown question {question_id!r}")
        if query.get("method") not in QUERY_METHODS:
            errors.append(f"queries[{query_id}].method: must be one of {sorted(QUERY_METHODS)}")
        for field in ("text", "goal"):
            if not nonempty_string(query.get(field)):
                errors.append(f"queries[{query_id}].{field}: required non-empty string")
        status = query.get("status")
        if status not in QUERY_STATUSES:
            errors.append(f"queries[{query_id}].status: must be one of {sorted(QUERY_STATUSES)}")
        elif status == "useful":
            useful_queries.add(query_id)
            if question_id in question_index:
                useful_questions.add(question_id)

    sources = ledger.get("sources")
    source_index = unique_index(sources, "sources", errors)
    summary["sources_total"] = len(sources) if isinstance(sources, list) else None
    seen_urls: set[str] = set()
    for source_id, source in source_index.items():
        url = source.get("url")
        if not valid_url(url):
            errors.append(f"sources[{source_id}].url: required http(s) URL")
        elif url in seen_urls:
            errors.append(f"sources[{source_id}].url: duplicate URL {url!r}")
        else:
            seen_urls.add(url)
        for field in ("title", "publisher"):
            if not nonempty_string(source.get(field)):
                errors.append(f"sources[{source_id}].{field}: required non-empty string")
        if source.get("source_type") not in SOURCE_TYPES:
            errors.append(f"sources[{source_id}].source_type: must be one of {sorted(SOURCE_TYPES)}")
        if not valid_date(source.get("published_at"), nullable=True):
            errors.append(f"sources[{source_id}].published_at: must be null or ISO date")
        if not valid_date(source.get("accessed_at")):
            errors.append(f"sources[{source_id}].accessed_at: required ISO date")
        query_ids = source.get("query_ids")
        if not isinstance(query_ids, list) or not query_ids:
            errors.append(f"sources[{source_id}].query_ids: required non-empty array")
        else:
            for query_id in query_ids:
                if query_id not in query_index:
                    errors.append(f"sources[{source_id}].query_ids: unknown query {query_id!r}")
                elif query_id not in useful_queries:
                    errors.append(f"sources[{source_id}].query_ids: query {query_id!r} is not useful")

    claims = ledger.get("claims")
    claim_index = unique_index(claims, "claims", errors)
    summary["claims_total"] = len(claims) if isinstance(claims, list) else None
    covered_questions: set[str] = set()
    material_claims: list[tuple[str, dict[str, Any], list[str]]] = []
    material_supported = 0
    for claim_id, claim in claim_index.items():
        question_id = claim.get("question_id")
        if question_id not in question_index:
            errors.append(f"claims[{claim_id}].question_id: unknown question {question_id!r}")
        if not nonempty_string(claim.get("text")):
            errors.append(f"claims[{claim_id}].text: required non-empty string")
        material = claim.get("material")
        if not isinstance(material, bool):
            errors.append(f"claims[{claim_id}].material: required boolean")
            material = False
        independent = claim.get("requires_independent")
        if not isinstance(independent, bool):
            errors.append(f"claims[{claim_id}].requires_independent: required boolean")
            independent = False
        if claim.get("confidence") not in CONFIDENCE:
            errors.append(f"claims[{claim_id}].confidence: must be one of {sorted(CONFIDENCE)}")

        evidence = claim.get("evidence")
        evidence_source_ids: list[str] = []
        evidence_ok = isinstance(evidence, list) and bool(evidence)
        if not evidence_ok:
            errors.append(f"claims[{claim_id}].evidence: required non-empty array")
        else:
            for position, item in enumerate(evidence):
                item_path = f"claims[{claim_id}].evidence[{position}]"
                if not isinstance(item, dict):
                    errors.append(f"{item_path}: required object")
                    evidence_ok = False
                    continue
                source_id = item.get("source_id")
                if source_id not in source_index:
                    errors.append(f"{item_path}.source_id: unknown source {source_id!r}")
                    evidence_ok = False
                else:
                    evidence_source_ids.append(source_id)
                for field in ("quote", "locator"):
                    if not nonempty_string(item.get(field)):
                        errors.append(f"{item_path}.{field}: required non-empty string")
                        evidence_ok = False

        if len(evidence_source_ids) != len(set(evidence_source_ids)):
            errors.append(f"claims[{claim_id}].evidence: duplicate source_id")
            evidence_ok = False
        if independent:
            publishers = {
                source_index[source_id].get("publisher", "").strip().casefold()
                for source_id in evidence_source_ids
                if source_id in source_index
            }
            if len(evidence_source_ids) < 2 or len(publishers) < 2:
                errors.append(
                    f"claims[{claim_id}]: independent support requires two sources from distinct publishers"
                )
                evidence_ok = False
        if evidence_ok and question_id in question_index:
            covered_questions.add(question_id)
        if material:
            material_claims.append((claim_id, claim, evidence_source_ids))
            if evidence_ok:
                material_supported += 1

    summary["questions_covered"] = len(covered_questions)
    summary["material_claims_total"] = len(material_claims)
    summary["material_claims_supported"] = material_supported

    contradictions = ledger.get("contradictions")
    if not isinstance(contradictions, list):
        errors.append("contradictions: required array")
    else:
        for position, item in enumerate(contradictions):
            item_path = f"contradictions[{position}]"
            if not isinstance(item, dict):
                errors.append(f"{item_path}: required object")
                continue
            if not nonempty_string(item.get("statement")):
                errors.append(f"{item_path}.statement: required non-empty string")
            if not nonempty_string(item.get("resolution")):
                errors.append(f"{item_path}.resolution: required non-empty string")
            source_ids = item.get("source_ids")
            if not isinstance(source_ids, list) or len(set(source_ids)) < 2:
                errors.append(f"{item_path}.source_ids: requires at least two distinct sources")
            else:
                for source_id in source_ids:
                    if source_id not in source_index:
                        errors.append(f"{item_path}.source_ids: unknown source {source_id!r}")

    gaps = ledger.get("gaps")
    if not isinstance(gaps, list):
        errors.append("gaps: required array")
        gaps = []
    else:
        for position, gap in enumerate(gaps):
            if not nonempty_string(gap):
                errors.append(f"gaps[{position}]: required non-empty string")
    summary["open_gaps"] = len(gaps)

    verdict = ledger.get("verdict")
    summary["verdict"] = verdict if isinstance(verdict, str) else None
    if verdict not in VERDICTS:
        errors.append(f"verdict: must be one of {sorted(VERDICTS)}")
    elif verdict == "done" and gaps:
        errors.append("verdict: done requires gaps=[]")
    elif verdict == "need_more" and not gaps:
        errors.append("verdict: need_more requires at least one gap")

    missing_retrieval = sorted(essential_questions - useful_questions)
    if verdict == "done" and missing_retrieval:
        errors.append(f"queries: essential questions lack useful retrieval: {missing_retrieval}")
    missing_coverage = sorted(essential_questions - covered_questions)
    if verdict == "done" and missing_coverage:
        errors.append(f"claims: essential questions lack supported claims: {missing_coverage}")
    if verdict == "done" and not material_claims:
        errors.append("claims: done requires at least one material claim")

    summary["valid"] = not errors
    summary["ready_to_synthesize"] = summary["valid"] and verdict == "done"

    if synthesis_path is not None:
        summary["synthesis_checked"] = True
        if not synthesis_path.is_file():
            errors.append(f"synthesis: file not found: {synthesis_path}")
        else:
            try:
                synthesis = synthesis_path.read_text(encoding="utf-8")
            except (OSError, UnicodeError) as exc:
                errors.append(f"synthesis: unreadable text: {exc}")
                synthesis = ""
            substantive = "\n".join(
                line for line in synthesis.splitlines() if line.strip() and not line.lstrip().startswith("#")
            ).strip()
            if len(substantive) < 80:
                errors.append("synthesis: requires at least 80 substantive non-heading characters")
            cited_urls = {match.rstrip(".,;:") for match in URL_RE.findall(synthesis)}
            unknown_urls = sorted(cited_urls - seen_urls)
            if unknown_urls:
                errors.append(f"synthesis: cites URLs absent from sources: {unknown_urls}")
            for claim_id, claim, evidence_source_ids in material_claims:
                required = 2 if claim.get("requires_independent") else 1
                cited = {
                    source_index[source_id]["url"]
                    for source_id in evidence_source_ids
                    if source_id in source_index and source_index[source_id].get("url") in cited_urls
                }
                if len(cited) < required:
                    errors.append(
                        f"synthesis: material claim {claim_id!r} needs {required} cited evidence source(s)"
                    )

    summary["valid"] = not errors
    summary["ready_to_synthesize"] = summary["valid"] and verdict == "done"
    summary["ok"] = summary["ready_to_synthesize"] and summary["synthesis_checked"]
    return summary


def main() -> int:
    if len(sys.argv) not in {2, 3} or sys.argv[1] in {"-h", "--help"}:
        output = blank_summary()
        output["errors"] = [
            "usage: scout-research-state.py <research.json> [synthesis.md]"
        ]
        print(json.dumps(output, ensure_ascii=False, indent=2))
        return 2

    ledger_path = Path(sys.argv[1]).expanduser()
    synthesis_path = Path(sys.argv[2]).expanduser() if len(sys.argv) == 3 else None
    try:
        summary = validate(ledger_path, synthesis_path)
    except Exception as exc:  # keep degraded output machine-readable
        summary = blank_summary()
        summary["errors"] = [f"unexpected validator error: {type(exc).__name__}: {exc}"]
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0 if summary["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
