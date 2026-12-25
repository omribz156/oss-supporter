# Validation Gates

Run these before cloning deeply, installing dependencies, commenting, or opening
a PR.

## Hard Reject

- repo is archived or read-only
- issue is closed
- duplicate PR already covers it
- repo has no recent maintenance signal
- issue is crowded with drive-by comments
- issue is vague, huge, or product-directional
- project prohibits the assistance needed for the proposed action
- task requires live security probing without authorization
- useful action would mostly serve your contribution graph

## Assistance and review

Check the contribution guide, relevant templates and maintainer instructions
once per project before investing time. Link the source in the workbench.
Separate requirements from preferences and label any local defaults.

- **Code** — check whether the planned implementation and tests are welcome.
- **Public writing** — check drafting, translation and disclosure guidance for the specific message.
- **Personal checks** — identify any review, testing or attestation the contributor must perform.

Human review and human authorship are separate requests. Apply each to
the work it covers. If one step needs input, flag it early and continue
with the useful work that can proceed. Recheck if guidance changes.

## Quarantine

Proceed slowly or skip when:

- maintainer activity is unclear
- setup is heavy for a tiny patch
- issue is labeled easy but underspecified
- generated docs require source tracing
- CI is already broadly failing
- stale project has a fresh-looking issue but no maintainer replies

## Who wants the change?

Record who requested it and their role in the **target repository**. Check
the project's maintainer list and relevant decisions. GitHub's author
association is a clue. A membership badge alone cannot establish who decides
scope. Use `unknown` when you cannot verify a role.

Link the maintainer's words about this specific change, or record
`no position found`. An upstream merge establishes what the dependency
supports. The downstream project decides what to ship. If its documentation
explicitly excludes the feature, ask once in the existing thread and wait
for a scope decision before opening a PR.

## Proceed

Good signs:

- current issue, clear expected behavior
- no duplicate PR
- maintainers welcome contributions
- scope is narrow
- local or source-backed verification is realistic
- patch/comment will reduce maintainer effort

## Minimum Evidence

Before public action, know:

- target link
- current issue/PR state
- requester role and target maintainer position, with evidence where available
- duplicate search result
- intended help type
- validation result
- verification plan
- disclosure text
