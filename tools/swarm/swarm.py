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


def snapshot(root, data, mission):
    result = dict(mission=board.state(root, mission), until=mission["until"],
                  config=data["config"], samples=data["samples"], jobs=data["jobs"])
    result["counts"] = dict(Counter(j["state"] for j in data["jobs"].values()))
    result["stale"] = [key for key, j in data["jobs"].items() if j["state"] == "running"
                       and time.time() - j["heartbeat"] >= board.STALE_SECONDS]
    result["needs_work"] = result["mission"] == "active" and not result["counts"].get("queued") \
        and result["counts"].get("running", 0) < data["config"]["workers"]
    return result


def report(root, data, mission):
    view = snapshot(root, data, mission)
    stats = data["samples"]
    counts = ", ".join(f"{n} {state}" for state, n in sorted(view["counts"].items()))
    lines = ["# Private swarm report", "", f"Mission {view['mission']} · {mission['goal']}",
             f"Deadline {view['until'] or 'end of pass'}", "",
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
        with board.transaction(root, create=config):
            return config
    if op in ("status", "report"):
        with board.transaction(root, read=True) as (data, mission):
            return (report if op == "report" else snapshot)(root, data, mission)
    if op == "claim":
        stop = time.monotonic() + args.wait
        while True:
            sample = probe(root) if args.check_hardware else None
            with board.transaction(root) as (data, mission):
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
                view = snapshot(root, data, mission)
                gates = board.dispatch(data, sample)
                queued = [j["lane"] for j in data["jobs"].values() if j["state"] == "queued"]
                view["needs_work"] = any(not reasons for reasons in gates.values()) and all(
                    gates[lane] for lane in queued)
            print(json.dumps(dict(at=int(time.time()), hardware=sample, blocked=gates,
                                  stale=view["stale"], needs_work=view["needs_work"])), flush=True)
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
