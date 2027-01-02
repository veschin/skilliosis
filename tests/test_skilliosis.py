#!/usr/bin/env python3
"""Tests for skilliosis.py skill manager (bad paths first, then happy paths)."""

from __future__ import annotations

import io
import json
import os
import stat
import subprocess
import sys
import tarfile
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT = REPO_ROOT / "skilliosis.py"


def run_cli(
    args: list[str],
    *,
    home: Path,
    cwd: Path | None = None,
    stdin_text: str | None = None,
    env_extra: dict[str, str] | None = None,
) -> subprocess.CompletedProcess[str]:
    env = {
        "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
        "HOME": str(home),
        "LANG": "C.UTF-8",
    }
    if env_extra:
        env.update(env_extra)
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        cwd=str(cwd or REPO_ROOT),
        env=env,
        input=stdin_text,
        text=True,
        capture_output=True,
        timeout=30,
    )


def make_source_repo(root: Path) -> Path:
    skills = root / "skills"
    (skills / "d2" / "scripts").mkdir(parents=True)
    (skills / "d2" / "SKILL.md").write_text(
        '---\nname: d2\ndescription: "D2 architecture diagrams"\n---\n# D2\n',
        encoding="utf-8",
    )
    script = skills / "d2" / "scripts" / "d2ctl.sh"
    script.write_text("#!/usr/bin/env bash\necho ok\n", encoding="utf-8")
    script.chmod(0o755)

    (skills / "rdd").mkdir(parents=True)
    (skills / "rdd" / "SKILL.md").write_text(
        '---\nname: rdd\ndescription: "Result-driven development"\n---\n# RDD\n',
        encoding="utf-8",
    )
    (skills / "rdd" / "extra.txt").write_text("v1\n", encoding="utf-8")
    return root


def build_tarball(dest_tar: Path, members: dict[str, bytes | str], symlinks: dict[str, str] | None = None) -> Path:
    with tarfile.open(dest_tar, "w:gz") as tf:
        for name, data in members.items():
            raw = data.encode("utf-8") if isinstance(data, str) else data
            info = tarfile.TarInfo(name=name)
            info.size = len(raw)
            info.mode = 0o755 if name.endswith(".sh") else 0o644
            tf.addfile(info, io.BytesIO(raw))
        for name, target in (symlinks or {}).items():
            info = tarfile.TarInfo(name=name)
            info.type = tarfile.SYMTYPE
            info.linkname = target
            tf.addfile(info)
    return dest_tar


class SkilliosisBadPathTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory(prefix="skilliosis-test-")
        self.root = Path(self.tmp.name)
        self.home = self.root / "home"
        self.home.mkdir()
        self.src = make_source_repo(self.root / "src")

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_non_tty_without_subcommand_exits_nonzero(self) -> None:
        res = run_cli(["--source", str(self.src)], home=self.home, stdin_text="")
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("interactive", (res.stderr + res.stdout).lower())

    def test_unknown_harness_rejected_without_mutations(self) -> None:
        res = run_cli(
            ["--source", str(self.src), "install", "d2", "--target", "bogus-harness"],
            home=self.home,
        )
        self.assertEqual(res.returncode, 2)
        self.assertIn("bogus-harness", res.stderr)
        self.assertEqual(list(self.home.iterdir()), [])

    def test_unknown_skill_rejected_atomically_before_any_install(self) -> None:
        dest = self.root / "dest"
        res = run_cli(
            ["--source", str(self.src), "install", "d2", "no-such-skill", "--dest", str(dest)],
            home=self.home,
        )
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("no-such-skill", res.stderr)
        self.assertFalse((dest / "d2").exists())

    def test_path_traversal_skill_name_rejected_on_install_and_remove(self) -> None:
        dest = self.root / "dest"
        dest.mkdir()
        victim = self.root / "victim"
        victim.mkdir()
        (victim / "keep.txt").write_text("precious\n", encoding="utf-8")

        for cmd in ("install", "remove"):
            res = run_cli(
                ["--source", str(self.src), cmd, "../victim", "--dest", str(dest)],
                home=self.home,
            )
            self.assertEqual(res.returncode, 2, f"{cmd} must reject traversal")
            self.assertIn("invalid skill name", res.stderr.lower())
            self.assertTrue((victim / "keep.txt").exists())

    def test_install_without_skills_or_all_fails(self) -> None:
        dest = self.root / "dest"
        res = run_cli(
            ["--source", str(self.src), "install", "--dest", str(dest)],
            home=self.home,
        )
        self.assertNotEqual(res.returncode, 0)
        self.assertFalse(dest.exists())

    def test_remove_without_skills_or_all_fails(self) -> None:
        dest = self.root / "dest"
        dest.mkdir()
        res = run_cli(
            ["--source", str(self.src), "remove", "--dest", str(dest)],
            home=self.home,
        )
        self.assertNotEqual(res.returncode, 0)

    def test_tarball_path_traversal_is_blocked(self) -> None:
        evil_tar = build_tarball(
            self.root / "evil.tar.gz",
            {
                "skilliosis-main/skills/d2/SKILL.md": "---\nname: d2\ndescription: x\n---\n",
                "skilliosis-main/skills/../../escaped.txt": "pwned",
            },
        )
        dest = self.root / "dest"
        res = run_cli(
            ["--remote", "--tar-url", evil_tar.as_uri(), "install", "d2", "--dest", str(dest)],
            home=self.home,
        )
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("traversal", res.stderr.lower())
        self.assertFalse((dest / "d2").exists())
        self.assertFalse((self.root / "escaped.txt").exists())

    def test_tarball_windows_drive_path_is_blocked(self) -> None:
        evil_tar = build_tarball(
            self.root / "evil-drive.tar.gz",
            {
                "skilliosis-main/skills/d2/SKILL.md": "---\nname: d2\ndescription: x\n---\n",
                "C:Windows/System32/evil.txt": "pwned",
            },
        )
        dest = self.root / "dest"
        res = run_cli(
            ["--remote", "--tar-url", evil_tar.as_uri(), "install", "d2", "--dest", str(dest)],
            home=self.home,
        )
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("drive", res.stderr.lower())
        self.assertFalse((dest / "d2").exists())

    def test_tarball_symlink_escape_is_blocked(self) -> None:
        # Both absolute symlink and relative chained symlink must be rejected
        for label, symlinks in (
            ("abs", {"skilliosis-main/skills/d2/leak": "/etc/passwd"}),
            (
                "relative-escape",
                {"skilliosis-main/skills/d2/sub/leak": "../../../other"},
            ),
            (
                "chained",
                {
                    "skilliosis-main/a/b": "..",
                    "skilliosis-main/a/b/c": "..",
                },
            ),
        ):
            evil_tar = build_tarball(
                self.root / f"evil-{label}.tar.gz",
                {"skilliosis-main/skills/d2/SKILL.md": "---\nname: d2\ndescription: x\n---\n"},
                symlinks=symlinks,
            )
            dest = self.root / f"dest-{label}"
            res = run_cli(
                ["--remote", "--tar-url", evil_tar.as_uri(), "install", "d2", "--dest", str(dest)],
                home=self.home,
            )
            self.assertNotEqual(res.returncode, 0, f"{label} symlink must fail")
            self.assertIn("symlink", res.stderr.lower())
            self.assertFalse((dest / "d2").exists())

    def test_local_source_escaping_symlink_is_blocked(self) -> None:
        os.symlink("../../outside", self.src / "skills/d2/badlink")
        dest = self.root / "dest"
        res = run_cli(
            ["--source", str(self.src), "install", "d2", "--dest", str(dest)],
            home=self.home,
        )
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("symlink", res.stderr.lower())
        self.assertFalse((dest / "d2").exists())

    def test_all_combined_with_explicit_skills_is_rejected(self) -> None:
        dest = self.root / "dest"
        for cmd in ("install", "remove"):
            res = run_cli(
                ["--source", str(self.src), cmd, "d2", "--all", "--dest", str(dest)],
                home=self.home,
            )
            self.assertEqual(res.returncode, 2)
            self.assertIn("--all", res.stderr)

    def test_source_combined_with_tar_url_is_rejected(self) -> None:
        res = run_cli(
            ["--source", str(self.src), "--tar-url", "file:///tmp/x.tar.gz", "list"],
            home=self.home,
        )
        self.assertEqual(res.returncode, 2)
        self.assertIn("--source", res.stderr)

    def test_update_reports_uninstalled_skill_even_when_another_skill_updates(self) -> None:
        res = run_cli(
            ["--source", str(self.src), "install", "d2", "--target", "agy"],
            home=self.home,
        )
        self.assertEqual(res.returncode, 0, res.stderr)
        (self.src / "skills/d2/SKILL.md").write_text(
            '---\nname: d2\ndescription: "Updated"\n---\n# D2 v2\n',
            encoding="utf-8",
        )
        upd = run_cli(
            ["--source", str(self.src), "update", "d2", "rdd", "--target", "agy"],
            home=self.home,
        )
        self.assertEqual(upd.returncode, 1)
        self.assertIn("rdd", upd.stderr)
        self.assertIn("# D2 v2", (self.home / ".gemini/config/skills/d2/SKILL.md").read_text(encoding="utf-8"))

    def test_tar_url_env_overrides_local_clone(self) -> None:
        tar_path = build_tarball(
            self.root / "env-override.tar.gz",
            {"skilliosis-main/skills/d2/SKILL.md": '---\nname: d2\ndescription: "From env tar"\n---\n'},
        )
        res = run_cli(
            ["list", "--json"],
            home=self.home,
            env_extra={"SKILLIOSIS_TAR_URL": tar_path.as_uri()},
        )
        self.assertEqual(res.returncode, 0, res.stderr)
        data = json.loads(res.stdout)
        self.assertEqual([item["name"] for item in data], ["d2"])
        self.assertEqual(data[0]["description"], "From env tar")

    def test_dry_run_makes_zero_filesystem_changes(self) -> None:
        dest = self.root / "dest"
        res = run_cli(
            ["--source", str(self.src), "install", "--all", "--dest", str(dest), "--dry-run"],
            home=self.home,
        )
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertFalse(dest.exists())


class SkilliosisHappyPathTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory(prefix="skilliosis-happy-")
        self.root = Path(self.tmp.name)
        self.home = self.root / "home"
        self.home.mkdir()
        self.src = make_source_repo(self.root / "src")

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_list_json_returns_skills_and_descriptions(self) -> None:
        res = run_cli(["--source", str(self.src), "list", "--json"], home=self.home)
        self.assertEqual(res.returncode, 0, res.stderr)
        data = json.loads(res.stdout)
        names = [item["name"] for item in data]
        self.assertEqual(names, ["d2", "rdd"])
        self.assertEqual(data[0]["description"], "D2 architecture diagrams")

    def test_install_into_all_five_harnesses_personal_paths(self) -> None:
        res = run_cli(
            [
                "--source",
                str(self.src),
                "install",
                "d2",
                "--target",
                "omp,pi,opencode,agy,claude-code",
            ],
            home=self.home,
        )
        self.assertEqual(res.returncode, 0, res.stderr)

        expected = [
            self.home / ".omp/agent/managed-skills/d2/SKILL.md",
            self.home / ".pi/agent/skills/d2/SKILL.md",
            self.home / ".config/opencode/skills/d2/SKILL.md",
            self.home / ".gemini/config/skills/d2/SKILL.md",
            self.home / ".claude/skills/d2/SKILL.md",
        ]
        for path in expected:
            self.assertTrue(path.is_file(), f"missing installed file: {path}")

        # Executable mode preserved on scripts/d2ctl.sh
        script_mode = (self.home / ".gemini/config/skills/d2/scripts/d2ctl.sh").stat().st_mode
        self.assertTrue(bool(script_mode & stat.S_IXUSR))

    def test_project_scope_paths_for_all_five_harnesses(self) -> None:
        proj = self.root / "myproj"
        proj.mkdir()
        res = run_cli(
            [
                "--source",
                str(self.src),
                "install",
                "d2",
                "--project",
                "--target",
                "omp,pi,opencode,agy,claude-code",
            ],
            home=self.home,
            cwd=proj,
        )
        self.assertEqual(res.returncode, 0, res.stderr)
        for rel in (
            ".omp/skills/d2/SKILL.md",
            ".pi/skills/d2/SKILL.md",
            ".opencode/skills/d2/SKILL.md",
            ".agents/skills/d2/SKILL.md",
            ".claude/skills/d2/SKILL.md",
        ):
            self.assertTrue((proj / rel).is_file(), f"missing project skill: {rel}")

    def test_update_refreshes_changed_skill_and_deletes_stale_files_only_inside_skill(self) -> None:
        dest = self.home / ".gemini/config/skills"
        custom = dest / "my-private-skill"
        custom.mkdir(parents=True)
        (custom / "SKILL.md").write_text("---\nname: my-private-skill\n---\n", encoding="utf-8")

        res = run_cli(
            ["--source", str(self.src), "install", "rdd", "--target", "agy"],
            home=self.home,
        )
        self.assertEqual(res.returncode, 0, res.stderr)
        # Plant a ghost file inside installed rdd to verify clean replacement
        (dest / "rdd" / "ghost.txt").write_text("stale\n", encoding="utf-8")
        # Modify source rdd
        (self.src / "skills/rdd/extra.txt").write_text("v2\n", encoding="utf-8")

        # Status must detect outdated rdd and not touch d2
        st = run_cli(["--source", str(self.src), "status", "--target", "agy", "--json"], home=self.home)
        self.assertEqual(st.returncode, 0, st.stderr)
        st_data = json.loads(st.stdout)
        self.assertEqual(st_data[0]["installed"]["rdd"], "outdated")
        self.assertNotIn("d2", st_data[0]["installed"])

        # Update without args updates installed skills (rdd) without installing d2
        upd = run_cli(["--source", str(self.src), "update", "--target", "agy"], home=self.home)
        self.assertEqual(upd.returncode, 0, upd.stderr)
        self.assertEqual((dest / "rdd" / "extra.txt").read_text(encoding="utf-8"), "v2\n")
        self.assertFalse((dest / "rdd" / "ghost.txt").exists())
        self.assertFalse((dest / "d2").exists())
        self.assertTrue((custom / "SKILL.md").is_file())

    def test_remove_all_only_removes_catalog_skills_preserving_custom_skills(self) -> None:
        dest = self.home / ".claude/skills"
        custom = dest / "custom-user-skill"
        custom.mkdir(parents=True)
        (custom / "SKILL.md").write_text("---\nname: custom-user-skill\n---\n", encoding="utf-8")

        res = run_cli(
            ["--source", str(self.src), "install", "--all", "--target", "claude"],
            home=self.home,
        )
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertTrue((dest / "d2" / "SKILL.md").is_file())
        self.assertTrue((dest / "rdd" / "SKILL.md").is_file())

        rm = run_cli(
            ["--source", str(self.src), "remove", "--all", "--target", "claude-code"],
            home=self.home,
        )
        self.assertEqual(rm.returncode, 0, rm.stderr)
        self.assertFalse((dest / "d2").exists())
        self.assertFalse((dest / "rdd").exists())
        self.assertTrue((custom / "SKILL.md").is_file())

    def test_update_and_remove_handle_readonly_files(self) -> None:
        dest = self.root / "ro-dest"
        res = run_cli(["--source", str(self.src), "install", "rdd", "--dest", str(dest)], home=self.home)
        self.assertEqual(res.returncode, 0, res.stderr)
        ro_file = dest / "rdd" / "extra.txt"
        ro_file.chmod(0o444)
        (self.src / "skills/rdd/extra.txt").write_text("v2\n", encoding="utf-8")

        upd = run_cli(["--source", str(self.src), "update", "rdd", "--dest", str(dest)], home=self.home)
        self.assertEqual(upd.returncode, 0, upd.stderr)
        self.assertEqual(ro_file.read_text(encoding="utf-8"), "v2\n")

        ro_file.chmod(0o444)
        rm = run_cli(["--source", str(self.src), "remove", "rdd", "--dest", str(dest)], home=self.home)
        self.assertEqual(rm.returncode, 0, rm.stderr)
        self.assertFalse((dest / "rdd").exists())

    def test_remote_tarball_install_works_from_file_uri(self) -> None:
        tar_path = build_tarball(
            self.root / "good.tar.gz",
            {
                "skilliosis-main/skills/d2/SKILL.md": '---\nname: d2\ndescription: "Remote D2"\n---\n# Remote\n',
                "skilliosis-main/skills/d2/scripts/d2ctl.sh": "#!/usr/bin/env bash\necho remote\n",
            },
        )
        dest = self.root / "remote-dest"
        res = run_cli(
            ["--remote", "--tar-url", tar_path.as_uri(), "install", "d2", "--dest", str(dest)],
            home=self.home,
        )
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("# Remote", (dest / "d2" / "SKILL.md").read_text(encoding="utf-8"))
        self.assertTrue(bool((dest / "d2" / "scripts" / "d2ctl.sh").stat().st_mode & stat.S_IXUSR))

    def test_standalone_script_falls_back_to_tar_url_env(self) -> None:
        standalone_dir = self.root / "standalone"
        standalone_dir.mkdir()
        copied_script = standalone_dir / "skilliosis.py"
        copied_script.write_text(SCRIPT.read_text(encoding="utf-8"), encoding="utf-8")

        tar_path = build_tarball(
            self.root / "standalone.tar.gz",
            {"skilliosis-main/skills/d2/SKILL.md": '---\nname: d2\ndescription: "Standalone D2"\n---\n'},
        )
        dest = self.root / "standalone-dest"
        res = subprocess.run(
            [sys.executable, str(copied_script), "install", "d2", "--dest", str(dest)],
            cwd=str(standalone_dir),
            env={
                "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
                "HOME": str(self.home),
                "SKILLIOSIS_TAR_URL": tar_path.as_uri(),
            },
            text=True,
            capture_output=True,
            timeout=30,
        )
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertTrue((dest / "d2" / "SKILL.md").is_file())

    def test_install_into_unified_agents_and_codex_personal_and_project_paths(self) -> None:
        res = run_cli(
            [
                "--source",
                str(self.src),
                "install",
                "d2",
                "--target",
                "unified,openai-codex",
            ],
            home=self.home,
        )
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertTrue((self.home / ".agents/skills/d2/SKILL.md").is_file())
        self.assertTrue((self.home / ".codex/skills/d2/SKILL.md").is_file())

        proj = self.root / "proj-unified"
        proj.mkdir()
        res_proj = run_cli(
            [
                "--source",
                str(self.src),
                "install",
                "d2",
                "--project",
                "--target",
                "agents,agy,codex",
            ],
            home=self.home,
            cwd=proj,
        )
        self.assertEqual(res_proj.returncode, 0, res_proj.stderr)
        self.assertTrue((proj / ".agents/skills/d2/SKILL.md").is_file())
        self.assertTrue((proj / ".codex/skills/d2/SKILL.md").is_file())
        # agents and agy share .agents/skills in --project mode and must deduplicate cleanly
        self.assertEqual(res_proj.stdout.count(".agents/skills"), 1, res_proj.stdout)

    def test_symlinked_claude_to_agents_deduplicates_targets(self) -> None:
        agents_dir = self.home / ".agents" / "skills"
        agents_dir.mkdir(parents=True)
        claude_parent = self.home / ".claude"
        claude_parent.mkdir(parents=True)
        os.symlink("../.agents/skills", claude_parent / "skills")

        inst = run_cli(
            ["--source", str(self.src), "install", "d2", "--target", "agents,claude-code"],
            home=self.home,
        )
        self.assertEqual(inst.returncode, 0, inst.stderr)
        self.assertEqual(len(inst.stdout.strip().splitlines()), 1, inst.stdout)
        self.assertTrue((agents_dir / "d2" / "SKILL.md").is_file())

        (self.src / "skills/d2/SKILL.md").write_text(
            '---\nname: d2\ndescription: "D2 v2"\n---\n# D2 v2\n',
            encoding="utf-8",
        )
        upd = run_cli(
            ["--source", str(self.src), "update", "--target", "agents,claude-code"],
            home=self.home,
        )
        self.assertEqual(upd.returncode, 0, upd.stderr)
        self.assertEqual(len(upd.stdout.strip().splitlines()), 1, upd.stdout)
        self.assertNotIn("Already up-to-date", upd.stdout)

        rm = run_cli(
            ["--source", str(self.src), "remove", "--all", "--target", "agents,claude-code"],
            home=self.home,
        )
        self.assertEqual(rm.returncode, 0, rm.stderr)
        self.assertEqual(len(rm.stdout.strip().splitlines()), 1, rm.stdout)
        self.assertNotIn("No installed skilliosis skills found", rm.stdout)
        self.assertFalse((agents_dir / "d2").exists())

    def test_real_repo_skills_include_d2_and_list_cleanly(self) -> None:
        res = run_cli(["list", "--json"], home=self.home)
        self.assertEqual(res.returncode, 0, res.stderr)
        names = {item["name"] for item in json.loads(res.stdout)}
        self.assertEqual(
            names,
            {
                "autodrawio-v2",
                "d2",
                "issue",
                "llm-docs",
                "org-md-docx-pdf",
                "rdd",
                "ru-formal",
                "skill-opensource",
                "skilliosis",
                "summarize-media",
                "write-a-skill",
            },
        )

    def test_bundled_skill_script_matches_root_script_byte_for_byte(self) -> None:
        bundled = REPO_ROOT / "skills" / "skilliosis" / "scripts" / "skilliosis.py"
        self.assertTrue(bundled.is_file(), "bundled skills/skilliosis/scripts/skilliosis.py missing")
        self.assertEqual(
            SCRIPT.read_bytes(),
            bundled.read_bytes(),
            "skills/skilliosis/scripts/skilliosis.py drifted from root skilliosis.py",
        )
        self.assertTrue(bool(bundled.stat().st_mode & stat.S_IXUSR))

    def test_bundled_skill_script_runs_standalone(self) -> None:
        bundled = REPO_ROOT / "skills" / "skilliosis" / "scripts" / "skilliosis.py"
        tar_path = build_tarball(
            self.root / "bundled-test.tar.gz",
            {"skilliosis-main/skills/d2/SKILL.md": '---\nname: d2\ndescription: "Bundled test"\n---\n'},
        )
        dest = self.root / "bundled-dest"
        res = subprocess.run(
            [sys.executable, str(bundled), "install", "d2", "--dest", str(dest)],
            cwd=str(self.root),
            env={
                "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
                "HOME": str(self.home),
                "SKILLIOSIS_TAR_URL": tar_path.as_uri(),
            },
            text=True,
            capture_output=True,
            timeout=30,
        )
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertTrue((dest / "d2" / "SKILL.md").is_file())

    def test_interactive_mode_over_real_pty(self) -> None:
        import pty
        import select

        master_fd, slave_fd = pty.openpty()
        env = {
            "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
            "HOME": str(self.home),
            "LANG": "C.UTF-8",
        }
        proc = subprocess.Popen(
            [sys.executable, str(SCRIPT), "--source", str(self.src)],
            stdin=slave_fd,
            stdout=slave_fd,
            stderr=slave_fd,
            env=env,
            close_fds=True,
        )
        os.close(slave_fd)
        # Feed: targets "5,6" (agy, claude-code) -> action "1" (install) -> skill "1" (d2)
        answers = [b"5,6\n", b"1\n", b"1\n"]
        out_chunks: list[bytes] = []
        try:
            for ans in answers:
                # Wait briefly for prompt output then send answer
                ready, _, _ = select.select([master_fd], [], [], 5.0)
                if ready:
                    try:
                        out_chunks.append(os.read(master_fd, 4096))
                    except OSError:
                        break
                os.write(master_fd, ans)
            while True:
                ready, _, _ = select.select([master_fd], [], [], 2.0)
                if not ready:
                    break
                try:
                    chunk = os.read(master_fd, 4096)
                    if not chunk:
                        break
                    out_chunks.append(chunk)
                except OSError:
                    break
            rc = proc.wait(timeout=10)
        finally:
            os.close(master_fd)
            if proc.poll() is None:
                proc.kill()
                proc.wait()

        output = b"".join(out_chunks).decode("utf-8", errors="replace")
        self.assertEqual(rc, 0, output)
        self.assertTrue((self.home / ".gemini/config/skills/d2/SKILL.md").is_file(), output)
        self.assertTrue((self.home / ".claude/skills/d2/SKILL.md").is_file(), output)


if __name__ == "__main__":
    unittest.main()
