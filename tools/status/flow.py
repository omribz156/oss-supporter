#!/usr/bin/env python3
"""Connect issue selection, local test runs, private review and verified delivery."""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import cases
import packet
import review
from packet import require

sys.path.insert(0, str(review.ROOT / "tools" / "lead-score"))
import lead_score


def private(path):
    path = Path(path).resolve()
    require(not path.is_relative_to(review.ROOT), "Use a private directory outside the public checkout")
    return path


def save(path, data):
    private(path)
    if isinstance(data, (list, dict)):
        data = json.dumps(data, indent=2, sort_keys=True) + "\n"
    with path.open("xb") as out:
        path.chmod(0o600)
        out.write(data if isinstance(data, bytes) else data.encode())


def lead(target):
    result = lead_score.score_target(target)
    if result["decision"] == "error":
        raise ValueError(result["risks"][0])
    repo, number = target.split("#")
    require(result["url"].lower() == f"https://github.com/{repo}/issues/{number}".lower()
            and result["updated"], "Check renamed or transferred issue")
    return result


def scout(repo, limit):
    require(lead_score.TARGET_RE.fullmatch(repo + "#1") and repo.split("/")[1] not in (".", ".."),
            "Expected owner/repo")
    rows = lead_score.gh_json(["issue", "list", "-R", repo, "--state", "open", "--limit",
                                str(limit), "--json", "number"])
    leads = [lead(f"{repo}#{row['number']}") for row in rows]
    for row in sorted(leads, key=lambda x: -x["score"]):
        print(row["decision"], row["target"], json.dumps(row["title"]))
        for risk in row["risks"]:
            print(" ", risk)


def start(folder, target):
    require(re.fullmatch(r"[A-Za-z0-9_-]+", folder.name), "Use a short letter, number or slug as key")
    result = lead(target)
    folder.mkdir(mode=0o700, parents=True)
    save(folder / "lead.json", result)
    save(folder / "item.json", dict(state="waiting", label=result["title"], why="",
                                    reason="Review issue history and contribution rules.",
                                    kind="PR", title="", disclosure="AI-assisted."))
    save(folder / "evidence.md", "")
    save(folder / "body.md", "")
    print(result["decision"], result["url"], *result["risks"], sep="\n")


def git(repo, *args):
    result = subprocess.run(["git", "-C", str(repo), *args], capture_output=True)
    require(result.returncode == 0, f"git {args[0]} failed. Inspect the local checkout.")
    return result.stdout


def clean_head(repo):
    require(not git(repo, "status", "--porcelain", "--untracked-files=normal"),
            "Use a clean test checkout. Include any new tests in a local commit.")
    return git(repo, "rev-parse", "HEAD").decode().strip()


def capture(folder, repo, phase, command, base=None):
    """Only execute a command supplied explicitly on the CLI, never text from a lead."""
    require(command and (folder / "lead.json").is_file(), "Start a slice and supply a test command")
    head = clean_head(repo)
    run = dict(command=command, head=head, platform=platform.platform())
    if phase == "before":
        base = base or head
        require(re.fullmatch("[0-9a-f]{40}", base), "Use a full base SHA")
        git(repo, "merge-base", "--is-ancestor", base, head)
        run["base"] = base
    else:
        first = review.read(folder / "before.json")
        require(not base and all(first[k] == run[k] for k in ("platform", "command")),
                "Repeat the same command and platform. Set --base only on the before run.")
        base = first["base"]
        git(repo, "merge-base", "--is-ancestor", base, head)
        git(repo, "diff", "--check", base, head)
        patch = git(repo, "diff", "--no-ext-diff", "--no-textconv", "--binary", base, head)
        require(patch, "No changes from base")
        run["patch"] = hashlib.sha256(patch).hexdigest()
    log = folder / (phase + ".log")
    require(not (folder / (phase + ".json")).exists() and not (folder / "fix.patch").exists(),
            "Keep earlier evidence. Use a new slice for a new run.")
    private(log)
    with log.open("xb") as out:
        log.chmod(0o600)
        result = subprocess.run(command, cwd=repo, stdin=subprocess.DEVNULL, stdout=out,
                                stderr=subprocess.STDOUT)
    require(head == clean_head(repo), "Test changed the checkout. Inspect the log.")
    run["exit"] = result.returncode
    run["log"] = hashlib.sha256(log.read_bytes()).hexdigest()
    if phase == "after":
        save(folder / "fix.patch", patch)
    save(folder / (phase + ".json"), run)
    print(phase, head, "exit", run["exit"], log.name)
    return int(result.returncode != 0)


