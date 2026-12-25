from __future__ import annotations

import io
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pr_body_builder


class PrBodyBuilderTests(unittest.TestCase):
    def test_discussion_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            source, out = Path(tmp) / "draft.md", Path(tmp) / "review.md"
            text = "Checked `--help` on Windows.\n\nThe example now prints なし.\n"
            source.write_text(text, encoding="utf-8")
            pr_body_builder.main(["--message-file", str(source), "--out", str(out)])
            result = out.read_text(encoding="utf-8")
            self.assertEqual(result, text + "\nAI-assisted.\n")
            self.assertEqual(source.read_text(encoding="utf-8"), text)
            self.assertEqual(pr_body_builder.render_message(result), result)

    def test_explicit_disclosure(self) -> None:
        footer = "AI-assisted translation."
        result = pr_body_builder.render_message("Tested.\n\nAI-assisted.\n", footer)
        self.assertEqual(result, "Tested.\n\n" + footer + "\n")
        self.assertEqual(pr_body_builder.render_message(result, footer), result)

    def test_reject_empty_discussion(self) -> None:
        for body in ("  ", "AI-assisted.", "\nAI-assisted.", "Implemented with agent assistance."):
            with self.assertRaises(ValueError):
                pr_body_builder.render_message(body)

    def test_preview_replaces_legacy_footer_once(self) -> None:
        text = "Checked.\n\nImplemented with agent assistance.\n\nAI-assisted.\n"
        self.assertEqual(pr_body_builder.render_message(text), "Checked.\n\nAI-assisted.\n")

    def test_custom_disclosure_for_both_modes(self) -> None:
        footer = "AI helped draft the tests."
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "message.md"
            path.write_text("Checked.\n\nAI-assisted.\n", encoding="utf-8")
            for inputs in (["--summary", "Fix", "--verify", "Test"], ["--message-file", str(path)]):
                with self.subTest(inputs=inputs), redirect_stdout(io.StringIO()) as output:
                    pr_body_builder.main([*inputs, "--disclosure", footer])
                    preview = output.getvalue()
                    self.assertTrue(preview.endswith("\n\n" + footer + "\n"))
                    self.assertEqual(preview.count(footer), 1)
                    self.assertNotIn("AI-assisted.", preview)
                    self.assertEqual(pr_body_builder.render_message(preview, footer), preview)
                with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                    pr_body_builder.parse_args([*inputs, "--disclosure", " "])

    def draft(self, text: str, *args: str) -> str:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "README.md"
            path.write_text(text, encoding="utf-8")
            output = io.StringIO()
            with redirect_stdout(output):
                self.assertEqual(pr_body_builder.main(["--slice-readme", str(path), *args]), 0)
            return output.getvalue()

    def test_real_slice_template(self) -> None:
        template = Path(__file__).resolve().parents[3] / "templates/work-slice.md"
        text = template.read_text(encoding="utf-8")
        blank = self.draft(text)
        self.assertIn("<summary item>", blank)
        self.assertIn("<verification command or note>", blank)
        filled = text.replace("## Changes", "## Changes\n\n- Fixed typo")
        filled = filled.replace("## Verification", "## Verification\n\n- Checked links")
        filled = filled.replace("outstanding input:", "outstanding input: private review note")
        self.assertIn("private review note", filled)
        body = self.draft(filled)
        self.assertNotIn("private review note", body)
        self.assertIn("Summary:\n- Fixed typo\n\nVerification:\n- Checked links\n\n", body)
        self.assertNotIn("Planned wording", body)
        self.assertNotIn("manually reviewed", body)
        self.assertTrue(body.endswith("\n\nAI-assisted.\n"))
        self.assertEqual(body.count("AI-assisted."), 1)

    def test_summary_alias_and_explicit_overrides(self) -> None:
        text = "## Summary\n\n- From summary\n\n## Verification\n\n- Old check\n"
        self.assertIn("- From summary", self.draft(text))
        body = self.draft(text, "--summary", "Explicit", "--verify", "New check")
        self.assertIn("- Explicit", body)
        self.assertIn("- New check", body)
        self.assertNotIn("From summary", body)
        self.assertNotIn("Old check", body)

    def test_renders_body(self) -> None:
        body = pr_body_builder.render_body(["change"], ["test"], "#1")

        self.assertIn("Summary:\n- change", body)
        self.assertIn("Verification:\n- test", body)
        self.assertIn("Fixes #1.", body)


if __name__ == "__main__":
    unittest.main()
