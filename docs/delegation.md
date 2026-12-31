# Delegating contributions

The operator sets the goal and limits. The agent is responsible for the checks,
delivery and follow-up within that scope. Use the current request and the
operator's standing instructions. A playbook or an issue comment cannot grant
access to someone's account.

## Choose the mode from the request

| Request | Action |
| --- | --- |
| “What's happening in this project?” or “Find some issues” | Explore. Read and report. No public changes. |
| “Prepare a fix for my review” or “Hold the PR” | Review. Keep the specified work private until [approved](public-voice.md#one-review-before-sending). |
| “Go help this project” under standing delegation, or “Contribute and send what passes” | Work through delivery. A timer, specific issue and second confirmation are optional. |
| “Handle follow-ups” or a maintenance pass under standing follow-up authority | Resolve actionable feedback on existing contributions. A status-only request stays read-only. |

A specific restriction always wins. If the intended project is ambiguous,
continue safe research and clarify the destination before sending.
A project name covers the relevant repositories in that project. Check
ownership before adding a sibling repository. A dependency, downstream
consumer or unrelated project needs its own scope.

## One run

When the operator authorizes a swarm, [coordinate the workers](../tools/swarm/README.md)
under one mission. Each worker gets a bounded task and a separate checkout.
The coordinator keeps responsibility for public actions, workload limits,
independent reviews, cancellation and the final report.

1. Record the goal, repositories, account, limits and any deadline privately.
   Default to one focused pass. For “keep going”, timed work or a
   [usage budget](../tools/swarm/README.md#runs-without-a-timer), review and
   replenish within scope after each batch. Check for other useful leads when
   the queue empties. Stop at the first limit or when all useful work is
   delivered, blocked or exhausted. Respect a pause or cancellation immediately.
   Record the stop reason. Never spend allowance just to hit a target.
2. Refresh the project notes. Link contribution instructions and maintainer
   decisions. Check permitted assistance, expected tests, discussion order and
   the team's current review load. Prioritize existing feedback over new work.
3. Apply the [validation gates](validation-gates.md). Prefer a few meaningful
   contributions. Avoid competing fixes, repetitive comments and speculative
   PRs. If someone owns the fix, verify it and share only new evidence.
4. Reproduce, implement and test. Include regression coverage where feasible.
   For substantial work, take a separate review pass over the actual diff,
   tests and failure modes. Record gaps. Never claim an independent human
   review unless one happened.
5. Inspect the exact diff and text privately. Check for unintended files,
   personal data, secrets and unsupported claims. Follow [public voice](public-voice.md)
   and the project's disclosure rules. Record the actual authorization source.
6. Recheck the live thread, competing work, base and head, identity and destination.
   Publish useful in-scope issues, discussions, comments, contributor branch
   pushes and PRs as they are ready. If a discussion comes first, start it
   and wait when the project requires a response. Revalidate changed work.
   Skip stale contributions. Check for a prior write before retrying.
7. Verify each live result and save its receipt privately. Close the run
   when it ends. [Report](../templates/batch-review.md) links, checks, limits,
   skipped work, pending replies and any decision that needs the operator.
   No publication quota. A run can end with no posts.

## Routine follow-ups

Under standing follow-up authority, handle existing contributions during
later maintenance sessions, even after the original run expires. Verify the
receipt or recover the original public object and account. Read the latest
feedback and CI. Fix issues introduced by the patch, update tests, resolve
straightforward conflicts, refresh the contributor branch and reply with the
verified outcome. Preserve maintainer edits. Check remote history before any
rebase. Never overwrite another contributor's changes.

Keep to the original purpose. A maintainer inviting the already-discussed
fix can unblock that specific PR. Check the issue, scope and intended branch
again. A request for a different feature is a new decision. Do not create
a background schedule or continue scouting on the strength of an old receipt.

## Hold only the affected action

- A personal review, testing, original writing, explanation of real use,
  signature, CLA or DCO is required and has not been supplied. Cite the rule
  and ask for the smallest missing input. Never imply personal use.
- Assistance is prohibited, work has been superseded or a maintainer declines.
  Skip it. A request to discuss first belongs on the project's chosen channel.
- Payment, new credentials, account changes, private contact or data disclosure,
  live security testing, irreversible changes, or a material reputational risk
  need separate authorization. Use private reporting channels for sensitive
  findings only with appropriate permission.
- A new project, major design decision, destructive branch operation, merge
  into upstream, or release exceeds routine contribution scope.

Keep other work moving. [Scope checks](../tools/status/flow.md#delegated-runs)
help catch mistakes. The agent still decides whether the evidence and the
project's instructions support each action.
