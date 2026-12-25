# Operating Model

OSS Supporter is a small-loop workflow for agent-assisted open source help.
It works with any model, shell, editor, operating system, or hosting platform.

## Roles

- The operator reviews the evidence, decides what to send and takes responsibility for the contribution.
- The agent can investigate, implement, test, draft, publish approved work and follow up.
- Scout: a narrow research pass that finds candidates or checks status.
- Maintainer: the project owner/reviewer whose time we are trying to save.

## Loop

1. Scout for a lead.
2. Run [validation checks](validation-gates.md), including project expectations, before heavy work.
3. Claim the lead in the private workbench.
4. Create a work slice.
5. Reproduce or source-check the issue.
6. [Prepare a fix](#confirmed-bugs) for a confirmed bug, or help verify an existing fix.
7. Verify at a depth matching the risk.
8. [Review once](public-voice.md#one-review-before-sending) with each target,
   exact message, disclosure and any diff. Recheck and publish authorized items.
9. Watch review and CI.
10. Record outcomes and reusable lessons.

## Confirmed bugs

For a clear, unclaimed bug, prepare a focused patch and a regression test.
Show the failure before the change and the passing result afterward. Include
the diff, checks and proposed PR in the same review as any required report.
Use an existing issue when available. Skip a separate report when a direct
PR is welcome.

Follow the project's order for discussion, implementation and submission.
If an issue goes first, keep the work active through the linked PR. Wait for
a reply only when the project requires it or the fix depends on a decision.
Recheck ownership before submitting. If another contributor has taken it,
offer useful verification on their work. Record any reason for stopping at
a report and what would unblock the fix.

## Work Types

- Comment: source-backed triage, reproduction, duplicate trace, or support note.
- Docs: focused correction or missing workflow detail.
- Test: narrow regression or coverage for an accepted behavior.
- CI: small broken workflow or lint fix.
- Code: a focused fix or port with tests for the affected behavior and platforms.

For larger contributions, agree on the intended behavior and boundaries
first. Carry the work through verification without pausing at each step.
Split the change where parts can be reviewed and tested independently.

## Relationship Projects

Balance one-shot help with a small set of relationship projects. These are repos
where repeated useful help is welcome and setup cost drops over time.

Rules:

- still run validation gates
- still disclose assistance
- still keep patches scoped
- do not assume trust means product-direction freedom

## Stop Conditions

Stop or ask before:

- legal/account actions
- live security probing
- paid/commercial scope
- large refactors
- product decisions
- private maintainer contact
- heavy setup for tiny value
