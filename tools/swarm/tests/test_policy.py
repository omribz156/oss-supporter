from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from policy import reasons


CONFIG = dict(workers=4, cpu_slots=2, gpu_slots=1, min_disk_gib=10, allow_unknown=False)
IDLE = dict(cpu_busy_pct=15, gpu_busy_pct=10, memory_pressure="normal",
            disk_free_gib=10, thermal_warning=False)
LANES = ("light", "cpu", "gpu")


class PolicyTests(unittest.TestCase):
    def test_worker_and_lane_caps(self):
        for lane in LANES:
            self.assertEqual(reasons(lane, IDLE, {}, CONFIG), [])
            self.assertTrue(reasons(lane, IDLE, {"light": 4}, CONFIG))
        self.assertTrue(reasons("cpu", IDLE, {"cpu": 2}, CONFIG))
        self.assertTrue(reasons("gpu", IDLE, {}, dict(CONFIG, gpu_slots=0)))
        self.assertTrue(reasons("gpu", IDLE, {"gpu": 1}, CONFIG))
        self.assertFalse(reasons("light", IDLE, {"gpu": 1, "cpu": 2}, CONFIG))
        with self.assertRaises(ValueError):
            reasons("other", IDLE, {}, CONFIG)

    def test_unknown_probes_do_not_block_light_work(self):
        self.assertFalse(reasons("light", {}, {}, CONFIG))
        for lane in ("cpu", "gpu"):
            for key in ("cpu_busy_pct", "memory_pressure", "disk_free_gib"):
                sample = {**IDLE, key: None}
                self.assertTrue(reasons(lane, sample, {}, CONFIG), key)
                self.assertFalse(reasons(lane, sample, {}, dict(CONFIG, allow_unknown=True)))
        self.assertTrue(reasons("gpu", dict(IDLE, gpu_busy_pct=None), {}, CONFIG))
        self.assertFalse(reasons("cpu", dict(IDLE, gpu_busy_pct=None), {}, CONFIG))

    def test_known_hazards_override_allow_unknown(self):
        for lane in LANES:
            for hazard in (dict(thermal_warning=True), dict(disk_free_gib=9.9),
                           dict(memory_pressure="critical"), dict(memory_available_pct=4)):
                self.assertTrue(reasons(lane, hazard, {}, dict(CONFIG, allow_unknown=True)), hazard)

    def test_backpressure_leaves_room_for_light_work(self):
        for sample in (dict(IDLE, cpu_busy_pct=85), dict(IDLE, memory_pressure="warning"),
                       dict(IDLE, memory_pressure=None, memory_available_pct=14)):
            self.assertFalse(reasons("light", sample, {}, CONFIG))
            for lane in ("cpu", "gpu"):
                self.assertTrue(reasons(lane, sample, {}, dict(CONFIG, allow_unknown=True)))

    def test_memory_signal_overrides_file_cache_and_swap(self):
        sample = dict(IDLE, memory_available_pct=2, swap_used_gib=3)
        self.assertFalse(reasons("cpu", sample, {}, CONFIG))
        sample.update(memory_pressure=None, memory_available_pct=15)
        self.assertFalse(reasons("cpu", sample, {}, CONFIG))

    def test_gpu_load_and_explicit_sharing(self):
        sample = dict(IDLE, gpu_busy_pct=94)
        config = dict(CONFIG, gpu_slots=2)
        self.assertTrue(reasons("gpu", sample, {}, config))
        self.assertFalse(reasons("cpu", sample, {"gpu": 1}, CONFIG))
        self.assertFalse(reasons("gpu", sample, {"gpu": 1}, config))
        self.assertTrue(reasons("gpu", sample, {"gpu": 2}, config))
        self.assertTrue(reasons("gpu", dict(sample, cpu_busy_pct=90), {"gpu": 1}, config))


if __name__ == "__main__":
    unittest.main()
