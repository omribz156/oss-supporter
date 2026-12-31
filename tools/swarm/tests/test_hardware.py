"""Offline hardware fixtures. No external probes or elevated access required."""
from contextlib import ExitStack
import json
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import hardware


class HardwareTests(unittest.TestCase):
    def setUp(self):
        stack = ExitStack()
        self.addCleanup(stack.close)
        self.disk = stack.enter_context(patch.object(hardware.shutil, "disk_usage"))
        self.disk.return_value.free = 21 * hardware.GIB
        stack.enter_context(patch.object(hardware.os, "cpu_count", return_value=8))
        stack.enter_context(patch.object(hardware.time, "sleep"))
        self.commands = stack.enter_context(patch.object(subprocess, "check_output"))

    def sample(self, system):
        with patch.object(sys, "platform", system):
            return hardware.sample()

    def test_mac_recent_cpu_and_numeric_only_device_readings(self):
        outputs = {
            "/usr/sbin/iostat": " us sy id 1m 5m 15m\n 2  8 90  1 1 1\n 40 11 49  2 1 1\n",
            "/usr/sbin/ioreg": '"private"="omit me","Device Utilization %"=94',
            "hw.memsize": str(8 * hardware.GIB),
            "kern.memorystatus_vm_pressure_level": "2",
            "/usr/bin/vm_stat": "page size of 16384 bytes\nPages free: 65536.\nPages inactive: 131072.",
            "vm.swapusage": "total = 2048.00M used = 512.00M free = 1536.00M",
            "/usr/bin/pmset": "Note: No thermal warning level has been recorded",
        }
        self.commands.side_effect = lambda args, **kw: outputs.get(args[0], outputs.get(args[-1]))
        self.assertEqual(self.sample("darwin"), dict(
            cpu_count=8, cpu_busy_pct=51, gpu_busy_pct=94, memory_pressure="warning",
            memory_available_pct=37.5, memory_total_gib=8, swap_used_gib=0.5,
            disk_free_gib=21, thermal_warning=False))

    def test_mac_partial_and_invalid_readings(self):
        self.commands.return_value = "private\n 2  4 94  1 1 1\n\"Device Utilization %\"=101"
        sample = self.sample("darwin")
        self.assertIsNone(sample["cpu_busy_pct"])  # Only the since-boot row.
        self.assertIsNone(sample["gpu_busy_pct"])
        self.assertIsNone(sample["thermal_warning"])
        self.assertNotIn("private", json.dumps(sample))

    def test_probe_errors_do_not_escape(self):
        self.disk.side_effect = OSError("private")
        self.commands.side_effect = subprocess.TimeoutExpired("private", 3)
        with patch.object(hardware.os, "cpu_count", return_value=None):
            sample = self.sample("darwin")
        self.assertEqual(sample.pop("cpu_count"), 1)
        self.assertTrue(all(value is None for value in sample.values()))

    @patch.object(Path, "glob", return_value=[])
    def test_linux_excludes_guest_ticks_and_handles_multiple_gpus(self, _):
        ticks = iter(["cpu 10 0 20 40 0 0 0 0 0 0", "cpu 20 0 25 45 0 0 0 0 9 0"])
        info = "MemTotal: 8388608 kB\nMemAvailable: 2097152 kB\nSwapTotal: 0 kB\nSwapFree: 0 kB\n"
        self.commands.return_value = "N/A\n37\n88\n"
        with patch.object(hardware, "_read", side_effect=lambda p: next(ticks) if p.name == "stat" else info):
            sample = self.sample("linux")
        self.assertEqual(sample["cpu_busy_pct"], 75)
        self.assertEqual(sample["gpu_busy_pct"], 88)
        self.assertEqual(sample["memory_available_pct"], 25)
        self.assertEqual(sample["memory_total_gib"], 8)
        self.assertEqual(sample["swap_used_gib"], 0)
        self.assertIsNone(sample["memory_pressure"])

    @patch.object(Path, "glob", return_value=[])
    @patch.object(Path, "read_text", side_effect=PermissionError("private"))
    def test_no_procfs_or_gpu_tools(self, *_):
        self.commands.side_effect = FileNotFoundError("private")
        sample = self.sample("linux")
        for key in ("cpu_busy_pct", "memory_available_pct", "swap_used_gib", "gpu_busy_pct"):
            self.assertIsNone(sample[key])

    @patch.object(hardware.ctypes, "WinDLL", create=True)
    def test_windows_system_times_include_idle_in_kernel(self, dll):
        ticks = iter([(10, 20, 10), (30, 45, 25)])

        def get_times(idle, system, user):
            idle._obj.value, system._obj.value, user._obj.value = next(ticks)
            return 1

        def get_memory(ptr):
            self.assertEqual(ptr._obj.length, 64)
            ptr._obj.total = 16 * hardware.GIB
            ptr._obj.available = 4 * hardware.GIB
            return 1

        dll.return_value = Mock(GetSystemTimes=get_times, GlobalMemoryStatusEx=get_memory)
        sample = self.sample("win32")
        self.assertEqual(sample["cpu_busy_pct"], 50)
        self.assertEqual(sample["memory_total_gib"], 16)
        self.assertEqual(sample["memory_available_pct"], 25)
        self.assertIsNone(sample["gpu_busy_pct"])


if __name__ == "__main__":
    unittest.main()
