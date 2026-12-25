import sys
from pathlib import Path
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import review

URL = "https://github.com/example/project/pull/8"


def run(number, attempt=1, workflow=10, conclusion="action_required", branch="topic"):
    return dict(workflow_id=workflow, run_number=number, run_attempt=attempt,
                head_branch=branch, pull_requests=[], conclusion=conclusion,
                html_url=f"{workflow}/{number}/{attempt}")


def thread(key, login, actor="User", resolved=False, outdated=False):
    author = dict(login=login, __typename=actor) if login else None
    comment = dict(author=author, updatedAt="now", url=URL + "#discussion_r" + key)
    return dict(id=key, isResolved=resolved, isOutdated=outdated, comments=dict(nodes=[comment]))


def page(*nodes, more=False, head="abc"):
    connection = dict(nodes=nodes, pageInfo=dict(hasNextPage=more))
    return dict(data=dict(repository=dict(pullRequest=dict(headRefOid=head, reviewThreads=connection))))


def report(signals):
    item = dict(kind="pr", state="open", review="", merge="CLEAN", approvals=[],
                checks="passed", updated="today", head="abc", threads=signals)
    return dict(author="me", schema=1, with_checks=True, with_threads=True, items={URL: item})


class InboxTests(unittest.TestCase):
    def test_approval_order_and_independent_workflows(self):
        runs = [run(2, 2, conclusion="success"), run(1), run(2), run(3, workflow=11),
                run(1, branch="other")]
        self.assertEqual(review.approval_runs(runs, 8), ["10/1/1", "11/3/1"])

    def test_new_gate_after_pass(self):
        self.assertEqual(review.approval_runs([run(5), run(4, conclusion="success")], 8),
                         ["10/5/1"])

    def test_active_threads_and_roles(self):
        pages = [page(thread("1", "ME"), thread("2", "robot", "Bot"), more=True),
                 page(thread("3", "other"), thread("4", "x", resolved=True),
                      thread("5", "x", outdated=True), thread("6", None))]
        with patch.object(review, "gh", return_value=pages):
            active = review.threads(URL, "abc", "me")
        self.assertEqual({k: v["role"] for k, v in active.items()},
                         {"1": "self", "2": "bot", "3": "other", "6": "unknown"})
        messages = list(review.inbox(report(active)))
        self.assertEqual(sum("read inline" in s for s in messages), 2)
        self.assertFalse(any("read inline" in s for s in review.inbox(report(active), report(active))))

    def test_incomplete_or_mixed_revision(self):
        entry = thread("1", "other")
        for pages in [[], [page(more=True)], [page(head="def")],
                      [page(entry, more=True), page(entry)], [dict(errors=["partial"])]]:
            with patch.object(review, "gh", return_value=pages), self.assertRaises(ValueError):
                review.threads(URL, "abc", "me")

    def test_edited_reply_is_new_activity(self):
        original = {"id": dict(role="other", url=URL, updated="today")}
        revised = {"id": dict(role="other", url=URL, updated="tomorrow")}
        self.assertEqual(list(review.inbox(report(revised), report(original))),
                         [f"read inline thread · {URL}"])

    def test_bad_scope_or_missing_checks(self):
        with self.assertRaises(ValueError):
            list(review.inbox(dict(report({}), with_checks=False)))
        with self.assertRaises(ValueError):
            list(review.inbox(report({}), dict(report({}), author="other")))


if __name__ == "__main__":
    unittest.main()
