"""Local machine snapshots. Return only aggregate values and never probe remotely."""
from __future__ import annotations

import ctypes
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time

GIB = 1024 ** 3


def _run(*args: str) -> str:
    """Use absolute system tools only. Probe output and errors stay local."""
    try:
        return subprocess.check_output(args, stdin=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                       env={"LC_ALL": "C", "PATH": "/usr/bin:/usr/sbin:/bin"},
                                       timeout=3, encoding="utf-8", errors="replace")
    except (OSError, subprocess.SubprocessError):
        return ""


def _read(path: Path) -> str:
    try:
        return path.read_text(encoding="ascii", errors="replace")
    except OSError:
        return ""


def _pct(part: int, total: int = 100) -> float | None:
    if total > 0 and 0 <= part <= total:
        return round(100 * part / total, 1)
    return None


def _cpu_busy(read_ticks) -> float | None:
    """Sample cumulative (idle, total) counters twice."""
    start = read_ticks()
    if start:
        time.sleep(0.5)
        end = read_ticks()
        if end:
            idle, total = (b - a for a, b in zip(start, end))
            return _pct(total - idle, total)
    return None


def _mac(result: dict) -> None:
    def sysctl(key):
        return _run("/usr/sbin/sysctl", "-n", key).strip()

    # The first iostat row is the average since boot. Use only the second.
    cpu = _run("/usr/sbin/iostat", "-c", "2", "-w", "1", "-n", "0")
    idle = re.findall(r"^ *\d+ +\d+ +(\d{1,3}) +", cpu, re.M)
    if len(idle) >= 2:
        result["cpu_busy_pct"] = _pct(100 - int(idle[-1]))
    gpu = _run("/usr/sbin/ioreg", "-r", "-c", "AGXAccelerator", "-d", "1")
    busy = re.search(r'"Device Utilization %"\s*=\s*(\d{1,3})\b', gpu)
    if busy:
        result["gpu_busy_pct"] = _pct(int(busy[1]))

    result["memory_pressure"] = {"1": "normal", "2": "warning", "4": "critical"}.get(
        sysctl("kern.memorystatus_vm_pressure_level"))
    total = sysctl("hw.memsize")
    if re.fullmatch(r"[1-9]\d{0,18}", total):
        result["memory_total_gib"] = round(int(total) / GIB, 2)
        vm = _run("/usr/bin/vm_stat")
        size = re.search(r"page size of (\d{1,7}) bytes", vm)
        pages = dict(re.findall(r"Pages (free|inactive):\s*(\d{1,18})\.", vm))
        if size and len(pages) == 2:
            # Reclaimable memory estimate. The kernel's pressure level is separate.
            available = sum(map(int, pages.values())) * int(size[1])
            result["memory_available_pct"] = _pct(available, int(total))
    used = re.search(r"used\s*=\s*(\d+(?:\.\d+)?)\s*([KMGT])\b", sysctl("vm.swapusage"))
    if used:
        result["swap_used_gib"] = round(float(used[1]) * 1024 ** ("KMGT".index(used[2]) - 2), 3)

    therm = _run("/usr/bin/pmset", "-g", "therm")
    level = re.search(r"Thermal_Level\s*=\s*(\d+)", therm)
    if level:
        result["thermal_warning"] = int(level[1]) > 0
    elif "No thermal warning level has been recorded" in therm:
        result["thermal_warning"] = False


def _linux_ticks():
    fields = _read(Path("/proc/stat")).split("\n", 1)[0].split()
    # guest and guest_nice after steal are already counted in user and nice.
    ticks = fields[1:9]
    if fields[:1] == ["cpu"] and len(ticks) >= 4 and all(s.isdigit() for s in ticks):
        values = list(map(int, ticks))
        return sum(values[3:5]), sum(values)
    return None


def _linux(result: dict) -> None:
    result["cpu_busy_pct"] = _cpu_busy(_linux_ticks)
    info = _read(Path("/proc/meminfo"))
    kb = {k: int(v) for k, v in re.findall(r"^(\w+):\s+(\d{1,18}) kB$", info, re.M)}
    if kb.get("MemTotal"):
        result["memory_total_gib"] = round(kb["MemTotal"] / 1024 ** 2, 2)
        result["memory_available_pct"] = _pct(kb.get("MemAvailable", -1), kb["MemTotal"])
    if "SwapFree" in kb and kb["SwapFree"] <= kb.get("SwapTotal", -1):
        result["swap_used_gib"] = round((kb["SwapTotal"] - kb["SwapFree"]) / 1024 ** 2, 3)

    # Report the busiest visible device. A missing driver is not an idle GPU.
    values = _run("/usr/bin/nvidia-smi", "--query-gpu=utilization.gpu",
                  "--format=csv,noheader,nounits").splitlines()
    values += [_read(p).strip() for p in Path("/sys/class/drm").glob("card*/device/gpu_busy_percent")]
    result["gpu_busy_pct"] = max((int(v) for v in values if re.fullmatch(r"\d{1,3}", v)
                                  and int(v) <= 100), default=None)


def _windows(result: dict) -> None:
    class MemoryStatus(ctypes.Structure):
        _fields_ = [("length", ctypes.c_uint32), ("load", ctypes.c_uint32),
                    ("total", ctypes.c_uint64), ("available", ctypes.c_uint64),
                    ("remaining", ctypes.c_uint64 * 5)]

    kernel = ctypes.WinDLL("kernel32")
    mem = MemoryStatus(ctypes.sizeof(MemoryStatus))
    if kernel.GlobalMemoryStatusEx(ctypes.byref(mem)) and mem.total:
        result["memory_total_gib"] = round(mem.total / GIB, 2)
        result["memory_available_pct"] = _pct(mem.available, mem.total)

    def ticks():
        idle, system, user = (ctypes.c_uint64() for _ in range(3))
        if kernel.GetSystemTimes(ctypes.byref(idle), ctypes.byref(system), ctypes.byref(user)):
            return idle.value, system.value + user.value
        return None

    result["cpu_busy_pct"] = _cpu_busy(ticks)


def sample(volume=".") -> dict:
    """Sample the host and selected filesystem. Unknown readings are None."""
    result = dict(cpu_count=os.cpu_count() or 1, cpu_busy_pct=None, gpu_busy_pct=None,
                  memory_pressure=None, memory_available_pct=None, memory_total_gib=None,
                  swap_used_gib=None, disk_free_gib=None, thermal_warning=None)
    try:
        result["disk_free_gib"] = round(shutil.disk_usage(volume).free / GIB, 2)
    except OSError:
        pass
    probe = {"darwin": _mac, "linux": _linux, "win32": _windows}.get(sys.platform)
    if probe:
        try:
            probe(result)
        except (AttributeError, OSError, ValueError):
            pass  # Preserve any readings already gathered.
    return result
