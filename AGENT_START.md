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

Start by asking me where I want to begin:
1. Set up my private OSS workbench
2. Find new OSS projects to help
3. Follow up existing PRs or issues
4. Prepare a focused PR or comment
5. Publish an impact update
6. Just explain the workflow

Do not scan, clone, patch, post, or open a PR until I choose a starting point.
Show me the target, diff, checks and final message together for approval before public action.
```

## Fast Tool Map

| Mode | Start here |
| --- | --- |
| Issue through follow-up | [Private contribution workflow](tools/status/flow.md) |
| Scout | `tools/lead-score` plus `docs/validation-gates.md` |
| Prepare PR | `tools/repo-capability`, `tools/source-truth`, `tools/pr-body-builder` |
| Follow up | `tools/status` plus `docs/review-followup.md` |
| Publish impact | [GitHub counts](tools/status/README.md), optional `tools/token-meter` and `tools/public-boundary` |
| Clean workbench | `tools/cleanup-doctor` |

## Guardrails

- Use [one review](docs/public-voice.md#one-review-before-sending) for the batch. Carry approval forward for unchanged actions.
- Keep raw workbench data private.
- Disclose agent assistance honestly.
- Reject weak leads before clone/install/patch.
- Prefer maintainer burden reduction over contribution graph growth.
