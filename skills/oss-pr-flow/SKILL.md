---
name: oss-pr-flow
description: Execute a validated OSS contribution from claim to public action and cleanup. Use when a target has been chosen and the agent needs to create a slice, inspect policy, patch code/docs/tests, verify locally, write a PR or comment, disclose assistance, update ledgers, and watch the item.
---

# OSS PR Flow

## Job

Turn a validated OSS target into a focused public contribution with receipts.
Keep scope tight, verify honestly, disclose assistance, and update durable
memory.

Use `oss-scout` first when the target is not yet validated.

In an authorized [swarm](../../tools/swarm/README.md), claim one task first.
Workers stop at the private handoff. A different reviewer checks the exact
preview. Only the coordinator runs delivery checks and publishes.

For an existing issue, prefer the [contribution workflow](../../tools/status/flow.md)
when it fits. Run the same focused test on both revisions. Use one private
preview, record delegated scope or actual approval, and verify the receipt.

## First Reads

When working inside an OSS Supporter-style workbench, read:

- project instructions or `AGENTS.md`
- shared lead claims
- review/maintainer lessons
- validation gates, public voice, and review follow-up docs

Suggested public docs in this repo:

- `docs/validation-gates.md`
- `docs/public-voice.md`
- `docs/review-followup.md`
- `templates/work-slice.md`
- `templates/pr-body.md`
- `templates/issue-comment.md`

## Public Action Gates

After validation, prepare these locally:

- focused comments offering help
- reproductions or narrowed triage notes
- focused docs, tests, CI, bug fixes or agreed ports
- routine maintainer feedback updates

Apply [delegation](../../docs/delegation.md) and check [project expectations](../../docs/validation-gates.md#assistance-and-review)
at intake. In a delegated run, inspect the private preview, deliver useful
verified work, and report receipts. Do the same for routine follow-ups.
Honor a review-first request with [one review](../../docs/public-voice.md#one-review-before-sending)
of the exact messages, disclosures, checks and diffs. Separate personal input.
Recheck relevance and prior receipts, send once and verify on GitHub.

Also ask the operator before:

- account creation
- spending money
- private identity/payment/account details
- live security probes
- large refactors or product-direction changes
- legal/CLA actions that require the operator personally

## Flow

1. Confirm the target claim exists, or add it before clone/install/patch/comment.
2. Create a work slice using `templates/work-slice.md` or the local equivalent.
3. Read project policy: license, contribution docs, PR template, DCO/CLA signals, AI rules, and maintainer comments.
4. Clone or inspect only after validation gates pass.
5. For a confirmed bug, prepare the smallest fix and a regression test. Follow the [confirmed bug workflow](../../docs/operating-model.md#confirmed-bugs).
6. Demonstrate the failure before the fix and success afterward where feasible. If another contributor owns the fix, verify their patch instead.
7. Run focused verification first, then broader checks when cheap and relevant.
8. Pair any required report with the linked PR in the first review when permitted. If the report goes first, track the fix as active until submitted or explicitly blocked.
9. Check scope and inspect the exact diff and public text. Publish authorized actions.
10. Update slice, claims, scan notes, and follow-up ledger.

Use the [batch review](../../templates/batch-review.md) even when a batch
contains only one item. A test report alone leaves the public text unreviewed.
Verify saved receipts with the [read-only helper](../../tools/status/README.md)
and compare the remote file list and blobs against the tested tree.

For repeatable matrices, [compare by case ID](../../tools/status/README.md#compare-regression-cases).
Inspect lost coverage even when the pass count improves. On follow-up use
`packet.py --diff` privately to identify changed actions before requesting review.

## Verification Language

Say exactly what ran and what did not run. If a command failed for environment
reasons, include the failure and substitute verification. Do not hide unrelated
warnings; label them as existing only when you checked.

## Public Text

PR body shape:

```text
Summary:
- <change>
- <test/docs coverage>

Verification:
- <command or source check>

Notes:
- <known limitation, if any>

AI-assisted.
```

Use the [issue comment template](../../templates/issue-comment.md) when
the comment adds evidence beyond the PR.

Avoid agent theater, generic implementation-plan boilerplate, hype, fake
certainty, pressure on maintainers, unexpanded acronyms, and paraphrased
legal/template declarations.

## Review Feedback

Before replying to review, fetch top-level reviews, issue comments, and inline
pull comments. Patch first when feedback is valid and small. Reply with what
changed and what verification ran.

## Cleanup

After merge/close/drop:

- update claims
- update slice outcome
- move active items to done/watch as appropriate
- keep public-action links
- delete bulky local clones only when another patch is unlikely
- add reusable maintainer feedback to review lessons
