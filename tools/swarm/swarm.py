#!/usr/bin/env python3
"""Coordinate workers in one private flow.py mission. Never launches agents or publishes."""
from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import time

import hardware
import usage_budget
import swarm_board as board

sys.path.insert(0, str(board.ROOT / "tools" / "status"))
import packet
import review


def fingerprint(root, key, file, public):
    path = (root / file).resolve()
    board.require(path.is_relative_to(root), "Use a handoff inside the private mission")
    text = path.read_text(encoding="utf-8")
    board.require(text.strip(), "Empty handoff")
    if not public:
        return board.digest(text)
    entry = packet.entries(text).get(key)
    board.require(entry and entry[0][0] == "state: ready", "Expected a ready preview for this key")
    return board.digest(entry)


def capacity(data, mission, sample, active=True):
    gates = board.dispatch(data, sample)
    idle = active and any(not reasons for reasons in gates.values()) and all(
        gates[j["lane"]] for j in data["jobs"].values() if j["state"] == "queued")
    config = data["config"]
    ongoing = bool(mission["until"] or config.get("continuous") or "window_minutes" in config)
    return dict(needs_work=idle, refill=idle and ongoing, blocked=gates,
                usage=usage_budget.checkpoint(data))


def fill(data, mission, workers, sample):
    busy = {j["owner"].lower() for j in data["jobs"].values() if j["state"] == "running"}
    assignments = []
    for worker in workers:
        if board.slug(worker).lower() in busy:
            continue
        result = board.dispatch(data, sample, worker)
        if result["state"] != "running":
            break
        busy.add(worker.lower())
        assignments.append(result)
    pending = {state: [k for k, j in data["jobs"].items() if j["state"] == state]
               for state in ("review", "ready", "delivering", "held")}
    return dict(assignments=assignments, pending=pending, **capacity(data, mission, sample))


def snapshot(root, data, mission, sample=None):
    result = dict(mission=board.state(root, mission), until=mission["until"],
                  config=data["config"], samples=data["samples"], jobs=data["jobs"])
    result["counts"] = dict(Counter(j["state"] for j in data["jobs"].values()))
    result["stale"] = [key for key, j in data["jobs"].items() if j["state"] == "running"
                       and time.time() - j["heartbeat"] >= board.STALE_SECONDS]
    result.update(capacity(data, mission, sample, result["mission"] == "active"))
    return result


def report(root, data, mission):
    view = snapshot(root, data, mission)
    stats = data["samples"]
    counts = ", ".join(f"{n} {state}" for state, n in sorted(view["counts"].items()))
    usage = view["usage"]
    limit = "until useful work runs out" if data["config"].get("continuous") else "end of pass"
    if view["until"]:
        limit = "until deadline"
    if "window_minutes" in usage:
        limit = f"usage {usage['action']} · {usage.get('reason', 'within budget')}"
        if "points_left" in usage:
            limit += f" · {usage['remaining']}% remaining · reserve {usage['floor']}%"
    lines = ["# Private swarm report", "", f"Mission {view['mission']} · {mission['goal']}",
             f"Deadline {view['until'] or 'none'} · {limit}", "",
             f"{data['claims']} claims · {counts or 'no tasks'}", "",
             "## Resources", "", f"{stats.get('count', 0)} snapshots", ""]
    for key, label, unit in (("cpu_busy_pct", "Peak sampled CPU", "%"),
                             ("gpu_busy_pct", "Peak sampled GPU", "%"),
                             ("swap_used_gib", "Peak sampled swap", " GiB"),
                             ("disk_free_gib", "Minimum free disk", " GiB")):
        value = f"{stats[key]}{unit}" if key in stats else "unknown"
        lines.append(f"- {label} · {value}")
    lines.extend(["", "## Work", ""])
    for key, j in view["jobs"].items():
        lines.append(f"### {key} · {j['state']} · {j['target']}")
        lines.extend(["", j["task"], "", f"Lane {j['lane']} · worker {j.get('owner', 'unassigned')} "
                      f"· reviewer {j.get('reviewer', 'pending')}"])
        if j.get("file"):
            lines.append(f"- [Evidence or preview](<{j['file']}>)")
        for field in ("note", "previous", "reason", "url"):
            if j.get(field):
                lines.append(f"- {field.capitalize()} · {j[field]}")
        if j["state"] == "delivering":
            lines.append("- Verify whether the write happened before retrying")
        if key in view["stale"]:
            lines.append("- Check the worker before releasing its slot")
        lines.append("")
    return "\n".join(lines)


