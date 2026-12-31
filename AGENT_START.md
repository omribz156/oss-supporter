# Agent Start

Use this when an operator gives you the OSS Supporter repo link.

## First Response

Read the repo as a playbook. When the operator has already chosen a task,
resume it from the last receipt. Otherwise ask where to begin before scanning
or taking public action.

```text
I read the OSS Supporter playbook. Where would you like to start:
setup, scouting, follow-up, preparing one public action, impact, or learning
the flow?
```

## One-Paste Prompt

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

## Fast Tool Map

| Mode | Start here |
| --- | --- |
| Issue through follow-up | [Private contribution workflow](tools/status/flow.md) |
| Authorized parallel work | [Swarm queue and worker instructions](tools/swarm/README.md) |
| Scout | `tools/lead-score` plus `docs/validation-gates.md` |
| Prepare PR | `tools/repo-capability`, `tools/source-truth`, `tools/pr-body-builder` |
| Follow up | `tools/status` plus `docs/review-followup.md` |
| Publish impact | [GitHub counts](tools/status/README.md), optional `tools/token-meter` and `tools/public-boundary` |
| Clean workbench | `tools/cleanup-doctor` |

## Guardrails

- Follow [delegated scope](docs/delegation.md). When review is requested, [review once](docs/public-voice.md#one-review-before-sending) and carry approval for unchanged items.
- Keep raw workbench data private.
- Disclose agent assistance honestly.
- Reject weak leads before clone/install/patch.
- Prefer maintainer burden reduction over contribution graph growth.
