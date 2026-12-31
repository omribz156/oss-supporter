# Contribution workflow

Use this for GitHub issues that lead to a PR or a top-level issue comment.
Each private batch contains one folder per action. The helper reads GitHub
and writes local files. The contributor chooses the issue, writes the fix,
interprets the tests and sends reviewed work separately.

Use Python 3.10+, Git and authenticated GitHub CLI. Run from the playbook
root. Choose a private directory outside any public checkout. Keep command
arguments and test output free of credentials.

## Delegated runs

When coordinating several workers, initialize the [swarm queue](../swarm/README.md)
after recording the mission. In these batches only, the check also requires
an independent review and reserves one delivery. Reconcile any pending write
before trying again. Plain batches keep the existing workflow.

Use [the operator's instructions](../../docs/delegation.md) to choose the mode.
Status and scout commands are read-only. For a delegated project, record one
private batch before starting. Use exact repositories and a short goal without
private chat text. Append `--until 2030-01-01T16:00:00Z` with the actual end
time for a timed run. Omit it for a focused pass or an explicit request
to [continue without a timer](../swarm/README.md#runs-without-a-timer).

```sh
python tools/status/flow.py mission ../batch example/project --goal "Fix text import errors"
```

This records the current GitHub CLI login and scope in `mission.json`. Use
`check ../batch/A --mission` after the [private preview](#recheck-and-deliver).
Finish the batch after the pass, including on cancellation or a scope change.

```sh
python tools/status/flow.py finish ../batch
```

A finished or expired run cannot be reused for new work. Each check reads the
current account and scope. Mission checks log the item fingerprint separately
from personal approvals. Never use `--approved` to represent delegation.

### General packets and follow-ups

For [packet.py](README.md#private-review-preview) manifests, keep the preview
beside the manifest and specify a ready key. Use a fresh private directory
for follow-ups or keep them beside the finished batch with a new preview name.

```sh
python tools/status/packet.py ../batch/items.json ../batch/review.md
python tools/status/flow.py scope ../batch/items.json A --mission
python tools/status/packet.py ../later/replies.json ../later/review.md
python tools/status/flow.py scope ../later/replies.json B --follow-up ../batch/A/receipt.json
```

- Mission packets support `Issue` at `/issues/new`, `PR` at `/compare`,
  and `Comment` or `Reply` on a GitHub issue or PR. Use full GitHub URLs.
  Existing threads are checked live for moves, closure and locking.
- Use `--follow-up` only under actual standing maintenance authority. It checks
  the account, [original receipt](README.md), current text, applicable PR head,
  and exact open, unlocked thread. It works after the initial run ends.
  Use `Reply` or `Comment` for messages. For a code update use `Update` with
  a title, body, tested patch and our PR receipt. Supply the latest verified
  receipt after each change. Inspect any mismatch before refreshing it.
- Both modes compare the whole packet with its saved preview. Each selected
  action must match scope. Keep personal requirements in `input` and unresolved
  decisions in `waiting`. Use separate keys for independent destinations.

These commands check scope and write private records only. They cannot judge
the goal, current operator instructions, maintainer preferences or test quality.
Inspect these and check for duplicates immediately before each write. For
other destinations or an invited PR linked to an earlier issue, check the
scope and live evidence directly and keep a private record. No mass posting.

## Select and start

```sh
python tools/status/flow.py scout example/project --limit 5
python tools/status/flow.py start ../batch/A "example/project#7"
```

Scout ranks a sample of up to 20 open issues. Use `start` directly for
a known issue. Read the [lead history](../lead-score/README.md), check for
other work by topic and apply the [validation gates](../../docs/validation-gates.md).
The score is advisory. A new item starts in waiting and can appear alongside
finished work. Keep the saved issue snapshot in `lead.json`.

## Reproduce and verify

Use a clean local checkout. Inspect the project and its build steps before
running code. Rebuild each revision when tests import generated files.
Run a focused command against the original behavior. If the regression test
is new, commit it locally first and pass the full original commit with
`run --base BASE_SHA`. Keep that test in the final patch.

```sh
python tools/status/flow.py run ../batch/A before ../project -- node --test --test-reporter=tap test/lines.js
```

Read `before.log`. A failing command exits 1 and saves its actual exit code.
Check that the failure reproduces the issue. Implement the fix, commit the
candidate locally and rebuild. Repeat the same command on the same platform.

```sh
python tools/status/flow.py run ../batch/A after ../project -- node --test --test-reporter=tap test/lines.js
```

The runner executes only the supplied arguments, with the checkout as its
working directory and the caller's environment. It captures stdout and
stderr, records the tested commits, checks Git whitespace and saves
`fix.patch` from the base to the candidate. A clean Git status cannot establish
the freshness of ignored build outputs. Inspect patches for unrelated files.
Use a new slice for retries to preserve the earlier logs.

## Prepare one review

Set `why` in `item.json` to the observed problem and result. Write the
reproduction, policy links, limitations and checks in `evidence.md`.
For a ready action, set `state` to `ready` and put the exact message with
its disclosure in `body.md`. Follow [the voice guide](../../docs/public-voice.md).

| Field | Use |
| --- | --- |
| `kind` | `PR` for the issue's repository or `Comment` for the issue itself. Only PRs require both runs, a passing candidate and a title. |
| `cases` | Optional. Add `tap` for flat Node logs or `cargo` for one Rust test binary. For `json`, supply [case results](README.md#compare-regression-cases) in `base.json` and `candidate.json` with tested commit SHAs as revisions. |
| `state` | Use `input` or `waiting` with a specific `reason` for a blocker. A verified receipt moves a ready item to delivered. |
| `disclosure` | Defaults to `AI-assisted.`. Use the applicable project wording. |

```sh
python tools/status/flow.py review ../batch
python tools/status/flow.py review ../batch --diff
```

Inspect privately. Share before sending when review is requested. Use `--preview review2.md` to
save a revised preview and specify that name on subsequent checks and
recording. Unchanged items can still use their earlier approval.

## Recheck and deliver

```sh
# Delegated run
python tools/status/flow.py check ../batch/A --mission

# Alternatively, after individual review
python tools/status/flow.py check ../batch/A --approved
```

Use `--approved` only to record approval already received for this action.
Omit both flags for an informational check. The local approval record applies to the exact
item fingerprint. The command checks the issue's latest activity, availability,
ownership and linked attempts. PRs also check the default branch against
the tested base. A changed signal needs inspection. Carry approval forward
when its scope and evidence still hold. A successful command alone grants
no permission to publish.

Before sending, confirm current project guidance, intended branch and
the actual diff. Check for prior delivery, including after a timeout.
Send once with the normal project tools. Verify the result using the live
URL, expected author and numeric GitHub object ID from the response.

```sh
python tools/status/flow.py record ../batch/A https://github.com/example/project/pull/8 contributor 41
python tools/status/flow.py review ../batch --preview delivered.md
python tools/status/flow.py follow ../batch ../first.json
python tools/status/flow.py follow ../batch ../second.json --previous ../first.json
```

For a comment, use its URL ending in `#issuecomment-123` and comment ID.
Recording compares the live object with the reviewed wording, identity
and applicable PR title and head. A mismatch calls for investigation.
A saved receipt prevents rechecking the same item for delivery. Follow
refreshes verified destinations directly, including current PR threads
and CI. It reports issue activity by timestamp. Read the actual feedback
before replying. Use one contributor per batch and keep the last reviewed
snapshot as baseline.

Use the [general preview](README.md#private-review-preview) for other actions,
including new issues, review replies, non-default bases or external test
matrices. The [account inbox](README.md#follow-up-inbox) covers older work
without receipts.
