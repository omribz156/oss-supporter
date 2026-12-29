# Status Tools

Small GitHub CLI helpers for checking already-sent OSS work without re-reading
every PR thread by hand.

For an issue through delivery and follow-up, use the
[contribution workflow](flow.md). It connects the helpers below in a
private batch.

## Account review without a ledger

Use Python 3.10+ and GitHub CLI authenticated for public reads. No PowerShell
is needed for these commands. They make no public changes. Choose an existing
private directory outside the checkout. Each snapshot needs a new filename.

```bash
python tools/status/review.py snapshot LOGIN ../review-1.json --checks
python tools/status/review.py snapshot LOGIN ../review-2.json --checks --previous ../review-1.json
python tools/status/review.py impact ../review-2.json
python tools/status/review.py verify ../receipt-1.json ../receipt-2.json
```

- **snapshot** searches public GitHub.com repositories outside the login's
  own namespace. It records authored issues and PRs, plus open threads by
  others where the login commented. Public search can lag and does not
  capture every review or discussion. Keep direct links in the private ledger.
  Incomplete searches, overlapping pages and queries over 1,000 results stop
  the run. Use the ledger helper below for larger accounts.
- **--checks** adds head SHA, draft, merge and review state, check rollup
  and pull request workflows marked `action_required`. This costs two extra
  reads per open authored PR. Check the linked runs for superseded attempts.
  No reported checks is a distinct result. A failing check needs inspection
  before attributing it to the patch.
- **--previous** lists new, changed and missing URLs for the same login and
  options. A missing result needs a direct lookup. The JSON contains no
  comment bodies. Fetch changed reviews and inline threads before responding.
- **impact** reads the snapshot offline. It emits counts of authored work
  without the login, URLs, titles or bodies. Closed issues do not count as
  merged PRs. The date is UTC. Review the totals before publishing.
- **verify** checks an existing delivery against a private JSON file per
  action. Supply the reviewed body and title, exact link, GitHub object ID,
  author and, for a PR, the reviewed head SHA. For top-level comments use
  the full link ending in `#issuecomment-123` and omit title and SHA.
  Only CRLF is normalized. A changed head or body triggers inspection.
  Check the changed files separately. A mismatch never authorizes a resend.

Example PR receipt with synthetic values

```json
{
  "url": "https://github.com/example/project/pull/8",
  "id": 41,
  "who": "contributor",
  "title": "Preserve the last line",
  "body": "Checked the last line with and without a newline.\n\nAI-assisted.",
  "sha": "0123456789abcdef0123456789abcdef01234567"
}
```

## Follow-up inbox

```bash
python tools/status/review.py snapshot LOGIN ../today.json --threads
python tools/status/review.py inbox ../today.json
python tools/status/review.py inbox ../today.json --previous ../yesterday.json
```

Use `--threads` on both snapshots for a recurring pass. It includes
`--checks` and reads each open authored PR's inline threads across all
pages. The offline inbox links unresolved, current threads where someone
else replied last. An unknown author still merits inspection. GitHub bot
and self replies are counted separately. It records thread IDs, URLs,
timestamps and author categories. It does not save comment bodies.

With a previous snapshot, inspect new or edited replies, changed activity,
new failing check summaries, conflicts and review requests. The first
comparison with an older checks-only snapshot establishes a thread baseline.
Keep the last **reviewed** snapshot until you finish triage. Run without
`--previous` for outstanding items that have not changed. Missing search
results, closed PRs and top-level activity still need direct review.

For a given PR head, only the latest run number and attempt per workflow
and head branch contribute approval links. Runs listing other PRs alone
are excluded. GitHub sometimes leaves the PR list empty on fork runs.
Verify ambiguous links on GitHub. A workflow approval is separate from
the CI summary and may require a maintainer.

## Private review preview

Use a trusted local JSON list. Paths are relative to the **output Markdown
file**. The preview includes the full bodies and links to private files.
Keep both files outside this checkout.

```json
[
  {
    "key": "A",
    "state": "ready",
    "label": "Last line",
    "why": "The last line disappeared without a trailing newline.",
    "evidence": "checks.md",
    "patch": "fix.patch",
    "actions": [
      {"kind": "Comment", "url": "https://github.com/example/project/issues/7", "body": "comment.md"}
    ]
  }
]
```

```bash
python tools/status/packet.py ../batch.json ../preview.md
python tools/status/packet.py ../batch.json ../preview.md --check
python tools/status/packet.py ../batch.json ../preview.md --diff
```

Use `ready` for complete actions, including a title unless the kind is
`Comment` or `Reply`. The default disclosure line is `AI-assisted.`.
Set `disclosure` on the action when a different line is required.
Use `input`, `waiting` or `delivered` with a specific `reason` and no
actions for everything else. Omit `patch` for a text-only contribution.

