#!/usr/bin/env python3
"""Compare two local test runs by case ID, keeping coverage gaps visible."""
from __future__ import annotations

import argparse
from collections import Counter
import re
import json
from pathlib import Path
import sys

RESULTS = {"pass", "fail", "skip", "error"}


def load(path):
    data = json.loads(path.read_text(encoding="utf-8"))
    for key in ("suite", "platform", "fixtures", "revision"):
        if not isinstance(data.get(key), str) or not data[key].strip():
            raise ValueError(f"Missing {key} in {path.name}")
    cases = {}
    for row in data["cases"]:
        name, result = row["id"], row["result"]
        if not isinstance(name, str) or not name.strip() or name in cases:
            raise ValueError(f"Empty or duplicate case ID in {path.name}")
        if result not in RESULTS:
            raise ValueError(f"Unknown case result in {path.name}")
        cases[name] = result
    if not cases:
        raise ValueError(f"No cases in {path.name}")
    return {**data, "cases": cases}


def cargo(path):
    """Read one complete, non-interleaved Cargo libtest run with --color never."""
    text = path.read_text(encoding="utf-8")
    suites = re.findall(r"^ *Running (.+?) \(.+\)$", text, re.M)
    counts = re.findall(r"^running (\d+) tests?$", text, re.M)
    summaries = re.findall(
        r"^test result: (ok|FAILED)\. (\d+) passed; (\d+) failed; (\d+) ignored; 0 measured;",
        text, re.M)
    if not (len(suites) == len(counts) == len(summaries) == 1):
        raise ValueError("Expected a single complete Cargo test binary per log")
    status, passed, failed, ignored = summaries[0]
    results = {"ok": "pass", "FAILED": "fail", "ignored": "skip"}
    cases = {}
    for name, outcome in re.findall(r"^test (.+?) \.\.\. (ok|FAILED|ignored)(?:, .*)?$", text, re.M):
        if name in cases:
            raise ValueError("Duplicate Cargo test name")
        cases[name] = results[outcome]
    expected = dict(zip(results.values(), map(int, (passed, failed, ignored))))
    if (not cases or len(cases) != int(counts[0]) or Counter(cases.values()) != Counter(expected)
            or (status == "FAILED") != bool(expected["fail"])):
        raise ValueError("Test rows and Cargo summary disagree")
    # Plain libtest logs carry no fixture digest or platform identity.
    return dict(suite=suites[0], platform=None, fixtures=None, cases=cases)


def tap(path):
    """Read flat Node test runner TAP. Reject nested plans and partial runs."""
    text = path.read_text(encoding="utf-8")
    plans = re.findall(r"^1\.\.([0-9]+)$", text, re.M)
    rows = re.findall(r"^(not ok|ok) ([0-9]+) - (.+)$", text, re.M)
    if (not text.startswith("TAP version 13\n") or len(plans) != 1 or not rows
            or int(plans[0]) != len(rows) or re.search(r"^Bail out!", text, re.M)):
        raise ValueError("Expected a complete flat Node TAP log")
    results = {}
    for index, (status, number, name) in enumerate(rows, 1):
        if int(number) != index or name in results or re.search(r" # (?:SKIP|TODO)\b", name, re.I):
            raise ValueError("Expected ordered, unique Node tests without directives")
        results[name] = "pass" if status == "ok" else "fail"
    counts = Counter(results.values())
    for field, count in (("tests", len(rows)), ("suites", 0), ("pass", counts["pass"]),
                         ("fail", counts["fail"]), ("skipped", 0), ("cancelled", 0), ("todo", 0)):
        if re.findall(rf"^# {field} (\d+)$", text, re.M) != [str(count)]:
            raise ValueError("Node test rows and summary disagree")
    return dict(suite="Node TAP", platform=None, fixtures=None, cases=results)


def category(old, new):
    if new is None:
        return "missing"
    if new == "error":
        return "execution error"
    if new == "skip":
        return "lost coverage" if old in ("pass", "fail") else "skipped"
    if old not in ("pass", "fail"):
        return "newly tested " + new
    if old == new:
        return "still failing" if new == "fail" else "still passing"
    return "regression" if old == "pass" else "recovered"


def compare(base, candidate):
    for key in ("suite", "platform", "fixtures"):
        if base[key] != candidate[key]:
            raise ValueError(f"Different {key}. Compare equivalent runs.")
    a, b = base["cases"], candidate["cases"]
    groups = {}
    for name in sorted(a.keys() | b.keys()):
        status = category(a.get(name), b.get(name))
        groups.setdefault(status, []).append(name)
    return groups


def verdict(groups):
    if {"missing", "execution error", "lost coverage"} & groups.keys():
        return 2
    if {"regression", "newly tested fail"} & groups.keys():
        return 1
    if not {"still passing", "recovered", "still failing"} & groups.keys():
        return 2
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", type=Path)
    parser.add_argument("candidate", type=Path)
    formats = parser.add_mutually_exclusive_group()
    formats.add_argument("--tap", action="store_true", help="Read two flat Node TAP logs")
    formats.add_argument("--cargo", action="store_true", help="Read two single-binary Cargo test logs")
    parser.add_argument("--details", action="store_true", help="Include private case identifiers")
    args = parser.parse_args()
    reader = cargo if args.cargo else tap if args.tap else load
    if args.cargo or args.tap:
        print("Raw logs: confirm matching platform and fixtures separately.", file=sys.stderr)
    base, candidate = reader(args.base), reader(args.candidate)
    groups = compare(base, candidate)
    print(json.dumps({label: len(rows) for label, rows in groups.items()}, sort_keys=True))
    if args.details:
        for label, names in sorted(groups.items()):
            if label != "still passing":
                print(json.dumps({label: names}))
    return verdict(groups)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, KeyError, TypeError, AttributeError, OSError) as error:
        print(f"Cannot compare: {error}", file=sys.stderr)
        sys.exit(2)