def probe(root):
    # Measure the volume where the private batch lives, even from another checkout.
    return hardware.sample(root)


def run(args):
    op = args.op
    if op == "hardware":
        return hardware.sample()
    root = args.batch.resolve()
    if op == "init":
        config = {k: getattr(args, k) for k in
                  ("workers", "cpu_slots", "gpu_slots", "min_disk_gib", "allow_unknown")}
        board.require(1 <= args.workers <= 16 and 1 <= args.cpu_slots <= args.workers
                      and 0 <= args.gpu_slots <= min(2, args.workers) and args.min_disk_gib > 0,
                      "Invalid worker, CPU, GPU or disk limit")
        if args.continuous:
            config["continuous"] = True
        if args.use_points or args.keep_percent is not None:
            config["window_minutes"] = args.window_minutes or 10080
            if args.use_points:
                board.require(args.use_points <= 100, "Use 1 to 100 points")
                config["use_points"] = args.use_points
            else:
                board.require(0 <= args.keep_percent <= 100, "Keep 0 to 100 percent")
                config["keep_percent"] = args.keep_percent
        else:
            board.require(not args.window_minutes, "Specify a budget for this window")
        with board.transaction(root, create=config):
            return config
    if op in ("status", "report"):
        with board.transaction(root, read=True) as (data, mission):
            return (report if op == "report" else snapshot)(root, data, mission)
    if op == "usage":
        with board.transaction(root) as (data, mission):
            return usage_budget.record(data, args.used_percent, args.window_minutes,
                                       args.reset_at, args.unavailable)
    if op in ("claim", "dispatch"):
        stop = time.monotonic() + getattr(args, "wait", 0)
        while True:
            sample = probe(root) if args.check_hardware else None
            with board.transaction(root) as (data, mission):
                if sample is not None:
                    board.observe(data, sample)
                if op == "dispatch":
                    return dict(until=mission["until"], **fill(data, mission, args.workers, sample))
                result = board.dispatch(data, sample, args.worker, args.key, args.lane)
                result["until"] = mission["until"]
            if result["state"] != "wait" or time.monotonic() >= stop:
                return result
            time.sleep(min(15, max(0, stop - time.monotonic())))
    if op == "monitor":
        for i in range(args.samples):
            if i:
                time.sleep(args.interval)
            sample = probe(root)
            with board.transaction(root) as (data, mission):
                board.observe(data, sample)
                view = snapshot(root, data, mission, sample)
            summary = {k: view[k] for k in ("blocked", "usage", "stale", "needs_work", "refill")}
            print(json.dumps(dict(at=int(time.time()), hardware=sample, **summary)), flush=True)
        return
    if op == "delivered":
        receipt_path = (root / args.receipt).resolve()
        board.require(receipt_path.is_relative_to(root), "Expected a private receipt")
        receipt = review.read(receipt_path)
        with board.transaction(root, read=True) as (data, mission):
            board.delivered(data, mission, args.key, receipt, review.reference)
        review.verify(receipt)
    key = args.key
    with board.transaction(root) as (data, mission):
        if op == "add":
            board.add(data, mission, key, args.target, args.lane, args.task)
        elif op == "hold":
            board.hold(data, key, args.reason, args.stopped, args.unposted)
        elif op == "retry":
            board.retry(data, key)
        elif op in ("submit", "heartbeat"):
            j = board.owned(data, key, args.worker, args.claim)
            if op == "heartbeat":
                j["heartbeat"] = time.time()
            else:
                file = args.preview or args.evidence
                public = bool(args.preview)
                board.submit(j, file, fingerprint(root, key, file, public), public)
        elif op == "accept":
            j = board.job(data, key)
            board.require(j["state"] == "review", "Expected a pending review")
            current = fingerprint(root, key, j["file"], j["public"])
            board.require(current == args.fingerprint, "Inspect the current handoff before accepting")
            board.accept(j, args.reviewer, current, args.note)
        elif op == "delivered":
            board.delivered(data, mission, key, receipt, review.reference)
        return dict(key=key, **board.job(data, key))


