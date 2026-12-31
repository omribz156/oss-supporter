from __future__ import annotations

import io
import json
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from check_public_boundary import main, scan


class PublicBoundaryTests(unittest.TestCase):
    def test_clean_public_markdown_passes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "README.md").write_text("Public aggregate docs only.\n", encoding="utf-8")

            self.assertEqual(scan(root), [])

    def test_swarm_state_is_private_even_in_a_binary_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / ".swarm").mkdir()
            (root / ".swarm" / "board.sqlite3").write_bytes(b"\xff")
            (root / "board.sqlite3-journal").touch()
            self.assertEqual([item.rule for item in scan(root)], ["private-swarm"] * 2)

    def test_private_path_is_flagged(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            private_path = "C:" + r"\projects\oss-supporter\work"
            (root / "README.md").write_text(f"Do not publish {private_path}", encoding="utf-8")

            findings = scan(root)

            self.assertEqual(findings[0].rule, "private-windows-path")

    def test_diagnostics_never_echo_matched_content(self) -> None:
        samples = {
            "github-token": "ghp_" + "a" * 36,
            "openai-token": "sk-" + "b" * 40,
            "generic-secret-assignment": 'password = "' + "c" * 24 + '"',
            "private-unix-path": "/" + "Users/example/private",
        }
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "notes.md"
            for rule, value in samples.items():
                with self.subTest(rule=rule):
                    path.write_text("Heading\n" + value, encoding="utf-8")
                    output = io.StringIO()
                    with redirect_stdout(output):
                        self.assertEqual(main(["--root", tmp]), 1)
                    self.assertIn(f"notes.md:2 | {rule}", output.getvalue())
                    self.assertNotIn(value, output.getvalue() + repr(scan(Path(tmp))))

    def test_paths_in_json(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            paths = [
                "/" + "home/operator/work",
                "C:" + r"\Users\example\work",
                "~/.codex/" + "archived_sessions/log.jsonl",
            ]
            (root / "data.json").write_text(json.dumps(paths), encoding="utf-8")
            self.assertEqual(
                {item.rule for item in scan(root)},
                {"private-unix-path", "private-windows-path", "session-path"},
            )

    def test_secret_in_filename_is_redacted(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            value = "ghp_" + "a" * 36
            (Path(tmp) / (value + ".md")).write_text(value, encoding="utf-8")
            output = io.StringIO()
            with redirect_stdout(output):
                self.assertEqual(main(["--root", tmp]), 1)
            self.assertIn("github-token", output.getvalue())
            self.assertNotIn(value, output.getvalue())

    def test_force_added_private_file_is_not_skipped(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            subprocess.run(["git", "init", "-q"], cwd=root, check=True)
            (root / ".gitignore").write_text("work/\n", encoding="utf-8")
            (root / "work").mkdir()
            log = root / "work" / "résumé.jsonl"
            log.write_text("{}\n", encoding="utf-8")
            self.assertEqual(scan(root), [])
            subprocess.run(["git", "add", "-f", "work"], cwd=root, check=True)
            self.assertIn("raw-log-file", {item.rule for item in scan(root)})


if __name__ == "__main__":
    unittest.main()
