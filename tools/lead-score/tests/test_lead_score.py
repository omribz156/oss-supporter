#!/usr/bin/env python3

from __future__ import annotations

import contextlib
import importlib.util
import io
import pathlib
import unittest
from unittest.mock import patch


MODULE_PATH = pathlib.Path(__file__).resolve().parents[1] / "lead_score.py"
SPEC = importlib.util.spec_from_file_location("lead_score", MODULE_PATH)
assert SPEC and SPEC.loader
lead_score = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(lead_score)


class LeadScoreTest(unittest.TestCase):
    def test_invalid_target_is_error_without_network(self) -> None:
        result = lead_score.score_target("not-a-target")
        self.assertEqual(result["decision"], "error")
        self.assertIn("owner/repo#123", result["risks"][0])

    def score(self, assigned=False, attempts=None):
        latest = lead_score.datetime.now(lead_score.timezone.utc).isoformat()
        repo = dict(pushedAt=latest)
        issue = dict(state="OPEN", updated_at=latest, assignees=["someone"] if assigned else [],
                     body="a" * 100)
        with patch.object(lead_score, "gh_json", side_effect=[repo, issue, []]), \
             patch.object(lead_score, "prior_attempts", return_value=attempts or []):
            return lead_score.score_target("a/b#1")

    def test_assigned_or_closed_attempt_requires_review(self):
        self.assertEqual(self.score()["decision"], "proceed")
        self.assertEqual(self.score(assigned=True)["decision"], "watch")
        prior = dict(number=7, url="https://github.com/a/b/pull/7", state="CLOSED")
        result = self.score(attempts=[prior])
        self.assertEqual(result["decision"], "watch")
        self.assertIn(prior["url"], " ".join(result["risks"]))

    def test_rest_issue_metadata_and_locked_state(self):
        issue = dict(state="open", comments=17, locked=True, html_url="https://github.com/a/b/issues/1",
                     updated_at="2026-01-01T00:00:00Z")
        with patch.object(lead_score, "gh_json", side_effect=[{}, issue, [dict(number=5)]]), \
             patch.object(lead_score, "prior_attempts", return_value=[]):
            result = lead_score.score_target("a/b#1")
        self.assertFalse(result["available"])
        self.assertEqual(result["url"], issue["html_url"])
        self.assertEqual(result["open_prs"], [5])
        self.assertIn("Crowded issue: 17 comments.", result["risks"])

    def test_history_deduplicates_and_filters_other_projects(self):
        pr = dict(number=3, url="https://github.com/a/b/pull/3", state="OPEN",
                  repository=dict(nameWithOwner="A/b"))
        unrelated = dict(pr, number=4, repository=dict(nameWithOwner="other/project"))

        def page(nodes, more):
            history = dict(nodes=nodes, pageInfo=dict(hasNextPage=more))
            return dict(data=dict(repository=dict(issue=dict(timelineItems=history))))

        pages = [page([dict(source=pr)], True),
                 page([dict(subject=pr), dict(source=unrelated), dict(source={})], False)]
        with patch.object(lead_score, "gh_json", return_value=pages):
            self.assertEqual([x["number"] for x in lead_score.prior_attempts("a", "b", 1)], [3])
        with patch.object(lead_score, "gh_json", return_value=pages[:1]), self.assertRaises(RuntimeError):
            lead_score.prior_attempts("a", "b", 1)

    def test_markdown_output(self) -> None:
        result = {"target": "x/y#1", "decision": "watch", "score": 2, "reasons": ["clear"], "risks": []}
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            lead_score.print_markdown(result)
        self.assertIn("## Lead Score: `x/y#1`", buffer.getvalue())
        self.assertIn("- Decision: `watch`", buffer.getvalue())


if __name__ == "__main__":
    unittest.main()
