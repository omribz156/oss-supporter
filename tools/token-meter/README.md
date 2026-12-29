# Token Meter

Privacy-first local usage scanner for Codex JSONL logs.

It reads local session logs, aggregates token counts, and writes sanitized JSON
or Markdown impact snapshots. It does not publish prompts, responses, raw paths,
session IDs, or transcript content.

## Supported Source

Codex JSONL logs:

- `$CODEX_HOME/sessions/**/*.jsonl`
- `$CODEX_HOME/archived_sessions/*.jsonl`
- `~/.codex/sessions/**/*.jsonl`
- `~/.codex/archived_sessions/*.jsonl`

The scanner also finds `.jsonl.zst` in both directories. Reading those files
requires Python 3.14+ with the standard Zstandard module. Older interpreters
still process plain logs and count unreadable archives as warnings. Use
`--fail-on-warnings` to catch partial coverage before sharing a total.

The parser uses `event_msg` rows where `payload.type == "token_count"` and
counts `payload.info.last_token_usage`. If `last_token_usage` is missing, it
falls back to a safe delta from `total_token_usage`. When a refresh repeats
the same positive cumulative counters, the previous request is counted once.
An equal-sized request with advancing counters still counts.

## Usage

```bash
python tools/token-meter/token_meter.py --include-cwd oss-supporter
```

Write files:

```bash
python tools/token-meter/token_meter.py \
  --include-cwd oss-supporter \
  --json-out impact/oss-supporter-impact.local.json \
  --markdown-out impact/oss-supporter-impact.local.md
```

Limit by date:

```bash
python tools/token-meter/token_meter.py --since 2026-05-01 --until 2026-05-31
```

Use a custom Codex home:

```bash
python tools/token-meter/token_meter.py --codex-home /path/to/.codex
```

## Output

The JSON output contains:

- scan metadata
- date bounds and counts of directory filters
- total input, cached input, output, reasoning output, and total tokens
- totals by day
- totals by model
- warning count

It intentionally does not include:

- prompts
- responses
- raw local paths
- raw session IDs
- raw JSONL rows

## Notes

JSON schema v2 replaces `filters.include_cwd` and `filters.include_cwd_regex`
with `include_cwd_count` and `include_cwd_regex_count`. Keep older JSON exports
private because they may include full paths or custom expressions.

Directory matching is case-insensitive and includes the whole session if
any recorded working directory matches. After moving machines, use the new
workbench directory and check the matched count. A local scan only covers
the logs you have on this machine.

Token counts are usage estimates from local logs, not invoices. Cached input is
reported separately because providers often price it differently.

## Publishing

Generated `.local.*` files are private review artifacts. To publish impact:

1. Generate local JSON and Markdown.
2. Review for accidental private details.
3. Copy aggregate values into `templates/impact-snapshot.md`.
4. Commit the sanitized copy as `impact/YYYY-MM.md`.
5. Update `impact/README.md` with the newest snapshot row.
