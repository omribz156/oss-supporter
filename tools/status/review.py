#!/usr/bin/env python3
"""Read-only GitHub follow-up, impact counts and delivery verification."""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ITEM = re.compile(
    r"https://github\.com/([\w-]+/[\w.-]+)/(issues|pull)/([1-9]\d*)"
    r"(?:#issuecomment-([1-9]\d*))?", re.ASCII
)


def gh(*args):
    # Never echo API output or diagnostic text on errors.
    result = subprocess.run(["gh", *args], capture_output=True, timeout=60)
    if result.returncode:
        raise ValueError("GitHub read failed. Check access and rate limits.")
    return json.loads(result.stdout)


def get(path, **params):
    fields = [arg for k, v in params.items() for arg in ("-f", f"{k}={v}")]
    return gh("api", "--hostname", "github.com", "--method", "GET", path, *fields)


def reference(url):
    match = ITEM.fullmatch(url)
    if not match or match[1].split("/")[1] in (".", ".."):
        raise ValueError("Expected a GitHub issue, PR or issue comment URL")
    return match.groups()


def search(query):
    """Fail closed on partial results, including a changing page boundary."""
    rows = {}
    total = None
    for page in range(1, 11):
        data = get("search/issues", q=query, sort="created", order="asc", page=page, per_page=100)
        if total is None:
            total = data["total_count"]
        if data["incomplete_results"] or total != data["total_count"] or total > 1000:
            raise ValueError("Partial or changing GitHub search. Narrow the scope or retry.")
        for row in data["items"]:
            url = row["html_url"]
            reference(url)
            if url in rows:
                raise ValueError("Duplicate across search pages. Retry the snapshot.")
            rows[url] = row
        if len(rows) == total:
            return rows
        if not data["items"]:
            break
    raise ValueError("Incomplete search pagination")


def summarize(pr):
    counts = Counter((c.get("conclusion") or c.get("state") or c.get("status") or "UNKNOWN").upper()
                     for c in (pr["statusCheckRollup"] or []))
    if not counts:
        return "unreported"
    if counts.keys() & {"ACTION_REQUIRED", "FAILURE", "ERROR", "TIMED_OUT", "CANCELLED", "STALE", "STARTUP_FAILURE"}:
        return "inspect"
    if counts.keys() - {"SUCCESS", "NEUTRAL", "SKIPPED"}:
        return "pending"
    return "passed" if counts["SUCCESS"] else "skipped/neutral"


def approval_runs(runs, number):
    """Keep the newest attempt per workflow on this head, regardless of list order."""
    latest = {}
    for run in runs:
        if run["pull_requests"] and not any(p["number"] == number for p in run["pull_requests"]):
            continue
        key = (run["workflow_id"], run.get("head_branch"))
        order = (run["run_number"], run["run_attempt"])
        if key not in latest or order > latest[key][0]:
            latest[key] = order, run
    return sorted(run["html_url"] for _, run in latest.values()
                  if run["conclusion"] == "action_required")


THREADS = """query($owner:String!, $name:String!, $number:Int!, $endCursor:String) {
  repository(owner:$owner, name:$name) {
    pullRequest(number:$number) {
      headRefOid
      reviewThreads(first:100, after:$endCursor) {
        pageInfo { hasNextPage endCursor }
        nodes {
          id isResolved isOutdated
          comments(last:1) { nodes { author { login __typename } url updatedAt } }
        }
      }
    }
  }
}"""


def threads(url, sha, author):
    """Keep only the last public signal from each current inline thread."""
    repo, _, number, _ = reference(url)
    owner, name = repo.split("/")
    pages = gh("api", "--hostname", "github.com", "graphql", "--paginate", "--slurp",
               "-f", "query=" + THREADS, "-f", "owner=" + owner, "-f", "name=" + name,
               "-F", "number=" + number)
    signals = {}
    seen = set()
    more = True
    for page in pages:
        if page.get("errors") or not more:
            raise ValueError(f"Invalid thread response for {url}")
        pr = page["data"]["repository"]["pullRequest"]
        if not pr or pr["headRefOid"] != sha:
            raise ValueError(f"Head changed while checking threads on {url}")
        connection = pr["reviewThreads"]
        more = connection["pageInfo"]["hasNextPage"]
        for thread in connection["nodes"]:
            key = thread["id"]
            if key in seen:
                raise ValueError(f"Overlapping thread pages for {url}")
            seen.add(key)
            if thread["isResolved"] or thread["isOutdated"]:
                continue
            comments = thread["comments"]["nodes"]
            if not comments:
                raise ValueError(f"Missing latest comment on {url}")
            comment = comments[0]
            actor = comment["author"] or {}
            if actor.get("__typename") == "Bot":
                role = "bot"
            elif actor.get("login", "").casefold() == author.casefold():
                role = "self"
            else:
                role = "other" if actor else "unknown"
            signals[key] = dict(role=role, url=comment["url"], updated=comment["updatedAt"])
    if more:
        raise ValueError(f"Incomplete thread pages for {url}")
    return signals


