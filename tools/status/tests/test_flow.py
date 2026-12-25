"""Local Git fixtures and offline GitHub reads for the contribution workflow."""
import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import flow

URL = "https://github.com/example/project/issues/7"
LEAD = dict(target="example/project#7", title="Drops the last line", url=URL, risks=[],
            decision="proceed", score=9, available=True, assigned=False, references=[], updated="now", open_prs=[])
BODY = "Preserve the last line.\n\nAI-assisted."


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()
        self.batch = self.root / "batch"
        self.a = self.batch / "A"
        self.preview = self.batch / "review.md"
        self.output = io.StringIO()
        self.enter = contextlib.ExitStack()
        self.addCleanup(self.enter.close)
        self.enter.enter_context(contextlib.redirect_stdout(self.output))
        self.score = self.enter.enter_context(patch.object(flow.lead_score, "score_target", return_value=LEAD))
        self.api = self.enter.enter_context(patch.object(flow.review, "get", side_effect=AssertionError("network")))
        self.create(self.a)

    def create(self, folder, **fields):
        flow.main(["start", str(folder), LEAD["target"]])
        self.update(folder, state="ready", kind="Comment", why="Incorrect output", **fields)
        (folder / "body.md").write_text(BODY, encoding="utf-8")
        (folder / "evidence.md").write_text("Reproduced.", encoding="utf-8")

    def update(self, folder, **fields):
        path = folder / "item.json"
        path.write_text(json.dumps({**flow.review.read(path), **fields}), encoding="utf-8")

    def render(self):
        flow.main(["review", str(self.batch)])

    def test_unfinished_work_can_wait_beside_ready_action(self):
        flow.start(self.batch / "B", LEAD["target"])
        self.render()
        self.assertIn("1 ready · 0 input · 1 waiting", self.preview.read_text(encoding="utf-8"))

    def test_follow_catches_ci_recovery_without_issue_activity(self):
        url = URL.replace("issues/7", "pull/8")
        flow.save(self.a / "receipt.json", dict(url=url, who="dev"))
        self.api.side_effect = None
        self.api.return_value = dict(html_url=url, state="open", merged_at=None, updated_at="today")
        current = dict(head="abc", checks="inspect", review="", merge="CLEAN", approvals=["pending"])
        with patch.object(flow.review, "checks", return_value=current), patch.object(flow.review, "threads", return_value={}):
            first = self.root / "first.json"
            flow.follow(self.batch, first, None)
            current.update(checks="passed", approvals=[])
            flow.follow(self.batch, self.root / "second.json", first)
        self.assertIn("checks now passed", self.output.getvalue())
        self.assertIn("approvals now 0", self.output.getvalue())

    def test_scope_and_drift(self):
        b = self.batch / "B"
        self.create(b)
        self.update(b, state="waiting", reason="Owner is investigating")
        self.render()
        self.update(b, reason="New information")
        flow.main(["check", str(self.a), "--approved"])
        flow.main(["check", str(self.a)])
        self.assertEqual(len(list(self.a.glob("approved-*.json"))), 1)
        with self.assertRaisesRegex(ValueError, "Only ready"):
            flow.check(b, self.preview, True)
        with self.assertRaisesRegex(ValueError, "Review changed"):
            flow.preview(self.batch, self.preview, True)
        self.assertIn("current/B", self.output.getvalue())
        (self.a / "evidence.md").write_text("Different", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Item changed"):
            flow.check(self.a, self.preview)

    def test_changed_issue_or_overlap(self):
        self.render()
        for change in (dict(available=False), dict(updated="later"), dict(open_prs=[8]), dict(assigned=True)):
            self.score.return_value = dict(LEAD, **change)
            with self.assertRaises(ValueError):
                flow.check(self.a, self.preview)
        self.assertFalse(list(self.a.glob("approved-*")))

    def test_private_and_exclusive(self):
        with self.assertRaises(ValueError):
            flow.private(flow.review.ROOT / "batch")
        with self.assertRaises(FileExistsError):
            flow.start(self.a, LEAD["target"])
        self.render()
        with self.assertRaises(FileExistsError):
            self.render()
        with self.assertRaises(ValueError):
            flow.main(["review", str(self.batch), "--preview", "../escape.md"])

    def test_no_incomplete_or_duplicate_message(self):
        b = self.batch / "B"
        self.create(b)
        with self.assertRaisesRegex(ValueError, "duplicate action"):
            self.render()
        (b / "body.md").write_text("No footer", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "disclosure"):
            self.render()
        self.assertFalse(self.preview.exists())

    def test_verify_comment_and_follow(self):
        self.render()
        url = URL + "#issuecomment-9"
        with self.assertRaisesRegex(ValueError, "destination"):
            flow.record(self.a, self.preview, url.replace("/7#", "/8#"), "dev", 9)
        self.api.side_effect = None
        self.api.return_value = dict(html_url=url, user=dict(login="dev"), body=BODY, id=9)
        with self.assertRaisesRegex(ValueError, "mismatch"):
            flow.record(self.a, self.preview, url, "someone", 9)
        self.assertFalse((self.a / "receipt.json").exists())
        flow.record(self.a, self.preview, url, "dev", 9)
        self.assertEqual(flow.build(self.a)["state"], "delivered")
        with self.assertRaisesRegex(ValueError, "Already recorded"):
            flow.check(self.a, self.preview)
        self.api.return_value = dict(html_url=URL, state="open", updated_at="today")
        first = self.root / "first.json"
        flow.follow(self.batch, first, None)
        self.api.return_value["updated_at"] = "tomorrow"
        flow.follow(self.batch, self.root / "second.json", first)
        self.assertIn("open discussion · " + URL, self.output.getvalue())
        self.assertNotIn(BODY, first.read_text(encoding="utf-8"))

    def checkout(self):
        self.repo = self.root / "code"
        self.repo.mkdir()
        flow.git(self.repo, "init", "-q")
        self.command = [sys.executable, "-c", "import sys;print('run');sys.exit(int(open('result').read()))"]
        self.commit("1")
        self.base = flow.clean_head(self.repo)
        self.assertEqual(flow.main(["run", str(self.a), "before", str(self.repo), "--", *self.command]), 1)
        self.update(self.a, kind="PR", title="Keep the last line")

    def commit(self, value):
        (self.repo / "result").write_text(value + "\n", encoding="utf-8")
        flow.git(self.repo, "add", "result")
        flow.git(self.repo, "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                 "-c", "commit.gpgsign=false", "commit", "-qm", "Fixture")

    def test_real_git_capture_and_changed_patch(self):
        self.checkout()
        self.commit("0")
        self.assertEqual(flow.capture(self.a, self.repo, "after", self.command), 0)
        self.render()
        self.assertIn("exit 1 → 0", self.preview.read_text(encoding="utf-8"))
        self.api.side_effect = None
        self.api.return_value = dict(sha="moved")
        with self.assertRaisesRegex(ValueError, "branch moved"):
            flow.check(self.a, self.preview)
        self.api.return_value = dict(sha=self.base)
        flow.check(self.a, self.preview)
        (self.a / "fix.patch").write_text("Changed", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "File changed"):
            flow.check(self.a, self.preview)

    def test_dirty_mismatch_and_red_candidate(self):
        self.checkout()
        (self.repo / "result").write_text("0", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "clean test"):
            flow.capture(self.a, self.repo, "after", self.command)
        self.commit("2")
        with self.assertRaisesRegex(ValueError, "same command"):
            flow.capture(self.a, self.repo, "after", ["different"])
        self.assertEqual(flow.capture(self.a, self.repo, "after", self.command), 1)
        with self.assertRaisesRegex(ValueError, "Candidate command failed"):
            self.render()

    def test_capture_case_revision_and_log(self):
        self.checkout()
        self.commit("0")
        flow.capture(self.a, self.repo, "after", self.command)
        self.update(self.a, cases="json")
        for name in ("base", "candidate"):
            flow.save(self.a / (name + ".json"), dict(platform="test", suite="test", fixtures="1",
                      revision=self.base, cases=[dict(id="case", result="pass")]))
        with self.assertRaisesRegex(ValueError, "Case revisions"):
            self.render()
        (self.a / "before.log").write_text("edited", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Log changed"):
            self.render()

    def test_scout_is_bounded_and_reads_only(self):
        with patch.object(flow.lead_score, "gh_json", return_value=[dict(number=7)]) as read:
            flow.main(["scout", "example/project", "--limit", "1"])
            self.assertEqual(read.call_args.args[0][:2], ["issue", "list"])
            self.assertIn("proceed example/project#7", self.output.getvalue())


if __name__ == "__main__":
    unittest.main()
