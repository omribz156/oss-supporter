"""Exercise the private queue offline, including real concurrent SQLite claims."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import redirect_stdout
from datetime import datetime, timezone
from io import StringIO
import json
from pathlib import Path
import sys
import tempfile
import time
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
        self.assertFalse(self.cli("status")["refill"])
        report = self.cli("report")
        for part in ("Check fixtures", "done", "example/tools:a", "reviewer two", "verified results"):
            self.assertIn(part, report)

    def usage(self, used, minutes=10080, reset=None):
        return self.cli("usage", "--used-percent", used, "--window-minutes", minutes,
                        "--reset-at", reset or self.reset)

    def test_points_survive_refills_and_stop_at_the_original_floor(self):
        self.init("--use-points", 10)
        self.reset = int(time.time()) + 3600
        self.add("A")
        self.assertEqual(self.cli("claim", "one")["state"], "refresh")
        self.assertEqual(self.usage(5)["floor"], 85)
        self.cli("claim", "one")
        self.assertEqual(self.usage(6)["points_left"], 9)
        self.assertTrue(self.cli("status")["refill"])
        self.assertTrue(self.cli("status")["needs_work"])
        self.add("B")
        self.assertEqual(self.cli("claim", "two")["key"], "B")
        self.add("C")
        self.assertEqual(self.usage(15)["action"], "stop")
        self.assertIn("reserve 85%", self.cli("report"))
        self.assertFalse(self.cli("status")["needs_work"])
        self.assertEqual(self.cli("dispatch", "three")["assignments"], [])
        self.assertEqual(self.cli("claim", "three", "--wait", 60)["state"], "stop")
        with self.assertRaisesRegex(ValueError, "closed"):
            self.usage(1)
        with self.assertRaisesRegex(ValueError, "Reserve reached"):
            board.gate(self.root, {"key": "C"}, None, "operator", "")
        self.cli("hold", "A", "stopped safely", "--stopped")

    def test_refresh_preserves_start_and_window(self):
        self.init("--use-points", 10)
        self.reset = int(time.time()) + 3600
        self.assertEqual(self.usage(101)["action"], "refresh")
        self.usage(8)
        self.assertEqual(self.usage(9, 300)["action"], "refresh")
        self.assertFalse(self.cli("status")["needs_work"])
        self.assertEqual(self.usage(9)["floor"], 82)
        self.assertEqual(self.cli("usage", "--unavailable")["action"], "refresh")
        self.assertEqual(self.usage(7)["action"], "refresh")
        self.assertEqual(self.usage(10)["points_left"], 8)
        with patch("time.time", return_value=time.time() + 901):
            self.assertEqual(self.cli("claim", "one")["state"], "refresh")
        self.assertEqual(self.usage(11, reset=self.reset + 30)["action"], "stop")
        self.assertEqual(self.cli("status")["usage"]["action"], "stop")

    def test_floor_already_reached_and_invalid_reset_units(self):
        self.init("--keep-percent", 85)
        self.reset = int(time.time()) + 1000
        self.assertEqual(self.usage(5, reset=self.reset * 1000)["action"], "refresh")
        self.assertEqual(self.usage(15)["action"], "stop")
        self.assertFalse(self.cli("status")["refill"])

    def test_dispatch_competing_waves(self):
        self.init()
        for key in "ABC":
            self.add(key)
        barrier = Barrier(2)

        def fill(name):
            barrier.wait(timeout=10)
            with board.transaction(self.root) as (data, mission):
                return swarm.fill(data, mission, [name, "shared"], None)["assignments"]

        with ThreadPoolExecutor(max_workers=2) as pool:
            jobs = sum(pool.map(fill, ["one", "two"]), [])
        self.assertEqual(len(jobs), 3)
        self.assertEqual({j["key"] for j in jobs}, {"A", "B", "C"})
        self.assertEqual({j["owner"] for j in jobs}, {"one", "two", "shared"})

    def test_absolute_floor_and_reset(self):
        self.init("--keep-percent", 85)
        self.reset = int(time.time()) + 60
        self.assertEqual(self.usage(12)["points_left"], 3)
        with patch("time.time", return_value=self.reset):
            self.assertEqual(self.cli("status")["usage"]["action"], "stop")
            with self.assertRaisesRegex(ValueError, "closed"):
                self.usage(0, reset=self.reset + 3600)
        self.assertEqual(self.usage(17)["action"], "stop")

    def test_dispatch_one_probe_for_a_wave_and_skip_busy_workers(self):
        self.init("--continuous")
        for key, lane in (("A", "gpu"), ("B", "gpu"), ("C", "light"), ("D", "cpu")):
            self.add(key, lane)
        wave = self.cli("dispatch", "one", "ONE", "two", "three", "--check-hardware")
        self.assertEqual([job["key"] for job in wave["assignments"]], ["A", "C", "D"])
        self.assertEqual(self.cli("status")["samples"]["count"], 1)
        self.assertFalse(wave["needs_work"])
        (self.root / "local.md").write_text("result", encoding="utf-8")
        self.cli("submit", "A", "one", 1, "--evidence", "local.md")
        wave = self.cli("dispatch", "two", "one", "three")
        self.assertEqual(wave["pending"]["review"], ["A"])
        self.assertEqual(wave["assignments"][0]["key"], "B")
        self.sample.assert_called_once()
        self.assertIn("until useful work runs out", self.cli("report"))

    def test_dispatch_refill_if_only_busy_lanes_are_queued(self):
        self.init("--continuous")
        self.add("A", "gpu")
        self.add("B", "gpu")
        wave = self.cli("dispatch", "one", "two")
        self.assertTrue(wave["needs_work"])
        self.assertTrue(wave["refill"])
        self.assertTrue(wave["blocked"]["gpu"])
        self.assertTrue(self.cli("status")["needs_work"])
        self.sample.assert_not_called()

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
