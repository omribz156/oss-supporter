# Maintainer Lessons

Reusable lessons from real review comments, CI surprises, and closed PRs. Keep
this public and sanitized: name public projects only when the lesson is useful.

## Before Opening

- Read related closed attempts and the entire discussion. For configuration
  bugs, identify who owns the value, when it becomes available and which
  consumers need it. A passing example can still duplicate configuration
  logic. [Starlight review](https://github.com/withastro/starlight/pull/4541#issuecomment-8059411004)
- Check the behavior a downstream tool depends on. For example, apply a
  generated patch with fuzz disabled and compare the resulting bytes. Record
  newly broken cases separately from failures already present on the base.
- When upstream fixes an unrelated build failure, test the merge locally.
  Compare every file in the resulting PR against the last reviewed blobs.
  Preserve maintainer edits and keep unrelated fixes on their own branches.

- Preserve PR template wording, legal checkboxes, DCO lines, and license
  declarations exactly when a project asks for them.
- Check project AI policies before patching. Some projects reject AI-generated
  contributions even with disclosure.
- Trace generated files back to their source templates before changing the
  visible output.
- Verify delegated-tool docs against the upstream tool, not only the wrapper
  repo.
- If a maintainer asks for a process step, do the exact small step and avoid a
  second nudge.

## During Review

- Fetch top-level reviews, inline pull comments, and issue/PR comments before
  patching a `CHANGES_REQUESTED` PR.
- Patch first, verify second, reply third.
- Keep replies concrete: what changed, what command ran, what remains blocked.
- Treat broad CI failures separately from patch-specific checks. Do not patch
  blind while logs are unavailable.
- Use body files or structured API input for multiline public text; shell
  quoting can flatten Markdown or eat backticks.

## Patterns That Repeated

- Visual examples need rendered verification. Code that looks aligned can still
  fail in the actual Storybook/demo layout.
- Regression tests should hit the original boundary. Config bugs often need
  import-time or env-loading coverage, not only downstream object mutation.
- Preserve behavioral contracts when changing primitives. For example, replacing
  a broadcast channel with bounded queues must still preserve multi-subscriber
  delivery semantics, not only improve backpressure.
- Compatibility flags need version gates when a CLI supports older tool
  versions.
- Platform-level constraints can be wider than the reported feature path. If a
  host rejects duplicate URIs globally, dedupe against the whole host state.
- Terraform provider state fixes are design-sensitive. Preserve existing plan
  modifier conventions unless maintainers confirm a different strategy.
- Sourced shell helpers should avoid leaking strict mode or exiting the caller's
  shell.
- Docs repos can carry legacy and current publication trees at the same time.
  Patch the active publishing source, not the visible-but-deprecated mirror.
- Strict organizations may require every commit in a PR to satisfy signature or
  verification gates. Check this early; rewriting history late is possible but
  noisy.
- If maintainers reject the direction rather than the implementation, stand
  down cleanly and record the decision. Do not keep polishing a path they do not
  want.

## Public Voice Reminder

Lead with useful work, not agent theater. A good shape:

```text
Summary: <what changed>.
Verification: <what ran>.

AI-assisted.
```

If the venue has stricter disclosure or AI rules, follow the venue.
