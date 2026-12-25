"""Offline GitHub fixtures. Never use the operator's account."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import review

URL = "https://github.com/example/project/pull/8"
ISSUE = URL.replace("pull", "issues")
BODY = "Checked the fixture.\n\nAI-assisted."
PR = dict(url=URL, who="contributor", id=41, title="Fix", body=BODY, sha="abc")
LIVE = dict(html_url=URL, user={"login": "contributor"}, id=41, title="Fix",
            body=BODY.replace("\n", "\r\n"), head={"sha": "abc"})


def page(*urls, total=None):
    return dict(total_count=len(urls) if total is None else total, incomplete_results=False,
                items=[dict(html_url=url) for url in urls])


def report(items):
    return dict(author="contributor", schema=1, checked="2026-05-28T01:02:03Z",
                with_checks=True, items=items)


class ReviewTests(unittest.TestCase):
    def setUp(self):
        block = patch.object(review.subprocess, "run", side_effect=AssertionError("network call"))
        self.addCleanup(block.stop)
        block.start()

    def test_pagination(self):
        with patch.object(review, "get", side_effect=[page(URL, total=2), page(ISSUE, total=2)]) as api:
            self.assertEqual(set(review.search("example")), {URL, ISSUE})
            self.assertEqual(api.call_args.kwargs["page"], 2)

    def test_incomplete_is_not_zero(self):
        for pages in [
            [dict(page(), incomplete_results=True)], [page(total=1001)],
            [page(URL, total=2), page(URL, total=2)],
            [page(URL, total=2), page(ISSUE, total=3)], [page(total=1)],
        ]:
            with patch.object(review, "get", side_effect=pages), self.assertRaises(ValueError):
                review.search("example")

    def test_public_scope_and_counts(self):
        prs = {URL: dict(updated_at="today", state="closed", pull_request={"merged_at": "today"})}
        issues = {ISSUE: dict(updated_at="today", state="closed")}
        other = {"https://github.com/other/repo/issues/1": dict(updated_at="today", state="open")}
        with patch.object(review, "search", side_effect=[prs, issues, other]) as api:
            data = review.snapshot("contributor", False)
        for call in api.call_args_list:
            self.assertIn("is:public -user:contributor", call.args[0])
        self.assertEqual(review.impact(data), dict(date=data["checked"][:10], repositories=1,
                         prs=1, merged=1, closed_unmerged=0, open=0, issues=1))
        self.assertNotIn("contributor", json.dumps(review.impact(data)))

    def test_delta_does_not_assume_merge(self):
        old = report({URL: {"checks": "pending"}, ISSUE: {"state": "open"}})
        new = report({URL: {"checks": "passed"}})
        self.assertEqual(list(review.changes(old, new)),
                         [f"missing, recheck {ISSUE}", f"changed checks {URL}"])
        with self.assertRaises(ValueError):
            list(review.changes(old, dict(new, author="someone")))

    def test_status_precedence(self):
        for states, expected in [
            ([], "unreported"), (["SKIPPED"], "skipped/neutral"),
            (["SUCCESS", "NEUTRAL"], "passed"), (["SUCCESS", "IN_PROGRESS"], "pending"),
            (["PENDING", "ACTION_REQUIRED"], "inspect"), (["FAILURE", "PENDING"], "inspect"),
        ]:
            rows = [{"conclusion": s} for s in states]
            self.assertEqual(review.summarize({"statusCheckRollup": rows}), expected)

    def test_workflow_gate_is_independent(self):
        pr = dict(state="OPEN", headRefOid="abc", mergeStateStatus="BLOCKED", isDraft=False,
                  reviewDecision="", statusCheckRollup=[dict(state="SUCCESS")])
        runs = [dict(conclusion="action_required", html_url=str(n), pull_requests=[dict(number=n)],
                     workflow_id=11, run_number=1, run_attempt=1)
                for n in [7, 8]]
        with patch.object(review, "gh", return_value=pr), patch.object(
                review, "get", return_value=dict(total_count=2, workflow_runs=runs)) as api:
            result = review.checks(URL)
            self.assertEqual(api.call_args.kwargs["head_sha"], "abc")
            self.assertEqual(result["approvals"], ["8"])
            self.assertEqual(result["checks"], "passed")

    def test_exact_pr_receipt(self):
        with patch.object(review, "get", return_value=LIVE):
            self.assertEqual(review.verify(PR), URL)
            for field in ("title", "id", "who", "body", "sha"):
                with self.assertRaisesRegex(ValueError, field):
                    review.verify(dict(PR, **{field: "different"}))

    def test_comment_identity_includes_parent(self):
        url = ISSUE + "#issuecomment-41"
        with patch.object(review, "get", return_value=dict(LIVE, html_url=url)) as api:
            self.assertEqual(review.verify(dict(url=url, who="contributor", body=BODY, id=41)), url)
            api.assert_called_once_with("repos/example/project/issues/comments/41")
            with self.assertRaises(ValueError):
                review.verify(dict(PR, url=URL + "#issuecomment-41"))

    def test_no_untrusted_paths(self):
        for url in (URL + "?key=example", URL.replace("project", ".."), URL + "/files",
                    URL.replace("github.com", "example.com")):
            with self.assertRaises(ValueError):
                review.verify(dict(PR, url=url))
        with self.assertRaises(ValueError):
            review.snapshot("contributor is:private", False)

    def test_no_public_output_or_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            existing = Path(d) / "old.json"
            existing.write_text("old", encoding="utf-8")
            for dest in (existing, review.ROOT / "snapshot.json"):
                with patch.object(sys, "argv", ["review", "snapshot", "example", str(dest)]):
                    with self.assertRaises(ValueError):
                        review.main()
            self.assertEqual(existing.read_text(encoding="utf-8"), "old")


if __name__ == "__main__":
    unittest.main()
