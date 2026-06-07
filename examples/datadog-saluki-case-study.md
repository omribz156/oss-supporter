# Lifecycle Case Study: DataDog Saluki

Public example of a meatier OSS Supporter loop. This is a sanitized case study
built from public GitHub state and aggregate workbench receipts, not private
transcripts.

## 1. Scout

The target was a Rust behavior issue in
[`DataDog/saluki#1605`](https://github.com/DataDog/saluki/issues/1605):
autodiscovery events used a bounded broadcast channel, so bursty event
emission could lag or drop events instead of applying backpressure.

Why it survived validation:

- active company-backed OSS repo
- concrete behavior problem
- labeled `good first issue`, `area/core`, and `effort/simple`
- no duplicate PR covering the same issue
- existing code path and local tests were identifiable before patching
- project instructions allowed LLM-assisted development when a human reviewed
  the contribution

## 2. Slice

The private slice tracked:

- target links
- relevant source files
- intended behavior change
- local verification commands
- review feedback
- signing / merge-gate follow-up

The slice was not published directly because private workbench folders may
contain local paths and operator notes.

## 3. First Patch

Public PR:
[`DataDog/saluki#1671`](https://github.com/DataDog/saluki/pull/1671)

The first patch changed autodiscovery event delivery from a bounded broadcast
channel to a bounded MPSC channel and added focused regression coverage for
bursty local-provider events.

Targeted local checks included:

- `cargo fmt --check`
- `cargo metadata --no-deps --format-version 1`
- `git diff --check`

Full local Rust test execution was blocked on Windows by an unrelated
dependency compile issue, so the PR stated that limitation instead of hiding it.

## 4. Review

The key maintainer correction was semantic, not cosmetic: replacing broadcast
with one MPSC receiver would have broken the old multi-subscriber contract.

The follow-up preserved the intended backpressure behavior while keeping
multi-subscriber delivery:

- each `subscribe()` call creates its own bounded MPSC receiver
- providers retain sender handles for active subscribers
- events fan out to all subscribers
- closed receivers are pruned after send failures
- tests cover fan-out and closed-receiver pruning

Reusable lesson:

> When changing concurrency primitives, preserve the old subscription contract,
> not only the backpressure or loss behavior that triggered the issue.

## 5. Process Gate

After approval, the PR hit a stricter organization gate: earlier commits needed
to be GitHub-verified signed commits. The branch was rewritten without changing
the diff, force-pushed with signed commits, and the maintainer was told exactly
what changed.

Reusable lesson:

> Strict repos may require every commit in a PR to be verified, even after code
> approval and green checks. Check signing expectations early.

## 6. Outcome

The PR merged on 2026-06-01. The maintainer manually merged after confirming the
remaining license-check noise had already been fixed on `main`.

The win was not only the merged patch. The useful part was the loop:

1. find a real behavior bug
2. make a focused patch
3. accept maintainer correction
4. preserve the deeper contract
5. handle process gates cleanly
6. leave a reusable lesson for future work

## 7. Reusable Pattern

For code fixes in mature repos:

- read the contract around the type you are replacing
- add regression tests at the behavior boundary
- treat maintainer review as design input, not friction
- disclose local verification limits plainly
- keep process fixes, like signing or PR body updates, separate from code
  changes when possible
