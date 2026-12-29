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

    def delegate(self, *args):
        self.api.side_effect = None
        self.api.return_value = {"login": "dev"}
        flow.main(["mission", str(self.batch), "Example/Project", "--goal", "Fix parser errors", *args])

    def test_delegation_is_explicit_and_distinct_from_review(self):
        self.render()
        self.delegate()
        flow.main(["check", str(self.a)])
        self.assertFalse(list(self.a.glob("mission-*")))
        flow.main(["check", str(self.a), "--mission"])
        self.assertFalse(list(self.a.glob("approved-*")))
        record, = self.a.glob("mission-*")
        self.assertEqual(flow.review.read(record)["source"], "mission")
        self.score.return_value = dict(LEAD, updated="today")
        with self.assertRaisesRegex(ValueError, "changed"):
            flow.main(["check", str(self.a), "--mission"])
        self.score.return_value = LEAD
        flow.main(["finish", str(self.batch)])
        with self.assertRaisesRegex(ValueError, "finished"):
            flow.main(["check", str(self.a), "--mission"])
        with self.assertRaises(FileExistsError):
            self.delegate()

    def test_mission_time_account_and_repository(self):
        self.render()
        with self.assertRaisesRegex(ValueError, "UTC offset"):
            self.delegate("--until", "2099-01-01T12:00")
        with self.assertRaisesRegex(ValueError, "expired"):
            self.delegate("--until", "2001-01-01T12:00Z")
        with self.assertRaisesRegex(ValueError, "exact"):
            flow.main(["mission", str(self.batch), "example/*", "--goal", "Help"])
        self.delegate("--until", "2099-01-01T12:00+02:00")
        args = ["check", str(self.a), "--mission"]
        flow.main(args)
        self.api.return_value = {"login": "other"}
        with self.assertRaisesRegex(ValueError, "account"):
            flow.main(args)
        with self.assertRaisesRegex(ValueError, "outside"):
            flow.check_mission(self.batch, [dict(url=URL.replace("project", "project-2"), kind="Comment")])
        with patch.object(flow, "datetime", wraps=flow.datetime) as clock:
            self.api.return_value = {"login": "dev"}
            clock.now.return_value = flow.datetime.fromisoformat("2099-01-01T10:00+00:00")
            with self.assertRaisesRegex(ValueError, "expired"):
                flow.main(args)

    def packet_args(self, *actions, **fields):
        manifest = self.batch / "batch.json"
        items = [dict(key="A", label="Parser", why="Final line", state="ready",
                      evidence="A/evidence.md", actions=list(actions), **fields)]
        flow.save(manifest, items)
        flow.save(self.preview, flow.packet.render(items, self.batch))
        return ["scope", str(manifest), "A"]

    def test_packet_mission_checks_all_destinations_and_exact_evidence(self):
        self.delegate()
        issue = dict(kind="Issue", url=URL[:-1] + "new", body="A/body.md", title="Missing last line")
        args = self.packet_args(issue) + ["--mission"]
        flow.main(args)
        self.assertFalse(list(self.batch.glob("approved-*")))
        with self.assertRaisesRegex(ValueError, "outside"):
            flow.check_mission(self.batch, [issue, dict(issue, url=issue["url"].replace("example", "other"))])
        with self.assertRaisesRegex(ValueError, "Unsupported"):
            flow.check_mission(self.batch, [dict(issue, kind="Merge")])
        (self.a / "evidence.md").write_text("New result", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Preview changed"):
            flow.main(args)

    def test_packet_rechecks_live_thread_and_requires_evidence_for_pr(self):
        self.delegate()
        args = self.packet_args(dict(kind="Comment", url=URL, body="A/body.md")) + ["--mission"]
        self.api.side_effect = [{"login": "dev"}, dict(html_url=URL, state="closed", locked=False)]
        with self.assertRaisesRegex(ValueError, "closed or locked"):
            flow.main(args)
        self.assertFalse(list(self.batch.glob("mission-*")))
        self.preview.unlink()
        (self.batch / "batch.json").unlink()
        args = self.packet_args(dict(kind="PR", title="Fix", url=URL.replace("issues/7", "compare"),
                                     body="A/body.md")) + ["--mission"]
        with self.assertRaisesRegex(ValueError, "tested patch"):
            flow.main(args)

    def test_followup_after_finish_is_limited_to_verified_thread(self):
        self.delegate()
        flow.main(["finish", str(self.batch)])
        receipt = dict(url=URL + "#issuecomment-9", id=9, who="dev", body="Previous")
        path = self.root / "old.json"
        flow.save(path, receipt)
        reply = dict(kind="Reply", body="A/body.md", url=URL)
        args = self.packet_args(reply) + ["--follow-up", str(path)]
        posted = dict(html_url=receipt["url"], id=9, user={"login": "dev"}, body="Previous")
        thread = dict(html_url=URL, state="open", locked=False)
        self.api.side_effect = [{"login": "dev"}, posted, thread]
        flow.main(args)
        self.assertTrue(list(self.batch.glob("follow-up-*")))
        for change in (dict(locked=True), dict(state="closed")):
            self.api.side_effect = [{"login": "dev"}, posted, dict(thread, **change)]
            with self.assertRaisesRegex(ValueError, "closed or locked"):
                flow.main(args)
        with self.assertRaisesRegex(ValueError, "original thread"):
            flow.check_followup(path, [dict(reply, url=URL+"1")])
        with self.assertRaisesRegex(ValueError, "our PR"):
            flow.check_followup(path, [dict(reply, kind="Update")])
        self.api.side_effect = [{"login": "dev"}, dict(posted, body="Edited")]
        with self.assertRaisesRegex(ValueError, "mismatch"):
            flow.main(args)

    def test_followup_update_checks_our_pr_head(self):
        url = URL.replace("issues", "pull")
        prior = dict(url=url, id=11, who="dev", title="Bug", body="old", sha="abc")
        path = self.root / "previous.json"
        flow.save(path, prior)
        action = dict(url=url, kind="Update", title="Fix", body="A/body.md")
        flow.save(self.a / "patch", "diff")
        args = self.packet_args(action, patch="A/patch") + ["--follow-up", str(path)]
        live = dict(html_url=url, id=11, user={"login": "dev"}, title="Bug", body="old",
                    head={"sha": "abc"})
        self.api.side_effect = [{"login": "dev"}, live, dict(html_url=url, state="open", locked=False)]
        flow.main(args)
        self.api.side_effect = [{"login": "dev"}, dict(live, head={"sha": "def"})]
        with self.assertRaisesRegex(ValueError, "mismatch for sha"):
            flow.main(args)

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
