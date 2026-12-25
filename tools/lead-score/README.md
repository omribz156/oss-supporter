# Lead Score

Score one GitHub issue before cloning or planning.

```bash
python tools/lead-score/lead_score.py owner/repo#123
python tools/lead-score/lead_score.py owner/repo#123 --markdown
```

Requires authenticated `gh` with `gh api --paginate --slurp`. Quote the
target when your shell treats a hash as a comment.

Read the linked attempts before coding. The helper checks assignments and
paginates the issue timeline for connected and cross-referenced PRs in
the same repository. It deduplicates them by number. An assignee, prior
attempt or possible open overlap caps a positive score at `watch`. Check
whether the author is still working on the issue and why earlier attempts
closed. A reference can be incidental. The score does not grant permission
or establish ownership.

The score uses push dates, issue state, freshness, comment count, labels
and an open PR search by issue number. A `proceed` score can still include
a crowding warning. Read the discussion for maintainer interest and existing
work, search by topic for duplicates, and check the project's contribution
policy. The [validation gates](../../docs/validation-gates.md) take precedence.
