#!/usr/bin/env python3
"""Prepare OSS messages for local review, without posting."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path


DISCLOSURE = "AI-assisted."
LEGACY_DISCLOSURE = "Implemented with agent assistance."


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if args.message_file:
        text = Path(args.message_file).read_text(encoding="utf-8")
        body = render_message(text, args.disclosure)
    else:
        body = build_pr(args)

    if args.out:
        Path(args.out).write_text(body, encoding="utf-8")
    else:
        print(body, end="")
    return 0


def render_message(text: str, disclosure: str = DISCLOSURE) -> str:
    """Preserve the submitted Markdown and add the chosen footer once."""
    body = text.rstrip()
    footer = disclosure.strip()
    if not body.strip() or not footer:
        raise ValueError("Message and disclosure must both contain text")
    known = (footer, DISCLOSURE, LEGACY_DISCLOSURE)
    suffixes = tuple("\n" + label for label in known)
    while suffix := next((s for s in suffixes if body.endswith(s)), None):
        body = body.removesuffix(suffix).rstrip()
    if not body or body.strip() in known:
        raise ValueError("A disclosure alone is not a message")
    return f"{body}\n\n{footer}\n"


def build_pr(args: argparse.Namespace) -> str:
    summary = args.summary or []
    verification = args.verify or []

    if args.slice_readme:
        text = Path(args.slice_readme).read_text(encoding="utf-8")
        summary = summary or section_lines(text, "Changes") or section_lines(text, "Summary")
        verification = verification or section_lines(text, "Verification")

    return render_body(
        summary or ["<summary item>"],
        verification or ["<verification command or note>"],
        args.fixes,
        args.disclosure,
    )


def parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Prepare a PR body or discussion message for review.")
    parser.add_argument("--message-file", help="Markdown issue, discussion, comment or reply body.")
    parser.add_argument("--disclosure", default=DISCLOSURE, help="Assistance footer for either preview.")
    parser.add_argument("--slice-readme", help="Read Changes (or Summary) and Verification from a slice README.")
    parser.add_argument("--summary", action="append", default=[], help="Summary bullet. Repeatable.")
    parser.add_argument("--verify", action="append", default=[], help="Verification bullet. Repeatable.")
    parser.add_argument("--fixes", help="Issue reference, for example #123.")
    parser.add_argument("--out", help="Write body to a file.")
    args = parser.parse_args(argv)
    if args.message_file and (args.slice_readme or args.summary or args.verify or args.fixes):
        parser.error("Use --message-file separately from PR inputs.")
    if not args.disclosure.strip():
        parser.error("--disclosure requires a nonempty footer.")
    if args.message_file and args.out and Path(args.message_file).resolve() == Path(args.out).resolve():
        parser.error("Choose a separate output file to preserve the original message.")
    return args


def section_lines(text: str, name: str) -> list[str]:
    match = re.search(rf"(?ms)^##\s+{re.escape(name)}\s*\n(?P<body>.*?)(?=^##\s+|\Z)", text)
    if not match:
        return []
    items = map(clean_bullet, match.group("body").splitlines())
    return [item for item in items if item]


def clean_bullet(value: str) -> str:
    return re.sub(r"^[-*](?:\s+|$)", "", value.strip())


def render_body(
    summary: list[str], verification: list[str], fixes: str | None = None, disclosure: str = DISCLOSURE
) -> str:
    lines = ["Summary:"]
    lines.extend(f"- {clean_bullet(item)}" for item in summary)
    lines.append("")
    lines.append("Verification:")
    lines.extend(f"- {clean_bullet(item)}" for item in verification)
    if fixes:
        lines.append("")
        lines.append(f"Fixes {fixes}.")
    return render_message("\n".join(lines), disclosure)


if __name__ == "__main__":
    sys.exit(main())
