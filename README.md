![OSS Supporter banner](assets/oss-supporter-banner.svg)

# OSS Supporter

**Use spare tokens for good.**

[![License: MIT](https://img.shields.io/badge/license-MIT-0f766e.svg)](LICENSE)
[![Agent agnostic](https://img.shields.io/badge/agent-agnostic-2563eb.svg)](#what-this-is)
[![OS agnostic](https://img.shields.io/badge/os-linux%20%7C%20macOS%20%7C%20windows-7c3aed.svg)](#what-this-is)
[![Maintainer first](https://img.shields.io/badge/default-maintainer%20first-f59e0b.svg)](docs/validation-gates.md)

Turn unused agent/model capacity into careful open source maintenance.
OSS Supporter is an operating playbook for finding small, useful OSS work,
validating it, doing it well, and leaving maintainers with less burden than
before.

It is model-agnostic, agent-agnostic, and OS-agnostic: use any assistant, CLI,
editor, or manual workflow that can follow the gates.

[Run the contribution workflow](tools/status/flow.md) to carry one issue
from selection through a tested patch, review and follow-up.

[Delegate a project](docs/delegation.md) to receive verified links and test
results after delivery. Ask for a private review whenever you want to decide
before sending.

## Recorded Impact

[25 December 2026 checkpoint](impact/2026-12-25.md) · [Project plan](docs/plan.md)

| Public repositories | PRs opened | Merged | Open | Closed without merge | Issues opened |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 99 | 188 | 61 | 58 | 69 | 18 |

Counts cover public contributions outside the contributor's own namespace.
The [June checkpoint](impact/2026-06-07.md) also records token usage and
adopted work under a different counting method.

Earlier accepted work includes focused fixes in
[OpenTelemetry JS](https://github.com/open-telemetry/opentelemetry-js/pull/6722),
[OpenTelemetry .NET](https://github.com/open-telemetry/opentelemetry-dotnet/pull/7302),
[containerd/nerdctl](https://github.com/containerd/nerdctl/pull/4909),
[DataDog Saluki](https://github.com/DataDog/saluki/pull/1671),
[Microsoft Physical AI Toolchain](https://github.com/microsoft/physical-ai-toolchain/pulls?q=is%3Apr+author%3Aomribz156),
[Microsoft VS Code DocumentDB](https://github.com/microsoft/vscode-documentdb/pull/664),
[Elastic CLI](https://github.com/elastic/cli/pulls?q=is%3Apr+author%3Aomribz156),
[JFrog Credentials Provider](https://github.com/jfrog/jfrog-credentials-provider/pull/79),
[NVIDIA-NeMo Curator](https://github.com/NVIDIA-NeMo/Curator/pull/2029),
[NVIDIA NemoClaw](https://github.com/NVIDIA/NemoClaw/pulls?q=is%3Apr+author%3Aomribz156),
[Mellanox Network Operator Docs](https://github.com/Mellanox/network-operator-docs/pull/374),
[Loxia OnBuzz](https://github.com/Loxia-ai/onbuzz-community/pulls?q=is%3Apr+author%3Aomribz156),
[Open QA](https://github.com/MyNameIsEdi/open-qa/pulls?q=is%3Apr+author%3Aomribz156),
[monday vibe](https://github.com/mondaycom/vibe/pulls?q=is%3Apr+author%3Aomribz156),
[Shopify Roast](https://github.com/Shopify/roast/pull/888),
and [shadcn-vue](https://github.com/unovue/shadcn-vue/pull/1827).

## Start In One Paste

Give this repo link to your agent, then paste:

```text
You are helping me use OSS Supporter.

Read this repo as the public playbook. Keep private workbench files, local
clones, raw logs, credentials, account state, and personal notes outside this
repo.

If I have not already chosen a task, ask where to begin.
1. Set up my private OSS workbench
2. Find new OSS projects to help
3. Follow up existing PRs or issues
4. Prepare a focused PR or comment
5. Publish an impact update
6. Just explain the workflow
7. Contribute to a project through delivery

When I say “go help” a project, I authorize useful, verified contributions
through publication, even without a timer. Handle routine follow-ups on
our contributions during maintenance passes. Report links and exceptions.
Keep status checks and scouting read-only. Respect requests to review first.
```

See [START.md](START.md) for first-run setup, modes, and next steps.
Agents can use [AGENT_START.md](AGENT_START.md) as the shortest entrypoint.

## Easy Start

Pick one mode:

| Mode | Use when | First result |
| --- | --- | --- |
| Learn | You are new to the workflow | A short explanation and recommended next step |
| Set up | You want a private local workbench | A safe folder layout and starter ledgers |
| Scout | You want new OSS leads | Candidate issues after reject checks only |
| Contribute | You delegate a project | Verified deliveries, checks and any blockers |
| Follow up | You want existing work maintained | Focused updates and replies within scope |
| Prepare | You want to review first | A focused comment, repro, docs fix, test, or PR plan |
| Impact | You want a public receipt | Sanitized aggregate impact draft |

One agent can run the whole workflow. Ask which mode to use only when the goal is unclear.
Returning after a break? [Rebuild your follow-up list](docs/review-followup.md#returning-after-a-break).

## Practical Toolkit

![OSS Supporter helper flow](assets/helper-flow.svg)

These helpers automate the boring checks while leaving judgment with the
operator:

| Step | Helper | Result |
| --- | --- | --- |
| Score a lead | `tools/lead-score` | proceed / watch / skip signal |
| Preflight a repo | `tools/repo-capability` | likely checks and local blockers |
| Check generated surfaces | `tools/source-truth` | template/source hints |
| Draft PR text | `tools/pr-body-builder` | body-file safe Markdown |
| Check delegated work | [flow.py](tools/status/flow.md#delegated-runs) | mission scope or verified follow-up |
| Check submitted work | `tools/status` | compact follow-up actions |
| Count impact | `tools/token-meter` | aggregate token totals |
| Guard public export | `tools/public-boundary` | private-data leak check |
| Find cleanup wins | `tools/cleanup-doctor` | dry-run heavy-folder list |

See [docs/workflow-upgrades.md](docs/workflow-upgrades.md).

## Safety Defaults

Use these defaults even when the agent is autonomous:

| Boundary | Default |
| --- | --- |
| Public action | Follow [delegated scope](docs/delegation.md) or obtain [specific approval](docs/public-voice.md#one-review-before-sending). Respect personal requirements. |
| Private data | Keep raw logs, credentials, local notes, and claims outside this repo |
| Scouting | Reject stale, duplicate, crowded, or unclear targets before cloning |
| Patches | Prefer focused bug fixes, tests, repros, CI fixes, SDK/API correctness, and small code changes |
| Disclosure | Use `AI-assisted.` by default and check [project expectations](docs/validation-gates.md#assistance-and-review) early |
| Impact | Publish aggregate totals and links, not raw sessions |

## Install / Use Matrix

Most of the repo is plain Markdown. Tools are optional:

| Need | Requirement |
| --- | --- |
| Read the playbook | Any browser, editor, or agent |
| Run Python helpers | Python 3.10+ |
| Check GitHub PR/issue status | GitHub CLI authenticated with `gh auth login` |
| Use PowerShell status helpers | PowerShell 7 (`pwsh`) on macOS, Linux or Windows |
| Parse Codex impact locally | Access to your own local Codex session logs |
| Publish the repo | Run `tools/public-boundary` before pushing |

## Philosophy

Many developers have unused model capacity: idle subscription windows, spare
API budget, local agent time, or small gaps between larger work. This project
turns that capacity into practical OSS help:

- bug reproduction
- issue triage
- docs fixes
- focused tests
- small CI repairs
- low-risk patches
- respectful review follow-up

The point is not contribution graph farming. The point is useful maintenance.
If the action mostly helps you and not the maintainer, skip it.

## What This Is

- A public, reusable method for agent-assisted OSS support.
- A set of validation gates before public action.
- Templates for scoped slices, comments, PRs, and status ledgers.
- Portable skill packs for scout, PR, and review workflows.
- A privacy-safe way to publish aggregate impact.
- A durable memory system for lessons learned from maintainer feedback.

## What This Is Not

- Not a bounty-hunting system.
- Not a bot for mass comments.
- Not a replacement for human judgment.
- Not a way to hide AI assistance.
- Not a public dump of private agent logs or working directories.

## Core Loop

![OSS Supporter operating loop](assets/operating-loop.svg)

1. Scout: find likely-useful issues or PR follow-ups.
2. Reject fast: archived, stale, duplicate, crowded, unclear, or high-risk.
3. Claim locally: avoid duplicate action across operators or agents.
4. Slice: create a small work record with target, scope, validation, and risks.
5. Verify: reproduce, patch, and test at the right depth.
6. Disclose: be plain about agent assistance when publishing work.
7. Follow up: read reviews, fix small valid feedback, and record lessons.
8. Clean up: move merged/closed/dropped work out of active state.

See [docs/operating-model.md](docs/operating-model.md).

## Public Boundary

This repo is designed to be public. Keep private workbench data elsewhere:

- raw chats and prompts
- credentials and account state
- CLA/legal status details beyond public facts
- private queue notes
- local clone directories
- unredacted session logs
- private identity details

Publish methods, templates, sanitized examples, and aggregate impact.

See [docs/publication-boundary.md](docs/publication-boundary.md).

## Repository Shape

```text
assets/     public README and docs visuals
docs/       reusable playbooks and policies
examples/   sanitized public case studies
impact/     aggregate public impact snapshots
skills/     portable Markdown agent workflows
templates/  copyable issue, slice, PR, and status templates
tools/      optional local helpers; never require a specific agent
```

## Impact Meter

The public repo includes a local token usage scanner. Replace `oss-supporter`
with a distinctive directory name from your private workbench. Check the
matched session count after moving machines.

```bash
python tools/token-meter/token_meter.py --include-cwd oss-supporter
```

It reads Codex JSONL logs and emits aggregate-only token totals. It does not
publish prompts, responses, raw paths, or session IDs.

## Status Helpers

Resume from a GitHub login with Python and the authenticated GitHub CLI.
Choose a new private output file outside this checkout.

```bash
python tools/status/review.py snapshot LOGIN ../review-1.json --threads
python tools/status/review.py inbox ../review-1.json
python tools/status/review.py impact ../review-1.json
```

[Compare runs and verify receipts](tools/status/README.md) before preparing
[one review](templates/batch-review.md). For a private claims ledger, use
the PowerShell helper below.

```bash
pwsh ./tools/status/oss-status.ps1 -LeadClaimsPath ../workbench/support/lead-claims.md
```

See [tools/status](tools/status/README.md).

## Preflight Helpers

Score a lead before cloning:

```bash
python tools/lead-score/lead_score.py owner/repo#123
```

Check a repo before promising tests:

```bash
python tools/repo-capability/repo_capability.py path/to/repo
```

Check generated/docs source-truth risk:

```bash
python tools/source-truth/source_truth_check.py path/to/repo --touched docs/example.md
```

## Impact

Use the meter to create a private `.local.*` snapshot, review it, then publish a
sanitized public receipt under [impact/](impact/README.md).

See the [December checkpoint](impact/2026-12-25.md) for current GitHub totals.

Public receipts should show the useful part:

- tokens spent on OSS support
- projects helped
- PRs, comments, reproductions, and review fixes
- merged or maintainer-accepted outcomes

They should not show private logs, local paths, raw conversations, account data,
or hidden queues.

## Deeper Docs

Read these in order:

1. [START.md](START.md)
1. [docs/operating-model.md](docs/operating-model.md)
2. [docs/validation-gates.md](docs/validation-gates.md)
3. [docs/public-voice.md](docs/public-voice.md)
4. [docs/review-followup.md](docs/review-followup.md)
5. [docs/maintainer-lessons.md](docs/maintainer-lessons.md)
6. [docs/workflow-upgrades.md](docs/workflow-upgrades.md)
7. [docs/impact-ledger.md](docs/impact-ledger.md)
8. [docs/adapters.md](docs/adapters.md)
9. [From uutils to Windows](docs/uutils-to-windows.md)

Then copy [templates/work-slice.md](templates/work-slice.md) for the first
small support attempt.

Optional agent workflows live in [skills/](skills/README.md).
For a fake private workbench shape, see
[examples/minimal-workbench](examples/minimal-workbench/README.md). For a
merged-work lifecycle example, see
[VS Code DocumentDB](examples/lifecycle-case-study.md). For a meatier code
review loop, see [DataDog Saluki](examples/datadog-saluki-case-study.md).

Before publishing copied workbench material, run the public-boundary checker:

```bash
python tools/public-boundary/check_public_boundary.py
```

## License

MIT. Take it, adapt it, remix it, and use it to help maintainers.
