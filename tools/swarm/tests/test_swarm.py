"""Exercise the private queue offline, including real concurrent SQLite claims."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import redirect_stdout
from datetime import datetime, timezone
from io import StringIO
import json
from pathlib import Path
import sys
import tempfile
from threading import Barrier
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import swarm
import swarm_board as board


IDLE = dict(cpu_busy_pct=12, gpu_busy_pct=3, memory_pressure="normal",
            disk_free_gib=40, swap_used_gib=0, thermal_warning=False)


class SwarmTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()
        self.mission = dict(goal="Check fixtures", repos=["example/tools"], login="operator",
                            until=None, opened="2026-01-01T00:00:00+00:00")
        self.scope = self.root / "mission.json"
        probe = patch.object(swarm.hardware, "sample", return_value=IDLE)
        self.sample = probe.start()
        self.addCleanup(probe.stop)

    def cli(self, op, *args):
        output = StringIO()
        with redirect_stdout(output):
            swarm.main([op, str(self.root), *map(str, args)])
        text = output.getvalue()
        if op == "report":
            return text
        if op == "monitor":
            return [json.loads(line) for line in text.splitlines()]
        return json.loads(text)

    def init(self, *args):
        self.scope.write_text(json.dumps(self.mission), encoding="utf-8")
        return self.cli("init", *args)

    def add(self, key, lane="light"):
        return self.cli("add", key, "example/tools:" + key, lane, "Check " + key)

    def test_limits_and_scope(self):
        for option, value in (("--workers", 0), ("--workers", 17), ("--cpu-slots", 4),
                              ("--gpu-slots", 3), ("--min-disk-gib", 0)):
            with self.subTest(option=option), self.assertRaises(ValueError):
                self.init(option, value)
        self.init()
        job = self.cli("add", "A", "Example/Tools#7", "light", "Review")
        self.assertEqual(job["target"], "example/tools#7")
        for target in ("other/tools#7", "example/tools#0", "example/tools", "example/tools#7"):
            with self.subTest(target=target), self.assertRaises(ValueError):
                self.cli("add", "B", target, "light", "Review")
        with self.assertRaises(ValueError):
            self.add("a")
        self.assertEqual(self.cli("status")["counts"], {"queued": 1})
        self.mission["repos"].append("other/tools")
        self.scope.write_text(json.dumps(self.mission), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Mission changed"):
            self.add("B")

    def test_default_claims_enforce_slots_without_probing(self):
        self.init()
        self.add("gpu", "gpu")
        self.add("second", "gpu")
        self.add("cpu", "cpu")
        self.add("docs")
        self.assertEqual(self.cli("claim", "one")["key"], "gpu")
        self.assertEqual(self.cli("claim", "two")["key"], "cpu")
        self.assertEqual(self.cli("claim", "three")["key"], "docs")
        self.assertEqual(self.cli("claim", "four")["state"], "wait")
        self.assertEqual(self.cli("status")["samples"], {})
        self.sample.assert_not_called()

    def test_optional_probe_is_per_claim_and_missing_data_is_not_idle(self):
        self.init()
        self.add("gpu", "gpu")
        self.sample.return_value = {}
        self.assertEqual(self.cli("claim", "one", "--check-hardware")["state"], "wait")
        self.assertEqual(self.cli("claim", "one")["state"], "running")
        self.sample.assert_called_once_with(self.root)
        self.assertEqual(self.cli("status")["samples"], {"count": 1})

    def test_dispatch_skips_blocked_lanes_and_honors_selectors(self):
        self.init("--workers", 2)
        self.add("train", "gpu")
        self.add("cpu", "cpu")
        self.add("docs")
        self.sample.return_value = dict(IDLE, gpu_busy_pct=95)
        first = self.cli("claim", "one", "--check-hardware")
        self.sample.assert_called_once_with(self.root)
        self.assertEqual(first["key"], "cpu")
        with self.assertRaises(ValueError):
            self.cli("claim", "ONE")
        self.assertIn("gpu", self.cli("claim", "two", "--key", "train", "--check-hardware")["blocked"])
        self.assertEqual(self.cli("claim", "two", "--lane", "cpu")["state"], "empty")
        self.assertEqual(self.cli("claim", "two", "--lane", "light")["key"], "docs")
        self.sample.return_value = IDLE
        self.assertEqual(self.cli("claim", "three")["state"], "wait")
        self.assertEqual(self.cli("status")["counts"], {"running": 2, "queued": 1})

    def test_claim_wait_resamples_and_records_extrema(self):
        self.init()
        self.add("train", "gpu")
        self.sample.side_effect = [dict(IDLE, gpu_busy_pct=92, swap_used_gib=1),
                                   dict(IDLE, cpu_busy_pct=40, disk_free_gib=20)]
        with patch.object(swarm.time, "sleep") as sleep:
            result = self.cli("claim", "worker", "--wait", 30, "--check-hardware")
        sleep.assert_called_once()
        self.assertEqual(result["key"], "train")
        self.assertEqual(self.cli("status")["samples"], dict(
            count=2, gpu_busy_pct=92, cpu_busy_pct=40, disk_free_gib=20, swap_used_gib=1))

    def test_concurrent_workers_claim_each_job_once_within_slots(self):
        self.init("--workers", 4, "--cpu-slots", 2, "--gpu-slots", 1)
        for key in ("gpu1", "gpu2", "cpu1", "cpu2", "cpu3", "light"):
            self.add(key, key.rstrip("123"))
        start = Barrier(8)

        def claim(worker):
            start.wait(timeout=10)
            # Each contender opens its own connection, as separate CLI processes do.
            with board.transaction(self.root) as (data, _):
                return board.dispatch(data, IDLE, worker)

        with ThreadPoolExecutor(max_workers=8) as pool:
            results = list(pool.map(claim, [f"w{i}" for i in range(8)]))
        winners = [r for r in results if r["state"] == "running"]
        self.assertEqual(len(winners), 4)
        self.assertEqual({r["key"] for r in winners}, {"gpu1", "cpu1", "cpu2", "light"})
        self.assertEqual(len({r["claim"] for r in winners}), 4)
        self.assertEqual(self.cli("status")["counts"], {"running": 4, "queued": 2})

    def test_stale_claim_requires_confirmed_stop_and_new_claim(self):
        self.init("--workers", 1)
        self.add("A", "cpu")
        self.add("B", "cpu")
        with patch.object(board.time, "time", return_value=100) as now:
            old = self.cli("claim", "worker")["claim"]
            now.return_value += board.STALE_SECONDS
            self.assertEqual(self.cli("status")["stale"], ["A"])
            self.assertEqual(self.cli("claim", "other")["state"], "wait")
            with self.assertRaises(ValueError):
                self.cli("heartbeat", "A", "other", old)
            self.cli("heartbeat", "A", "worker", old)
            self.assertEqual(self.cli("status")["stale"], [])
            now.return_value += board.STALE_SECONDS
            self.assertIn("Check the worker", self.cli("report"))
            with self.assertRaises(ValueError):
                self.cli("hold", "A", "restart")
            self.cli("hold", "A", "restart", "--stopped")
            self.assertEqual(self.cli("retry", "A")["previous"], "restart")
            new = self.cli("claim", "worker", "--key", "A")["claim"]
            self.assertNotEqual(new, old)
            (self.root / "check.txt").write_text("ok", encoding="utf-8")
            with self.assertRaises(ValueError):
                self.cli("heartbeat", "A", "worker", old)
            with self.assertRaises(ValueError):
                self.cli("submit", "A", "worker", old, "--evidence", "check.txt")
            self.assertEqual(self.cli("heartbeat", "A", "worker", new)["state"], "running")

    def test_hold_retry_removes_prior_review(self):
        self.init()
        self.add("A")
        self.cli("hold", "A", "missing input")
        self.assertEqual(self.cli("claim", "one")["state"], "empty")
        self.assertIn("missing input", self.cli("report"))
        self.cli("retry", "A")
        claim = self.cli("claim", "one")["claim"]
        (self.root / "notes").write_text("testing", encoding="utf-8")
        self.cli("submit", "A", "one", claim, "--evidence", "notes")
        self.cli("hold", "A", "incomplete")
        fresh = self.cli("retry", "A")
        self.assertEqual(fresh["state"], "queued")
        for field in ("claim", "owner", "fingerprint", "file"):
            self.assertNotIn(field, fresh)

    def test_local_evidence_requires_unchanged_file_and_independent_review(self):
        self.init()
        self.add("A")
        claim = self.cli("claim", "one")["claim"]
        path = self.root / "notes"
        path.write_text(" ", encoding="utf-8")
        for file in ("../notes", "notes"):
            with self.assertRaises(ValueError):
                self.cli("submit", "A", "one", claim, "--evidence", file)
        path.write_text("first", encoding="utf-8")
        pending = self.cli("submit", "A", "one", claim, "--evidence", "notes")
        self.assertEqual(pending["state"], "review")
        fingerprint = pending["fingerprint"]
        with self.assertRaises(ValueError):
            self.cli("accept", "A", "ONE", fingerprint, "read")
        with self.assertRaises(ValueError):
            self.cli("accept", "A", "two", fingerprint, " ")
        path.write_text("changed", encoding="utf-8")
        for attempt in (fingerprint, board.digest("changed")):
            with self.assertRaises(ValueError):
                self.cli("accept", "A", "two", attempt, "read")
        path.write_text("first", encoding="utf-8")
        done = self.cli("accept", "A", "two", fingerprint, "verified results")
        self.assertEqual(done["state"], "done")
        with self.assertRaises(ValueError):
            self.cli("hold", "A", "restart")
        self.assertTrue(self.cli("status")["needs_work"])
        report = self.cli("report")
        for part in ("Check fixtures", "done", "example/tools:a", "reviewer two", "verified results"):
            self.assertIn(part, report)

    def test_monitor_never_claims_work(self):
        self.init()
        self.add("A", "gpu")
        self.sample.side_effect = [dict(IDLE, gpu_busy_pct=95), IDLE]
        with patch.object(swarm.time, "sleep") as sleep:
            first, last = self.cli("monitor", "--samples", 2, "--interval", 3)
        sleep.assert_called_once_with(3)
        self.assertTrue(first["blocked"]["gpu"])
        self.assertFalse(last["blocked"]["gpu"])
        self.assertFalse(last["needs_work"])
        self.assertEqual(self.cli("status")["counts"], {"queued": 1})

    def test_expired_and_finished_are_read_only(self):
        self.mission["until"] = "2100-01-01T00:00:00Z"
        self.init()
        self.add("A")
        with patch.object(board, "datetime", wraps=datetime) as clock:
            clock.now.return_value = datetime(2100, 1, 1, tzinfo=timezone.utc)
            with self.assertRaises(ValueError):
                self.cli("claim", "one")
            self.assertEqual(self.cli("status")["mission"], "expired")
            self.assertIn("expired", self.cli("report"))
        (self.root / "finished.json").write_text("{}", encoding="utf-8")
        with self.assertRaises(ValueError):
            self.add("B")
        status = self.cli("status")
        self.assertEqual(status["mission"], "finished")
        self.assertFalse(status["needs_work"])
        self.assertEqual(status["counts"], {"queued": 1})


if __name__ == "__main__":
    unittest.main()
