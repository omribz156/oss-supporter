"""Decide whether one more task can start, without probing or changing the host."""


def reasons(lane: str, sample: dict | None, active: dict, config: dict) -> list[str]:
    """Return blockers for a proposed claim. The caller validates slot limits."""
    if lane not in ("light", "cpu", "gpu"):
        raise ValueError(f"Unknown lane: {lane}")

    blocked = []
    if sum(active.values()) >= config["workers"]:
        blocked.append("All workers are occupied")
    if lane != "light" and active.get(lane, 0) >= config[f"{lane}_slots"]:
        blocked.append(f"No {lane.upper()} slots available")

    # None means the worker chose a slot-only claim. An empty snapshot
    # means a requested probe returned no usable readings.
    if sample is None:
        return blocked

    heavy = lane != "light"
    require_data = heavy and not config["allow_unknown"]

    def reading(key: str, label: str):
        value = sample.get(key)
        if value is None and require_data:
            blocked.append(f"Check {label}")
        return value

    if sample.get("thermal_warning"):
        blocked.append("Wait for the thermal warning to clear")
    disk = reading("disk_free_gib", "free disk space")
    if disk is not None and disk < config["min_disk_gib"]:
        blocked.append(f"Free disk space is below {config['min_disk_gib']} GiB")

    # Prefer the OS pressure signal. File cache and existing swap can persist
    # while memory pressure is normal.
    pressure = sample.get("memory_pressure")
    if pressure == "critical" or (heavy and pressure == "warning"):
        blocked.append(f"Wait for memory pressure to fall from {pressure}")
    elif pressure is None:
        available = reading("memory_available_pct", "memory availability")
        if available is not None and available < (15 if heavy else 5):
            blocked.append(f"Only {available:g}% memory available")

    if heavy:
        cpu = reading("cpu_busy_pct", "CPU utilization")
        if cpu is not None and cpu >= 85:
            blocked.append(f"CPU is {cpu:g}% busy")
    # An active GPU worker can saturate the device. A second slot is opt-in.
    if lane == "gpu" and not active.get("gpu", 0):
        gpu = reading("gpu_busy_pct", "GPU utilization")
        if gpu is not None and gpu >= 80:
            blocked.append(f"GPU is {gpu:g}% busy")
    return blocked