def inbox(data, previous=None):
    """Prioritize inspection. Do not infer maintainer intent from activity."""
    if not data["with_checks"]:
        raise ValueError("Inbox requires a snapshot with --checks")
    before = {}
    if previous is not None:
        compatible(previous, data)
        before = previous["items"]
    if not data.get("with_threads"):
        yield "Inline threads not included. Use --threads for a review pass."
    elif previous and not previous.get("with_threads"):
        yield "First inline thread baseline. Showing all active third-party threads."
    groups = Counter()
    for url, item in sorted(data["items"].items()):
        old = before.get(url, {})
        if item["kind"] != "pr" or item["state"] != "open":
            if previous and old != item and (old or item["state"] == "open"):
                yield f"{item['state']} {item['kind']} · {url}"
            continue
        reasons = []
        fresh = not old or old.get("head") != item["head"]
        if item["review"] == "CHANGES_REQUESTED" and (fresh or old.get("review") != item["review"]):
            reasons.append("changes requested")
        if item["merge"] == "DIRTY" and (fresh or old.get("merge") != "DIRTY"):
            reasons.append("conflict")
        if item["checks"] == "inspect" and (fresh or old.get("checks") != "inspect"):
            reasons.append("check needs inspection")
        if item["approvals"]:
            groups["PRs with workflow approvals"] += 1
            if set(item["approvals"]) - set(old.get("approvals", [])):
                reasons.append("workflow approval")
        if old and old.get("head") != item["head"]:
            reasons.append("head changed")
        if previous and old.get("updated") != item["updated"]:
            reasons.append("activity" if old else "new PR")
        for key, signal in item.get("threads", {}).items():
            if signal["role"] in ("self", "bot"):
                groups[signal["role"] + " last"] += 1
            elif old.get("threads", {}).get(key) != signal:
                yield f"read inline thread · {signal['url']}"
        if reasons:
            yield f"{', '.join(reasons)} · {url}"
    for url in sorted(before.keys() - data["items"].keys()):
        yield f"missing, recheck · {url}"
    for label, count in sorted(groups.items()):
        yield f"{label} · {count}"


def checks(url):
    repo, _, number, _ = reference(url)
    pr = gh("pr", "view", number, "-R", "github.com/" + repo, "--json",
            "state,headRefOid,mergeStateStatus,reviewDecision,isDraft,statusCheckRollup")
    if pr["state"] != "OPEN":
        raise ValueError("PR changed during snapshot. Retry.")
    sha = pr["headRefOid"]
    runs = get(f"repos/{repo}/actions/runs", head_sha=sha, per_page=100, event="pull_request")
    if runs["total_count"] != len(runs["workflow_runs"]):
        raise ValueError("Incomplete workflow list")
    # A held fork run may be absent from the check rollup altogether.
    gates = approval_runs(runs["workflow_runs"], int(number))
    return dict(head=sha, merge=pr["mergeStateStatus"], review=pr["reviewDecision"],
                draft=pr["isDraft"], checks=summarize(pr), approvals=gates)


def snapshot(author, with_checks, with_threads=False):
    with_checks = with_checks or with_threads
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9-]*", author):
        raise ValueError("Expected a GitHub login")
    scope = f"is:public -user:{author}"
    items = {}
    queries = {
        "pr": f"author:{author} is:pr",
        "issue": f"author:{author} is:issue",
        "discussion": f"commenter:{author} -author:{author} is:open",
    }
    for kind, query in queries.items():
        for url, row in search(f"{scope} {query}").items():
            state = row["state"]
            if kind == "pr" and row["pull_request"]["merged_at"]:
                state = "merged"
            if url in items:
                raise ValueError("Overlapping search results. Retry.")
            items[url] = dict(kind=kind, state=state, updated=row["updated_at"])
    if with_checks:
        urls = [u for u, r in items.items() if r["kind"] == "pr" and r["state"] == "open"]
        with ThreadPoolExecutor(3) as pool:
            for url, result in zip(urls, pool.map(checks, urls)):
                items[url].update(result)
            if with_threads:
                def active(url):
                    return threads(url, items[url]["head"], author)
                for url, result in zip(urls, pool.map(active, urls)):
                    items[url]["threads"] = result
    return dict(schema=1, author=author, with_checks=with_checks, with_threads=with_threads,
                checked=datetime.now(timezone.utc).isoformat(), items=items)