def proof(folder, item):
    before, after = [review.read(folder / (phase + ".json")) for phase in ("before", "after")]
    require(all(before[k] == after[k] for k in ("platform", "command")), "Test runs differ")
    for phase, run in (("before", before), ("after", after)):
        log = folder / (phase + ".log")
        require(hashlib.sha256(log.read_bytes()).hexdigest() == run["log"], f"Log changed: {log.name}")
    require(after["exit"] == 0, "Candidate command failed")
    item.update(patch=folder.name + "/fix.patch", patch_sha256=after["patch"],
                before=before, after=after)
    item["why"] += (f"\n\nBase `{before['base']}` · tested before `{before['head']}` · "
                    f"tested after `{after['head']}`\n\n{after['platform']} · "
                    f"exit {before['exit']} → {after['exit']}\n\n    " + json.dumps(before["command"]))
    if before["exit"] == 0:
        item["why"] += "\n\nBoth commands passed. Check the reproduction separately."


def build(folder):
    key = folder.name
    lead_data = review.read(folder / "lead.json")
    info = review.read(folder / "item.json")
    if (folder / "receipt.json").exists():
        receipt = review.read(folder / "receipt.json")
        return dict(key=key, label=receipt["title"] or lead_data["title"], state="delivered",
                    why="Verified delivery", evidence=key + "/receipt.json", reason=receipt["url"])
    state = info["state"]
    require(state != "delivered", "Verify the delivery with record")
    if state == "waiting" and not info["why"].strip():
        return dict(key=key, label=info["label"], state=state, evidence=key + "/lead.json",
                    why=lead_data["url"], reason=info["reason"])
    require(info["why"].strip(), f"{key}: explain the result")
    item = dict(key=key, label=info["label"], state=state, lead=lead_data,
                why=f"[Issue]({lead_data['url']}) · {info['why']}", evidence=key + "/evidence.md")
    risks = lead_data["risks"]
    if risks:
        item["why"] += "\n\nAt intake · " + " ".join(risks)
    if state != "ready":
        item["reason"] = info["reason"]
        return item
    kind = info["kind"]
    require(kind in ("Comment", "PR"), "Choose PR or Comment on the issue")
    url = lead_data["url"]
    if kind == "PR":
        proof(folder, item)
        url = url.split("/issues/")[0] + "/compare"
    if info.get("cases"):
        reader = {"cargo": cases.cargo, "tap": cases.tap, "json": cases.load}[info["cases"]]
        names = ["before.log", "after.log"] if info["cases"] != "json" else ["base.json", "candidate.json"]
        a, b = (reader(folder / name) for name in names)
        if kind == "PR" and info["cases"] == "json":
            require(a["revision"] == item["before"]["head"] and b["revision"] == item["after"]["head"],
                    "Case revisions differ from tested commits")
        groups = cases.compare(a, b)
        require(not cases.verdict(groups), "Inspect regressions or missing coverage")
        item["runs"] = {}
        for name in names:
            packet.checked_file(folder, name, item["runs"])
        item["why"] += "\n\n" + " · ".join(f"{len(v)} {k}" for k, v in sorted(groups.items()))
    item["actions"] = [dict(kind=kind, url=url, title=info["title"] if kind == "PR" else "",
                            body=key + "/body.md", disclosure=info["disclosure"])]
    return item


def preview(root, output, diff):
    items = [build(p.parent) for p in sorted(root.glob("*/item.json"))]
    text = packet.render(items, root)
    if diff:
        saved = output.read_text(encoding="utf-8")
        for line in packet.differences(saved, text):
            print(line)
        require(saved == text, "Review changed")
    else:
        save(output, text)
    print(text.splitlines()[2], output)


def reviewed(folder, output):
    require(not (folder / "receipt.json").exists(), "Already recorded. Follow the receipt.")
    item = build(folder)
    require(item["state"] == "ready", "Only ready actions can be checked")
    saved = packet.entries(output.read_text(encoding="utf-8"))
    current = packet.entries(packet.render([item], folder.parent))
    require(saved.get(folder.name) == current[folder.name], "Item changed. Compare with review --diff.")
    return item, current[folder.name][1].split()[1]


