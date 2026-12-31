"""Transactional private mission queue. No process execution or network access."""
from __future__ import annotations

import hashlib
import json
import re
import sqlite3
import time
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

import policy
import usage_budget

LANES = ("light", "cpu", "gpu")
ROOT = Path(__file__).resolve().parents[2]
STALE_SECONDS = 30 * 60


def require(value, message):
    if not value:
        raise ValueError(message)


def slug(value):
    require(re.fullmatch(r"[A-Za-z0-9_-]{1,64}", value), "Expected a short identifier")
    return value


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def state(root, mission):
    if (root / "finished.json").exists():
        return "finished"
    if mission["until"]:
        end = datetime.fromisoformat(mission["until"].replace("Z", "+00:00"))
        if datetime.now(timezone.utc) >= end:
            return "expired"
    return "active"


@contextmanager
def transaction(root, *, create=None, read=False):
    """Serialize claims and updates. Never wait on probes, agents or GitHub in a transaction."""
    root = root.resolve()
    folder = root / ".swarm"
    file = folder / "board.sqlite3"
    scope = root / "mission.json"
    require(not root.is_relative_to(ROOT), "Use a private batch outside the public repo")
    require(not any(p.is_symlink() for p in (scope, folder, file)), "Unexpected mission symlink")
    mission = json.loads(scope.read_text(encoding="utf-8"))
    if create is not None:
        require(state(root, mission) == "active", "Mission is not active")
        folder.mkdir(mode=0o700)
        file.touch(mode=0o600, exist_ok=False)
    require(file.is_file(), "Initialize the swarm first")
    db = sqlite3.connect(file.as_uri() + "?mode=rw", uri=True, timeout=10)
    try:
        with db:
            db.execute("BEGIN IMMEDIATE")
            if create is not None:
                db.execute("CREATE TABLE board (id INTEGER PRIMARY KEY, data TEXT NOT NULL)")
                board = dict(scope=digest(mission), config=create, jobs={}, samples={}, claims=0)
            else:
                board = json.loads(db.execute("SELECT data FROM board WHERE id=1").fetchone()[0])
            require(board["scope"] == digest(mission), "Mission changed. Start a new batch.")
            if not read:
                require(state(root, mission) == "active", "Mission is not active")
            yield board, mission
            if not read:
                require(state(root, mission) == "active", "Mission is not active")
                db.execute("INSERT OR REPLACE INTO board VALUES(1, ?)", (json.dumps(board),))
    finally:
        db.close()


def add(board, mission, key, target, lane, task):
    target = target.lower()
    match = re.fullmatch(r"([\w-]+/[\w.-]+)(?:#[1-9]\d*|:[a-z0-9_-]+)", target, re.ASCII)
    require(match and match[1] in mission["repos"], "Use an in-scope owner/repo#number or owner/repo:topic")
    require(key.lower() not in (k.lower() for k in board["jobs"]), "Duplicate key")
    require(all(j["target"] != target for j in board["jobs"].values()), "Target already tracked")
    require(lane in LANES and task.strip(), "Specify a lane and task")
    board["jobs"][slug(key)] = dict(target=target, task=task, lane=lane, state="queued")


def job(board, key):
    require(key in board["jobs"], "Unknown task")
    return board["jobs"][key]


def observe(board, sample):
    stats = board["samples"]
    stats["count"] = stats.get("count", 0) + 1
    for key in ("cpu_busy_pct", "gpu_busy_pct", "swap_used_gib", "disk_free_gib"):
        value = sample.get(key)
        if value is not None:
            fn = min if key == "disk_free_gib" else max
            stats[key] = fn(stats.get(key, value), value)


def dispatch(board, sample, worker=None, key=None, lane=None):
    active = [j for j in board["jobs"].values() if j["state"] == "running"]
    counts = {kind: sum(j["lane"] == kind for j in active) for kind in LANES}
    gates = {kind: policy.reasons(kind, sample, counts, board["config"]) for kind in LANES}
    quota = usage_budget.checkpoint(board)
    if quota["action"] != "continue":
        if worker is not None:
            return dict(state=quota["action"], usage=quota)
        return {kind: [quota["reason"]] for kind in LANES}
    if worker is None:
        return gates
    slug(worker)
    require(all(j["owner"].lower() != worker.lower() for j in active), "Worker already has a task")
    if key:
        require(job(board, key)["state"] == "queued", "Task is not queued")
    waiting = {}
    for name, j in board["jobs"].items():
        if j["state"] != "queued" or (key and key != name) or (lane and lane != j["lane"]):
            continue
        if gates[j["lane"]]:
            waiting[j["lane"]] = gates[j["lane"]]
            continue
        board["claims"] += 1
        j.update(state="running", owner=worker, claim=board["claims"], heartbeat=time.time())
        return dict(key=name, **j)
    return dict(state="wait" if waiting else "empty", blocked=waiting)


