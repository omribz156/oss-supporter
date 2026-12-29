# From uutils to Windows

Use this playbook to follow one command from a failing example to a released
Windows package. Start at the first missing step. A command can already work
on Windows upstream and still be absent from Microsoft's installer.

## From a port idea to a PR

Start a private [work slice](../templates/work-slice.md). Carry the same
example through each step. Record a link or a test result for each claim.

| Step | What to bring to review |
| --- | --- |
| Choose | One real shell task, the best existing Windows alternative and the gap that remains. |
| Check scope | Current issues, PRs, discussions, assignments, intentional exclusions and a maintainer's position in the target project. |
| Pick a target | The project that owns the behavior, a pinned base and a feature issue where required. [Microsoft asks for an issue](https://github.com/microsoft/coreutils/blob/main/CONTRIBUTING.md) for new features. Check [delegation](delegation.md) and project-specific authorship rules. |
| Implement | One focused branch per reviewable change. Include a failure or missing command on the baseline, a regression test, help, examples and known differences. |
| Exercise | Test the exact proposed diff on native Windows x64 and ARM64 for a new Windows command. Check dispatch, redirected input, errors, encoding and real shell behavior. |
| Install | For a packaging change or new command, [test setup and removal](#test-the-installer) on disposable hosts. Check an upgrade from the published package. |
| Prepare public messages | Check [authorship guidance](https://uutils.org/reviews/#ai-assisted-contributions) at intake. Include the full discussion text, issue or PR title, replies and accurate assistance disclosure in [one review](public-voice.md#one-review-before-sending) alongside the tested diff, evidence and limitations. |

Keep independent commands independently testable. If command B depends on A,
test A alone and then A+B. For a tightly coupled pair, consider one PR with
separable commits if the project permits. For stacked PRs, rebase B on A
after A lands, repeat the affected tests and offer only B's diff.
For a uutils contribution, a Microsoft packaging experiment is optional.
Label the first downstream step that still needs a merge or dependency update.

## Would someone use it?

Before coding, walk through one real task. Compare the command with the
closest Windows or PowerShell equivalent. What would a user gain in CMD,
PowerShell or a shared script? Check where familiar syntax might conceal
different behavior, especially with text encoding, pipes or process control.

Record the example and the trade-off alongside the maintainer's position.
If the benefit is unclear, discuss it first. [Microsoft's scope discussion](https://github.com/microsoft/coreutils/issues/56#issuecomment-4621980355)
weighs common use and availability in a default installation.

### Check for work already in progress

Search issues and PRs across titles, bodies and comments. Inspect cross-references,
closed proposals, assignments and recent reviews. A contributor can have merge
access. A recent merge by that person in the same repository provides evidence
of their role. Record the actual scope decision separately.

When an existing PR is blocked, try its regression cases against a minimal
experiment on current main. Track the two revisions separately. For a pipeline,
check intermediate bytes as well as the final output. Two broken transformations
can cancel each other out.

## Choose the repository

| What you can reproduce | Where to start |
| --- | --- |
| Wrong output, exit status or Windows behavior in an upstream command | The implementing [uutils project](https://uutils.org/). Check its own contributor guide. |
| Fixed upstream, broken in Microsoft's pinned revision | Compare the fix with the [pinned dependencies](https://github.com/microsoft/coreutils/tree/main/deps). Check for an update in flight before asking for a bump. |
| The pinned command works but is missing from the package | Search [Microsoft's issues and PRs](https://github.com/microsoft/coreutils/issues). Ask about that command individually. |
| No upstream equivalent exists | Check the scope of related uutils projects. A Windows-native feature can start with a Microsoft feature request when there is evidence of demand. |
| Only the Windows launcher, installer, aliases or DOS compatibility path fails | [microsoft/coreutils](https://github.com/microsoft/coreutils/blob/main/CONTRIBUTING.md) accepts direct bug fixes. |

Search open **and closed** discussions, linked PRs and assignments. Reuse the
existing thread. Discuss non-trivial upstream changes first. Microsoft makes
[individual inclusion decisions](https://github.com/microsoft/coreutils/issues/56#issuecomment-4662921308).
Apply the [maintainer check](validation-gates.md#who-wants-the-change) separately
in both projects. Even the author of a merged Windows port may be an external
requester in Microsoft's repo. Check the [intentional exclusions](https://github.com/microsoft/coreutils#intentionally-dropped)
before proposing a packaging change.

## Learn the review style from merged changes

| Change | What to take from the review |
| --- | --- |
| [coreutils #15701](https://github.com/uutils/coreutils/pull/15701) | A concrete Windows symlink failure, a narrow path conversion and [functional coverage requested in review](https://github.com/uutils/coreutils/pull/15701#issuecomment-6373469089). Exercise the command, even when a helper has a unit test. |
| [coreutils #12077](https://github.com/uutils/coreutils/pull/12077) and [#12083](https://github.com/uutils/coreutils/pull/12083) | Windows support for `tty` landed first. Reporting an MSYS2 terminal path came separately, retaining a fallback when the name is unavailable. |
| [util-linux #75](https://github.com/uutils/util-linux/pull/75) | Review corrected how `rev --zero` handled records. Put an example with actual separator bytes in the test. |
| [Microsoft #37](https://github.com/microsoft/coreutils/pull/37/files) | Enabling `paste` touched the manifest, lockfile and README. The [conflicts table](https://github.com/microsoft/coreutils/pull/37#discussion_r3350729546) lists collisions only. |
| [Microsoft #150](https://github.com/microsoft/coreutils/pull/150) | A contributor fixed `find /` dispatch in the Windows wrapper. Review narrowed the condition and preserved DOS `/?` handling. Test both interpretations. |

### Before sending upstream

Read [the shared review guide](https://uutils.org/reviews/) and the target's
current rules. For [uutils/coreutils](https://github.com/uutils/coreutils),
read [AGENTS.md](https://github.com/uutils/coreutils/blob/main/AGENTS.md),
[CONTRIBUTING.md](https://github.com/uutils/coreutils/blob/main/CONTRIBUTING.md)
and [DEVELOPMENT.md](https://github.com/uutils/coreutils/blob/main/DEVELOPMENT.md).

- Use manuals and black-box runs for comparison. Never read, copy, derive
  from or link GNU implementation code. Write original Rust and fixtures.
- Capture the inputs, OS, version, stdout, stderr and exit code. Add the
  smallest regression test that fails before the fix and passes afterward.
  In coreutils, look in `tests/by-util/test_<utility>.rs` and `src/uu/<utility>`.
  Check help, English locale strings and docs when behavior changes.
- Keep commits atomic. Name the component and observable result. A title like
  `ln: preserve Windows path separators in symlink targets` is easy to scan.
  State the failure and what changed. Use `Closes #N` only for a complete fix.
- **The human contributor reads the diff and writes the issue, PR description
  and review replies in their own words** for uutils/coreutils,
  [findutils](https://github.com/uutils/findutils/blob/main/AGENTS.md) and
  [diffutils](https://github.com/uutils/diffutils/blob/main/AGENTS.md). Assistance with
  code is allowed. Follow [public voice](public-voice.md) for disclosure and
  approval. Never attest to testing or review someone else has to perform.

Example checks from a coreutils checkout for a Windows `ln` change. Use the
actual utility and feature set. Confirm the filter ran the intended cases.

```sh
cargo test --features windows test_ln
cargo fmt --all -- --check
cargo clippy --features windows --all-targets -- -D warnings
git diff --check
```

Run Windows behavior tests on Windows. A feature flag does not change the
host OS. Check the project's CI matrix for other affected targets. Inspect
failed logs before requesting a rerun. Update the same PR and check inline
threads as well as top-level reviews. See [review follow-up](review-followup.md).

## Document the command

[Microsoft's command reference](https://learn.microsoft.com/en-us/windows/core-utils/commands)
expects `--help` for every command. Try both `coreutils.exe <name> --help`
and `coreutils.exe --help <name>` on Windows. Verify that help exits successfully
without consuming input or changing state. Run the examples through the same
shell a reader will use.

- For an existing uutils command, check its [English messages](https://github.com/uutils/coreutils/blob/main/src/uu/paste/locales/en-US.ftl)
  and argument definitions. [uudoc](https://github.com/uutils/coreutils/blob/main/src/bin/uudoc.rs)
  generates manual pages and the documentation book from upstream commands.
- For a Windows-only command, put usage in the CLI itself. Document Windows
  differences and a working example in the README. Cover input, output,
  errors and any behavior that could replace or delete data.
- Check the [Microsoft Learn source](https://github.com/MicrosoftDocs/windows-dev-docs/blob/docs/hub/core-utils/commands.md)
  separately when the command ships. Link to the documentation for the
  implementation people actually receive.

## Test the installer

Use a disposable native Windows runner with no existing installation. Start
with Microsoft's [public build configuration](https://github.com/microsoft/coreutils/blob/main/build.ps1)
and [installer script](https://github.com/microsoft/coreutils/blob/main/coreutils.iss).
Pin the compiler and published baseline installers by SHA-256. Keep unsigned
test installers on the runner. Do not distribute them as Microsoft releases.

1. Check the OS architecture and the executable's PE machine type. Build a
   release from the reviewed patch. Record the base and all dependency pins.
2. Install into a clean environment with PATH integration. Compare the installed
   executable to the build. Confirm that the installer created the command links.
3. Launch fresh CMD and PowerShell processes outside the source tree using the
   persisted machine and user PATH. Check command resolution and the operator's
   original example. Verify profile integration if selected. A noninteractive
   shell does not exercise interactive PSReadLine editing.
4. Uninstall and check the application directory, registry entries, PATH and
   profile against their previous state.
5. Install the published baseline. Confirm the gap. Install the candidate over
   it and repeat the checks, including duplicate links or profile sections,
   then uninstall again.

The [clipboard workflow](https://github.com/omribz156/oss-windows-lab/blob/main/.github/workflows/pbpaste.yml)
and [installer test](https://github.com/omribz156/oss-windows-lab/blob/main/tests/test_installer.py)
are a worked example. Adapt the command names, baseline and smoke checks for
other ports. Keep private fixtures, raw logs and credentials off public runners.

## Match the PR to the test

For a Git patch generated with `git diff --binary`, compare from the same
base and with identical diff settings. Run from the clean proposal checkout.
Set `BASE` to the parent of the change and `PATCH` to the exact file from
the tested lab commit. For stacked changes, check each patch in order.

```sh
test -z "$(git status --porcelain)" &&
git diff --check "$BASE" HEAD &&
git diff --binary "$BASE" HEAD | cmp - "$PATCH"
```

Check the run's commit SHA, inputs, selected test counts and job conclusions.
Recheck the target and competing PRs before publishing. A changed patch or
base needs fresh evidence. Follow the project's human authorship rules.
Keep the patch, draft and review links together. Check scope and required
personal input separately. Lab access alone does not authorize upstream posts.

## Prove the handoff

**Example — a shipped grep fix.** [uutils/grep #11](https://github.com/uutils/grep/pull/11)
made a quiet match succeed even after a file error. [Microsoft #174](https://github.com/microsoft/coreutils/pull/174/files)
advanced the grep dependency to a revision containing the fix.
[Release 2026.9.3](https://github.com/microsoft/coreutils/releases/tag/v2026.9.3)
selects `grep` and [WinGet points to the release installers](https://github.com/microsoft/winget-pkgs/blob/master/manifests/m/Microsoft/Coreutils/2026.9.3/Microsoft.Coreutils.installer.yaml).

Reproduce the source check in a fresh clone. Use full history for ancestry.
Replace the tag, dependency, merged commit and test when tracing another fix.

```sh
git clone --branch v2026.9.3 https://github.com/microsoft/coreutils.git
cd coreutils
git merge-base --is-ancestor 3c8c8672a48ce22b5f321143abfa53944de8a18e HEAD
git submodule update --init deps/grep
git ls-tree HEAD deps/grep
git -C deps/grep merge-base --is-ancestor 191085c9f08598bf27f3353f17f4c6563f3f8249 HEAD
git grep 'package = "uu_grep"' HEAD -- Cargo.toml
cd deps/grep
cargo test --locked --test test_grep quiet_match_overrides_file_error -- --exact
```

The first ancestry check tests Microsoft's merge against the release. The
second tests the upstream merge against the pin. Each exits 0 for an ancestor
and 1 otherwise. A missing object is inconclusive. For a rebased
fork or cherry-pick, inspect the pinned code and run the regression there.
For a downstream merge, also check that the release tag contains that merge.

**Counterexample — a pin alone proves too little.** [findutils #704](https://github.com/uutils/findutils/pull/704)
made `locate` and `updatedb` work on Windows. The same Microsoft release
contains that commit in its findutils dependency, but [build.rs](https://github.com/microsoft/coreutils/blob/v2026.9.3/build.rs#L55-L58)
registers only `find` and `xargs` from it.

## Check the Microsoft build and release

For a repeatable native check, see the [Windows lab workflow](https://github.com/omribz156/oss-windows-lab/blob/main/.github/workflows/windows.yml).
Run a reviewed patch against a pinned base on an isolated Windows host.
Keep the test harness separate from the upstream diff. Use PowerShell and
CMD to check the actual executable, output and exit codes. For terminal
detection, test both redirected input and a fresh Windows console.

[Standard GitHub-hosted runners in public repos](https://docs.github.com/en/billing/concepts/product-billing/github-actions)
are free. Review the patch, test inputs and anything the logs might print
before publishing. Use manual dispatch, read-only permissions, pinned
dependencies and no secrets. Keep personal machines off public runner pools.
For private changes or desktop behavior, use a disposable Windows VM.

1. Use a fresh checkout of the target Microsoft branch and run
   `git submodule update --init --recursive`. Record `git submodule status`.
   Inspect `.gitmodules` because the coreutils dependency is a Microsoft fork.
2. Check `Cargo.toml`, `build.rs`, `src/main.rs` and `src/manager.rs`.
   For an existing utility, follow the neighboring dependency entries.
   Let Cargo update the lockfile, inspect the diff and avoid unrelated upgrades.
   Update stale exclusions. Keep generated command maps out of the patch.
3. On Windows with Rust and the MSVC build tools, start with
   `cargo build --locked --target x86_64-pc-windows-msvc`. Run the resulting
   binary by full path. Check ARM64 separately when affected. The complete
   [build script](https://github.com/microsoft/coreutils/blob/main/build.ps1)
   also builds installers. A CLA check alone proves nothing about the build.
4. Check `--list`, invoke the utility through the executable, then check the
   installed command link, CMD and PowerShell. Include a redirected stream,
   errors and a conflicting shell name where applicable. Record missing checks.
5. Verify [the release](https://github.com/microsoft/coreutils/releases),
   [WinGet manifest](https://github.com/microsoft/winget-pkgs/tree/master/manifests/m/Microsoft/Coreutils)
   and installed version separately. Microsoft's [developer setup](https://github.com/microsoft/WindowsDeveloperConfig/tree/main/windows-dev-config)
   can install the package. That does not imply a default Windows installation.

For the grep example, run this in PowerShell with a verified installation.
Adjust the path for a custom install. The [installer](https://github.com/microsoft/coreutils/blob/v2026.9.3/coreutils.iss#L85-L89)
puts the multi-call executable one directory above the command links on PATH.
The missing input must precede the matching input. Capture each exit code
immediately. Explicitly invoking the executable avoids aliases.

```powershell
winget list --id Microsoft.Coreutils --exact
$exe = Join-Path $env:ProgramFiles 'coreutils\coreutils.exe'
if (!(Test-Path -LiteralPath $exe)) { throw 'Check the Coreutils install directory' }
& $exe --version
$utilities = @(& $exe --list)
if ($LASTEXITCODE -ne 0 -or 'grep' -cnotin $utilities) { throw 'grep missing' }
$missing = Join-Path ([IO.Path]::GetTempPath()) ([guid]::NewGuid().ToString())
'abcd' | & $exe grep -q abc $missing -
$match = $LASTEXITCODE
'abcd' | & $exe grep -q zzz $missing -
$miss = $LASTEXITCODE
if ($match -ne 0 -or $miss -ne 2) { throw "Unexpected grep status $match / $miss" }
```

Keep one private [work slice](../templates/work-slice.md) per change. Record
the upstream merge, downstream pin, enabled command, Microsoft PR, tag,
WinGet version and Windows smoke result. Mark each as verified, pending or
inapplicable with evidence. Stop at the last verified step when reporting impact.
