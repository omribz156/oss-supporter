"""Exercise packet and issue flows without contacting GitHub."""
import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import swarm
import flow

URL = "https://github.com/example/project/issues/7"
BODY = "Added a regression test.\n\nAI-assisted."


class DeliveryTests(unittest.TestCase):
    def setUp(self):
        stack = contextlib.ExitStack()
        self.addCleanup(stack.close)
        self.root = Path(stack.enter_context(tempfile.TemporaryDirectory())).resolve() / "batch"
        stack.enter_context(contextlib.redirect_stdout(io.StringIO()))
        stack.enter_context(patch.object(swarm, "probe", return_value={}))
        self.thread = dict(html_url=URL, state="open", locked=False)
        self.receipt = dict(url=URL + "#issuecomment-23", who="dev", id=23, body=BODY)
        self.live = {"user": {"login": "dev"}, "repos/example/project/issues/7": self.thread,
                     "repos/example/project/issues/comments/23":
                     dict(html_url=self.receipt["url"], id=23, body=BODY, user={"login": "dev"})}
        stack.enter_context(patch.object(flow.review, "get", side_effect=self.live.__getitem__))
        flow.mission(self.root, ["example/project", "example/other"], "Test", None)
        self.issue = self.root / "A"
        self.preview = self.root / "review.md"
        self.manifest = self.root / "items.json"
        self.item = dict(key="A", label="Parser", why="Drops a line", evidence="proof.md", state="ready",
                         actions=[dict(kind="Comment", url=URL, body="body.md")])
        (self.root / "proof.md").write_text("Reproduced.")
        (self.root / "body.md").write_text(BODY)
        (self.root / "receipt.json").write_text(json.dumps(self.receipt))
        self.cli("init")
        self.cli("add", "A", "example/project#7", "light", "Investigate")
        self.cli("claim", "writer")

    def cli(self, cmd, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            swarm.main([cmd, str(self.root), *args])
        return json.loads(out.getvalue())

    def render(self):
        self.manifest.write_text(json.dumps([self.item]))
        self.preview.write_text(flow.packet.render([self.item], self.root))

    def accept(self):
        row = self.cli("submit", "A", "writer", "1", "--preview", "review.md")
        self.cli("accept", "A", "reviewer", row["fingerprint"], "Verified evidence")

    def scope(self):
        flow.scope(self.manifest, "A", self.preview, None)

    def test_public_packet_needs_review_scope_and_live_receipt(self):
        self.render()
        with self.assertRaisesRegex(ValueError, "independent"):
            self.scope()
        self.accept()
        with self.assertRaisesRegex(ValueError, "through flow"):
            self.cli("delivered", "A", "receipt.json")
        self.thread["locked"] = True
        with self.assertRaisesRegex(ValueError, "locked"):
            self.scope()
        self.thread["locked"] = False
        self.scope()
        self.live["repos/example/project/issues/comments/23"]["body"] = "Edited"
        with self.assertRaisesRegex(ValueError, "Receipt mismatch"):
            self.cli("delivered", "A", "receipt.json")
        self.live["repos/example/project/issues/comments/23"]["body"] = BODY
        self.assertEqual(self.cli("delivered", "A", "receipt.json")["url"], self.receipt["url"])
        with self.assertRaises(ValueError):
            self.scope()

    def test_replaced_evidence_and_new_preview_require_new_review(self):
        self.render()
        self.accept()
        (self.root / "proof.md").write_text("Different result")
        self.render()
        with self.assertRaisesRegex(ValueError, "independent"):
            self.scope()

    def test_concurrent_edit_is_rechecked_after_live_read(self):
        self.render()
        self.accept()

        def read(path):
            (self.root / "body.md").write_text("Unreviewed.\n\nAI-assisted.")
            return self.live[path]

        with patch.object(flow.review, "get", side_effect=read):
            with self.assertRaisesRegex(ValueError, "changed during"):
                self.scope()
        self.assertEqual(self.cli("status")["jobs"]["A"]["state"], "ready")

    def test_reservation_prevents_duplicate_send_even_before_receipt(self):
        self.render()
        self.accept()
        self.scope()
        with self.assertRaises(ValueError):
            self.scope()
        with self.assertRaisesRegex(ValueError, "never posted"):
            self.cli("hold", "A", "Interrupted")
        self.cli("hold", "A", "Confirmed no post", "--unposted")
        self.cli("retry", "A")
        with self.assertRaises(ValueError):
            self.scope()

    def test_linked_file_must_stay_inside_batch(self):
        (self.root.parent / "outside").write_text("Private")
        self.item["evidence"] = "../outside"
        with self.assertRaisesRegex(ValueError, "inside the batch"):
            self.render()

    def test_general_pr_binds_exact_head(self):
        self.item["actions"] = [dict(kind="PR", url="https://github.com/example/project/compare",
                                     title="Fix parser", body="body.md")]
        self.item["patch"] = "fix.patch"
        self.item["head"] = "a" * 40
        (self.root / "fix.patch").write_text("Regression patch")
        self.render()
        self.accept()
        self.scope()
        url = "https://github.com/example/project/pull/9"
        receipt = dict(self.receipt, url=url, title="Fix parser", sha="b" * 40)
        path = self.root / "receipt.json"
        path.write_text(json.dumps(receipt))
        with self.assertRaisesRegex(ValueError, "tested head"):
            self.cli("delivered", "A", "receipt.json")
        receipt["sha"] = self.item["head"]
        path.write_text(json.dumps(receipt))
        self.live["repos/example/project/pulls/9"] = dict(
            html_url=url, id=23, title=receipt["title"], user={"login": "dev"},
            body=BODY, head={"sha": receipt["sha"]})
        self.assertEqual(self.cli("delivered", "A", "receipt.json")["state"], "done")

    def test_finish_reports_running_work_and_stops_claims(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            flow.finish(self.root)
        self.assertIn("A running at close", out.getvalue())
        self.assertEqual(self.cli("status")["mission"], "finished")
        with self.assertRaisesRegex(ValueError, "not active"):
            self.cli("claim", "two")

    def test_monitor_flags_free_capacity_even_with_blocked_queue(self):
        self.cli("add", "B", "example/project#9", "gpu", "Benchmark")
        with patch.object(swarm, "probe", return_value={"gpu_busy_pct": 95}):
            result = self.cli("monitor")
        self.assertTrue(result["needs_work"])
        self.assertTrue(result["blocked"]["gpu"])

    def test_wrong_thread_in_same_mission(self):
        self.item["actions"][0]["url"] = URL[:-1] + "9"
        self.live["repos/example/project/issues/9"] = dict(self.thread, html_url=URL[:-1] + "9")
        self.render()
        self.accept()
        with self.assertRaisesRegex(ValueError, "thread"):
            self.scope()

    def test_changed_pr_patch_and_other_repo(self):
        self.item["actions"] = [dict(kind="PR", url="https://github.com/example/other/compare",
                                     title="Parser fix", body="body.md")]
        self.item["patch"] = "fix.patch"
        (self.root / "fix.patch").write_text("initial")
        self.render()
        self.accept()
        with self.assertRaisesRegex(ValueError, "repository"):
            self.scope()
        (self.root / "fix.patch").write_text("revised")
        self.render()
        with self.assertRaisesRegex(ValueError, "independent"):
            self.scope()

    def test_issue_workflow_uses_same_review_and_receipt(self):
        lead = dict(target="example/project#7", title="Parser", url=URL, risks=[],
                    decision="proceed", available=True, updated="now", assigned=False,
                    references=[], open_prs=[])
        with patch.object(flow, "lead", return_value=lead):
            flow.start(self.issue, lead["target"])
            (self.issue / "item.json").write_text(json.dumps(dict(
                state="ready", label="Parser", why="Regression", kind="Comment", disclosure="AI-assisted.")))
            (self.issue / "body.md").write_text(BODY)
            (self.issue / "evidence.md").write_text("Reproduced")
            flow.preview(self.root, self.preview, False)
            with self.assertRaisesRegex(ValueError, "independent"):
                flow.check(self.issue, self.preview, delegated=True)
            self.accept()
            flow.check(self.issue, self.preview, delegated=True)
            flow.record(self.issue, self.preview, self.receipt["url"], "dev", 23)
            result = self.cli("delivered", "A", "A/receipt.json")
            self.assertEqual(result["state"], "done")
            self.assertFalse(list(self.issue.glob("approved-*.json")))


if __name__ == "__main__":
    unittest.main()