def impact(data):
    rows = data["items"]
    own = {u: r for u, r in rows.items() if r["kind"] != "discussion"}
    prs = Counter(r["state"] for r in own.values() if r["kind"] == "pr")
    return {"date": data["checked"][:10], "repositories": len({reference(u)[0].lower() for u in own}),
            "prs": sum(prs.values()), "merged": prs["merged"], "open": prs["open"],
            "closed_unmerged": prs["closed"], "issues": len(own) - sum(prs.values())}


def compatible(old, new):
    if any(old[k] != new[k] for k in ("author", "schema", "with_checks")):
        raise ValueError("Use the same account, schema and check options for comparison")


def changes(old, new):
    compatible(old, new)
    before, after = old["items"], new["items"]
    for url in sorted(before.keys() | after.keys()):
        reference(url)
        if url not in after:
            yield f"missing, recheck {url}"
        elif url not in before:
            yield f"new {url}"
        elif before[url] != after[url]:
            keys = [k for k in sorted(before[url].keys() | after[url].keys())
                    if before[url].get(k) != after[url].get(k)]
            if not (old.get("with_threads") and new.get("with_threads")):
                keys = [key for key in keys if key != "threads"]
            if keys:
                yield f"changed {','.join(keys)} {url}"


def verify(receipt):
    """Check a saved write against the exact GitHub object. Never retry a write."""
    url = receipt["url"]
    repo, kind, number, comment = reference(url)
    path = f"repos/{repo}/"
    if comment:
        path += f"issues/comments/{comment}"
    else:
        path += ("pulls/" if kind == "pull" else "issues/") + number
    live = get(path)
    fields = {"url": live["html_url"], "who": live["user"]["login"], "id": live["id"],
              "body": live["body"]}
    if not comment:
        fields["title"] = live["title"]
        if kind == "pull":
            fields["sha"] = live["head"]["sha"]
    for field, actual in fields.items():
        expected = receipt[field]
        if field == "body" and isinstance(actual, str) and isinstance(expected, str):
            actual = actual.replace("\r\n", "\n")
            expected = expected.replace("\r\n", "\n")
        if not expected or actual != expected:
            raise ValueError(f"Receipt mismatch for {field} on {url}. Inspect before retrying.")
    return url


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    snap = commands.add_parser("snapshot")
    snap.add_argument("author")
    snap.add_argument("out", type=Path)
    snap.add_argument("--previous", type=Path)
    snap.add_argument("--checks", action="store_true")
    snap.add_argument("--threads", action="store_true", help="Include inline review signals and checks")
    queue = commands.add_parser("inbox")
    queue.add_argument("snapshot", type=Path)
    queue.add_argument("--previous", type=Path)
    commands.add_parser("impact").add_argument("snapshot", type=Path)
    commands.add_parser("verify").add_argument("receipts", nargs="+", type=Path)
    args = parser.parse_args()
    if args.command == "verify":
        errors = 0
        for path in args.receipts:
            try:
                print("verified", verify(read(path)))
            except (KeyError, TypeError, ValueError, OSError, subprocess.TimeoutExpired) as exc:
                errors += 1
                print("inspect", path.name, str(exc) if isinstance(exc, ValueError) else type(exc).__name__,
                      file=sys.stderr)
        return int(bool(errors))
    if args.command == "inbox":
        for line in inbox(read(args.snapshot), read(args.previous) if args.previous else None):
            print(line)
        return 0
    if args.command == "impact":
        print(json.dumps(impact(read(args.snapshot)), indent=2))
        return 0
    dest = args.out.resolve()
    if args.out.is_symlink() or dest.is_relative_to(ROOT) or dest.exists():
        raise ValueError("Choose a new private output file outside the public checkout")
    old = read(args.previous) if args.previous else None
    current = snapshot(args.author, args.checks, args.threads)
    delta = list(changes(old, current)) if old is not None else []
    with dest.open("x", encoding="utf-8") as f:
        dest.chmod(0o600)
        json.dump(current, f, indent=2, sort_keys=True)
        f.write("\n")
    print(json.dumps(impact(current)))
    for line in delta:
        print(line)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, OSError, KeyError, TypeError, subprocess.TimeoutExpired) as error:
        sys.exit(str(error) if isinstance(error, ValueError) else type(error).__name__)