def owned(board, key, owner, claim):
    j = job(board, key)
    require(j["state"] == "running" and (owner, claim) == (j["owner"], j["claim"]),
            "Wrong worker or stale claim")
    return j


def hold(board, key, reason, stopped=False, unposted=False):
    j = job(board, key)
    require(j["state"] not in ("done", "held") and reason.strip(), "Expected unfinished task and reason")
    require(j["state"] != "running" or stopped, "Confirm the worker stopped before releasing its slot")
    require(j["state"] != "delivering" or unposted, "Check GitHub and confirm the action was never posted")
    j.update(state="held", reason=reason)


def retry(board, key):
    j = job(board, key)
    require(j["state"] == "held", "Hold the task before requeuing")
    board["jobs"][key] = dict(target=j["target"], task=j["task"], lane=j["lane"], state="queued",
                              previous=j["reason"])


def submit(j, file, fingerprint, public):
    j.update(state="review", file=file, fingerprint=fingerprint, public=public)


def accept(j, reviewer, fingerprint, note):
    require(j["state"] == "review" and fingerprint == j["fingerprint"], "Review changed or missing")
    require(slug(reviewer).lower() != j["owner"].lower(), "Choose an independent reviewer")
    require(note.strip(), "Record what was checked")
    j.update(state="ready" if j["public"] else "done", reviewer=reviewer, note=note)


def gate(root, item, entry, login, body):
    """Called by flow after it recomputes the packet and checks live scope."""
    if not (root / ".swarm").exists():
        return
    with transaction(root) as (board, mission):
        usage_budget.require_capacity(board)
        j = job(board, item["key"])
        require(j["state"] == "ready" and j["fingerprint"] == digest(entry),
                "Swarm task needs independent review of this exact preview")
        require(login == mission["login"], "Mission account changed")
        require(len(item["actions"]) == 1, "Use one public action per swarm task")
        action = item["actions"][0]
        repo, _, number = j["target"].partition("#")
        repo = repo.split(":")[0]
        url = action["url"].split("#")[0].lower()
        require(url.startswith("https://github.com/" + repo + "/"), "Wrong task repository")
        if number:
            if "lead" in item:
                require(item["lead"]["target"].lower() == j["target"], "Wrong task lead")
            if action["kind"] in ("Comment", "Reply", "Update"):
                require(url.endswith("/" + number), "Wrong task thread")
        head = item.get("after", {}).get("head") or item.get("head")
        if action["kind"] in ("PR", "Update"):
            require(head and re.fullmatch("[0-9a-f]{40}", head), "Include the tested head in the preview")
        checked = dict(url=url, kind=action["kind"], title=action.get("title") or "",
                       body=digest(body.replace("\r\n", "\n")), head=head)
        require(not any(v.get("checked") == checked and v["state"] in ("delivering", "done")
                        for v in board["jobs"].values()), "Action already reserved or delivered")
        j.update(state="delivering", checked=checked)


def delivered(board, mission, key, receipt, reference):
    """Match a live-verified receipt to a checked action, including its body."""
    j = job(board, key)
    require(j["state"] == "delivering" and "checked" in j, "Check this task through flow first")
    dest = j["checked"]
    url = receipt["url"]
    repo, kind, _, comment = reference(url)
    require(receipt["who"] == mission["login"] and
            digest(receipt["body"].replace("\r\n", "\n").strip()) == dest["body"],
            "Receipt account or text mismatch")
    if dest["kind"] in ("Comment", "Reply"):
        require(comment and url.split("#")[0].lower() == dest["url"], "Wrong comment destination")
    else:
        expected = "issues" if dest["kind"] == "Issue" else "pull"
        require(not comment and kind == expected and receipt["title"] == dest["title"]
                and dest["url"].startswith(f"https://github.com/{repo.lower()}/"), "Wrong issue or PR")
        if dest["kind"] == "Update":
            require(url.lower() == dest["url"], "Wrong update destination")
        if dest["head"]:
            require(receipt["sha"] == dest["head"], "Wrong tested head")
    require(all(v.get("url") != url for v in board["jobs"].values()), "Receipt already recorded")
    j.update(state="done", url=url)
