# Public Boundary Checker

Small dependency-free scanner for the public repo boundary.

It catches common mistakes before publishing:

- tracked `.local.*` impact exports
- raw `.jsonl` / `.log` files
- common Windows, macOS and Linux home directory paths
- Codex session paths
- raw Codex app directives
- obvious token/secret literals

Run from the repo root:

```bash
python tools/public-boundary/check_public_boundary.py
```

Run it after preparing a public update and before committing. The checker
reports the relative file, line and rule while redacting matched content.
In a Git checkout it includes tracked files even under ignored directories.
Review filenames and the staged diff separately.

The checker is intentionally conservative and easy to port. If it flags a false
positive, prefer rewriting the public text to be less private rather than adding
large allowlists.
