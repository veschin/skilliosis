#!/usr/bin/env python3
# portable-ignore-file: test fixtures intentionally plant forbidden paths and bad frontmatter.
"""Calibrated Frozen Judge & TZ-traced bad-path tests for validate-skills.py."""

from __future__ import annotations

import importlib.util
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

sys.dont_write_bytecode = True

SCRIPT_PATH = Path(__file__).resolve().parent / "validate-skills.py"
SPEC = importlib.util.spec_from_file_location("validate_skills", SCRIPT_PATH)
assert SPEC and SPEC.loader
MOD = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MOD
SPEC.loader.exec_module(MOD)


def _write_skill(store: Path, slug: str, skill_md: str, extras: dict[str, str] | None = None) -> Path:
    d = store / slug
    d.mkdir(parents=True, exist_ok=True)
    (d / "SKILL.md").write_text(skill_md, encoding="utf-8")
    for rel, body in (extras or {}).items():
        p = d / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(body, encoding="utf-8")
    return d


class CalibratedJudgeTests(unittest.TestCase):
    """Bad paths FIRST (planted-bad != 0), then positive reference (reference == 0)."""

    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="skills-judge-"))
        self.store = self.tmp / ".agents" / "skills"
        self.store.mkdir(parents=True)

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    # --- Bad paths: frontmatter format compatibility across 6 harnesses ---

    def test_bad_yaml_unquoted_colon_fails(self) -> None:
        _write_skill(self.store, "bad-yaml", "---\nname: bad-yaml\ndescription: broken: colon: here\n---\n# X\n")
        _, findings = MOD.validate_store(self.store)
        self.assertIn("FM_YAML", {f.rule for f in findings})

    def test_bad_fallback_yaml_unclosed_quote_and_indicators(self) -> None:
        _, err1 = MOD.parse_frontmatter('---\nname: ok\ndescription: "unclosed\n---\n', use_fallback=True)
        self.assertIsNotNone(err1)
        _, err2 = MOD.parse_frontmatter("---\nname: ok\ndescription: @leading-at\n---\n", use_fallback=True)
        self.assertIsNotNone(err2)
        _, err3 = MOD.parse_frontmatter("---\nname: ok\ndescription: #comment-like\n---\n", use_fallback=True)
        self.assertIsNotNone(err3)
        parsed, err4 = MOD.parse_frontmatter("---\nname: ok\ndescription: |\n  line1\n  line2\n---\n", use_fallback=True)
        self.assertIsNone(err4)
        self.assertEqual(parsed["description"], "line1\nline2")

    def test_bad_description_over_1024_including_raw_whitespace_fails(self) -> None:
        _write_skill(self.store, "too-long", f'---\nname: too-long\ndescription: "{"a" * 1024} "\n---\n# X\n')
        _, findings = MOD.validate_store(self.store)
        self.assertIn("FM_DESC", {f.rule for f in findings})

    def test_bad_name_mismatch_and_slug_fails(self) -> None:
        _write_skill(self.store, "dir-name", '---\nname: Wrong_Name\ndescription: "Valid desc."\n---\n# X\n')
        _, findings = MOD.validate_store(self.store)
        self.assertIn("FM_NAME", {f.rule for f in findings})

    def test_bad_duplicate_skill_name_across_nested_subskill_fails(self) -> None:
        _write_skill(
            self.store,
            "parent-skill",
            '---\nname: parent-skill\ndescription: "Parent."\n---\n',
            extras={"sub/SKILL.md": '---\nname: collided\ndescription: "Nested subskill."\n---\n'},
        )
        _write_skill(self.store, "collided", '---\nname: collided\ndescription: "Top-level."\n---\n')
        _, findings = MOD.validate_store(self.store)
        self.assertIn("FM_DUPLICATE_NAME", {f.rule for f in findings})

    def test_bad_nonstandard_frontmatter_keys_fail(self) -> None:
        _write_skill(
            self.store,
            "extra-fm",
            '---\nname: extra-fm\ndescription: "Desc."\nx-omp-provenance:\n  generator: manage_skill\n---\n# X\n',
        )
        _, findings = MOD.validate_store(self.store)
        self.assertIn("FM_KEYS", {f.rule for f in findings})

    def test_bad_optional_frontmatter_types_fail(self) -> None:
        _write_skill(
            self.store,
            "bad-types",
            (
                "---\n"
                "name: bad-types\n"
                'description: "Valid."\n'
                "license: 123\n"
                "compatibility: 456\n"
                "metadata: not-a-map\n"
                "allowed-tools: [a, b]\n"
                'disable-model-invocation: "yes"\n'
                "argument-hint: 999\n"
                "---\n"
            ),
        )
        _, findings = MOD.validate_store(self.store)
        type_errs = [f for f in findings if f.rule == "FM_TYPE"]
        self.assertEqual(len(type_errs), 6)

    def test_bad_depth_2_category_dir_fails(self) -> None:
        _write_skill(
            self.store,
            "category/nested",
            '---\nname: nested\ndescription: "Depth 2 skill invisible to agy/omp."\n---\n# X\n',
        )
        _, findings = MOD.validate_store(self.store)
        self.assertIn("DIR_DEPTH", {f.rule for f in findings})

    def test_bad_forbidden_artifacts_and_symlinks_fail(self) -> None:
        d = _write_skill(self.store, "dirty-skill", '---\nname: dirty-skill\ndescription: "Dirty."\n---\n# X\n')
        (d / ".git").mkdir()
        (d / ".DS_Store").write_text("x", encoding="utf-8")
        os.symlink(d / "nonexistent", d / "broken-link")
        outside = self.tmp / "outside.txt"
        outside.write_text("secret", encoding="utf-8")
        os.symlink(outside, d / "escape-link")
        _, findings = MOD.validate_store(self.store)
        rules = {f.rule for f in findings}
        self.assertIn("FORBIDDEN_ARTIFACT", rules)
        self.assertIn("BROKEN_SYMLINK", rules)
        self.assertIn("SYMLINK_ESCAPE", rules)

    # --- Bad paths: zero-hardcode portability rules ---

    def test_bad_hardcoded_home_linux_macos_windows_tilde_user_fail(self) -> None:
        _write_skill(
            self.store,
            "hardcoded-home",
            (
                "---\nname: hardcoded-home\ndescription: \"Valid.\"\n---\n"
                "Linux: `/home/alice/bin/tool`\n"
                "macOS: `/Users/bob/bin/tool`\n"
                "Windows: `C:\\Users\\carol\\app`\n"
                "TildeUser: `~dave/bin/tool`\n"
            ),
        )
        _, findings = MOD.validate_store(self.store)
        home_errs = [f for f in findings if f.rule == "PORTABLE_HOME"]
        self.assertEqual(len(home_errs), 4)

    def test_bad_hardcoded_harness_paths_including_path_home_join_and_non_md_exts(self) -> None:
        _write_skill(
            self.store,
            "hardcoded-harness",
            '---\nname: hardcoded-harness\ndescription: "Valid."\n---\nRun `~/.omp/agent/managed-skills/foo/run.sh`.\n',
            extras={
                "scripts/tool.py": 'from pathlib import Path\nCLI = Path.home() / ".gemini/config/skills/foo/run"\n',
                "scripts/extra.lua": 'local p = "/home/alice/secret.lua"\n',
                "scripts/extra.rb": 'P = "$CODEX_HOME/skills/foo"\n',
            },
        )
        _, findings = MOD.validate_store(self.store)
        rules = {(Path(f.path).name, f.rule) for f in findings}
        self.assertIn(("SKILL.md", "PORTABLE_HARNESS_PATH"), rules)
        self.assertIn(("tool.py", "PORTABLE_HARNESS_PATH"), rules)
        self.assertIn(("extra.lua", "PORTABLE_HOME"), rules)
        self.assertIn(("extra.rb", "PORTABLE_HARNESS_PATH"), rules)

    def test_bad_bare_portable_ignore_without_structured_reason_fails(self) -> None:
        _write_skill(
            self.store,
            "bare-ignore",
            (
                "---\n"
                "name: bare-ignore\n"
                'description: "portable-ignore-file: should not work inside frontmatter"\n'
                "---\n"
                "Run `/home/alice/x` portable-ignore\n"
            ),
        )
        _, findings = MOD.validate_store(self.store)
        self.assertIn("PORTABLE_HOME", {f.rule for f in findings})

    def test_bad_skill_uri_fails(self) -> None:
        _write_skill(
            self.store,
            "skill-uri",
            '---\nname: skill-uri\ndescription: "Valid."\n---\nSee `skill://other-skill`.\n',
        )
        _, findings = MOD.validate_store(self.store)
        self.assertIn("PORTABLE_SKILL_URI", {f.rule for f in findings})

    # --- Bad paths: doctor shadow, consumer, and live probe checks ---

    def test_bad_doctor_detects_shadow_legacy_omp_broken_symlink_and_consumers(self) -> None:
        _write_skill(self.store, "demo", '---\nname: demo\ndescription: "Valid demo skill."\n---\n# Demo\n')
        _write_skill(self.tmp / ".gemini" / "config" / "skills", "demo", '---\nname: demo\ndescription: "Shadow."\n---\n')
        _write_skill(self.tmp / ".omp" / "skills", "legacy", '---\nname: legacy\ndescription: "Legacy OMP."\n---\n')
        os.symlink(self.tmp / "missing-target", self.tmp / ".omp" / "skills" / "dangling")
        (self.tmp / ".pi" / "agent").mkdir(parents=True)
        os.symlink(self.tmp / "wrong-store", self.tmp / ".pi" / "agent" / "skills")
        (self.tmp / ".gemini" / "config" / "GEMINI.md").write_text(
            "See /home/alice/.gemini/config/skills/demo/SKILL.md\n", encoding="utf-8"
        )
        (self.tmp / ".omp" / "agent").mkdir(parents=True)
        (self.tmp / ".omp" / "agent" / "AGENTS.md").write_text(
            "Run /home/alice/bin/foo\n", encoding="utf-8"
        )

        # Ambient SKILLS_STORE must not override --home
        with mock.patch.dict(os.environ, {"SKILLS_STORE": "/nonexistent/env/store"}):
            summary, findings = MOD.run_doctor(MOD.default_store(self.tmp, explicit_home=True), self.tmp, live=False)
        rules = {f.rule for f in findings}
        self.assertGreater(summary["errors"], 0)
        self.assertIn("SHADOW_SKILL", rules)
        self.assertIn("SHADOW_BROKEN_SYMLINK", rules)
        self.assertIn("SHADOW_SYMLINK", rules)
        self.assertIn("CLAUDE_BRIDGE", rules)
        self.assertIn("CONSUMER_STALE_PATH", rules)
        self.assertIn("CONSUMER_HARDCODED_HOME", rules)

    def test_bad_live_probes_catch_codex_system_alias_duplicates_and_no_cli(self) -> None:
        raw_codex = json.dumps(
            [
                {
                    "content": [
                        {
                            "text": (
                                "<skills_instructions>\n"
                                "### Skill roots\n"
                                f"- `r0` = `{self.store}`\n"
                                f"- `r1` = `{self.tmp / '.codex/skills/.system'}`\n"
                                "### Available skills\n"
                                "- imagegen: Builtin. (file: r1/imagegen/SKILL.md)\n"
                                "- dup-skill: First. (file: r0/dup-skill/SKILL.md)\n"
                                "- dup-skill: Second. (file: r0/nested/dup-skill/SKILL.md)\n"
                                "</skills_instructions>"
                            )
                        }
                    ]
                }
            ]
        )
        user_skills, sys_skills = MOD._parse_codex_prompt_skills(raw_codex, self.tmp)
        self.assertEqual(sys_skills, {"imagegen"})
        self.assertNotIn("imagegen", user_skills)
        self.assertEqual(len(user_skills["dup-skill"]), 2)

        # When zero CLIs exist on PATH, --live must fail with LIVE_NO_HARNESS
        findings: list[MOD.Finding] = []
        with mock.patch.object(MOD.shutil, "which", return_value=None):
            MOD.run_live_probes(self.store, self.tmp, {"demo"}, findings)
        self.assertIn("LIVE_NO_HARNESS", {f.rule for f in findings})

    def test_omp_ignored_skills_fallback_parser(self) -> None:
        cfg = self.tmp / ".omp" / "agent" / "config.yml"
        cfg.parent.mkdir(parents=True)
        cfg.write_text("skills:\n  customDirectories: []\n  ignoredSkills:\n    - beads\n    - vhs\n", encoding="utf-8")
        self.assertEqual(MOD._read_omp_ignored_skills(self.tmp, use_fallback=True), {"beads", "vhs"})

    # --- CLI modes & git pre-commit hook E2E ---

    def test_cli_skill_filter_json_and_portable_pre_commit_hook(self) -> None:
        # Copy validator into temp store as write-a-skill so hook executes it cleanly
        was = _write_skill(
            self.store,
            "write-a-skill",
            '---\nname: write-a-skill\ndescription: "Skill authoring."\n---\n',
        )
        (was / "scripts").mkdir()
        shutil.copy2(SCRIPT_PATH, was / "scripts" / "validate-skills.py")
        _write_skill(self.store, "good-skill", '---\nname: good-skill\ndescription: "Good."\n---\n`$HOME/bin`\n')

        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = MOD.main(["validate", "--store", str(self.store), "--skill", "good-skill", "--json"])
        self.assertEqual(rc, 0)
        payload = json.loads(buf.getvalue())
        self.assertEqual(payload["skills_checked"], 1)
        self.assertEqual(payload["errors"], 0)

        # Init git repo and install hook; verify hook has zero hardcoded /home/ and rejects bad commit
        subprocess.run(["git", "-C", str(self.store), "init", "-q"], check=True)
        subprocess.run(["git", "-C", str(self.store), "config", "user.name", "Test"], check=True)
        subprocess.run(["git", "-C", str(self.store), "config", "user.email", "t@example.com"], check=True)
        self.assertEqual(MOD.install_hook(self.store), 0)
        hook_text = (self.store / ".git" / "hooks" / "pre-commit").read_text(encoding="utf-8")
        self.assertIsNone(MOD.HOME_HARDCODE_RE.search(hook_text))

        # Good commit passes hook
        subprocess.run(["git", "-C", str(self.store), "add", "-A"], check=True)
        r_ok = subprocess.run(["git", "-C", str(self.store), "commit", "-m", "init"], capture_output=True, text=True)
        self.assertEqual(r_ok.returncode, 0, r_ok.stdout + r_ok.stderr)

        # Plant bad skill -> commit MUST be rejected by pre-commit hook
        _write_skill(self.store, "bad-commit", '---\nname: bad-commit\ndescription: "Bad."\n---\n/home/alice/leak\n')
        subprocess.run(["git", "-C", str(self.store), "add", "-A"], check=True)
        r_bad = subprocess.run(["git", "-C", str(self.store), "commit", "-m", "bad"], capture_output=True, text=True)
        self.assertNotEqual(r_bad.returncode, 0)

    # --- Happy path: calibrated reference MUST pass with exit 0 ---

    def test_reference_clean_store_and_doctor_pass(self) -> None:
        _write_skill(
            self.store,
            "demo",
            (
                "---\n"
                "name: demo\n"
                'description: "Use when running demo checks."\n'
                "---\n\n"
                'SKILL_ROOT="${SKILL_ROOT:-$HOME/.agents/skills/demo}"\n'
                'Run `python3 "$SKILL_ROOT/scripts/run.py"` with `$HOME/.config/demo.json`.\n'
                "Homebrew Linux prefix: `/home/linuxbrew/.linuxbrew/bin/tool`\n"
                "Literal mount: `/home/alice/srv` <!-- portable-ignore: remote mount doc -->\n"
            ),
            extras={
                "scripts/run.py": "#!/usr/bin/env python3\nfrom pathlib import Path\nROOT = Path(__file__).resolve().parent.parent\n",
                "agents/openai.yaml": 'interface:\n  display_name: "Demo"\n',
            },
        )
        (self.tmp / ".claude").mkdir(parents=True)
        os.symlink(self.store, self.tmp / ".claude" / "skills")
        (self.tmp / ".gemini" / "config").mkdir(parents=True)
        (self.tmp / ".gemini" / "config" / "GEMINI.md").write_text(
            "See `$HOME/.agents/skills/demo/SKILL.md`.\n", encoding="utf-8"
        )
        _write_skill(
            self.tmp / ".codex" / "skills" / ".system",
            "builtin-sys",
            '---\nname: builtin-sys\ndescription: "Codex builtin."\n---\n',
        )

        rc = MOD.main(["doctor", "--store", str(self.store), "--home", str(self.tmp)])
        self.assertEqual(rc, 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
