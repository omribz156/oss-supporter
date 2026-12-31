#!/usr/bin/env python3
"""Render a trusted local review manifest to Markdown. No GitHub writes."""
from __future__ import annotations

import argparse
import difflib
import hashlib
import json
from pathlib import Path
import re
import sys

STATES = ("ready", "input", "waiting", "delivered")


def require(value, message):
    if not value:
        raise ValueError(message)


def checked_file(root, name, hashes, expected=None):
    path = root / name
    if (root / ".swarm").exists():
        require(path.resolve().is_relative_to(root.resolve()), "Swarm evidence must stay inside the batch")
    content = path.read_bytes()
    digest = hashlib.sha256(content).hexdigest()
    require(content.strip(), f"Empty file: {path.name}")
    require(expected is None or digest == expected, f"File changed: {path.name}")
    hashes[name] = digest
    return content


def render(items, root, *, bodies=None):
    groups = {state: [] for state in STATES}
    keys = set()
    actions = set()
    for item in items:
        key = item["key"]
        require(key and key not in keys and " · " not in key and len(key.splitlines()) == 1,
                "Missing, duplicate or ambiguous item key")
        keys.add(key)
        state = item["state"]
        require(state in groups, f"{key}: unknown state")
        lines = [f"### {key} · {item['label']}", item["why"]]
        require(all(s.strip() for s in (item["label"], item["why"])), f"{key}: missing summary")
        evidence = item["evidence"]
        require((root / evidence).is_file(), f"{key}: missing evidence")
        hashes = {}
        checked_file(root, evidence, hashes)
        lines.append(f"[Evidence](<{evidence}>)")
        if item.get("patch"):
            checked_file(root, item["patch"], hashes, item.get("patch_sha256"))
            lines.append(f"[Patch](<{item['patch']}>)")
        if "head" in item:
            require(re.fullmatch("[0-9a-f]{40}", item["head"]), "Expected a full commit SHA")
            lines.append(f"Tested head `{item['head']}`")
        if state != "ready":
            require(not item.get("actions"), f"{key}: separate ready actions from other items")
            require(item["reason"].strip(), f"{key}: give the specific reason or receipt")
            lines.append(item["reason"])
        else:
            require(item["actions"], f"{key}: no message for approval")
            for action in item["actions"]:
                url, kind = action["url"], action["kind"]
                require(re.fullmatch(r"https://github\.com/[\w.-]+/[\w.-]+(?:/[^\s()]*)?", url),
                        f"{key}: expected a GitHub destination")
                require(kind.strip(), f"{key}: missing action")
                body = checked_file(root, action["body"], hashes, action.get("sha256")).decode("utf-8").strip()
                if bodies is not None:
                    bodies[key] = body
                disclosure = action.get("disclosure", "AI-assisted.")
                require(disclosure.strip() and disclosure in body.splitlines(),
                        f"{key}: missing disclosure")
                title = action.get("title") or ""
                require(kind in ("Comment", "Reply") or title.strip(), f"{key}: missing title")
                identity = (url, kind, title, body)
                require(identity not in actions, f"{key}: duplicate action")
                actions.add(identity)
                lines.append(f"[{kind}]({url})")
                if title:
                    lines.append(title)
                # Preserve nested Markdown examples without executing their formatting.
                fence = "`" * max([3] + [len(x) + 1 for x in re.findall(r"`+", body)])
                lines.append(f"{fence}text\n{body}\n{fence}")
        stamp = json.dumps([item, hashes], sort_keys=True).encode()
        lines.append(f"<!-- {hashlib.sha256(stamp).hexdigest()} -->")
        groups[state].append("\n\n".join(lines))
    require(keys, "Empty review")
    counts = " · ".join(f"{len(rows)} {state}" for state, rows in groups.items())
    result = ["# Private review", counts, f"Proposed public actions · {len(actions)}"]
    for state, entries in groups.items():
        if entries:
            result.extend([f"## {state.title()}", *entries])
    return "\n\n".join(result) + "\n"


def entries(text):
    """Read the sections produced by render, including older saved previews."""
    sections = {}
    state = None
    key = None
    lines = []
    for line in text.splitlines():
        if key is not None:
            if re.fullmatch(r"<!-- [0-9a-f]{64} -->", line):
                sections[key] = (lines, line)
                key = None
            else:
                lines.append(line)
        elif line.startswith("## "):
            state = line[3:].lower()
            require(state in STATES, "Unknown review group")
        elif line.startswith("### "):
            key, sep, label = line[4:].partition(" · ")
            require(sep and key and key not in sections and state, "Invalid review section")
            lines = [f"state: {state}", f"label: {label}"]
    require(sections and key is None, "Incomplete saved preview")
    return sections


def differences(saved, current):
    """Only print public text and metadata from items whose review changed."""
    before, after = entries(saved), entries(current)
    for key in sorted(before.keys() | after.keys()):
        old, old_stamp = before.get(key, ([], None))
        new, new_stamp = after.get(key, ([], None))
        if old != new:
            yield from difflib.unified_diff(old, new, f"reviewed/{key}", f"current/{key}", lineterm="")
        elif old_stamp != new_stamp:
            yield f"{key} · linked file or manifest changed. Recheck the patch and evidence."
    if saved != current and before == after:
        yield "Review layout or entry order changed. Check the complete preview."


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("preview", type=Path, help="Private Markdown file beside the referenced files")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--diff", action="store_true", help="Show changes locally, including private text")
    modes.add_argument("--check", action="store_true", help="Compare with the saved review")
    args = parser.parse_args()
    out = args.preview.resolve()
    require(not out.is_relative_to(Path(__file__).resolve().parents[2]), "Use a private preview path")
    require(not args.preview.is_symlink(), "Use a regular preview file")
    data = json.loads(args.manifest.read_text(encoding="utf-8"))
    text = render(data, out.parent)
    if args.check or args.diff:
        saved = out.read_text(encoding="utf-8")
        if args.diff:
            for change in differences(saved, text):
                print(change)
        require(saved == text, "Review changed. Compare before sending.")
    else:
        with out.open("x", encoding="utf-8") as f:
            out.chmod(0o600)
            f.write(text)
    print(" · ".join(text.splitlines()[2:5:2]))


if __name__ == "__main__":
    try:
        main()
    except (OSError, KeyError, TypeError, ValueError) as error:
        sys.exit(f"Review incomplete: {error}")
