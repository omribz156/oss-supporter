# Tools

Tools in this repo should be optional and portable.

Rules:

- no agent/vendor lock-in
- no raw log publishing
- privacy-safe defaults
- dry-run or preview output before writing public files
- document input and output formats
- support Linux, macOS, and Windows where practical

Included tools:

- [swarm coordination](swarm/README.md) for private claims, hardware checks, independent review and a consolidated report
- [contribution workflow](status/flow.md) for issue selection, test capture, review, delivery receipts and follow-up
- [lead-score](lead-score/README.md): score one GitHub issue before clone/build effort
- [repo-capability](repo-capability/README.md): detect likely verification commands and local blockers
- [source-truth](source-truth/README.md): search generated/template/source hints before patching
- [pr-body-builder](pr-body-builder/README.md): prepare PRs, issues, comments and replies with the disclosure visible before review
- [token-meter](token-meter/README.md): local aggregate Codex JSONL usage exporter
- [status](status/README.md): GitHub CLI helpers for compact PR/comment follow-up
- [public-boundary](public-boundary/README.md): privacy/safety scanner before publishing
- [cleanup-doctor](cleanup-doctor/README.md): dry-run heavy-folder scanner

Adapter notes live in [docs/adapters.md](../docs/adapters.md).

The [GitHub review helper](status/README.md) rebuilds missing records, compares
snapshots, tracks inline threads, checks delivery receipts and generates
aggregate impact counts. [Compare case outcomes](status/README.md#compare-regression-cases)
and [review just the changes](status/README.md#private-review-preview)
before a follow-up.
See the [project plan](../docs/plan.md) for current priorities.

Run `python tools/run_checks.py` for offline Python tests, PowerShell tests
when available, and the public boundary scan. CI uses `--require-pwsh`.

Before publishing copied workbench material, run:

```bash
python tools/public-boundary/check_public_boundary.py
```