def deadline(value):
    if value is None:
        return None
    end = datetime.fromisoformat(value[:-1] + "+00:00" if value.endswith("Z") else value)
    require(end.tzinfo is not None, "Include the UTC offset in --until")
    require(datetime.now(timezone.utc) < end, "Mission expired")
    return end.isoformat()


def mission(root, repos, goal, until):
    require(goal.strip(), "Describe the delegated work")
    for repo in repos:
        require(lead_score.TARGET_RE.fullmatch(repo + "#1") and repo.split("/")[1] not in (".", ".."),
                "List exact owner/repo names")
    end = deadline(until)
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    save(root / "mission.json", dict(goal=goal, repos=sorted(set(r.lower() for r in repos)),
         until=end, login=review.get("user")["login"], opened=datetime.now(timezone.utc).isoformat()))
    print("Recorded delegated scope. Finish this batch when the run ends.")


def check_mission(root, actions):
    data = review.read(private(root / "mission.json"))
    require(not (root / "finished.json").exists(), "Mission finished")
    require(isinstance(data["repos"], list) and data["goal"].strip(), "Invalid mission")
    for action in actions:
        url, kind = action["url"], action["kind"]
        if kind in ("PR", "Issue"):
            suffix = "compare" if kind == "PR" else "issues/new"
            match = re.fullmatch(r"https://github\.com/([\w-]+/[\w.-]+)/" + suffix, url, re.ASCII)
            require(match, "Expected a GitHub compare or new issue URL")
            repo = match[1]
        else:
            require(kind in ("Comment", "Reply"), "Unsupported mission action")
            repo = review.reference(url)[0]
        require(repo.lower() in data["repos"], "Destination outside mission")
    require(review.get("user")["login"] == data["login"], "GitHub account changed")
    deadline(data["until"])
    print("Mission scope:", data["goal"], "· until", data["until"] or "mission closure")
    return dict(source="mission", login=data["login"], opened=data["opened"], until=data["until"])


def check_thread(url):
    repo, _, number, _ = review.reference(url)
    live = review.get(f"repos/{repo}/issues/{number}")
    require(live["html_url"] == url.split("#")[0] and live["state"] == "open" and not live["locked"],
            "Thread moved, closed or locked")


def check_followup(receipt, actions):
    prior = review.read(receipt)
    url = prior["url"].split("#")[0]
    _, kind, _, comment = review.reference(prior["url"])
    for action in actions:
        require(action["url"].split("#")[0] == url, "Follow-up must target the original thread")
        review.reference(action["url"])
        if action["kind"] == "Update":
            require(kind == "pull" and not comment, "An update needs our PR receipt")
        else:
            require(action["kind"] in ("Reply", "Comment"), "Expected a reply or PR update")
    require(review.get("user")["login"] == prior["who"], "GitHub account changed")
    review.verify(prior)
    check_thread(url)
    return dict(source="follow-up", login=prior["who"], receipt=prior["url"])


def log_scope(root, stamp, source):
    # A previous check is history only. Always run the checks again.
    path = root / (source["source"] + "-" + stamp + ".json")
    if not path.exists():
        save(path, dict(source, fingerprint=stamp, checked=datetime.now(timezone.utc).isoformat()))
    print("Scope checked. Confirm purpose, upstream rules, evidence and prior delivery. No post made.")


def swarm_module():
    sys.path.insert(0, str(review.ROOT / "tools" / "swarm"))
    import swarm_board
    return swarm_board


def finish(root):
    require((root / "mission.json").is_file(), "Missing mission")

    def close():
        save(root / "finished.json", dict(finished=datetime.now(timezone.utc).isoformat()))

    if not (root / ".swarm").exists():
        return close()
    # Serialize closure with the last claim. Cancellation must always be possible.
    with swarm_module().transaction(root, read=True) as (data, _):
        close()
        for key, task in data["jobs"].items():
            if task["state"] in ("running", "delivering"):
                print(key, task["state"], "at close. Check processes and reconcile any posting separately.")


def swarm_gate(root, item, entry, login):
    """A swarm batch also needs an independent review of this exact action."""
    if (root / ".swarm").exists():
        bodies = {}
        current = packet.entries(packet.render([item], root, bodies=bodies))[item["key"]]
        require(entry == current, "Swarm handoff changed during checks")
        swarm_module().gate(root, item, entry, login, bodies[item["key"]])


