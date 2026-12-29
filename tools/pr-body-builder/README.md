# PR and discussion messages

## Issues, discussions, comments and replies

Prepare an English Markdown body locally. Use the contributor's own text
where required. Put the target and any new title beside the preview in the
[private preview](../../docs/public-voice.md#one-review-before-sending).

```bash
python tools/pr-body-builder/pr_body_builder.py \
  --message-file ../workbench/message.md \
  --out ../workbench/preview.md
```

Both discussion and PR previews default to `AI-assisted.` Use
`--disclosure` for project-specific wording in either mode. Pass this
option explicitly even when the work slice mentions a custom disclosure.
The builder adds the selected footer once. Reuse the same footer when
rendering a preview again. Without `--out` it prints the preview. Nothing
is sent. Use the checked text unchanged when publishing.

## Pull requests

Build a safe body file for `gh pr create --body-file`.

```bash
python tools/pr-body-builder/pr_body_builder.py \
  --summary "Fix the narrow issue" \
  --verify "git diff --check" \
  --fixes "#123" \
  --out ../workbench/pr-body.local.md
```

Alternatively, pass `--slice-readme path/to/README.md` with a filled
[work slice](../../templates/work-slice.md). Use one bullet per line under
`## Changes` (or `## Summary`) and `## Verification`. Explicit flags override
the corresponding section. Empty sections produce visible placeholders.

Review the draft against the project's PR template and legal text. Confirm
the disclosure is accurate and check [scope](../../docs/delegation.md) before posting.
