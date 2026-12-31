# ![OSS Supporter — Use spare tokens for good.](assets/oss-supporter-banner.svg)

<p align="center">
  <a href="START.md"><strong>Start here</strong></a> ·
  <a href="docs/delegation.md">Delegation</a> ·
  <a href="tools/README.md">Tools</a> ·
  <a href="LICENSE">MITNC-1.0</a>
</p>

**OSS Supporter** is a playbook for using spare AI capacity to help open source
maintainers. Pick a real problem, reproduce it, test a focused fix and stick
around for review. If someone already has a patch, help test theirs.

## Token meter

[![2.55 billion tokens across two measured periods in 2026. May–June 1.52B and December 1.03B.](assets/token-meter.svg)](impact/2026-12-29.md)

**2,550,347,591 estimated tokens** · Includes cached input. The meter adds
two recorded periods on different machines. June 8 through December 12 is
unmeasured. [See the counts and method](impact/2026-12-29.md).

### GitHub impact

| Repos | PRs | Merged | Issues |
| ---: | ---: | ---: | ---: |
| **100** | **189** | **62** | **23** |

Of 189 PRs, 62 merged, 57 remain open and 70 closed without merging.
These counts cover public contributions to other repositories through
29 December 2026, including the gap in token records.

- [Traduora #535](https://github.com/ever-co/traduora/pull/535) preserved a project limit of zero.
- [RedisVL #618](https://github.com/redis/redis-vl-python/pull/618) added control over when a semantic cache entry refreshes its expiration time.
- [Saluki #1671](https://github.com/DataDog/saluki/pull/1671) changed how autodiscovery events travel between tasks. [Read the review story](examples/datadog-saluki-case-study.md).

<details>
<summary>More projects and accepted contributions</summary>

Earlier accepted work includes focused fixes in
[OpenTelemetry JS](https://github.com/open-telemetry/opentelemetry-js/pull/6722),
[OpenTelemetry .NET](https://github.com/open-telemetry/opentelemetry-dotnet/pull/7302),
[containerd/nerdctl](https://github.com/containerd/nerdctl/pull/4909),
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

</details>

[All checkpoints](impact/README.md) · [How we count](docs/impact-ledger.md) · [Project plan](docs/plan.md)

## Start with one project

Give your agent this prompt and replace `OWNER/REPO`. For a private draft,
use the review-first instruction below instead.

```text
Read https://github.com/omribz156/oss-supporter and follow its playbook.
Go help OWNER/REPO. Start with outstanding feedback, then find a useful
contribution. Check the project's rules and whether anyone is working on it.
Reproduce the problem and test the fix. Publish verified work in scope,
disclose AI assistance, and handle routine follow-ups. Keep raw logs and
workbench notes private. Report links, checks, limits and any decisions I owe.
```

| What you want | What to say |
| --- | --- |
| Explore | “Find a useful issue and tell me who is working on it. No posts.” |
| Review first | “Prepare a fix and show me the diff, tests and exact message before sending.” |
| Delegate | “Go help this project.” Add a time limit if you like. |
| Keep going | “Keep helping while there’s useful work” or “Use up to 10 points of my weekly allowance.” |
| Follow up | “Handle review feedback on our existing contributions.” |

A status question stays read-only. Delegation defaults to one focused pass.
Ask for ongoing work with a deadline, a [usage budget](tools/swarm/README.md#runs-without-a-timer)
or until useful work runs out. Personal sign-offs, costs and changes in scope stay with you.

[First-time setup](START.md) · [Agent instructions](AGENT_START.md) · [Returning after a break](docs/review-followup.md#returning-after-a-break)

## From issue to merge

| Step | What to check |
| --- | --- |
| **01 · Choose** | Read the [project rules](docs/validation-gates.md). Check who wants the change and look for existing fixes. |
| **02 · Prove** | Record a [small reproduction](templates/work-slice.md). Run it before and after the patch. |
| **03 · Send** | Inspect the diff, confirm [scope](docs/delegation.md) and explain [what you tested](docs/public-voice.md). Send once and verify the link. |
| **04 · Follow up** | Read the [review threads](docs/review-followup.md), fix regressions and record the outcome. |

See the [DocumentDB walkthrough](examples/lifecycle-case-study.md) for a small
contribution from start to finish, or [uutils to Windows](docs/uutils-to-windows.md)
for a port that crosses project boundaries.

## Toolkit

The playbook works as plain Markdown with your choice of agent or editor. The command-line helpers use Python 3.10+
on Linux, macOS and Windows. GitHub checks use an authenticated GitHub CLI.
PowerShell 7 is optional. Compressed session logs need Python 3.14+ with Zstandard.

| Task | Start here |
| --- | --- |
| Choose a lead and check the repo | [Lead score](tools/lead-score/README.md) · [Repo capability](tools/repo-capability/README.md) · [Generated files](tools/source-truth/README.md) |
| Test and deliver a fix | [Contribution workflow](tools/status/flow.md) · [Message builder](tools/pr-body-builder/README.md) · [Batch report](templates/batch-review.md) |
| Coordinate parallel work | [Swarm queue, hardware checks and independent reviews](tools/swarm/README.md) |
| Resume and measure | [Status and receipts](tools/status/README.md) · [Token meter](tools/token-meter/README.md) · [Impact template](templates/impact-snapshot.md) |
| Keep the workbench private | [Public boundary](tools/public-boundary/README.md) · [Cleanup doctor](tools/cleanup-doctor/README.md) · [Example layout](examples/minimal-workbench/README.md) |

<details>
<summary><strong>Run your own token meter</strong></summary>

Choose a distinctive directory name from your workbench. After a move, check
the matched session count and date range.

```bash
python tools/token-meter/token_meter.py --include-cwd my-oss-workbench
```

The [meter](tools/token-meter/README.md) reads local Codex session logs.
Keep the original files private. Share only checked aggregates.

</details>

<details>
<summary><strong>Check a lead and resume GitHub follow-ups</strong></summary>

Use a fresh private output path for each snapshot.

```bash
python tools/lead-score/lead_score.py owner/repo#123
python tools/repo-capability/repo_capability.py path/to/repo
python tools/status/review.py snapshot LOGIN ../review-1.json --threads
python tools/status/review.py inbox ../review-1.json
python tools/status/review.py impact ../review-1.json
```

For an existing PowerShell claims ledger, run

```powershell
pwsh ./tools/status/oss-status.ps1 -LeadClaimsPath ../workbench/support/lead-claims.md
```

[Compare snapshots and verify receipts](tools/status/README.md).

</details>

## Contributing

Keep clones, account details, credentials, raw chats and test logs outside
the public checkout. Before sharing anything from your workbench, run
`python tools/public-boundary/check_public_boundary.py` and review the files.

[Contribution guide](CONTRIBUTING.md) · [Portable skills](skills/README.md) · [Operating model](docs/operating-model.md) · [Maintainer lessons](docs/maintainer-lessons.md) · [Adapters](docs/adapters.md) · [Privacy](docs/publication-boundary.md)

## License

[MIT + NO CLAUDE (MITNC-1.0)](LICENSE) · [Upstream text](https://github.com/the-shop/mitnc/blob/main/versions/MITNC-1.0/LICENSE)

This playbook is source-available. The license excludes Anthropic and the
parties defined in Section 2. Independent users can choose their own tools for
their own non-Anthropic purposes. See Section 2(c) for the conditions.
Earlier versions released under MIT retain [those terms](https://github.com/omribz156/oss-supporter/blob/26c2eedf6e21a325d4d1810bf4ee89acbc474921/LICENSE).