def scope(manifest, key, output, receipt):
    root = manifest.parent
    items = review.read(manifest)
    text = packet.render(items, root)
    require(text == output.read_text(encoding="utf-8"), "Preview changed. Inspect with packet.py --diff.")
    item = next((i for i in items if i["key"] == key), None)
    require(item and item["state"] == "ready", "Choose a ready item")
    actions = item["actions"]
    if any(a["kind"] in ("PR", "Update") for a in actions):
        require(item.get("patch"), "Link the tested patch")
    if receipt:
        source = check_followup(receipt, actions)
    else:
        source = check_mission(root, actions)
        for action in actions:
            if action["kind"] in ("Comment", "Reply"):
                check_thread(action["url"])
        deadline(source["until"])
    entry = packet.entries(text)[key]
    swarm_gate(root, item, entry, source["login"])
    log_scope(root, entry[1].split()[1], source)


def check(folder, output, approved=False, delegated=False):
    item, stamp = reviewed(folder, output)
    require(not (approved and delegated), "Choose one authorization source")
    old = item["lead"]
    fresh = lead(old["target"])
    require(fresh["available"], "Issue locked, closed or archived")
    for field in ("url", "updated", "assigned", "references", "open_prs"):
        require(fresh[field] == old[field], f"Issue {field} changed. Inspect before sending.")
    if "after" in item:
        repo = old["target"].split("#")[0]
        live = review.get(f"repos/{repo}/commits/HEAD")
        require(live["sha"] == item["before"]["base"], "Default branch moved. Check the diff again.")
    if delegated or (approved and (folder.parent / ".swarm").exists()):
        source = check_mission(folder.parent, item["actions"])
        if (folder.parent / ".swarm").exists():
            entry = packet.entries(output.read_text(encoding="utf-8"))[folder.name]
            require(entry[1].split()[1] == stamp, "Preview changed during checks")
            swarm_gate(folder.parent, item, entry, source["login"])
    if delegated:
        log_scope(folder, stamp, source)
    else:
        approval = folder / ("approved-" + stamp + ".json")
        if approved and not approval.exists():
            save(approval, dict(preview=output.name, recorded=datetime.now(timezone.utc).isoformat()))
        print("Approval recorded for this version" if approval.exists() else "Approval not recorded")
    print("Matched review and issue.", *fresh["risks"], "Inspect destination before delivery.", sep="\n")


def record(folder, output, url, login, number):
    item, _ = reviewed(folder, output)
    action = item["actions"][0]
    repo, kind, _, comment = review.reference(url)
    if action["kind"] == "Comment":
        require(comment and url.split("#")[0] == action["url"], "Wrong comment destination")
    else:
        require(not comment and kind == "pull" and repo == review.reference(item["lead"]["url"])[0],
                "Wrong PR destination")
    receipt = dict(url=url, id=number, who=login, title=action["title"],
                   body=(folder / "body.md").read_text(encoding="utf-8").strip())
    if not comment:
        receipt["sha"] = item["after"]["head"]
    review.verify(receipt)
    save(folder / "receipt.json", receipt)
    print("Verified", url)