def positive(value):
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError("Use a positive integer")
    return number


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="op", required=True)
    sub.add_parser("hardware", help="Sample local hardware without creating a mission")

    def command(name, help_text, keyed=False):
        cmd = sub.add_parser(name, help=help_text)
        cmd.add_argument("batch", type=Path)
        if keyed:
            cmd.add_argument("key")
        return cmd

    cmd = command("init", "Attach one queue to an active flow mission")
    cmd.add_argument("--workers", type=int, default=3)
    cmd.add_argument("--cpu-slots", type=int, default=1)
    cmd.add_argument("--gpu-slots", type=int, default=1)
    cmd.add_argument("--min-disk-gib", type=int, default=10)
    cmd.add_argument("--allow-unknown", action="store_true", help="Allow heavy work with missing sensors")
    group = cmd.add_mutually_exclusive_group()
    group.add_argument("--continuous", action="store_true", help="Replenish while useful work remains")
    group.add_argument("--use-points", type=positive, help="Maximum drop in remaining percentage points")
    group.add_argument("--keep-percent", type=int, help="Stop at this remaining percentage")
    cmd.add_argument("--window-minutes", type=positive, help="Budget window length (default 10080, weekly)")
    cmd = command("usage", "Record a fresh provider reading or pause starts")
    cmd.add_argument("--used-percent", type=int)
    cmd.add_argument("--window-minutes", type=positive)
    cmd.add_argument("--reset-at", type=positive, help="Window reset as Unix seconds")
    cmd.add_argument("--unavailable", action="store_true")
    cmd = command("dispatch", "Fill idle workers in one transaction and list pending handoffs")
    cmd.add_argument("workers", nargs="+")
    cmd.add_argument("--check-hardware", action="store_true", help="Sample once for this wave")
    cmd = command("add", "Queue a unique target", True)
    cmd.add_argument("target")
    cmd.add_argument("lane", choices=board.LANES)
    cmd.add_argument("task")
    cmd = command("claim", "Reserve the first eligible task")
    cmd.add_argument("worker")
    cmd.add_argument("--check-hardware", action="store_true",
                     help="Sample hardware and apply pressure limits on each attempt")
    group = cmd.add_mutually_exclusive_group()
    group.add_argument("--key")
    group.add_argument("--lane", choices=board.LANES)
    cmd.add_argument("--wait", type=positive, default=0, metavar="SECONDS")
    for name in ("heartbeat", "submit"):
        cmd = command(name, "Refresh ownership" if name == "heartbeat" else "Request review", True)
        cmd.add_argument("worker")
        cmd.add_argument("claim", type=int)
    group = cmd.add_mutually_exclusive_group(required=True)
    group.add_argument("--preview", help="Saved private packet for a public action")
    group.add_argument("--evidence", help="Local result only")
    cmd = command("accept", "Record an independent review", True)
    cmd.add_argument("reviewer")
    cmd.add_argument("fingerprint")
    cmd.add_argument("note")
    cmd = command("hold", "Block or return a task for corrections", True)
    cmd.add_argument("reason")
    cmd.add_argument("--stopped", action="store_true", help="Worker and its processes have stopped")
    cmd.add_argument("--unposted", action="store_true", help="Verified no public delivery occurred")
    command("retry", "Requeue a held task", True)
    command("delivered", "Read back a checked delivery on GitHub", True).add_argument("receipt")
    command("status", "Read the private board")
    command("report", "Print the private Markdown handoff")
    cmd = command("monitor", "Collect a bounded series of machine and queue snapshots")
    cmd.add_argument("--samples", type=positive, default=1)
    cmd.add_argument("--interval", type=positive, default=60, metavar="SECONDS")
    result = run(parser.parse_args(argv))
    if result is not None:
        print(result if isinstance(result, str) else json.dumps(result))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, OSError, TypeError, sqlite3.Error, subprocess.TimeoutExpired) as error:
        sys.exit(str(error) if isinstance(error, ValueError) else type(error).__name__)
