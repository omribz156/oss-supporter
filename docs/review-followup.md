# Review Follow-Up

A status request is read-only. During an authorized maintenance pass,
[standing follow-up scope](delegation.md#routine-follow-ups) covers focused
patches, tests, branch updates and replies on existing contributions.
Recapture missing receipts from verified history. Preserve explicit holds.

## Returning After A Break

1. Recover the private claims, active ledger and slice receipts outside the
   public checkout. Preview the [status helper](../tools/status/README.md)
   with `-ListRefsOnly` to check which links it picked up.
2. If records are missing, rebuild a private list from authored PRs, issues
   and threads you commented on. Include recently closed and merged work.
   Deduplicate by project, item type and number. Record any gaps in coverage.
3. Read the latest conversation, review threads and maintainer commits before
   drafting replies. Check whether someone already fixed or superseded the
   patch. A merged PR can still have a question worth answering.
4. Handle direct questions and requested changes first. Check conflicts
   against the current base and head before proposing a rebase. Preserve
   maintainer edits. A conflict flag alone is no reason to rewrite history.
5. Record the last reviewed link, date and next action privately. Include the
   complete reply and disclosure with the target and any patch in the
   private record. Use [one review](public-voice.md#one-review-before-sending)
   if requested. Verify the live post and commit.

For an account-wide pass, [create a private snapshot](../tools/status/README.md)
before opening individual threads. Compare it with the same scope from the
previous pass. A check rollup can be green while a fork workflow awaits
approval. Compare the workflow run with the current head and the latest
attempt. Treat an older request as history if a newer attempt passed.

Use [one batch review](../templates/batch-review.md) for all remaining actions.
Keep delivered entries as links. A closed contribution can yield a useful
lesson without another comment.

## Status Check

For each open public action, check:

- state: open, merged, closed, draft
- maintainer comments
- reviews and inline comments
- CI failures
- legal/CLA gates
- mergeability
- duplicate or superseding PRs

## Decision Words

- clear: no requested action; wait
- fix: actionable feedback; patch if small
- blocked-user: legal/account/private action needed
- blocked-maintainer: maintainer decision or permission needed
- merged: record and clean up
- closed/dropped: record outcome and clean up
- unclear: fetch one more specific source, then decide

## Lessons

When feedback teaches a reusable rule, record:

- date
- project
- signal
- lesson
- future action pattern

Do not repeat the same mistake across projects.
