#!/usr/bin/env python3
"""
Fail-closed validator for rdd/bestpractices YAML datasets (schema v3: 00-cross-cutting + 8 stages + 4 kinds).
Exit codes:
  0 = all checks passed
  2 = validation error(s) found
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import Any

import yaml

STAGES = {
    "00-cross-cutting": ("Сквозные практики (все этапы)", 0),
    "01-analysis": ("Аналитика задачи", 1),
    "02-research": ("Ресерч", 2),
    "03-research-review": ("Ревью ресерча", 3),
    "04-design": ("Проектирование", 4),
    "05-prototyping": ("Прототипирование", 5),
    "06-implementation": ("Разработка", 6),
    "07-review": ("Ревью", 7),
    "08-integration": ("Интеграция", 8),
}

ALLOWED_KINDS = {"procedure", "research_method", "probe_oracle", "engineering_rule"}

# Canonical 2-level taxonomy (stage -> category -> (title_ru, description_en))
CATEGORIES: dict[str, dict[str, tuple[str, str]]] = {
    "00-cross-cutting": {
        "poc": ("Быстрый прототип на любом этапе", "On-demand risk-retiring probe PoCs to replace guessing with evidence at any stage."),
        "review": ("Итеративное ревью каждого этапа", "1-3 pass blind-spot and contradiction review before closing any stage."),
    },
    "01-analysis": {
        "outcome": ("Целевой результат и планирование", "Result cards, boundaries, project delivery plans, and cost-benefit framing."),
        "requirements": ("Интервью, требования и плохие пути", "Adversarial interviews, EARS requirements, failure scenarios, and invariants."),
    },
    "02-research": {
        "options": ("Методология, поиск и сравнение", "Research methodology design, scout PoCs, option discovery, comparative evaluation."),
        "profiling": ("Профайлинг данных и систем", "Zero-cost dry-run profiling, volume/noise audits, and reporting."),
    },
    "03-research-review": {
        "screening": ("Дистиллят, методология и отсев", "Evidence-based method compliance, verbatim fact distillate, mandatory screening."),
        "feasibility": ("Оценка реализуемости", "Design and network feasibility against constraints."),
    },
    "04-design": {
        "architecture": ("Архитектура и данные", "Evidence-anchored architecture, adversarial design gates, system/data/DB/network design."),
        "process": ("Процессы и контрольные точки", "Reusable workflow models and decision control gates."),
    },
    "05-prototyping": {
        "probe": ("Риск-снимающие прототипы", "Stage 5 deep architectural probes, modeling, and benchmark environments."),
        "oracle": ("Эталонные оракулы и калибровка", "Calibrated Frozen Judges with reference=0 and planted-bad!=0."),
    },
    "06-implementation": {
        "service": ("Сервисы, автоматизация и код", "Service operations, scheduled jobs, notifications, software/data changes."),
        "testing": ("Мотивированные тесты и TDD", "Spec/oracle-traced behavior tests, red-first TDD slices, test design artifacts."),
    },
    "07-review": {
        "audit": ("Независимое ревью и проверки", "Zero-Trust 6-point audit, docs/compat/modification review, defect reports."),
        "metrics": ("Метрики и производительность", "Measured process/network performance reports and data verification."),
    },
    "08-integration": {
        "delivery": ("Интеграция, релиз и эксплуатация", "Live wiring, product impact checks, release readiness, deploy/recovery, hygiene, gate close."),
    },
}

ID_RE = re.compile(r"^[a-z][a-z0-9_]{2,63}$")

VAGUE_PATTERNS = [
    re.compile(r"^\s*(looks good|check quality|verify it works|ensure quality|test everything|review carefully|make sure it works|something goes wrong|handle errors)\.?\s*$", re.I),
    re.compile(r"^\s*(всё работает|проверить качество|выглядит хорошо|убедиться что работает|что-то пошло не так)\.?\s*$", re.I),
]

ALLOWED_MATERIALITY = {"required", "conditional", "project"}
ALLOWED_STATUS = {"verified", "draft"}


def _nonempty_str(val: Any, min_len: int = 10) -> bool:
    return isinstance(val, str) and len(val.strip()) >= min_len


def _nonempty_str_list(val: Any, min_items: int = 1, min_len: int = 15) -> bool:
    return (
        isinstance(val, list)
        and len(val) >= min_items
        and all(_nonempty_str(item, min_len) for item in val)
    )


def validate_practice_file(filepath: Path, datasets_root: Path) -> tuple[list[str], dict[str, Any] | None]:
    errors: list[str] = []
    rel = filepath.relative_to(datasets_root)
    parts = rel.parts
    if len(parts) != 3 or not parts[2].endswith(".yaml"):
        return [f"{rel}: expected path layout <stage>/<category>/<id>.yaml"], None
    dir_stage, dir_cat, filename = parts
    file_stem = filename[:-5]

    try:
        raw = yaml.safe_load(filepath.read_text(encoding="utf-8"))
    except Exception as exc:
        return [f"{rel}: YAML parse error: {exc}"], None

    if not isinstance(raw, dict):
        return [f"{rel}: root must be a YAML mapping"], None

    pid = raw.get("id")
    kind = raw.get("kind")
    stage = raw.get("stage")
    category = raw.get("category")
    status = raw.get("status")

    if not isinstance(pid, str) or not ID_RE.match(pid):
        errors.append(f"{rel}: invalid 'id' ({pid!r}); must match {ID_RE.pattern}")
    elif pid != file_stem:
        errors.append(f"{rel}: 'id' ({pid}) does not match filename stem ({file_stem})")

    if kind not in ALLOWED_KINDS:
        errors.append(f"{rel}: invalid 'kind' ({kind!r}); expected one of {sorted(ALLOWED_KINDS)}")

    if stage not in STAGES:
        errors.append(f"{rel}: invalid 'stage' ({stage!r}); expected one of {sorted(STAGES)}")
    elif stage != dir_stage:
        errors.append(f"{rel}: 'stage' ({stage}) does not match directory ({dir_stage})")

    valid_cats = CATEGORIES.get(stage, {}) if isinstance(stage, str) else {}
    if not isinstance(category, str) or category not in valid_cats:
        errors.append(f"{rel}: invalid 'category' ({category!r}) for stage {stage!r}; expected one of {sorted(valid_cats)}")
    elif category != dir_cat:
        errors.append(f"{rel}: 'category' ({category}) does not match directory ({dir_cat})")

    if status not in ALLOWED_STATUS:
        errors.append(f"{rel}: invalid 'status' ({status!r}); expected one of {sorted(ALLOWED_STATUS)}")

    if not _nonempty_str(raw.get("title_ru"), 6):
        errors.append(f"{rel}: 'title_ru' must be a non-empty Russian title (>=6 chars)")
    elif not re.search(r"[а-яА-ЯёЁ]", raw["title_ru"]):
        errors.append(f"{rel}: 'title_ru' must contain Cyrillic characters for Russian retrieval")

    if not _nonempty_str(raw.get("summary_en"), 15):
        errors.append(f"{rel}: 'summary_en' must be a non-empty English summary (>=15 chars)")

    if not _nonempty_str(raw.get("applies"), 20):
        errors.append(f"{rel}: 'applies' must clearly state when this practice applies (>=20 chars)")

    if not _nonempty_str(raw.get("excludes"), 15):
        errors.append(f"{rel}: 'excludes' must explicitly state what is out of scope (>=15 chars)")

    for tag_field, require_cyrillic in [("tags_ru", True), ("tags_en", False)]:
        tags = raw.get(tag_field)
        if not isinstance(tags, list) or len(tags) < 3:
            errors.append(f"{rel}: '{tag_field}' must be a list of >=3 search keywords")
        else:
            bad_tags = [t for t in tags if not isinstance(t, str) or len(t.strip()) < 2]
            if bad_tags:
                errors.append(f"{rel}: '{tag_field}' contains invalid entries: {bad_tags}")
            norm_tags = [t.strip().lower() for t in tags if isinstance(t, str)]
            if len(norm_tags) != len(set(norm_tags)):
                errors.append(f"{rel}: '{tag_field}' contains duplicate tags")
            if require_cyrillic and not any(isinstance(t, str) and re.search(r"[а-яА-ЯёЁ]", t) for t in tags):
                errors.append(f"{rel}: 'tags_ru' must contain Cyrillic search keywords")

    inputs = raw.get("inputs")
    if not isinstance(inputs, list) or len(inputs) < 1:
        errors.append(f"{rel}: 'inputs' must be a non-empty list")
    else:
        for idx, inp in enumerate(inputs):
            if not isinstance(inp, dict):
                errors.append(f"{rel}: inputs[{idx}] must be a mapping")
                continue
            if not _nonempty_str(inp.get("name"), 2):
                errors.append(f"{rel}: inputs[{idx}].name missing")
            if inp.get("materiality") not in ALLOWED_MATERIALITY:
                errors.append(f"{rel}: inputs[{idx}].materiality must be in {sorted(ALLOWED_MATERIALITY)}")
            if not _nonempty_str(inp.get("question"), 10):
                errors.append(f"{rel}: inputs[{idx}].question must be >=10 chars")

    steps = raw.get("steps")
    if not isinstance(steps, list) or len(steps) < 1:
        errors.append(f"{rel}: 'steps' must be a non-empty list")
    else:
        seen_sids: set[str] = set()
        for idx, st in enumerate(steps):
            if not isinstance(st, dict):
                errors.append(f"{rel}: steps[{idx}] must be a mapping")
                continue
            sid = st.get("id")
            if not _nonempty_str(sid, 2):
                errors.append(f"{rel}: steps[{idx}].id missing")
            elif sid in seen_sids:
                errors.append(f"{rel}: duplicate step id '{sid}'")
            else:
                seen_sids.add(sid)
            if not _nonempty_str(st.get("action"), 20):
                errors.append(f"{rel}: steps[{idx}].action must be concrete (>=20 chars)")
            if not _nonempty_str(st.get("condition"), 10):
                errors.append(f"{rel}: steps[{idx}].condition must be >=10 chars")

    # Kind-specific contract validation
    if kind == "procedure":
        if not _nonempty_str(raw.get("return_trigger"), 15):
            errors.append(f"{rel}: kind='procedure' requires 'return_trigger' (>=15 chars)")
    elif kind == "research_method":
        if not _nonempty_str(raw.get("method_selection"), 15):
            errors.append(f"{rel}: kind='research_method' requires 'method_selection' (>=15 chars)")
        if not _nonempty_str_list(raw.get("evidence_rules"), 1, 15):
            errors.append(f"{rel}: kind='research_method' requires 'evidence_rules' (>=1 concrete rule)")
        if not _nonempty_str_list(raw.get("disqualifiers"), 1, 15):
            errors.append(f"{rel}: kind='research_method' requires 'disqualifiers' (>=1 concrete disqualifier)")
    elif kind == "probe_oracle":
        if not _nonempty_str(raw.get("hypothesis"), 15):
            errors.append(f"{rel}: kind='probe_oracle' requires 'hypothesis' (>=15 chars)")
        cal = raw.get("calibration")
        if not isinstance(cal, dict) or not _nonempty_str(cal.get("reference_pass"), 15) or not _nonempty_str(cal.get("planted_bad_fail"), 15):
            errors.append(f"{rel}: kind='probe_oracle' requires calibration.reference_pass and calibration.planted_bad_fail (>=15 chars each)")
        if not _nonempty_str(raw.get("stop_threshold"), 15):
            errors.append(f"{rel}: kind='probe_oracle' requires 'stop_threshold' (>=15 chars)")
    elif kind == "engineering_rule":
        rules = raw.get("rules")
        if not isinstance(rules, list) or len(rules) < 1:
            errors.append(f"{rel}: kind='engineering_rule' requires non-empty 'rules' list")

    checks = raw.get("checks")
    if not isinstance(checks, list) or len(checks) < 1:
        errors.append(f"{rel}: 'checks' must be a non-empty list of observable criteria")
    else:
        for idx, chk in enumerate(checks):
            if not isinstance(chk, dict):
                errors.append(f"{rel}: checks[{idx}] must be a mapping with 'criterion' and 'evidence'")
                continue
            crit = chk.get("criterion")
            evid = chk.get("evidence")
            if not _nonempty_str(crit, 20):
                errors.append(f"{rel}: checks[{idx}].criterion must be concrete (>=20 chars)")
            elif any(pat.match(crit) for pat in VAGUE_PATTERNS):
                errors.append(f"{rel}: checks[{idx}].criterion is vague/unverifiable: {crit!r}")
            if not _nonempty_str(evid, 15):
                errors.append(f"{rel}: checks[{idx}].evidence must specify concrete observable proof (>=15 chars)")
            elif any(pat.match(evid) for pat in VAGUE_PATTERNS):
                errors.append(f"{rel}: checks[{idx}].evidence is vague/unverifiable: {evid!r}")
            if isinstance(crit, str) and isinstance(evid, str) and crit.strip().lower() == evid.strip().lower():
                errors.append(f"{rel}: checks[{idx}].evidence must not duplicate criterion verbatim")

    bad_paths = raw.get("bad_paths")
    if not isinstance(bad_paths, list) or len(bad_paths) < 1:
        errors.append(f"{rel}: 'bad_paths' must have >=1 explicit failure case")
    else:
        for idx, bp in enumerate(bad_paths):
            if not isinstance(bp, dict):
                errors.append(f"{rel}: bad_paths[{idx}] must be a mapping with 'case' and 'invariant'")
                continue
            case_s = bp.get("case")
            inv_s = bp.get("invariant")
            if not _nonempty_str(case_s, 10) or (isinstance(case_s, str) and any(pat.match(case_s) for pat in VAGUE_PATTERNS)):
                errors.append(f"{rel}: bad_paths[{idx}].case must be concrete (>=10 chars)")
            if not _nonempty_str(inv_s, 15) or (isinstance(inv_s, str) and any(pat.match(inv_s) for pat in VAGUE_PATTERNS)):
                errors.append(f"{rel}: bad_paths[{idx}].invariant must be concrete (>=15 chars)")

    sources = raw.get("sources")
    if not isinstance(sources, list) or len(sources) < 1:
        errors.append(f"{rel}: 'sources' must have >=1 traceable source reference")
    else:
        for idx, src in enumerate(sources):
            if not isinstance(src, dict):
                errors.append(f"{rel}: sources[{idx}] must be a mapping with 'ref' and 'origin'")
                continue
            if not _nonempty_str(src.get("ref"), 2):
                errors.append(f"{rel}: sources[{idx}].ref missing")
            if not _nonempty_str(src.get("origin"), 5):
                errors.append(f"{rel}: sources[{idx}].origin missing")

    rules = raw.get("rules", [])
    if rules is not None:
        if not isinstance(rules, list):
            errors.append(f"{rel}: 'rules' must be a list when present")
        else:
            for idx, rule in enumerate(rules):
                if (
                    not isinstance(rule, dict)
                    or not _nonempty_str(rule.get("id"), 2)
                    or not _nonempty_str(rule.get("condition"), 10)
                    or not _nonempty_str(rule.get("guidance"), 15)
                ):
                    errors.append(f"{rel}: rules[{idx}] must have 'id', 'condition' (>=10 chars), and 'guidance' (>=15 chars)")

    return errors, raw if not errors else None


def validate_directory(datasets_root: Path, require_all_stages: bool = True, allow_drafts: bool = False) -> tuple[list[str], list[dict[str, Any]]]:
    errors: list[str] = []
    valid_practices: list[dict[str, Any]] = []
    seen_ids: dict[str, Path] = {}
    stage_verified_counts: dict[str, int] = {s: 0 for s in STAGES}

    if not datasets_root.is_dir():
        return [f"datasets directory not found: {datasets_root}"], []

    all_files = sorted(p for p in datasets_root.rglob("*") if p.is_file())
    stray = [p for p in all_files if p.suffix != ".yaml"]
    for sp in stray:
        errors.append(f"{sp.relative_to(datasets_root)}: stray non-.yaml file is forbidden inside datasets/")

    yaml_files = [p for p in all_files if p.suffix == ".yaml"]
    if not yaml_files:
        return errors + [f"no .yaml files found under {datasets_root}"], []

    for fp in yaml_files:
        f_errors, parsed = validate_practice_file(fp, datasets_root)
        if f_errors:
            errors.extend(f_errors)
            continue
        assert parsed is not None
        pid = parsed["id"]
        if pid in seen_ids:
            errors.append(f"duplicate practice id '{pid}' in {fp} and {seen_ids[pid]}")
            continue
        seen_ids[pid] = fp
        if parsed["status"] == "draft" and not allow_drafts:
            errors.append(f"{fp.relative_to(datasets_root)}: status='draft' rejected without --allow-drafts")
            continue
        if parsed["status"] == "verified":
            stage_verified_counts[parsed["stage"]] += 1
        parsed["_rel_path"] = str(fp.relative_to(datasets_root))
        valid_practices.append(parsed)

    if require_all_stages:
        empty_stages = [s for s, cnt in stage_verified_counts.items() if cnt == 0]
        if empty_stages:
            errors.append(f"stages with zero verified practices: {', '.join(empty_stages)}")

    return errors, valid_practices


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate rdd/bestpractices YAML dataset files (v3).")
    default_root = Path(__file__).resolve().parent.parent / "datasets"
    parser.add_argument("--datasets", type=Path, default=default_root, help="Path to datasets root")
    parser.add_argument("--file", type=Path, default=None, help="Validate a single YAML file")
    parser.add_argument("--allow-drafts", action="store_true", help="Allow status='draft' files")
    parser.add_argument("--no-stage-coverage", action="store_true", help="Do not require all stages to be populated")
    args = parser.parse_args(argv)

    if args.file:
        errs, _ = validate_practice_file(args.file.resolve(), args.datasets.resolve())
        if errs:
            for e in errs:
                print(f"ERROR: {e}", file=sys.stderr)
            return 2
        print(f"OK: {args.file}")
        return 0

    errs, practices = validate_directory(
        args.datasets.resolve(),
        require_all_stages=not args.no_stage_coverage,
        allow_drafts=args.allow_drafts,
    )
    if errs:
        for e in errs:
            print(f"ERROR: {e}", file=sys.stderr)
        print(f"FAILED: {len(errs)} validation error(s)", file=sys.stderr)
        return 2

    by_stage: dict[str, int] = {}
    for p in practices:
        by_stage[p["stage"]] = by_stage.get(p["stage"], 0) + 1
    summary = ", ".join(f"{s}={by_stage.get(s, 0)}" for s in sorted(STAGES))
    print(f"OK: {len(practices)} valid practices ({summary})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
