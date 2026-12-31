# Project plan

Updated 31 December 2026. The goal is to spend more time fixing useful
problems and less time rebuilding the same review by hand.

Use the [contribution workflow](../tools/status/flow.md) for an existing
issue that leads to a default-branch PR or a top-level comment. Keep
one private folder per action. Use the standalone helpers below for
other contribution types.

## Available now

| Step | Reusable support | Decision for the contributor |
| --- | --- | --- |
| Delegate | [Mission and follow-up checks](../tools/status/flow.md#delegated-runs) | Define the project, goal and any limits. |
| Coordinate | [Swarm queue](../tools/swarm/README.md) | Fill idle workers, limit CPU and GPU jobs and honor any usage reserve. |
| Resume | [GitHub snapshots and changes](../tools/status/README.md) | Read the feedback and decide what needs action. |
| Pick work | [Lead score and repo checks](workflow-upgrades.md) | Check real use, prior attempts, ownership and project rules. |
| Implement | [Validation gates](validation-gates.md) and [Windows porting](uutils-to-windows.md) | Reproduce the defect and test the behavior people rely on. |
| Review | [Batch preview](../tools/status/README.md#private-review-preview) with [exact public text](public-voice.md) | Review when requested and supply any required personal reasoning. |
| Deliver | [Receipt verification](../tools/status/README.md) | Confirm branch contents and resolve ambiguous writes before retrying. |
| Measure | [Aggregate checkpoint](../impact/README.md) | Keep authored merges separate from reports resolved by other people. |

## Using the workflow

1. Start with the [follow-up inbox](../tools/status/README.md#follow-up-inbox).
   Save a new baseline after reading the flagged activity.
2. Before picking new work, check the [issue timeline](../tools/lead-score/README.md).
   If someone owns the fix, verify their branch. For a closed attempt, record
   which design constraint a fresh proposal would address.
3. [Compare cases](../tools/status/README.md#compare-regression-cases) by ID.
   Equal pass counts can hide a regression and an unrelated recovery.
4. [Compare the review](../tools/status/README.md#private-review-preview) with
   the saved preview. Check delegated scope or carry approval for unchanged actions.

## Next improvements to evaluate

- In the first parallel contribution run, measure whether independent work
  delays the longest job. Record blocked starts, stale claims, review
  corrections and any duplicates. Compare with the same workload alone.

- The [case comparator](../tools/status/README.md#compare-regression-cases)
  reads Cargo, flat Node TAP and structured JSON. Check whether real batches
  need nested suites or multiple build targets before adding more adapters.
- Track a reviewed checkpoint per thread when a batch is only partly handled.

For the next real batch, count time spent gathering evidence, missed updates,
duplicate attempts and manual corrections. Keep a helper only when it saves
work without hiding uncertainty. Public posting stays under operator control.
