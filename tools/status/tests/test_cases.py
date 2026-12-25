import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import cases


def run(**tests):
    return dict(suite="cli", platform="linux", fixtures="v2", revision="abc", cases=tests)


class CaseTests(unittest.TestCase):
    def test_equal_counts_can_hide_a_regression(self):
        before = run(a="pass", b="fail", c="fail")
        after = run(a="fail", b="pass", c="fail")
        results = cases.compare(before, after)
        self.assertEqual(results, {"regression": ["a"], "recovered": ["b"], "still failing": ["c"]})
        self.assertEqual(cases.verdict(results), 1)

    def test_still_failing_is_not_new(self):
        results = cases.compare(run(a="fail", b="fail"), run(b="pass", a="fail"))
        self.assertEqual(cases.verdict(results), 0)

    def test_missing_skipped_and_broken_cases(self):
        results = cases.compare(run(a="pass", b="fail", c="pass"),
                                run(a="skip", c="error", d="pass"))
        self.assertEqual(results, {"lost coverage": ["a"], "missing": ["b"],
                                   "execution error": ["c"], "newly tested pass": ["d"]})
        self.assertEqual(cases.verdict(results), 2)

    def test_new_failure_and_no_common_coverage(self):
        self.assertEqual(cases.verdict(cases.compare(run(a="pass"), run(a="pass", b="fail"))), 1)
        self.assertEqual(cases.verdict(cases.compare(run(a="skip"), run(a="pass"))), 2)

    def test_context_mismatch(self):
        for key in ("platform", "suite", "fixtures"):
            with self.assertRaisesRegex(ValueError, key):
                cases.compare(run(a="pass"), {**run(a="pass"), key: "different"})

    def test_cargo_log_requires_one_complete_suite(self):
        log = """     Running tests/widget.rs (target/debug/widget-test)
running 3 tests
test a ... ok
test c ... ignored, needs a device
test b ... FAILED
test result: FAILED. 1 passed; 1 failed; 1 ignored; 0 measured; 0 filtered out
"""
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "result.txt"
            path.write_text(log, encoding="utf-8")
            self.assertEqual(cases.cargo(path)["cases"], {"a": "pass", "c": "skip", "b": "fail"})
            for broken in (log + log, log.split("test result")[0], log.replace("3 tests", "4 tests"),
                           log.replace("test b", "test a"), log.replace("1 passed", "2 passed")):
                path.write_text(broken, encoding="utf-8")
                with self.assertRaises(ValueError):
                    cases.cargo(path)

    def test_flat_node_tap_and_incomplete_results(self):
        log = """TAP version 13
ok 1 - alpha
not ok 2 - beta
1..2
# tests 2
# suites 0
# pass 1
# fail 1
# cancelled 0
# skipped 0
# todo 0
"""
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "result.txt"
            path.write_text(log, encoding="utf-8")
            self.assertEqual(cases.tap(path)["cases"], {"alpha": "pass", "beta": "fail"})
            for broken in (log + log, log.replace("beta", "alpha"), log.split("# todo")[0],
                           log.replace("1..2", "1..3"), log.replace("alpha", "alpha # SKIP"),
                           log.replace("suites 0", "suites 1"), log.replace("ok 1", "ok 2")):
                path.write_text(broken, encoding="utf-8")
                with self.assertRaises(ValueError):
                    cases.tap(path)

    def test_invalid_input(self):
        row = {"id": "one", "result": "pass"}
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "tests.json"
            for rows in ([], [row, row], [dict(row, result="unknown")], [dict(row, id="")]):
                path.write_text(json.dumps(dict(run(), cases=rows)), encoding="utf-8")
                with self.assertRaises(ValueError):
                    cases.load(path)


if __name__ == "__main__":
    unittest.main()
