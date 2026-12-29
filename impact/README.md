# Impact

This directory holds public aggregate impact snapshots.

Generate snapshots from private workbench data. Verify the aggregates,
check [publication scope](../docs/delegation.md) and sanitize before committing.

Do not commit raw logs or session files.

## GitHub counts

Use the [account review](../tools/status/README.md) to save a private snapshot.
Run `python tools/status/review.py impact ../review-1.json` offline. Check that
open, merged and closed without merge sum to all authored PRs. Publish only
reviewed aggregates. Report token totals separately when coverage is known.

## Token Receipt Flow

1. Generate a local snapshot:

   ```bash
   python tools/token-meter/token_meter.py \
     --include-cwd oss-supporter \
     --json-out impact/YYYY-MM.local.json \
     --markdown-out impact/YYYY-MM.local.md
   ```

2. Review the `.local.*` files privately.

3. Copy only safe aggregate values into a public file:

   ```text
   impact/YYYY-MM.md
   ```

4. Link the newest public snapshot from this file and the main README.

## Published Snapshots

Add newest first:

| Period | Snapshot | Tokens | Public repos referenced | Accepted / merged outcomes |
| --- | --- | ---: | ---: | ---: |
| 2026-12-29 checkpoint | [snapshot](2026-12-29.md) | 2,550,347,591 across two periods | 100 repositories | 62 authored PRs merged |
| 2026-12-25 checkpoint | [snapshot](2026-12-25.md) | Unmeasured | 99 repositories | 61 authored PRs merged |
| 2026-06-07 checkpoint | [snapshot](2026-06-07.md) | 1,523,011,192 | 126 tracked items | 60+ |
| 2026-05 | [snapshot](2026-05.md) | 1,473,567,820 | 121 | 39 |

Template: [impact-snapshot.md](../templates/impact-snapshot.md).

## Publish Checklist

- aggregate counts only
- public project links only
- no raw prompts or responses
- no private local paths
- no session IDs
- no account, token, or CLA details
- no hidden queues or private notes