def follow(root, out, previous):
    items = {}
    authors = set()
    for path in sorted(root.glob("*/receipt.json")):
        receipt = review.read(path)
        url = receipt["url"].split("#")[0]
        repo, kind, number, _ = review.reference(url)
        authors.add(receipt["who"])
        if url in items:
            continue
        pr = kind == "pull"
        live = review.get(f"repos/{repo}/{'pulls' if pr else 'issues'}/{number}")
        require(live["html_url"] == url, "Destination moved")
        row = dict(kind="pr" if pr else "discussion", state=live["state"], updated=live["updated_at"])
        if pr and live["merged_at"]:
            row["state"] = "merged"
        if pr and row["state"] == "open":
            row.update(review.checks(url))
            row["threads"] = review.threads(url, row["head"], receipt["who"])
        items[url] = row
    require(len(authors) == 1, "Expected receipts from one account")
    data = dict(schema=1, author=authors.pop(), with_checks=True, with_threads=True, items=items,
                checked=datetime.now(timezone.utc).isoformat())
    old = review.read(previous) if previous else None
    lines = list(review.inbox(data, old))
    if old:
        for url, item in items.items():
            before = old["items"].get(url, {})
            if item["state"] != "open" or "head" not in before:
                continue
            for field in ("checks", "review", "approvals"):
                if item[field] != before[field]:
                    value = len(item[field]) if field == "approvals" else item[field] or "none"
                    lines.append(f"{field} now {value} · {url}")
    save(out, data)
    for line in lines:
        print(line)
    for url, item in items.items():
        if not previous:
            print(item["state"], item.get("checks", ""), url)
        prior = old["items"].get(url, {}) if old else {}
        for link in sorted(set(item.get("approvals", [])) - set(prior.get("approvals", []))):
            print("inspect workflow", link)
    print(len(items), "destinations checked")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="op", required=True)
    begin = sub.add_parser("mission", help="Record an operator-delegated contribution run")
    begin.add_argument("folder", type=private)
    begin.add_argument("repos", nargs="+", help="Exact owner/repo names")
    begin.add_argument("--goal", required=True)
    begin.add_argument("--until", help="ISO 8601 end time with UTC offset for a timed run")
    finish_cmd = sub.add_parser("finish", help="Close a mission to new work")
    finish_cmd.add_argument("folder", type=private)
    scoped = sub.add_parser("scope", help="Check one ready item from a packet.py preview")
    scoped.add_argument("manifest", type=private)
    scoped.add_argument("key")
    scoped.add_argument("--preview", default="review.md")
    mode = scoped.add_mutually_exclusive_group(required=True)
    mode.add_argument("--mission", action="store_true")
    mode.add_argument("--follow-up", type=private, metavar="RECEIPT")
    scout_cmd = sub.add_parser("scout", help="Rank a few open issues")
    scout_cmd.add_argument("repo")
    scout_cmd.add_argument("--limit", type=int, default=5, choices=range(1, 21))
    start_cmd = sub.add_parser("start", help="Create a private issue folder")
    start_cmd.add_argument("folder", type=private)
    start_cmd.add_argument("target", help="owner/repo#123")
    run = sub.add_parser("run", help="Capture a command in a clean checkout")
    run.add_argument("--base", help="Base SHA before adding tests")
    run.add_argument("folder", type=private)
    run.add_argument("phase", choices=["before", "after"])
    run.add_argument("repo", type=Path)
    run.add_argument("command", nargs=argparse.REMAINDER)
    for op, description in [("review", "Build a batch preview"), ("check", "Recheck one reviewed item"),
                            ("record", "Verify an existing delivery")]:
        cmd = sub.add_parser(op, help=description)
        cmd.add_argument("folder", type=private, help="Batch" if op == "review" else "Issue folder")
        cmd.add_argument("--preview", default="review.md", help="Filename in the batch directory")
        if op == "review":
            cmd.add_argument("--diff", action="store_true")
        elif op == "check":
            mode = cmd.add_mutually_exclusive_group()
            mode.add_argument("--mission", action="store_true", help="Check this active delegated batch")
            mode.add_argument("--approved", action="store_true", help="Record operator approval already received")
        elif op == "record":
            cmd.add_argument("url")
            cmd.add_argument("login")
            cmd.add_argument("id", type=int, help="GitHub object ID")
    track = sub.add_parser("follow", help="Refresh verified destinations")
    track.add_argument("folder", type=private)
    track.add_argument("out", type=private)
    track.add_argument("--previous", type=Path)
    args = parser.parse_args(argv)
    if args.op == "scout":
        return scout(args.repo, args.limit)
    if args.op == "mission":
        return mission(args.folder, args.repos, args.goal, args.until)
    if args.op == "finish":
        return finish(args.folder)
    folder = args.manifest.parent if args.op == "scope" else args.folder
    if args.op == "start":
        return start(folder, args.target)
    if args.op == "run":
        return capture(folder, args.repo, args.phase, args.command, args.base)
    if args.op == "follow":
        return follow(folder, args.out, args.previous)
    require(re.fullmatch(r"[a-zA-Z0-9_-]+\.md", args.preview), "Choose a Markdown filename")
    if args.op == "scope":
        return scope(args.manifest, args.key, folder / args.preview, args.follow_up)
    output = (folder if args.op == "review" else folder.parent) / args.preview
    if args.op == "review":
        return preview(folder, output, args.diff)
    if args.op == "check":
        return check(folder, output, args.approved, args.mission)
    return record(folder, output, args.url, args.login, args.id)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, KeyError, TypeError, OSError, subprocess.TimeoutExpired, RuntimeError) as error:
        sys.exit(str(error) if isinstance(error, (ValueError, KeyError)) else type(error).__name__)