The first command creates a new file. It fingerprints each item, patch,
message and evidence file. Optional `patch_sha256` on the item and
`sha256` on an action validate earlier hashes. The second command compares
against the saved preview. The third shows line changes under each affected
key and flags evidence or patch changes when the text stayed the same.
Both exit nonzero on drift and leave the original untouched. Use `--diff`
only in a private terminal. If a pinned hash fails, first inspect the changed
file. Only bring back material changes. Check the live destination
and the exact wording separately. Use [scope checks](flow.md#delegated-runs)
for delegated work. Neither command grants approval or posts.

## Compare regression cases

```bash
python tools/status/cases.py ../base.json ../candidate.json
python tools/status/cases.py ../base.json ../candidate.json --details
```

For a focused Rust test binary, pass the two logs directly. Capture both
stdout and stderr from `cargo test --color never --test NAME FILTER` using
the same fixtures and platform on both revisions. Check the build exit
status separately. The parser checks the binary label, names, counts and
summary. It rejects duplicate, truncated or multi-binary results.
Raw Cargo output cannot prove fixture or platform identity.

```bash
python tools/status/cases.py --cargo ../before.log ../after.log
```

For a flat Node test file, capture both runs with
`node --test --test-reporter=tap test/lines.js` and compare with
`python tools/status/cases.py --tap ../before.log ../after.log`.
The reader expects TAP 13 with a complete Node summary, unique ordered
test names and no nested suites, skips, cancellations or TODO directives.
Check the platform, test files and runtime separately.

For other suites, write one JSON file per run from your test harness. Use stable, unique IDs
and the same fixture revision or digest. Include options or locale in the ID
when they change the behavior under test.

```json
{
  "suite": "line endings",
  "platform": "Linux ARM64",
  "fixtures": "v2",
  "revision": "base-commit",
  "cases": [
    {"id": "trailing-lf", "result": "pass"},
    {"id": "no-final-lf", "result": "fail"}
  ]
}
```

Results are `pass`, `fail`, `skip` or `error`. The default output shows counts.
Use `--details` privately for case IDs. The comparator checks the supplied
metadata and outcomes. It cannot verify how the harness ran.

| Exit | Meaning |
| --- | --- |
| 0 | No new failures or lost coverage. Check any existing failures separately. |
| 1 | A regression or a newly tested failure needs inspection. |
| 2 | Incomplete or incompatible evidence, missing tests, lost coverage, execution errors or no comparable cases. |

## PowerShell ledger review

Requirements:

- PowerShell 7 (`pwsh`) on macOS, Linux or Windows
- GitHub CLI (`gh`) authenticated for public repo reads, with `gh api --slurp`
  for PR detail. Offline previews and tests work without GitHub access.

### Start Offline

Run from the public repo root. Keep both scripts alongside `github.ps1`.
Copy [the claims template](../../templates/lead-claim.md) into your private
workbench. The helper reads the five-column ledger and older two-column
Field/Value claims. Include full GitHub URLs in Lead, Notes or Public link.
A PR link takes precedence over the issue in its row.

```sh
pwsh -NoProfile -File tools/status/oss-status.ps1 -LeadClaimsPath examples/minimal-workbench/support/lead-claims.md -ListRefsOnly
```

Expect one issue and one PR. To run all offline checks, use
`pwsh -NoProfile -File tools/status/tests/test_status.ps1`.

## Compact Sweep

```powershell
./tools/status/oss-status.ps1 -LeadClaimsPath ../workbench/support/lead-claims.md
```

The script reads a Markdown claims table, dedupes PR/issue links, queries
GitHub, and prints compact rows:

```text
action | target | state | review | merge | checks | comments/reviews | last signal
```

Useful actions:

- `clear`: open and merge-clean; no obvious action
- `watch`: waiting for review, maintainer, checks, or merge
- `blocked-user`: waiting on a user-only legal/account gate
- `watch-merge`: approved and likely waiting for merge
- `check-ci`: failing checks need interpretation
- `check-conflict`: inspect the current base and head for merge conflicts
- `fix-review`: review state says changes requested; fetch inline comments
- `cleanup-merged` / `cleanup-closed`: update receipts and cleanup

Include a separate active ledger when your workbench keeps open PRs outside the
claims file:

```powershell
./tools/status/oss-status.ps1 `
  -LeadClaimsPath ../workbench/support/lead-claims.md `
  -ActiveLedgerPath ../workbench/active-issues.md
```

Write JSON. Sweep output is always an array, including a single item or
`[]` for an empty sweep. Older versions could emit one object or leave stale
output when no rows matched.

```powershell
./tools/status/oss-status.ps1 `
  -LeadClaimsPath ../workbench/support/lead-claims.md `
  -JsonOut ../workbench/status-snapshot.local.json
```

Parse links without GitHub calls:

```powershell
./tools/status/oss-status.ps1 -LeadClaimsPath ../workbench/support/lead-claims.md -ListRefsOnly
```

## PR Detail

```powershell
./tools/status/oss-pr-detail.ps1 -Repo owner/repo -Number 123
```

Fetches review state, merge state, check summary, all pages of inline comment
locations and commit headlines. Read the actual threads before replying.
The sweep only sees ledger entries and cannot tell which questions need answers.

Include public comment/review bodies only when needed:

```powershell
./tools/status/oss-pr-detail.ps1 -Repo owner/repo -Number 123 -IncludeBodies
```

Write JSON:

```powershell
./tools/status/oss-pr-detail.ps1 `
  -Repo owner/repo `
  -Number 123 `
  -JsonOut ../workbench/pr-123.local.json
```

## Privacy

Keep ledgers and snapshots in a private folder outside the public checkout.
