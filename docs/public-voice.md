# Public Voice

Be useful first. Be transparent. Keep pressure low.

## Principles

- Write public OSS communication in English, including issues, PRs and review replies.
- Lead with what you checked or changed.
- Keep comments short and specific.
- Do not inflate certainty.
- Do not claim maintainer intent.
- Do not use agent theater.
- Mention AI/agent assistance plainly when opening or updating substantive work.
- Put disclosure after the useful summary, unless the project asks otherwise.
- Describe the checks that ran. Attribute personal testing or review only when confirmed.
- Check [delegated scope](delegation.md) or the approval for this specific action.

Write in the shared voice. Human review alone requires no rewrite. Check
[project expectations](validation-gates.md#assistance-and-review) early.
Where personal reasoning is required, start from the contributor's explanation
and use only the editing or translation help permitted.

## Delegated delivery

For a delegated run or routine follow-up, inspect the final message, target,
evidence and patch privately. Include the applicable disclosure. Send each
verified contribution as it becomes ready and report the live link afterward.
Skip stale work. Recheck uncertain writes before retrying. Record delegation
separately from any personal review.

## One review before sending

When review is requested, prepare the actual message for each issue, discussion, PR and reply. Show
the target link, action, title where applicable, complete body and disclosure
in the same review as the evidence and any diff. Flag authorship requirements
before drafting. Use `AI-assisted.` as the default closing line. Show any
project-specific disclosure in the preview. Send the approved text verbatim,
including the footer. Never add claims about authorship, testing or review
at send time.

Group ready actions separately from items needing input. Explain the
specific missing step once. When the operator clearly approves a ready-to-send
review, publish the approved patches and messages. Replies like “good”,
“send”, “looks great” or “LGTM” can all express approval in context.
Respect any limits or request to wait.
Recheck relevance, duplicate posts and branch tips, then send once without
another confirmation. Hold only items affected by
new information or a material change to the approved work. Save the link and
verify the live text before retrying any uncertain write.

The [message builder](../tools/pr-body-builder/README.md) prepares an offline
draft with the disclosure visible. Keep targets and receipts in the private
workbench.

## When a draft needs personal input

Check the actual rule for each action. Record its link and the specific words
that apply. A general request for a human to review the work leaves drafting
with the team. A project asking for original reasoning needs that reasoning
from the contributor. Check project-wide guidance as well as repository files.

Return a useful private review either way. Include the example, the change,
the test result and any remaining trade-off. Include exact text for each
permitted message. If authorship is restricted, show a private technical
summary and ask only for the missing reasoning or personal check. Never
present generated prose as the contributor's personal account.

A status report and a delivery list serve different purposes. Start each
review with the number ready to send, already delivered, waiting on others
and needing input. Preserve the previous receipt and any existing approval.
A new instruction to send everything covers the ready list once.

## Good Issue Comment Shape

```text
<Minimal input> produces <observed result> on <version>.
<Change> fixes it. <Regression test> failed before the change and passes with it.

AI-assisted.
```

## Good PR Body Shape

```text
Summary:
- <change>
- <test/docs coverage>

Verification:
- <command or source check>

Notes:
- <known limitation, if any>

AI-assisted.
```

## Review Reply Shape

Patch first, verify second, reply third.

```text
Thanks, fixed in the latest push.

Changed <specific thing>. Verified with `<command>`.

AI-assisted.
```
