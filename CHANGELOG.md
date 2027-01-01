# Changelog

All notable changes to xberg-io/actions are documented in this file.

## [Unreleased]

## [1.59.0] - 2027-01-01

### Removed

- `publish-zig`: multi-platform packages no longer bundle an Intel macOS (`osx-x64`) library. A staged `osx-x64`
  directory is left out with a warning; the generated `build.zig` already panicked for that target.

## [1.58.1] - 2026-12-28

### Fixed

- `guard-comments`: skip comments by organization members and bots.
- `publish-zig`: preserve versioned Linux shared libraries in multi-platform Zig packages.

## [1.58.0] - 2026-12-27

### Added

- `guard-comments`: takes the command out of a comment that tells the reader to download a script and run it, and keeps
  the rest. An issue with such a command loses its text and is closed and locked. The rules, their actions and the
  allowed addresses are in one data file.

### Fixed

- `reusable-validate-pr.yml`: the title check updates only a comment of `github-actions[bot]`. Before, it took any
  comment that held its hidden marker for its own, tried to edit that one, and did not post the title advice. The
  commit check prints each offending commit title on one line, as text. Before, GitHub could run a part of a title as
  a workflow command.
- `reusable-validate-issues.yml`: the title check updates only a comment of `github-actions[bot]`. Before, a comment
  by anyone that held the hidden marker kept the title advice from being posted.
- `reusable-actions-bump.yml`: a pull request from a fork no longer counts as the open update. Before, a fork's pull
  request from a branch named `ci/actions-bump` kept the workflow from opening its own.

## [1.57.1] - 2026-12-26

### Fixed

- `build-python-sdist`: the build fails, naming each package, when the `Cargo.lock` of the sdist pins a registry
  version that the workspace `Cargo.lock` does not. Before, an sdist could ship versions the workspace never tested.

## [1.57.0] - 2026-12-25

### Changed

- `reusable-validate.yml`: the `poly-version` default is `auto`, which installs the poly the caller's `mise.toml`
  pins when that is 0.40.0 or newer, v0.36.1 as before for an older pin, and v0.40.0 without a pin. An explicit
  version or `""` (latest) behaves as before.
- `reusable-validate.yml`: `setup-ruby` is no longer needed to lint Ruby on poly 0.39.0 or newer, which runs rbcop
  in-process. It still serves the `steep` project check.

## [1.56.0] - 2026-12-25

### Added

- `build-node-napi` has a `frozen-lockfile` input. The default `false` keeps the current behavior.

### Changed

- `publish-zig` keeps a release asset that is already uploaded unless `update-existing` is `true`, and reports the
  hashes of the kept asset. It replaced the asset on every rerun before.
- `build-python-wheels` installs cibuildwheel and its default before-build tools from hash-locked requirement files.
  A caller that sets `cibw-before-build-*` keeps its own command.

### Fixed

- `publish-zig` updates the hash in the release notes when the asset at the same URL is replaced, and fails instead of
  overwriting the notes when the release cannot be read.
- `build-python-sdist` keeps the workspace's locked dependency versions, and fails when they cannot be resolved.
- `publish-maven` fails a dry run when `mvn verify` fails, and passes the `-D` properties of `extra-args` to it. The
  dry run gets neither the Maven Central credentials nor the settings entry of `server-id`,
  and a deploy goal bound to `verify` writes to a temporary directory.
- `build-rust-ffi` fails when the built library is missing, and finds it in the workspace target directory when
  `manifest-path` names a workspace member.

## [1.55.0] - 2026-12-23

### Changed

- `setup-mise` installs mise 2026.12.16. It removes the `env.mise.*` directives, the `value`/`values` keys of
  `_.file`, `_.path` and `_.source`, and the `shorthands_file` setting (deprecated, removed in 2026.12.0).

## [1.54.8] - 2026-12-22

### Fixed

- `verify-install` with `regenerate: true` runs `alef test-apps generate`; alef 1.0 removed `alef e2e generate --registry`.

## [1.54.7] - 2026-12-21

### Fixed

- `publish-maven-gradle` prints Gradle's output when the version check cannot read a version. It discarded that
  output, so a failed release gave no cause.

## [1.54.6] - 2026-12-12

### Fixed

- `publish-npm` refuses to move a dist-tag onto an older version. Re-dispatching an older release repointed `latest`
  at it, so a fresh install got the older package while the newer one still existed; the action now reads the
  registry's current target and fails before the first publish unless `allow-downgrade` is set (#150).

## [1.54.5] - 2026-12-12

### Fixed

- `stage-java-natives` stages versioned shared libraries (`*.so.*`), so a versioned soname such as
  `libonnxruntime.so.1` reaches the jar instead of being silently dropped. A file matched by two globs is staged once,
  and the one-library-per-classifier check is unchanged (#148).
- The `publish-pypi-tools` test reads the uv version the publisher installs from `mise.toml` instead of hardcoding
  0.13.9, so a toolchain baseline bump no longer turns main red (#151).

## [1.54.4] - 2026-12-11

### Fixed

- `setup-elixir` no longer offers `https://cdn.hex.pm` as a mirror. The hostname stopped resolving (NXDOMAIN from
  both 8.8.8.8 and 1.1.1.1) on 2026-12-11, and `erlef/setup-beam` aborts the OTP/Elixir build-index fetch on the
  network error instead of falling through to the next mirror, so every Elixir job failed even though
  `https://builds.hex.pm` was healthy.

## [1.54.3] - 2026-12-09

### Fixed

- `build-go-ffi` rewrites an MSVC `.lib` with `strip_coff_bitcode.py` directly instead of routing it through
  `bash`. On a Windows runner `bash` can resolve to the WSL launcher, which is not installed, so the strip step
  printed the UTF-16 WSL help text and failed every Windows Go FFI build; the COFF rewriter needs neither a shell
  nor a Unix toolchain.

## [1.54.2] - 2026-12-09

### Fixed

- `build-rust-ffi` with `require-static` and `build-go-ffi` run cargo with `CARGO_TERM_COLOR=never` when they capture the
  `native-static-libs` note. A caller that set `CARGO_TERM_COLOR=always` got color codes in `native-static-libs.txt`,
  and a Go setup tool that copied the file failed to build. Other cargo steps keep the caller's color setting.

## [1.54.1] - 2026-12-05

### Fixed

- `build-go-ffi` strips LLVM LTO sections from the packaged static archive. Go's cgo validator
  rejects an archive that carries them, and a Rust staticlib embeds precompiled `std`'s bitcode
  even with LTO off. Windows `.lib` archives are rewritten in place; Mach-O and ELF archives use
  `llvm-objcopy`/`objcopy`, and the action installs `llvm-tools-preview` through `rustup` when the
  host has neither (macOS runners ship no `llvm-objcopy`). The archive is verified before it is
  packaged.

## [1.54.0] - 2026-12-04

### Removed

- **Breaking for `@v1` consumers:** Intel macOS (`x86_64-apple-darwin`) is no longer supported; Microsoft's last
  x86_64 macOS ONNX Runtime is 1.23.2 and the org moves to ORT 1.24 or later. Apple Silicon is unchanged.
  - `setup-onnx-runtime` fails with an error on an Intel macOS runner or `arch-id: x64` instead of silently
    staging 1.23.2; the 1.23.2 override and pins are gone.
  - `build-swift-artifactbundle` and `reusable-swift-release-prepare` no longer build the macOS x86_64 library or
    emit the `x86_64-apple-macosx` variant. `include-macos-x86_64` now defaults to `"false"`, and `"true"` (or an
    `x86_64-apple-darwin` entry in `targets`) fails with an error. The Intel iOS simulator is unchanged.
  - `install-alef`, `ensure-gh`, `lint-docs` and `setup-android-ndk` fail with an explicit error on an Intel macOS
    host. `setup-android-ndk` keeps the `darwin-x86_64` NDK prebuilt as a fallback on arm64 hosts.
  - `publish-zig` keeps the `osx-x64` mapping, but the generated `build.zig` panics for `.macos` on `.x86_64`.

## [1.53.1] - 2026-12-03

### Fixed

- `publish-nuget` asks nuget.org's flat-container index whether each package version already exists and skips
  it before uploading. `--skip-duplicate` still uploads the whole package before the server answers 409, and a
  75 MB runtime package outlived dotnet's 300 s timeout on that upload, so re-running a release failed on a
  version it had already published and re-sent the same bytes on every retry. Any lookup failure falls back to
  the push, whose duplicate handling and version pre-flight keep it safe.

## [1.53.0] - 2026-11-29

### Fixed

- `setup-onnx-runtime-gpu` stages ONNX Runtime from the `Microsoft.ML.OnnxRuntime.Gpu.Linux` NuGet package, else the
  `onnxruntime-gpu` PyPI wheel, each checked against the SHA-256 pin in `scripts/checksums.sha256` (1.32.0 is pinned).
  github.com/microsoft/onnxruntime release downloads have returned 404 since 2026-11-18, which broke every run; a
  version without both pins now fails before any download. Only `linux-x64-gpu` is accepted, the one platform the
  NuGet package ships, and 1.32.0 is a CUDA 13 build that needs CUDA 13 libraries, cuDNN 9 and a CUDA 13 driver.
  1.24.4 is pinned too, a CUDA 12 build (`libcudart.so.12`, cuDNN 9). Every other version, including the 1.24.2 that
  existing GPU callers pass (1.24.2 has no `onnxruntime-gpu` PyPI wheel), now fails: move to 1.24.4 to stay on CUDA 12
  or to 1.32.0 for CUDA 13, and update any hardcoded `onnxruntime-linux-x64-gpu-<version>` path to match.
- `setup-onnx-runtime` and `setup-onnx-runtime-gpu` bound each download instead of hanging until the job timeout: curl
  connects within 30 s, each attempt ends after 900 s and no retry starts after 900 s, so a stalled source gives up
  (and falls back to PyPI) within about 30 minutes. On Windows `Invoke-WebRequest` connects within 30 s and fails
  after 300 s without data. On Windows a NuGet package without `onnxruntime.dll` and `onnxruntime.lib` for the runner
  architecture fails before anything is cached.
- `setup-onnx-runtime` stages ONNX Runtime from the `Microsoft.ML.OnnxRuntime` NuGet package, else the `onnxruntime`
  PyPI wheel on Linux and macOS, each checked against the SHA-256 pin in `scripts/checksums.sha256`, instead of the
  github.com/microsoft/onnxruntime archives that return 404. Windows uses NuGet alone, since the wheel has no
  `onnxruntime.lib` import library. A version without its pins fails before any download.
- `setup-onnx-runtime` on Linux points `ORT_DYLIB_PATH` at `libonnxruntime.so` and fails when it is missing, instead
  of the first `libonnxruntime*.so*` match, which could be `libonnxruntime_providers_shared.so`.

### Changed

- `setup-onnx-runtime`'s `ort-version` is optional and defaults to 1.32.0, the version pinned for every platform.
  macOS x64 stages pinned 1.23.2, the last release Microsoft built for x86_64 macOS, instead of Homebrew's unpinned
  `onnxruntime`. The cache key moves to `onnx-v3` so trees extracted from the old archives are not restored.

## [1.52.2] - 2026-11-26

### Fixed

- `setup-mise`'s `install-tools.sh` reads the runner architecture from `RUNNER_ARCH` before `uname -m`. Git Bash on a
  Windows arm64 runner is an emulated x64 build, so the platform resolved to windows-x64 while mise installed for
  windows-arm64, and setup-rust's cargo-llvm-cov skip from 1.52.1 never applied there.

## [1.52.1] - 2026-11-26

### Fixed

- `setup-rust` skips cargo-llvm-cov with a warning, instead of failing the job, on a runner platform its mise lock has
  no entry for (windows-arm64 and macos-x64 release builds failed with mise's "No lockfile URL found ... (--locked
  mode)"). `setup-mise`'s `install-tools.sh` gains the opt-in `INSTALL_TOOLS_SKIP_UNLOCKED_PLATFORM=true` for this;
  a version no lock pins, or any other install failure, still fails.

### Changed

- `reusable-binstall-verify.yml` uses `cargo-bins/cargo-binstall@v1.28.0`.

## [1.52.0] - 2026-11-23

### Added

- `reusable-validate.yml` takes an optional `poly-workspace-timeout-secs` input, exported to `poly lint` as
  `POLY_HOOK_WORKSPACE_TIMEOUT`, so a workspace whose cold clippy build exceeds poly's 1800s default can raise the limit.

## [1.51.0] - 2026-11-19

### Changed

- `publish-crates` in dry-run mode runs one multi-package `cargo publish --dry-run --allow-dirty -p a -p b ...` over the
  whole publish set instead of one dry run per crate, so the verification build resolves unpublished workspace
  siblings locally rather than failing against crates.io. Real publishing stays per crate.

### Fixed

- `install-system-deps` keys its Windows libheif/vcpkg and Tesseract caches on the runner image (`ImageOS`) and the
  MSVC toolset major.minor, in the key and every `restore-keys` prefix. A cache built by one toolset was restored on
  another and failed to link (undefined `__std_rotate`); `ImageVersion` is not used because it changes weekly.

## [1.50.1] - 2026-11-19

### Changed

- `reusable-validate.yml` installs poly 0.36.1 by default (was 0.36.0). clang-format no longer claims JSON, JavaScript,
  Java, C# or protobuf files unless `[tools.clang-format] files` names them, and catalog tools honour their
  `files`/`exclude` settings, so a caller's `poly fmt` dry run stops reporting files its config excludes.
- Tooling follows the toolchains baseline v1.21.0: poly 0.36.1.

## [1.50.0] - 2026-11-19

### Changed

- `reusable-validate.yml` installs poly 0.36.0 by default (was 0.34.2) through `polylint/polylint@v0`, where the
  Action and its releases moved, and sets `POLY_TRUST=1` on its job: poly 0.36 ignores config keys that run programs
  (`[hooks]` jobs, `[tools]` overrides) in a repository nobody trusted, and a caller cannot set that env itself.
- Tooling follows the toolchains baseline v1.20.0: poly 0.36.0 with the v2 `poly.toml`, uv 0.13.9, node 26.13.1,
  pnpm 12.21.0, zig 0.17.1 and helm 4.3.2.

## [1.49.1] - 2026-11-19

### Fixed

- `require-job-results` loads again. Its `needs` input description held a `${{ }}` expression, which GitHub evaluates
  when it loads the action, where `needs` does not exist, so every job using the action failed before its first step.

## [1.49.0] - 2026-11-16

### Added

- `require-job-results` action: fails a publish job, naming its channel, when a job in its `needs` did not finish
  `success` (or `success`/`skipped` for `succeeded-or-skipped`). A publish job whose `if:` requires a matrix build to
  succeed is skipped when one leg fails, and a skipped job records no failure, so a channel could drop out of a
  release unnoticed. Gate the job on whether the channel is wanted and run this as its first step instead.
- `publish-scoop-manifests`: `commit: 'true'` commits the rendered manifests and pushes them, rebasing and retrying when
  another release pushed to the bucket first; new `committed` output. Callers ran this step inline, guarded by
  `git diff --quiet bucket/`, which ignores untracked files, so an app's first manifest was never committed (xberg was
  never added to the bucket). The action stages before comparing.
- `check-registry`: `required-files` (pypi only) lists filename globs that must each match a file of the version. A
  version PyPI holds only part of (xberg 1.3.9 has no Windows wheel and no sdist) then reports `exists=false`, so a
  caller that gates its build on `exists` rebuilds and `publish-pypi` uploads the missing files instead of the release
  staying incomplete.

### Fixed

- `publish-pypi` names the cause when PyPI rejects an upload with `400 Project size too large` and no
  `fallback-index-url` is set: the error says the project is over its total size limit and that a maintainer must
  request a size increase or delete old files. The step still fails.
- `publish-pypi` leaves files already on the registry out of the upload when a version is partially published.
  `uv publish --check-url` skips a same-name file only when its hash matches, and a rebuilt wheel rarely does, so
  completing a partial release failed on the files that were already there.
- `check-registry` normalises `assets` before handing it to alef: commas and newlines both separate names, and
  surrounding whitespace and empty entries are dropped. alef splits on commas only and compares names exactly, so the
  trailing newline of an `assets: |` block made the last asset unmatchable and a complete release always read as
  missing (xberg's CLI assets were rebuilt on every re-run).

## [1.48.3] - 2026-11-16

### Fixed

- `setup-rust` leaves sccache off on Windows when `use-sccache` is `true` (the default). sccache spawns rustc with
  the full command line, which exceeds the Windows limit (os error 206) for crates with many dependencies under
  Cargo 1.100's `build/<pkg>/<hash>/out` layout; without a wrapper cargo falls back to an argfile. The new value
  `force` keeps sccache on Windows.
- `build-swift-package` finds the swift-bridge output under Cargo 1.100's `build/<crate>/<hash>/out` layout as well as
  the older `build/<crate>-<hash>/out`, choosing the directory that holds `SwiftBridgeCore.h`. Under Rust 1.100 the
  lookup found nothing and failed the job after a full build.
- `reusable-validate.yml` installs the adrlint entry the caller's `mise.toml` declares (`github:polylint/adrlint` or
  the old `github:Goldziher/adrlint`), and `github:polylint/adrlint` when it declares neither, so a caller pinned to
  adrlint's new home no longer fails at setup.

## [1.48.2] - 2026-11-13

### Changed

- Use Rust 1.100.0 for the C#, Elixir, and Java musl builders and the Node GNU arm64 acceptance workflow.

## [1.48.1] - 2026-11-11

### Fixed

- `setup-rust` installs protoc from the official prebuilt release zip (29.3, matching the runner OS and architecture)
  when the package manager fails or leaves `protoc` off `PATH` on Linux and macOS, as it already did on Windows. A
  runner whose apt mirrors cannot be resolved no longer fails every job that sets up Rust.

## [1.48.0] - 2026-11-10

### Changed

- `reusable-validate` installs poly 0.34.2 by default (was 0.32.1) from `Goldziher/polylint@v0`, the repository's new
  name. Its format step runs `poly fmt .` and then `git diff --exit-code`: poly 0.33 made the dry run the default and
  rejects `--check`, and a caller pinning an older `poly-version` gets a rewrite instead, which the diff still fails.
- This repository follows toolchains v1.17.0: poly 0.34.2, uv 0.13.7, pnpm 12.18.0 and cargo-zigbuild 0.24.1. The
  `lint` task's format check drops `--check` for the same reason.
- Hook sources are pinned in `poly.lock`, written by `poly lock`; poly 0.34 no longer reads `poly-hooks.lock`.

## [1.47.0] - 2026-11-08

### Added

- `reusable-cli-release`: optional `binary-aliases` input ships extra names for the CLI binary in every archive: a
  copy of the binary in the `.tar.gz` legs and of the `.exe` in the Windows `.zip`. A crate that declares a second
  `[[bin]]` for the same program (html-to-markdown's `h2m`) needs it, or `cargo binstall` cannot find that binary in the
  archive and falls back to compiling from source.

## [1.46.2] - 2026-11-06

### Fixed

- `homebrew-build-bottles`: Linux bottles build with the latest Homebrew and `homebrew/core` at HEAD instead of
  Homebrew 6.0.12 and core as of July 2026, whose `rust` is 1.97.1. Formulas that need a newer rustc failed both Linux
  legs (crawlberg v1.13.0 requires rustc 1.99). The 6.0.13 `--build-bottle` regression the pin dodged could not be
  reproduced, and a full crawlberg 1.13.0 Linux bottle builds on Homebrew 7.0.12.
  `LINUX_BREW_PIN` still pins a brew tag, with core pinned to its date.

## [1.46.1] - 2026-11-06

### Fixed

- `publish-packagist`: polls `repo.packagist.org/p2/<package>.json` for the released version instead of
  `packagist.org/packages/<package>.json`, which the CDN caches for 12 hours. A new tag never showed up there within the
  poll window, so the job failed after Packagist had already published the version (liter-llm 2.7.0).

## [1.46.0] - 2026-11-06

### Changed

- `homebrew-build-bottles`: macOS bottles are retagged to the new `bottle-floor` input (default `sequoia`), so a bottle
  built on macos-26 installs on macOS 15 and later instead of macOS 26 only. macOS 15 is the oldest macOS Apple still
  supports and the minimum for every macOS artifact. Homebrew uses a bottle tagged for the host macOS or an older one,
  and `brew bottle` always tags with the host. The tarball name and the JSON manifest both carry the floor tag; Linux
  tags are unchanged. The build fails if any Mach-O in the bottle has an `LC_BUILD_VERSION` minos newer than the floor,
  so formulas that compile must set `MACOSX_DEPLOYMENT_TARGET=15.0`.

## [1.45.2] - 2026-11-05

### Fixed

- `setup-rust`: the lint-support probes compile into a temporary directory instead of writing `rust_out` into the
  caller's checkout, which made `prepare-swift-release` refuse the tree as dirty.

## [1.45.1] - 2026-11-05

### Changed

- `reusable-validate.yml`: `go-version` defaults to `1.27` and `golangci-lint-version` to `v2.15.0`. Modules now declare
  `go 1.27`, which auto-downloads Go 1.27, and the old default golangci-lint v2.12.2 (built with Go 1.26) failed typecheck on
  its standard library.

## [1.45.0] - 2026-11-04

### Added

- `reusable-cli-release.yml` takes `macos-deployment-target` (e.g. `26.0`) and exports it as
  `MACOSX_DEPLOYMENT_TARGET` on the macOS build legs only. A caller's workflow-level `env` never reaches a reusable
  workflow, so CLI binaries were built for rustc's default floor (11.0 arm64, 10.12 x86_64). Empty keeps that
  default; a value that is not `<major>.<minor>` fails the build.

## [1.44.0] - 2026-11-04

### Added

- `reusable-swift-release-prepare.yml` and the `prepare-swift-release` action give every Swift-shipping repository
  the same two-step release: prepare on `main` (build the bundle once, pin its checksum with alef, push the pin
  commit and the tag in one non-forced atomic push, attach the exact ZIP and receipt to a draft release), then
  Publish Release on the tag. The pin may change only the root `Package.swift` checksum value, Apple deployment
  targets come from its `platforms`, and a rerun completes a partial run from the same bytes, recognising an
  earlier pin or tag by content and failing when the branch moved or the tag diverges.

## [1.43.0] - 2026-11-04

### Added

- `publish-swift-release` publishes a prepared Swift bundle against a release tag that already pins its
  checksum. It verifies the tagged root `Package.swift`, the exact bundle bytes, any existing release asset and
  the legacy `release/swift/<version>` branch before mutating anything, uploads only a missing asset, creates
  the branch create-only at the tagged commit and never moves the tag, replacing the per-repository jobs that
  force-moved the core tag after publication had started.
- `build-swift-artifactbundle` writes a preparation receipt beside the ZIP when `receipt-version` is set,
  binding it to the repository, HEAD, version and digest so alef's version sync can pin the checksum before
  tagging.

### Changed

- Python 3.11 is now the minimum supported version; Python 3.10 reached end of life.

## [1.42.1] - 2026-10-31

### Fixed

- Accept breaking-change markers in scoped and unscoped conventional PR titles.
- Use the locked Actions UV pin when publishing Python artifacts without a source checkout.

## [1.42.0] - 2026-10-31

### Added

- `reusable-pubdev-publish.yml` runs the pub.dev publish job copied across the org: a tag-ref guard, then the
  package from an artifact (`artifact-name`, optionally from another run with `run-id`) or from a git checkout of
  `ref`, then `publish-pub` over OIDC. A downloaded package must hold `pubspec.yaml`, and with
  `require-native-libraries` a native library. `expected-version` defaults to the tag, so a stale pubspec fails
  instead of skipping as already published. The caller grants `contents: read`, `id-token: write` and
  `actions: read`.
- `reusable-plugin-release.yml` runs the plugin artifact job copied across the org: `setup-ai-rulez`, the public
  skill check, `package-ai-rulez-plugin`, a deterministic `<product>-plugins-<tag>.tar.gz` with its checksum, and
  `upload-release-assets`. The tag is required; `ref`, `product` (default the repository name), the version sync and
  public skill scripts, the config directory, the Cursor marketplace, `clobber` and an optional `provenance-script`
  bundled as `source-provenance.json` are inputs. The caller grants `contents: write` and keeps its triggers and
  concurrency.
- `reusable-actions-bump.yml` moves every `uses:` ref in `.github`, each tracked `action.yml` and `action.yaml` and
  the `paths` input to its latest major version with `gau --update --latest-tag --pin-style major --validate`. When
  that changes a file it runs actionlint on the changed workflows, commits with `commit-message`, and pushes to the
  default branch (`mode: push`) or opens or refreshes a pull request from `ci/actions-bump` (`mode: pr`, the
  default). A caller whose `mise.toml` does not declare gau or actionlint gets this repository's pins. Callers own
  the schedule and concurrency. With the `app-id` and `app-private-key` secrets it pushes and opens the pull request
  with a GitHub App token scoped to the caller; without them it uses `GITHUB_TOKEN` and fails before pushing a bump
  that changes a workflow, since GitHub rejects that push.
- `reusable-validate.yml` takes `lint-action-pins: true` to run `gau --lint-pins` over `.github` and each tracked
  `action.yml` and `action.yaml`, honouring the caller's `.gh-actions-updater.toml`, and fails when it scans no
  file. It needs gh-actions-updater 0.4.0 or newer in the caller's `mise.toml`.
- `actions-bump.yml` runs the bump here weekly in `pr` mode with the `BOT_APP_ID` app, and `.gh-actions-updater.toml` lists the upstreams
  with no major tag in `allow_full`.

### Changed

- `setup-ai-rulez` builds a pinned `source-revision` with `mise-tasks/build.sh` when the source has it, and keeps the
  pinned go-task build for revisions that predate ai-rulez's move to mise.

### Fixed

- Every composite reaches its own scripts through `$GITHUB_ACTION_PATH` instead of `${{ github.action_path }}`,
  which expands to the runner host's path and is not mounted inside a `container:` job. The mise fallback root of
  `setup-ai-rulez`, `setup-c-cpp-tools`, `setup-rust` and `publish-helm-chart` and `build-node-napi`'s Cargo adapter
  path move from `env:` into the script for the same reason. A test fails on any composite step that uses the
  expression.
- This repository's own AI-Rulez and toolchain gates run the local composites again, so a change to them is tested
  by its own pull request; `test-reusable-governance.yml` calls the two reusables to prove their wiring.
- The locked-Go container verifier explicitly fails version, executable-path and locked-mode mismatches under
  Bash 3.2, which does not apply `errexit` to failed `[[ ... ]]` comparisons (#118).
- The reusable-governance test workflow runs after `.ai-rulez/**` changes and supports manual validation of
  current main, retaining both required producers and their exposure budgets (#119).

### Tests

- `test-setup-mise.yml` runs a locked Go install inside a `debian:trixie` container on both Linux architectures.
- The test workflows install Python, uv, Node and Ruby through `setup-mise`, build the pure-Rust fixtures on
  `setup-rust`, and run pytest, ruff and actionlint through mise tasks.

## [1.41.0] - 2026-10-31

### Added

- `reusable-ai-rulez-validation.yml` runs the AI-Rulez validation job copied across the org: `setup-ai-rulez`,
  `validate-ai-rulez` and the agent-conventions `context-exposure` gate. `budgets` is required; module directories,
  the expected config count, plugin verification and its scripts, `repo-name`, a mise pre-install and the runner
  are inputs. Triggers and concurrency stay in the caller: the reusable sets no `concurrency`, since a called job's
  block would override the caller's.
- `reusable-toolchain.yml` runs the Toolchain job copied across the org: `check-toolchain` against the baseline,
  then `setup-mise` installing from the lock, on the `runner` input (default `ubuntu-latest`). Triggers and
  concurrency stay in the caller, as for `reusable-ai-rulez-validation.yml`.
- `setup-mise/scripts/install-tools.sh` reads `INSTALL_TOOLS_FALLBACK_ROOT`: a tool without a version that the
  caller's mise config does not declare installs the one version that directory's `mise.toml` selects, without
  the caller's `MISE_ENV` or `MISE_<TOOL>_VERSION`, `--locked` against its `mise.lock`, with a notice, instead of
  failing. The composites below pass this repository's root, whose `mise.toml` follows the toolchains baseline and
  now also declares `helm` and `github:taiki-e/cargo-llvm-cov`. The caller's config-file overrides
  (`MISE_CONFIG_FILE`, `MISE_GLOBAL_CONFIG_FILE`, `MISE_OVERRIDE_CONFIG_FILENAMES`, `MISE_DEFAULT_CONFIG_FILENAME`,
  `MISE_LOCKFILE`, `MISE_CONFIG_DIR`) do not apply there either, and the root is read only when a tool needs it. A
  version that lock lacks, a runner platform its block for that version does not cover, or a short name matching
  more than one of its tools fails with an error.

### Fixed

- `setup-mise/scripts/install-tools.sh` no longer exports `GOROOT` and `GOBIN` for Go. A `GOBIN` inside mise's Go
  install sent every later `go install` there; go finds its root from its own path, as it did under setup-go.
- `setup-mise/scripts/install-tools.sh` trusts the caller's mise config for its own mise calls, through
  `MISE_TRUSTED_CONFIG_PATHS` and without persisting it, so a config with `[env]` or tasks no longer fails as
  untrusted when the job did not run `setup-mise` first. It trusts the config implicitly only on `push`,
  `pull_request`, `schedule`, `workflow_dispatch`, `release`, `merge_group` and `workflow_call` runs and local runs;
  on any other event an untrusted config fails with an error asking the caller to set `MISE_TRUSTED_CONFIG_PATHS`.
- `setup-mise/scripts/install-tools.sh` installs a version matched against a lock with `MISE_LOCKED=1` even when
  the job did not set it, and rejects a tool name outside mise's character set.
- Give the manual Ruby fixture a discoverable Cargo workspace, register its gem build task, and use
  Ruby 4-compatible Magnus bindings.

### Changed

- `setup-mise/scripts/install-tools.sh` notices every `tool=version` install that no lock covers, not only when
  `MISE_LOCKED` is set, since that install skips checksum verification either way.
- Behavior change: `setup-mise/scripts/install-tools.sh` rejects a channel (`latest`, `stable`, `lts`, `nightly`)
  in place of a version, so `setup-zig` no longer takes `version: latest`; pass a release or `master`.
- `publish-helm-chart`, `setup-c-cpp-tools`, `setup-ai-rulez` and `setup-rust` take a `working-directory` input
  (default `.`): the directory whose `mise.toml` and `mise.lock` select the tools they install.
- `publish-helm-chart` installs Helm through mise instead of `azure/setup-helm`. `helm-version` is matched
  against the caller's mise locks. Behavior change: an empty `helm-version` installs the caller's `mise.toml`
  helm, else this repository's pinned helm 4.3.1, instead of the latest release.
- `setup-c-cpp-tools` installs uv (for the clang-format wheel) through mise instead of `astral-sh/setup-uv`: the
  caller's `mise.toml` uv, else this repository's pinned uv 0.13.6, instead of the latest release.
- `setup-ai-rulez` installs uv through mise instead of `astral-sh/setup-uv`, with the same fallback to the pinned
  uv 0.13.6 for a caller whose mise config declares no `uv` or that has no mise config.
- `setup-rust` installs cargo-llvm-cov through mise instead of `taiki-e/install-action`: the caller's
  `mise.toml` version, else this repository's pinned cargo-llvm-cov 0.9.1, instead of the latest release.

## [1.40.0] - 2026-10-31

### Added

- `setup-mise` takes a `tools` input that installs only the named tools, each `tool` or `tool=version`, and
  puts the selected versions first on `PATH` (with `JAVA_HOME` for Java and `GOROOT`/`GOBIN` for Go). A tool
  without a version takes the version `mise.toml` selects and fails when it declares none; a version is matched
  against `mise.lock` and the active profile locks, so `python=3.12` selects a locked `3.12.x`, and a version no
  lock covers installs unlocked with a notice.

### Changed

- The Python composites install Python and uv through mise instead of `actions/setup-python` and
  `astral-sh/setup-uv`, so the version comes from the caller's `mise.toml` and `mise.lock`: `setup-python-env`,
  `build-python-wheels`, `build-docs`, `publish-pypi`, `verify-package-contents` and `reusable-python-publish`.
  A `python-version` input still selects a version (`3.12` picks the newest locked `3.12.x`).
  Behavior changes: `setup-python-env`'s `python-version` is no longer required, and empty now means the
  caller's `mise.toml`; `build-python-wheels` and `build-docs` default `python-version` to empty (was `3.13`);
  `reusable-python-publish` defaults it to empty (was `3.10`, which it never applied) and now installs it;
  `verify-package-contents` uses the caller's Python instead of 3.15. Callers must declare `python` (and `uv`
  for `setup-python-env`, `publish-pypi` and `reusable-python-publish`) in `mise.toml` or pass the version.
- The Node composites install Node.js and pnpm through mise instead of `actions/setup-node` and
  `npm install --global pnpm@12.11.2`: `setup-node-workspace`, `setup-textlint`, `setup-chromium`, `publish-npm`
  and `reusable-docs-deploy`. pnpm now comes from the caller's `mise.toml` instead of 12.11.2, and
  `node-version` defaults to empty (was `26`), meaning the caller's `mise.toml`. `setup-node-workspace`'s
  `registry-url` still writes the `.npmrc` setup-node wrote (`$RUNNER_TEMP/.npmrc`, token read from
  `NODE_AUTH_TOKEN`, exported as `NPM_CONFIG_USERCONFIG`, unset token exported as setup-node's placeholder; a
  set token stays scoped to the caller's step).
  `publish-npm` installs only pnpm. Callers must declare `node` and `pnpm` (`pnpm` alone for `publish-npm`).
- The Java composites install Java, Maven and Gradle through mise instead of `actions/setup-java`, a curl of the
  Maven tarball and `gradle/actions/setup-gradle`'s `gradle-version`: `setup-maven`, `setup-gradle`,
  `publish-maven`, `publish-maven-gradle`, `test-java-ffi` and `setup-android-emulator`. A `java-version` is
  prefixed with the distribution (`25` selects the newest locked `temurin-25`). Behavior changes: `java-version`
  defaults to empty, meaning the caller's `mise.toml` (was `25` in `setup-gradle`, `publish-maven` and
  `publish-maven-gradle`, `25.0.2+10` in `test-java-ffi`); `setup-maven`'s `version` defaults to empty (was
  `3.9.11`) and `setup-gradle`'s `gradle-version` to empty (was `9.6.0`); `setup-android-emulator` takes the
  caller's Java instead of Temurin 25.0.5+8/25.0.4+101. `publish-maven`'s `setup-java` still writes the
  `~/.m2/settings.xml` server entry for `server-id` with `${env.MAVEN_USERNAME}`/`${env.MAVEN_PASSWORD}`
  references, and `test-java-ffi` still caches `~/.m2/repository`. `gradle/actions/setup-gradle` stays only for
  Gradle's caches. Callers must declare `java`, plus `maven` for `setup-maven` and `gradle` for `setup-gradle`.
- `setup-wasm-pack` and `build-wasm-package` install wasm-pack through mise instead of downloading the release
  archive. `wasm-pack-version` defaults to empty, meaning the caller's `mise.toml` (was `0.15.0` in
  `setup-wasm-pack` and `0.13.1` in `build-wasm-package`); `skip` still skips the install. Callers must declare
  `"github:rustwasm/wasm-pack"` (mise's registry has no `wasm-pack`) or pass the version.
- The Zig composites install Zig through mise instead of `mlugg/setup-zig` and the ziglang.org index script:
  `setup-zig`, `build-zig-package`, `publish-zig` and `build-swift-artifactbundle`. `zig-version` (`version` in
  `setup-zig`) defaults to empty, meaning the caller's `mise.toml` (was `0.17.0`, and `latest` in `setup-zig`);
  `setup-zig`'s `master` still installs the nightly from ziglang.org, which mise does not provide.
  `build-swift-artifactbundle` installs cargo-zigbuild through mise when none is on PATH, instead of an
  unpinned `cargo install cargo-zigbuild` whose failure was ignored, and fails when neither is available.
  Callers must declare `zig`, and `"github:rust-cross/cargo-zigbuild"` for `build-swift-artifactbundle` Linux
  targets unless setup-rust's `cargo-zigbuild-revision` installed one.
- `reusable-validate` installs Python, uv, Java, Go and Ruby through one `setup-mise` call (`tools`) instead
  of `actions/setup-python`, `astral-sh/setup-uv`, `actions/setup-java`, `actions/setup-go` and
  `ruby/setup-ruby`, and keeps the Go module cache and the Ruby bundle (`vendor/bundle`, deployment mode when
  locked) those actions kept. Behavior changes: `python-version`, `java-version`, `ruby-version` and
  `zig-version` default to empty, meaning the caller's `mise.toml` (were `3.13.18`, `25.0.5+8`, `3.4.12` and
  `0.17.0`); `go-version` stays `1.26` while golangci-lint v2.12.2 panics on Go 1.27; the Gradle JDK installs
  through mise; Ruby on Windows stays on `ruby/setup-ruby`. A caller without a `mise.toml` (xberg-enterprise)
  must add one: `uv` has no version input, so `setup-python` needs it declared.
- `run-test-apps` installs Ruby (except on Windows), Java and Zig from the caller's `mise.toml` through mise
  instead of `ruby/setup-ruby` 4.0.9, `actions/setup-java` Temurin 25.0.5+8 and `mlugg/setup-zig`.
- `lint-docs` installs lychee through mise from the caller's `mise.toml` instead of the latest release through
  `taiki-e/install-action`; callers must declare `lychee`.
- `setup-ai-rulez`'s `source-revision` build installs the Go version the AI-Rulez source's `go.mod` names
  through mise instead of `actions/setup-go`, and caches its modules on that source's `go.sum`.

### Fixed

- Reset the Pester rejection step after its five expected child failures, and lock Intel macOS tools for Chromium CI.
- Provision the pinned Poly formatter in the Python unit-test jobs so the formatting ownership contract runs in CI.
- Keep Windows tool-version CI checks independent of `/dev/stderr`, preserving mismatched-version failures.
- `build-node-napi` uses managed Zig linking for GNU ARM64 with glibc 2.17, avoiding the obsolete GCC linker
  metadata failure on Rust 1.99 while preserving warning denial and canonical npm platform names (#116).
- `build-swift-artifactbundle` requests only static archives for Apple targets, avoiding an unused dylib link
  that conflicts with generated Swift callback allowances while retaining warning gates and callback symbols (#115).
- `build-swift-artifactbundle` removes inherited macOS `dynamic_lookup` linker flags from cross-target
  builds, preserving macOS behavior and all other warning and security flags (#114).
- `setup-mise` installs mise 2026.10.24, which carries the remote file task fix (jdx/mise#15178), and its
  README names that pin instead of 2026.10.21.
- The `setup-android-emulator` docs name `mise run` e2e tasks instead of go-task `task <lang>:test:e2e` ones.

## [1.39.0] - 2026-10-30

### Changed

- `setup-ai-rulez` always installs the latest ai-rulez release through `Goldziher/ai-rulez@v5`. Its
  `ai-rulez-version` input is deprecated and ignored: a value other than `latest` logs a warning.
- `verify-ai-rulez-plugin`'s deprecated `ai-rulez-version` input installs the latest release through
  `Goldziher/ai-rulez@v5` instead of `uv tool install ai-rulez==<version>`, and warns on a specific version.
- This repository no longer pins ai-rulez in `mise.toml`, and its ai-rulez poly hook source follows the floating
  `v5` tag. Contributors install the CLI with `npm install -g ai-rulez@latest`.

## [1.38.0] - 2026-10-30

### Added

- `reusable-validate` takes a `check-adrs` input (default `false`) that installs adrlint from the caller's
  `mise.toml` and runs `adrlint lint`, `format --check` and `lock --check`, failing when no ADR was checked.

### Changed

- Use the shared xberg-bats setup, command stubs, and isolated PATH helpers throughout action shell suites.
  Run Swift manifest checksum and release URL substitution cases through the actual action step.

- Split Maven deployment orchestration into focused helpers and remove the final size baseline suppression.

## [1.37.0] - 2026-10-30

### Added

- `reusable-validate` takes a `check-toolchain` input (default `false`) that runs `check-toolchain` before any
  setup step, so callers get the toolchain drift gate without a separate job.

### Fixed

- `setup-rust` checks the sccache server before compilation and clears its compiler wrapper when cache startup fails,
  so cache backend outages do not prevent ordinary Rust builds. Cache diagnostics containing signed URLs stay out of logs.

### Changed

- This repository's `governance:check` and `governance:hooks:install` tasks come from the xberg-io/toolchains
  v1.7.0 `governance` and `governance-check` task sets instead of local definitions, and its toolchain baseline
  moves to v1.7.0.
- `reusable-validate` defaults follow the xberg-io/toolchains baseline: Java 25.0.5+8 (was 21; every
  binding compiles with `release` 25), Python 3.13.18, Ruby 3.4.12 and Zig 0.17.0 (was `latest`). Go stays on
  1.26: consumer modules declare `go 1.26`, and the default golangci-lint v2.12.2 panics on the Go 1.27 stdlib.
- The `bats-lib` and `setup-chromium` READMEs name `mise run` tasks instead of go-task ones.

## [1.36.0] - 2026-10-29

### Changed

- `build-docs` and `lint-docs` no longer fall back to a consumer's go-task Taskfile: each `docs:*` task runs
  through mise when the consumer's mise config defines it, else the tool runs directly. They no longer install
  go-task. Inputs are unchanged.
- `setup-ai-rulez` builds a `source-revision` with go-task v3.54.0 that `go install` puts in a private
  directory, instead of through `install-task`, so no `task` binary reaches later steps.
- This repository's hidden `governance:runtime` task, an ai-rulez minimum-version check that mise's exact pin
  made redundant, is gone.
- The `build-and-cache-binding` `build-command` description gives `mise run python:build:ci` as its example.

### Removed

- `install-task`, deprecated in 1.34.0. Every org repository runs its tasks with mise through `setup-mise`.

## [1.35.0] - 2026-10-29

### Changed

- `setup-mise` points mise's Windows inline task shell at Git Bash (`MISE_WINDOWS_DEFAULT_INLINE_SHELL_ARGS`,
  unless already set). mise otherwise runs inline `run` strings under `cmd /c`, which breaks the POSIX task bodies
  ported from go-task, whose built-in shell ran them on every OS.
- `setup-mise` exports `MISE_TASK_OUTPUT=interleave` (unless already set), so `mise run` output stays raw as under
  go-task instead of gaining `[task]` prefixes, which broke CI steps that grep or count it.
- `setup-mise` `config-ref` also restores `mise-tasks/` when the older checkout lacks it, so `mise run` works in
  release jobs that check out a tag predating the move to mise tasks.
- This repository's `governance:hooks:install` task comes from the shared xberg-io/toolchains v1.5.0 task library
  instead of a local copy, and its toolchain baseline moves to v1.5.0.

## [1.34.0] - 2026-10-29

### Changed

- `build-docs` and `lint-docs` run each `docs:*` task through mise when the consumer's mise config defines it,
  else through go-task when a Taskfile defines it, else the tool directly. They install go-task only for a
  consumer with a Taskfile whose docs tasks mise does not define, instead of on every run. Inputs are unchanged.
- This repository's own tasks move from `Taskfile.yml` to mise tasks under the same names (`mise run test`,
  `mise run lint`, ...); CI runs them through `setup-mise`, and go-task leaves the repository toolchain.
- The `setup-mise` test fixtures pin yq instead of task.

### Added

- `setup-mise` takes `install: false` to set up mise without installing tools, and exports
  `MISE_TASK_RUN_AUTO_INSTALL=false` when `install-args` names only some tools or nothing is installed, so a
  later `mise run` does not install the rest of `mise.toml`. Callers drop their own copies of that variable.

### Deprecated

- `install-task` is removed in a later release. Declare `task` in `mise.toml` and use `setup-mise`, or move to
  mise tasks.

## [1.33.0] - 2026-10-29

### Changed

- `reusable-validate` installs poly v0.31.2 by default. It reports unknown actionlint runner labels as warnings
  again (Goldziher/poly#43) and keeps skip-worktree files in the sparse staged snapshot (Goldziher/poly#44).
- This repository follows toolchain baseline v1.3.3 (poly 0.31.2, ai-rulez 5.9.2).

## [1.32.1] - 2026-10-28

### Changed

- `install-system-deps` moves the Linux and macOS OCR runtime to Tesseract 5.5.4; Windows stays on 5.5.3 until
  upstream publishes a 5.5.4 installer.

## [1.32.0] - 2026-10-28

### Changed

- macOS runners move to `macos-26` (Apple silicon) and `macos-26-intel` (Intel) because GitHub deprecated macOS 14.
  The `reusable-cli-release` `targets` and `reusable-binstall-verify` `targets` defaults build and verify
  `aarch64-apple-darwin` on `macos-26` instead of `macos-latest`.
- `reusable-validate` installs poly v0.31.0 by default, which honours ruff `target-version` and `requires-python`
  again (Goldziher/poly#42).
- This repository follows toolchain baseline v1.3.2 (poly 0.31.0).

## [1.31.1] - 2026-10-28

### Changed

- `reusable-validate` installs poly v0.29.0 by default instead of the latest release. poly 0.30.0 lints Python as
  3.11+ whatever `target-version` says (Goldziher/poly#42). Pass `poly-version: ""` to get the latest release.
- This repository follows toolchain baseline v1.3.1.

## [1.31.0] - 2026-10-28

### Changed

- `setup-node-workspace`, `setup-textlint` and the `reusable-docs-deploy` workflow default `node-version` to 26
  instead of 24; `setup-chromium` installs Node 26.
- This repository follows toolchain baseline v1.2.0 (Node 26.12.1).
- The ai-rulez Poly hook runs v5.8.0, and `task` requires ai-rulez 5.8.0 or newer.

### Fixed

- `setup-textlint` installs into `$RUNNER_TEMP/textlint` instead of `pnpm add -g`, puts its `node_modules/.bin` on
  `PATH` and exports `NODE_PATH` to its `node_modules`. Since 1.25.0 the global install failed with
  `ERR_PNPM_GLOBAL_BIN_DIR_NOT_IN_PATH`, and with that fixed textlint still could not load rules from pnpm 12's
  per-install global directories. `pnpm root -g` no longer locates the rules; use `NODE_PATH`.
- `setup-chromium` installs Playwright with npm and npx again. Since 1.25.0 it called `pnpm`, which
  is not on `PATH` after `actions/setup-node`, so every run failed with `pnpm: command not found` (exit 127) on
  Node 24 and 26 alike. Its Windows check no longer runs `chrome.exe --version`, which on Windows starts a browser
  that never exits and held the job for its 6h limit; it reads the file version and bounds the headless run to 120s.
  The install step moved to `scripts/install.sh` with a Bats suite that runs it without pnpm on `PATH`.

## [1.30.0] - 2026-10-28

### Added

- `setup-mise` installs the tools a repository pins in `mise.toml` through `jdx/mise-action` with a fixed mise version,
  in locked mode whenever a `mise.lock` (or the active `MISE_ENV` profile's lock) exists. Inputs: `working-directory`,
  `install-args`, `mise-env`, `github-token`, `cache` (`auto` skips the cache when a runner image presets
  `MISE_DATA_DIR`) and `config-ref`, which restores the mise config from another ref for older-tag checkouts.
- `check-toolchain` fails a job when the repository's `mise.toml` or `rust-toolchain.toml` drifts from the
  `xberg-io/toolchains` baseline tag named in `toolchains.toml`.

### Changed

- `install-task` installs Task through mise with retries; its inputs and outputs are unchanged. It is deprecated in
  favour of pinning `task` in `mise.toml` and running `setup-mise`.

## [1.29.0] - 2026-10-27

### Changed

- `setup-ai-rulez` and `verify-ai-rulez-plugin` accept `ai-rulez-version: latest`, and `setup-ai-rulez` defaults to it;
  the ai-rulez Poly hook runs v5.7.0, since hook sources need a fixed revision.
- `setup-ai-rulez` installs releases through the upstream `Goldziher/ai-rulez` action (a sha256-verified, cached
  binary) instead of `uv tool install`; that action's ref moves with the hook revision.
- Composite actions reference upstream actions by version tag instead of commit SHA.

### Fixed

- `install-system-deps` on Windows accepts a `v`-prefixed Tesseract version banner (`tesseract v5.5.3.20260724`).

## [1.28.0] - 2026-10-27

### Security

- Upgrade native HEIF stacks to libheif 1.23.7, libde265 1.1.3 and libaom 3.15.2; verify source checksums before building and reject stale native caches.

### Changed

- `install-system-deps` provides Tesseract 5.5.3 and Leptonica 1.87.0 on Linux and macOS, verifies real OCR output, and validates Tesseract 5.5.3 on Windows.
- Windows provisioning verifies LLVM 23.1.3 and CMake 4.4.4 and uses an isolated, immutable vcpkg baseline.
- Linux defaults to the current libheif security release; the new `libheif-version` input allows an explicit 1.19.8 ABI compatibility experiment without raising consumers' Rust API floor.
- `setup-ai-rulez` defaults to the 5.7.0 release, and the ai-rulez Poly hook runs 5.7.0.

## [1.27.1] - 2026-10-23

### Fixed

- Java test-app and Android setup actions select Temurin builds published for each runner OS and architecture.
- Explicit release target inputs override event defaults, so published releases honor requested channels.
- Maven setup tests retain the available Temurin release on Windows while other platforms use the updated JDK.
- Restore C imports and Windows link libraries in multi-platform Zig bundles, support macOS Bash 3, and quote hyphenated dependency names.

### Changed

- Update tool setup and validation action pins to their reviewed patch releases.

## [1.27.0] - 2026-10-22

### Changed

- Python type checks use native Pyrefly configuration in CI and local hooks.

### Fixed

- Python source archive validation is checked against its Python 3.11 minimum.
- Python source distributions can include internal Rust sources before their crates are published.
- Rust crate publishing dry runs report Cargo diagnostics and fail immediately when package verification fails.
- Swift Linux libraries use the selected official Zig 0.17.0 toolchain, avoiding Zig 0.16 libc++
  diagnostics that fail strict Rust builds while preserving existing warning and compatibility checks.
- Unix Zig setup verifies archive checksums and sizes before extraction and selects the downloaded
  release even when an older installation remains in the runner cache.

### Added

- `setup-rust` can install a verified official cargo-zigbuild commit through `cargo-zigbuild-revision`,
  supporting upstream cross-linker fixes before the next tool release.

## [1.26.1] - 2026-10-15

### Added

- `archive-python` permanently mirrors Python distributions to public GitHub Releases,
  verifies downloaded hashes and sizes, and generates a PEP 503 index with Python requirements.
- `publish-pypi` can use an explicitly configured, verified archive when PyPI rejects an
  upload because the project storage quota is exhausted. PyPI remains the primary publisher;
  authentication, package validation, network failures, and other errors still fail.

## [1.26.0] - 2026-10-14

### Added

- `package-ai-rulez-plugin` can export a verified Cursor team marketplace with
  `cursor-marketplace: "true"`; callers without the Cursor runtime retain the existing
  archive and Agent Plugins outputs.

### Changed

- `setup-ai-rulez` defaults to 5.3.0; governance CI uses the reviewed source revision
  containing plugin validation and cache-locking fixes absent from the stock release.
- Setup Go moves to v7. The release skill checks dereferenced commits and uses an
  explicit lease when updating the floating major tag.

### Fixed

- The general Linux and macOS unit-test jobs install the pinned ai-rulez CLI before
  running governance and plugin integration tests.

## [1.25.0] - 2026-10-14

### Added

- `setup-ai-rulez` installs a versioned CLI or builds an explicitly pinned source revision.
- `validate-ai-rulez` checks native configuration formats, strict validation, locks, generated
  output freshness, public skill exports, and explicit configuration counts.
- `verify-ai-rulez-plugin` verifies generated plugin resources and marketplace ownership without
  modifying the checkout.
- `package-ai-rulez-plugin` produces verified plugin archives, checksums, SBOMs, release plans,
  and marketplace metadata from a clean committed release tree.

### Changed

- AI governance uses layered plugin configuration and immutable shared convention references.

## [1.24.0] - 2026-10-10

### Added

- `build-rust-ffi` can require the FFI crate's static archive, exposes separate shared/static
  artifact outputs, and records Rust's `native-static-libs` linker requirements for downstream C
  and cgo consumers. Existing callers retain the original `library-path` and `target-dir` outputs;
  the stricter static requirement is opt-in.
- `build-go-ffi` now treats the static archive and, for plain Cargo builds, native-link metadata as
  required outputs instead of silently publishing a shared-only archive.

### Changed

- GitHub Action dependencies are refreshed with `gau`; `astral-sh/setup-uv` moves to `v10.3.0`.

## [1.23.0] - 2026-10-06

### Changed

- `build-zig-package` and `publish-zig` default `zig-version` moves from `0.16.0` to `0.17.0`; the `build-node-napi` and `publish-actions` tests exercise 0.17.0. `setup-zig`'s `latest` already resolves to the newest tag in ziglang.org's index, which is now 0.17.0. Callers that need the previous toolchain must pass `zig-version: "0.16.0"`.

## [1.22.2] - 2026-09-19

### Fixed

- `publish-pypi` no longer reports success for a partially published version. The idempotency
  check asked the PyPI JSON API whether the _version_ existed and skipped the whole publish on a
  hit. xberg 1.2.5 uploaded two macOS wheels before PyPI's project size limit returned 400; the
  re-run after the limit was raised found the version on the registry, skipped `uv publish` and
  went green with six wheels and the sdist still missing (xberg GH#1699). The check now reads
  the registry's file list for the version and skips only when every local dist file is already
  there; otherwise it names the missing files and publishes, and `--check-url` skips the ones
  present. A 200 that lists no files falls through to publishing rather than skipping.
- `fetch-test-documents` retries a GCS download on every transport error, not only on the HTTP
  codes curl's `--retry` covers by default. A reset connection (`curl: (35)`) failed the whole
  `cargo install (tract, windows-latest)` leg in sceptre on 2026-09-15 after a single attempt.
- `publish-zig` no longer detaches a draft release from its tag. Its `Append to release notes`
  step PATCHed `/repos/{owner}/{repo}/releases/{id}` with only `body`, and on a release that
  is a draft before and after the request GitHub answers that by resetting `tag_name` to a
  placeholder `untagged-*` -- reproduced against the live API, and the reason gh's own
  `release edit` re-sends `tag_name` on every edit (cli/cli#5422). Every publish workflow runs
  this step against the draft `prepare` created, so each release that reached it lost its
  tag: all twelve orphaned `untagged-*` drafts across crawlberg and liter-llm carry the Zig
  block. The PATCH now carries the tag the release was resolved by,
  which is a no-op on a healthy release and the repair on one already detached. The step
  moved into `scripts/append-release-notes.sh` so Bats can pin the request body. Closes #68.
- `publish-zig` rendered the Zig fetch block with literal `\n` and `\"` after the package
  name: the one-line body builder closed its `$'...'` quoting at the first variable, so
  everything after it was appended verbatim. Visible on every published Zig block.

## [1.22.1] - 2026-09-16

### Fixed

- `wait-for-package` no longer fails a Maven release that is already resolvable. The maven check
  polled `.../<group>/<artifact>/<version>/`, a directory listing repo1 generates lazily, after
  the files it lists. html-to-markdown 3.14.0 served `html-to-markdown-3.14.0.pom` and the `.jar`
  beside it, and `maven-metadata.xml` already named the version, while that listing was still 404
  -- the two-day-old 3.13.0 listing existed, the fresh one did not. Both Maven jobs in the 3.14.0
  publish run therefore burned the full 60-attempt backoff and reported a failure for artifacts
  that were live. It now requests the POM, which is the first thing every resolver fetches. This
  is the second index to produce the same false negative here; the first was solrsearch. Poll the
  artifact, never something built from it.

## [1.22.0] - 2026-09-16

### Added

- `setup-c-cpp-tools` installs a pinned `shfmt` (3.14.1), controlled by the new `install-shfmt`
  and `shfmt-version` inputs, and `reusable-validate` now provisions it. poly delegates shell
  formatting to `shfmt` only _when present_ and silently skips shell entirely when it is absent,
  so a runner without it formats nothing while a developer machine with it formats everything.
  That asymmetry is invisible until a generated file is compared byte-for-byte:
  html-to-markdown run 35080918605 regenerated `e2e/c/download_ffi.sh` unformatted and failed the
  fixture drift check against a tree a local `shfmt` had formatted. Pinned rather than taken from
  the distro for the same reason `clang-format` is -- an unpinned formatter makes `poly fmt
  --check` non-deterministic across machines.

## [1.21.3] - 2026-09-15

### Fixed

- `homebrew-build-bottles`'s trust assertion failed on a tap that HAD been trusted. Homebrew
  treats `user/homebrew-foo` and `user/foo` as one tap and records the short form, so
  `brew trust --tap xberg-io/homebrew-tap` stores `xberg-io/tap` — and comparing the raw action
  input against the store reported a missing entry that was in fact written. Every caller passes
  the `homebrew-`-prefixed spelling, so this broke all three bottle legs of alef 0.89.0,
  including the two Linux ones that had never failed before. Both sides are now normalised the
  way Homebrew normalises them.

## [1.21.2] - 2026-09-15

### Fixed

- `homebrew-build-bottles`'s trust assertion crashed with a Python traceback when
  `brew trust --json v1` emitted something other than JSON, failing the bottle build outright.
  An unparseable store now takes the same warn-and-continue path as an unreadable one; only a
  store that actually parsed can testify that the tap is missing.
- `Unit tests` has failed since 1.19.0 on a ruff `RUF100` error. `S603` is ignored repo-wide and
  the whole `S` family is ignored under `tests/`, so both `noqa` directives on
  `_tracked_pester_suites` were dead. Removed.

## [1.21.1] - 2026-09-15

### Fixed

- `homebrew-build-bottles`'s new trust assertion no longer hard-fails when the trust store
  cannot be read back. `brew trust --json v1` is the read-back shape Homebrew 7.0.1 documents,
  but aborting on a brew that spells it differently would turn a verification step into a fresh
  way for every bottle build to die. An unreadable store now warns and continues; a store that
  reads back _without_ the tap in it is still fatal.

## [1.21.0] - 2026-09-15

### Fixed

- `homebrew-build-bottles` treated `brew trust` as best-effort. `brew trust --tap` was run with
  `|| echo warning`, so a genuine failure — a locked trust store, a redirected `$HOME`, a bad tap
  name — was swallowed and resurfaced several commands later as the same
  `Cannot tap <tap>: invalid syntax in tap!` red herring the trust call exists to prevent. The
  step now distinguishes the two cases it was conflating: a Homebrew with no `trust` command at
  all (pre-7.0) is noted and skipped, while a `trust` command that fails is fatal and retried.
- `homebrew-build-bottles` now reads the trust store back and asserts the tap is in it. A zero
  exit from `brew trust` is not proof the entry landed — the store is lock-guarded and lives at a
  path `$XDG_CONFIG_HOME`/`$HOME` can redirect — so the run fails at the trust step with the
  actual reason instead of at the tap step with a misleading one.

## [1.20.0] - 2026-09-15

### Fixed

- `homebrew-build-bottles` could not tap `xberg-io/tap` at all. Homebrew 7.0 refuses to load
  formulae from an untrusted third-party tap, and `brew tap` surfaces that refusal as
  `Cannot tap <tap>: invalid syntax in tap!` — so the `brew trust` call that sat _after_
  `brew tap` was unreachable: the tap failed first and exhausted the retry loop. Trust is now
  granted before tapping, which `brew trust` supports because it resolves the name through
  `Tap.fetch` rather than from disk. The deprecated `HOMEBREW_NO_REQUIRE_TAP_TRUST` bypass is
  deliberately not used. Observed as a failed `arm64_sonoma` bottle in html-to-markdown 3.13.0
  and a failed `arm64_sequoia` bottle in alef 0.88.0.
- Android SDK setup failed wherever `android-actions/setup-android` was invoked without a
  `packages` input. Google removed the legacy `tools` SDK package while the action still
  defaults that input to `tools platform-tools`, so `sdkmanager tools` reports
  `Warning: Failed to find package 'tools'` and exits 1. `setup-android-emulator` and
  `reusable-validate` now name `platform-tools` explicitly. This is what took out all four
  kotlin-android-natives legs of the html-to-markdown 3.13.0 release.

## [1.19.0] - 2026-09-14

### Added

- `install-pester` and `run-pester` actions, for PowerShell suites on the Windows legs.
- `build-swift-artifactbundle` can split the build per target, so one slow target no longer
  serialises the whole bundle.
- A shared Bats helper library (`bats-lib`), with the existing suites moved onto it.

### Changed

- `install-bats` pins a default version and verifies the download against a pinned digest.

### Fixed

- `ensure-gh`'s latest-tag test, left behind by the helper refactor.
- `build-swift-artifactbundle` defined its target helpers after first use.

## [1.18.1] - 2026-09-13

### Fixed

- `publish-github-release` could fail on a release it had just created. `ensure_release.py`
  created the release and discarded the id it received; `upload_artifacts.py` then re-derived
  the same release from the releases _listing_ endpoint, and that listing has a read-after-write
  lag. Reported from a tree-sitter-language-pack v1.19.1 publish: the draft was created at
  13:36:19 and the upload failed 8.3 seconds later with "release not found (checked drafts and
  published)", against a draft that was real and sat at index 0 of page 1. The id is now passed
  from the create step to the upload step, which removes the second derivation rather than
  making it more patient — a retry would only narrow the window. The listing walk remains the
  fallback for callers uploading to a release this action did not create.
- `release_lookup._get_json` collapsed every failure — 403, rate-limit, 5xx, transport error —
  into the same `None` a genuine 404 produces, so any of them surfaced to the caller as the
  confident message "not found (checked drafts and published)". A 404 is still quiet; everything
  else now says what it was.

## [1.18.0] - 2026-09-13

### Added

- Pester test suites for all nine PowerShell action scripts (116 tests), a `test:pester` task,
  and a `Pester tests` workflow. Discrimination was proven by mutating each script and confirming
  the suite goes red, which caught two flaws in the tests themselves: `Should -Be` is
  case-insensitive, so a test of drive-letter lowercasing passed against a script with the
  lowercasing removed; and a stub binary was never made executable because `chmod` receives paths
  verbatim while PowerShell normalises separators.
- pytest suites for `build-android-natives`, `build-csharp-natives` (and its `musl_builder`),
  `build-go-ffi`, `build-java-natives`, `run-test-apps` and `stage-java-natives`, and Bats suites
  for `install-bats` and `run-bats`.
- A `test-coverage-by-language` rule and `testing-conventions` skill recording which framework
  each script language uses and that a green run is not evidence until the suite has been shown
  to fail against a broken script.

### Changed

- The pytest job now runs on macOS as well as Linux, and the Pester job on macOS as well as
  Windows. Single-platform suites are how `setup-zig` (bash 3.2) and `build-swift-package`
  (GNU vs BSD `stat`) each stayed broken for every consumer of one platform while CI stayed
  green; four Pester tests are `-Skip:($IsWindows)` and would otherwise have run on no runner at
  all while still reporting green.
- `test-run-bats` now also invokes `run-bats` with its default empty `args`. Every other step
  passed args explicitly, so the unbound-array failure below could not reach CI from any existing
  call site.

### Fixed

- `install-bats` rejected every valid Bats release and accepted malicious ones. The archive guard
  ran `awk ... END { exit !invalid }`, which exits 0 only when a link **is** present — the exact
  inverse of the intent. Real `bats-core` tarballs ship ten in-tree symlinks under
  `test/fixtures/`, so the guard failed closed on every genuine release while passing any archive
  containing a traversal link. Entries are now typed individually and each link target is
  resolved against the archive root, so in-tree links and hard links are accepted while
  `../`-escaping and absolute targets are refused.
- `build-rust-cli` failed on every macOS runner whenever `extra-cargo-args` was unset or
  resolved to a single token, and on any host build, for the same reason: `"${TARGET_FLAG[@]}"`,
  `"${EXTRA_ARGS[@]}"` and `"${extra_cargo_args_raw[@]}"` are unbound-variable errors on an empty
  array under `set -u` before bash 4.4. The surrounding code already accounted for bash 3.2 in
  one respect — it avoids the 4.3+ negative-index syntax — but not this one. Found by the new
  macOS pytest leg on its first run.
- `ensure-gh`, `install-alef` and `install-task` had the same defect in their `unix.sh`
  download paths: `auth_args` is empty whenever `GITHUB_TOKEN` is unset, so those actions
  aborted on macOS runners without a token.
- `run-bats` and `install-bats` failed under `set -u` on bash before 4.4 — `/bin/bash` on every
  macOS runner — because `"${arr[@]}"` on an empty array is treated as unbound. `run-bats` hit
  this with its default empty `args`.
- `stage-java-natives` matched `lib-name` as a substring and never inspected the file, so a
  dry-run placeholder satisfied the gate. It now requires the exact per-platform filename,
  exactly one match per classifier, and an ELF/Mach-O/PE magic number — nothing else checks the
  payload before it lands in a published JAR.
- `build-java-natives` dry runs wrote a zero-byte library that the above gate accepted.
- `build-csharp-natives` and `build-java-natives` discarded the `get_alpine_arch` result, so
  `docker` pulled the host-architecture image while the linker was configured for the target.
  The value is now passed as `--platform linux/<arch>`.
- `build-android-natives` crashed with `FileNotFoundError` instead of reporting a missing tool
  when `which` was absent, and built twice for a duplicated ABI.
- `run-test-apps` let a malformed `alef.toml` escape as a traceback, and reported "no matching
  entry" for a `language = "1.0.0"` shorthand rather than naming the entry it could not rewrite.

## [1.17.0] - 2026-09-13

### Security

- `reusable-validate.yml`'s `golangci-lint` installer now fetches `install.sh` pinned to an
  audited upstream commit SHA instead of the `golangci-lint-version` tag: that tag is a
  lightweight (unsigned) ref that anyone with push access upstream can force-move, so the prior
  "immutable version tag" comment overstated the guarantee. The caller-supplied
  `golangci-lint-version` is now passed through `env:` instead of being interpolated into `run:`,
  matching the existing `python-extra-projects` pattern, and is validated against a semver shape
  before use.
- ~20 composite actions (`build-and-cache-binding`, `build-docs`, `build-node-napi`,
  `build-python-wheels`, `build-ruby-gem`, `build-wasm-package`, `cache-binding-artifact`,
  `cleanup-rust-cache`, `ensure-gh`, `install-alef`, `install-task`, `lint-docs`, `publish-pypi`,
  `setup-go-cgo-env`, `setup-maven`, `setup-node-workspace`, `setup-onnx-runtime`,
  `setup-python-env`, `setup-r`, `setup-rust`, `setup-tesseract-cache`, `setup-zig`,
  `test-java-ffi`, `verify-ai-rulez-plugin`) now route every caller-supplied data input through
  `env:` instead of splicing `${{ inputs.* }}` directly into `run:`, closing the same
  script-injection surface as the golangci-lint fix above. Documented "run this command"
  contracts (`build-command`, `install-command`, `pre-run-command`) are left as direct splices —
  that is their intended arbitrary-command contract, not a defect.
- `list-language-definitions`'s `definitions-path` had a double quote-breakout surface: it sat
  inside both a bash `"..."` argument and an embedded Python string literal, so closing only one
  layer would have left it exploitable. The path is now passed as `sys.argv[1]` rather than
  interpolated into the Python source string, closing both layers at once.
- `reusable-cli-release.yml`'s build jobs (`cli-binaries`, `cli-binaries-extra`,
  `cli-binaries-musl`), `reusable-binstall-verify.yml`, and `reusable-check-registries.yml` now
  declare explicit least-privilege `permissions: contents: read` instead of inheriting whatever
  default `GITHUB_TOKEN` scope the caller repo or org has configured.
- `build-rust-cli`'s `extra-cargo-args` handling changed twice: the first fix (`read -ra`)
  regressed correctness — it silently dropped every line but the first of a multi-line value and
  did not honor quoting, so `--features "foo bar"` split into the two literal tokens `"foo` and
  `bar"`. It now uses `xargs -n1` to split the value, which honors quoting and processes every
  line, while still never re-executing the value as shell (metacharacters land as literal argv
  text). An unbalanced quote now fails the step loudly instead of silently truncating the value;
  a literal backslash in the value is treated as an escape by `xargs` and collapsed, a documented,
  accepted trade-off.
- `cleanup-rust-cache`'s `large-artifact-patterns` handling ran `rm -rf $pattern` against each
  caller-supplied line unquoted and unconstrained: a pattern of `--no-preserve-root /` became
  argv to `rm -rf`, an arbitrary-deletion primitive that (independently reproduced during this
  fix) attempted to delete `/etc/passwd` outside a sandboxed test. Patterns starting with `-`
  (would misparse as an `rm` flag), `/` (absolute), or containing `..` (traversal) are now
  rejected outright before any deletion is attempted.
- `cleanup-rust-cache`'s prior text-level rejection above (leading `-`, `/`, `..`) and expanding
  the glob from inside `target/` did not actually confine deletion to `target/`, despite an
  earlier changelog entry here claiming it did: `cd target` provides no containment once a child
  of `target/` is a symlink to somewhere else (e.g. `target/escape -> /elsewhere`), because a
  pattern like `escape/*.o` is ordinary relative text that matches straight through the symlink.
  Confinement is now checked on the _resolved_ path, not the pattern text: `target`'s own
  canonical (symlink-resolved) directory is compared against each glob match's own resolved path
  via `realpath`, and only a match that resolves under `target/`'s real location is deleted —
  reproduced against a real `target/escape -> outside/` symlink and a `victim.o` file placed
  outside `target/`, which the fixed script now leaves untouched.
- `build-docs`'s `docs-group` input was woven directly into a string that becomes another
  action's `install-command`, itself later executed as shell. That downstream splice is an
  intentional "run this command" contract for whoever authors `install-command`, but `docs-group`
  is only ever supposed to be a uv dependency-group name, not shell text; a hostile value could
  ride along inside the constructed command. It is now validated against `^[A-Za-z0-9_-]+$` and
  the constructed command references the validated step output, not the raw input.
- `build-python-wheels`'s `build-libheif` input was spliced directly into the multi-line
  `CIBW_BEFORE_ALL_LINUX` env value, which is itself later executed as shell inside the manylinux
  container by cibuildwheel. That splice happens at the GitHub Actions YAML-substitution layer
  before the container even exists, so the container boundary provided no protection. It is now
  validated as a strict `true`/`false` boolean, set as an ordinary env var, and forwarded into the
  container unmodified via `CIBW_ENVIRONMENT_PASS_LINUX`; the script reads it as a real shell
  variable evaluated only inside the container's own shell.
- Added `tests/test_security_regressions.py`: committed, mutation-proven adversarial regression
  tests for the golangci-lint, `list-language-definitions`, `build-rust-cli`, `cleanup-rust-cache`,
  `build-docs`, and `build-python-wheels` fixes above. Each test extracts the real `run:` script
  for its step directly from the action/workflow YAML (never a pasted copy) and asserts on argv
  arrays or filesystem side effects, never on a rejoined string — the `build-rust-cli` tests in
  particular assert exact argv counts, which is precisely the class of check that would have
  caught the `read -ra` regression above before it shipped.
- `build-rust-cli`'s `extra-cargo-args` handling had a residual defect after the `xargs` fix
  above: a whitespace-only value (e.g. `"   "`) passed the `[[ -n "$VAR" ]]` non-empty check, but
  `xargs -n1` emits nothing for it, and the subsequent `while read <<< ""` here-string still
  yielded one empty line, so a stray empty-string argv entry reached cargo. The guard now checks
  the _split result_ for non-emptiness rather than the raw input, so a whitespace-only value now
  contributes exactly zero argv entries, matching the empty-input case.
- `build-rust-cli`'s whitespace-only-guard fix above traded one defect for another: it also
  silently dropped a legitimate explicitly quoted empty argument (e.g. `--config ""`). Isolated
  the mechanism directly (`printf '%s' '--config ""' | xargs -n1 printf '%s\n' | od -c` shows
  only `--config\n` — the empty line for `""` never leaves xargs): xargs drops a wholly-empty
  TRAILING token but preserves a leading or middle one, so `--a "" --b ""` kept its first empty
  and lost its second. A non-empty sentinel is now appended to the value before it reaches xargs,
  so the value's own true last token is never itself trailing, and the sentinel is popped from the
  parsed array afterward. This single mechanism satisfies all three requirements at once:
  whitespace-only collapses to zero entries, a trailing quoted empty survives in position, and
  injected metacharacters remain inert literal tokens.

### Fixed

- `publish-homebrew-source-formulas/scripts/test_render.py` is now part of
  `tool.pytest.ini_options.testpaths`, so its 8 tests are collected by the release gate instead of
  silently skipped.

## [1.16.0] - 2026-09-13

### Added

- **`reusable-cli-release.yml` takes an `undraft-release` input.** Its "Ensure release is
  published (un-draft)" step ran unconditionally, which took the promotion decision away from a
  repo that gates it itself. crawlberg holds its release as a draft until every registry has
  published and its asset inventory is verified; on v1.6.3 the crates.io job failed,
  `promote-release` was correctly skipped, and this step published the release anyway -- so it
  went public with one of five crates missing from crates.io. Defaults `true`, so a consumer with
  no promotion gate of its own is unaffected.

### Fixed

- **`publish-crates` retries a publish that never reached crates.io.** crawlberg v1.6.3 lost its
  fifth crate to `[35] SSL connect error (Recv failure: Connection reset by peer)` during upload.
  Four crates were already live, the release gate derived from this job went red, and Ruby, PyPI,
  Hex, Packagist and Elixir all skipped off one dropped connection; re-dispatching the identical
  workflow published it first try. The retry loop already absorbed index-propagation lag but
  returned immediately on a transport failure. The retry stays narrow -- a refusal from the
  registry is an answer and still fails fast -- and an upload that landed before the drop is
  recognised as already published on the retry.
- **`setup-zig` worked on no macOS runner.** `unix.sh` used `mapfile`, a bash 4 builtin, and macOS
  ships bash 3.2 as `/bin/bash`, which is what `#!/usr/bin/env bash` resolves to there. It died
  with `mapfile: command not found` and then read the resolved URL and version out of an empty
  array.
- **`build-swift-package` worked on no Linux runner.** It tried BSD `stat -f '%m'` before GNU
  `stat -c '%Y'`. The BSD form does not fail on Linux: GNU `stat` reads `-f` as `--file-system`,
  treats `'%m'` as a filename, and prints filesystem details beginning `File: ...`. That string
  reached an arithmetic comparison and `set -u` aborted on the undefined name `File`. GNU-first
  fails cleanly on BSD, so the order was simply backwards, and the result is digit-checked either
  way now.
- **`setup-rust` would have failed on macOS for a musl target.** `${cc_rs_var^^}` is a bash 4
  expansion and a hard "bad substitution" under 3.2. Only a musl target reaches that branch, so it
  had never fired; it is derived with `tr` now.
- **Bats tests no longer assert what the runner happens to ship.** Tests restricted `PATH` to
  `$STUB_BIN:/usr/bin:/bin`, which is not isolation -- the scripts under test branch on
  `command -v <tool>`, and ubuntu-latest ships `gh`, `gpg2` and `dotnet` in `/usr/bin` where macOS
  does not, so the probe succeeded and the branch under test never ran. Each such test now mirrors
  the host's command directories minus the one command whose absence is the point, and asserts the
  mirror really lacks it. `run-bats` also passes `--print-output-on-failure`, so a CI-only failure
  is readable on its first occurrence.

## [1.15.0] - 2026-09-13

### Added

- **`install-bats` and `run-bats`**, plus Bats coverage for the shell scripts behind 22 actions
  (118 tests) and the three workflows that run them.

### Changed

- **Push-triggered workflows now run only on `main`.** 60 of the 63 had no `branches:` filter, so
  every push to a feature branch ran them and opening a PR from that branch ran the identical set
  again -- feature work cost twice the runner time it needed. All 60 already carry a
  `pull_request:` trigger, so branches stay gated by the PR trigger and `main` by the push
  trigger, and nothing loses coverage.

### Fixed

- **`SwiftyLab/setup-swift` is pinned to an audited commit SHA.** `@latest` was the only floating
  action reference left in the repository, and it is a real separately-maintained tag upstream --
  a distinct tag object from `v1.14.0` -- so it moved on the upstream maintainer's schedule. Both
  refs currently dereference to the same commit, so nothing about what runs changes; the pin only
  stops the ref moving underneath us.
- **The 65 `test-*` workflows no longer receive a write-scoped `GITHUB_TOKEN`.**
  `default_workflow_permissions` is `write` at both org and repo level, and none of them declared
  a `permissions:` block, so each ran with read/write credentials it never used. Every publishing
  path they exercise is a dry-run. The seven remaining workflows without a block genuinely need
  write scopes -- releases, Pages deploys, OIDC, issue and PR comments -- and are left for
  individual audit.

## [1.14.2] - 2026-09-12

### Fixed

- **`publish-github-release` can find the draft releases it creates.**
  `GET /repos/{owner}/{repo}/releases/tags/{tag}` resolves only _published_ releases -- a draft
  has no published git tag, so the endpoint 404s for one no matter how long the caller retries.
  The action creates releases as drafts so the caller can promote them once its asset checks
  pass, which meant every by-tag lookup failed against the release the action had just created:
  `upload_artifacts` exited on the 404 so no asset could ever upload, and `ensure_release` spent
  its full 20-attempt retry budget before creating a _second_ release for the same tag. Both now
  resolve the release by paging `GET /releases` and matching `tag_name`, which returns drafts for
  a token with push access, and fall back to the by-tag lookup for tokens that only see published
  releases. `verify-release-assets` already resolved releases this way.

  This blocked `tree-sitter-language-pack` v1.19.0: its parser-sources bundle failed to upload,
  and the release only completed after the draft was published by hand.

## [1.14.1] - 2026-09-11

### Fixed

- **`reusable-docs-deploy` now loads textlint's rules**, so `Lint prose` actually lints. The step
  passed `--rules-base-directory`, an experimental flag that resolves no rule modules at all on
  textlint 15.x: every run ended in "No rules found, textlint hasn't done anything" and exited 1,
  so the gate had never checked a document. `NODE_PATH` reaches the same dependency directory
  through node's own resolver while the working directory stays at the repository root, which is
  what keeps `.textlintrc.json` discovery and the document glob root-relative.

  The accompanying test asserted the recorded argv only, which the broken flag satisfied exactly,
  so it could not tell a working gate from one that linted nothing. It now asserts the environment
  the linter is invoked with.

## [1.14.0] - 2026-09-11

### Changed

- **`setup-node-workspace` and `reusable-docs-deploy` now bootstrap pnpm 12** instead of pnpm 10.
  The pin is only a bootstrap: pnpm self-manages down (or up) to whatever a repo's
  `packageManager` field names, so consumers still on pnpm 10 or 11 are unaffected and can migrate
  on their own schedule. What changes is the floor for repos that pin pnpm 12, whose lockfiles the
  old pnpm 10 bootstrap could not read.

  A pnpm 12 lockfile is a **two-document YAML**. The first document pins the package manager
  itself -- a `packageManagerDependencies` entry naming pnpm, plus `@pnpm/exe.<platform>` packages
  for all eight platforms -- and the second is the ordinary project lockfile, `settings:` block and
  all. `lockfileVersion` stays `'9.0'` in both. That is why the bootstrap version matters: pnpm 12
  reads a single-document pnpm 9/11 lockfile and upgrades it in place, but an older pnpm reading a
  two-document file sees only the package-manager document and no project dependencies.

  `test-build-node-napi` also drops `corepack enable && corepack prepare` in favour of the same
  `npm install --global pnpm@12` the real action uses. Homebrew's pnpm formula declares an
  explicit conflict with corepack, so the corepack path was both untested against the action's own
  behaviour and unreproducible on a common developer setup.

### Fixed

- **`verify-release-assets` resolves a tag to its _published_ release.** Deleting a Git tag
  converts its release into a draft, so a tag that has been deleted and re-created -- what
  `retag-for-republish` does -- carries two releases: the orphaned draft holding the failed
  attempt's asset list, and the live one. The action matched on `tag_name` and took whichever
  the API listed first, so a stale draft made every asset uploaded by the republish look
  missing while it was provably on the release. It now prefers the published release, and
  lists every release sharing the tag when more than one does, so the ambiguity names itself
  instead of reading as uploads still in flight (#64).

- **`retag-for-republish` reports the draft release it orphans.** Deleting the tag turns its
  release into a draft that stays invisible until something resolves the tag by name. The
  action now warns, naming the draft's id and asset count. It does not delete it: the draft
  can hold assets the published release does not (#64).

- Allow the reusable docs workflow to install prose dependencies from a standalone directory while retaining root-relative configuration and frozen installation (#62).

- `setup-rust` attempts required package installation when an unrelated apt index
  fails to refresh, while still failing if protobuf or musl-tools cannot be installed.

- `build-php-extension` now builds within the existing Cargo workspace when
  `rewrite-native-deps` is false or `dry-run` is true, preserving unpublished sibling
  dependencies and enforcing the workspace lockfile on Linux, macOS, and Windows.

- **`verify-release-assets` no longer fails on uploads that are still in flight.** The action
  retried only the release _lookup_, so a 404 right after `gh release create` was covered but a
  release found holding a partial asset list was taken as final. Assets arrive from many jobs in
  parallel and the release replica can serve a stale list seconds after the last upload job
  reports success, so a single evaluation failed every pattern whose asset had not landed yet.
  It now re-fetches and re-evaluates until every pattern matches or a ~5 minute budget is spent,
  logging the asset count each round so a genuine absence is distinguishable from propagation.
  A dry run still evaluates once.

  Observed on html-to-markdown v3.12.1: the job ran three seconds after the final upload job
  completed, saw 1 asset, and reported 21 missing patterns — all of which were present on the
  release moments later. Every publish target had succeeded, so the run was marked failed on a
  release that was in fact complete. A release gate that cries wolf is one people stop reading.

### Added

- **`build-node-napi`: `cross-compile` input.** `napi build -x` swaps the cargo subcommand for
  cargo-zigbuild, the only way to produce a musl cdylib for another architecture. Without an
  input for it consumers hand-rolled the step, and those copies predate the switch from
  `napi artifacts` to per-leg staging, so `@napi-rs/cli` 3.9.1's all-targets-present check
  broke every zig-cross leg it touched. The action's own test fixture pinned `@napi-rs/cli`
  3.7.2, which has no such check, so the suite could not have caught it; it now tracks ^3.9.1,
  covers a musl cross-compile leg, and asserts on the staged artifact count (#66).
- **`retract-incomplete-release` action.** A publish run creates its release as a draft,
  promotes it out of draft early so cargo-binstall and the bottle builders have resolvable
  assets, then publishes the registry targets; when one fails, `release-report` put the
  release back into draft. That is safe only until a channel has been pointed at it. A
  Homebrew formula pins `root_url .../releases/download/<tag>` and a Scoop manifest pins the
  same asset URLs, so once either is pushed to its public tap or bucket the draft state stops
  being private bookkeeping and becomes a 404 for every `brew upgrade` — which is exactly how
  crawlberg v1.5.0 left the tap advertising assets nobody could download for two days
  (xberg-io/crawlberg#41). The new action takes the results of the jobs that publish those
  channels and retracts only when none of them published; otherwise it reports the incomplete
  release loudly and leaves it published, to be rolled forward by the next release. It never
  fails the step, since the caller has already failed the job on the release verdict.
- **`reusable-validate`: `r-install-deps-script` input.** `setup-r` installs the interpreter and
  nothing else unless it is handed a script — its dependency step is gated on
  `install-deps-script != ''` — and this workflow never passed one. An R snippet session whose
  `before` needs devtools or rextendr therefore aborted while preparing itself with "there is no
  package called 'devtools'", which `--strict` fails exactly like a real snippet failure: 289 of
  the 1102 errors in html-to-markdown's CI Lint, none of them an actual bad snippet. Callers pass
  the path of their own installer (html-to-markdown ships `scripts/ci/r/install-deps.sh`).
  Omitting the input preserves the previous install-nothing behavior.
- **`reusable-validate`: `setup-android` input.** A `kotlin_android` snippet session prepares
  itself by running `./gradlew assembleDebug`, and the job had no Android SDK, so it aborted with
  "SDK location not found. Define a valid SDK location with an ANDROID_HOME environment variable"
  — another 235 of those 1102 errors. Opt-in and defaulting to false because installing an SDK
  costs minutes on every run and only one caller validates kotlin_android snippets. Requires a
  JDK, so enable `setup-java` alongside it. (`.github/workflows/reusable-validate.yml`)
- **`reusable-validate`: `gradle-java-version` input.** `java-version` is the JDK every JVM tool
  in the job runs on, but Gradle — the Android Gradle Plugin especially — usually supports a
  narrower range than Maven does, and one `alef snippets check` drives a Maven session and a
  Gradle session from a single process, so the two cannot be separated by ordering steps or by
  scoping `JAVA_HOME` to one step. Setting this installs a second JDK and points Gradle at it
  through `org.gradle.java.home` in `GRADLE_USER_HOME/gradle.properties`, which Gradle resolves
  ahead of a project's own `gradle.properties` and ahead of the `JAVA_HOME` environment variable,
  leaving Maven and checkstyle on `java-version`. Only the Gradle build JVM moves; the `gradlew`
  launcher still starts on `JAVA_HOME`. Empty (the default) keeps one JDK for everything, exactly
  as before. (`.github/workflows/reusable-validate.yml`)

## [1.11.2] - 2026-09-01

### Fixed

- `publish-npm`, `publish-pypi`, `publish-maven`, `publish-nuget` and `publish-rubygems` strip a
  `-dryrun-<sha>` tag suffix before comparing `expected-version` to an artifact's own version.
  `1.11.0` gave those five the release-version guard without the strip that `publish-crates` and
  the shell-based actions received, so once `v1` moved they failed every dry run on a correct
  checkout. A guard that can only fail is worse than no guard. The strip keys on the literal
  `-dryrun-` marker rather than the first hyphen, so `1.9.0-rc.2` is still compared in full.
- `install-alef` sends its `GITHUB_TOKEN` on the release-asset download. The action already put
  the token in the script's environment and `resolve.sh` already used it, but the download did
  not: unauthenticated github.com requests from shared runners share a low per-IP rate limit, and
  a 403 there is indistinguishable from any other failure -- it exhausts the retries and falls
  through to the `cargo install --git` fallback, which succeeds. That is the shape that hid alef
  v0.79.5 shipping zero release assets.

## [1.11.1] - 2026-09-01

### Fixed

- `validate-versions` asserts that the canonical `Cargo.toml` version is the version being
  released. The `version` input was declared and wired into the step environment but never read,
  so the action only proved the language manifests agreed with each other — which a stale
  checkout satisfies exactly as well as a correct one. Five product repos rely on it as their
  release gate. Omitting the input preserves the previous consistency-only behavior.
- `publish-maven-gradle` reads the version from the generated POM when neither `gradle.properties`
  nor `gradle properties -q` reports one. Every Kotlin Android package declares its version only
  in the vanniktech plugin's `coordinates(...)` block, leaving `project.version` unset, so the
  guard failed closed on correct projects and could not run at all on the packages it was added
  for. A `gradle.properties` without a `version` key no longer aborts the step either.
- `check-registry` fails when its `tag` input names a different release than `version`. `alef
  check-registry` has no tag option, so the input could never redirect the query and was silently
  discarded while two repos passed it.
- Release-version guards strip a `-dryrun-<sha>` tag suffix before comparing, in
  `validate-versions`, `publish-crates`, `publish-gleam`, `publish-hex`, `publish-maven-gradle`,
  `publish-pub` and `publish-r-package`. A dry run synthesizes that tag, so `publish-crates`
  failed every dry run on a correct checkout. The assertion still runs on dry runs — that is
  where a stale checkout should surface, while nothing has been published.

## [1.11.0] - 2026-09-01

### Added

- `publish-npm`, `publish-pypi`, `publish-maven`, `publish-nuget`, `publish-rubygems`,
  `publish-gleam`, `publish-hex`, `publish-maven-gradle` and `publish-pub` take an optional
  `expected-version` and assert every artifact carries it before the first publish. A registry's
  "already published" response was previously treated as an idempotent skip regardless of the
  artifact's version, so a stale build concluded success having shipped nothing for the tag.
  Omitting the input preserves the previous behavior and warns.

### Fixed

- `publish-crates` requires the crates.io index to carry the release version behind an
  already-published skip, and verifies every crate manifest against the release version before
  the first publish.
- `publish-packagist` fails when the release version never appears on Packagist. The poll result
  was computed and discarded, so the action could not fail at all.
- `publish-r-package` asserts that `DESCRIPTION` declares the release version and selects the
  built tarball by that version, instead of uploading whichever tarball `ls` listed first.

## [1.10.2] - 2026-08-30

### Fixed

- `setup-chrome` now creates a PATH wrapper instead of a symlink, preserving macOS Chrome's
  application-bundle-relative framework lookup while keeping the cross-platform alias.

## [1.10.1] - 2026-08-30

### Fixed

- The `validate-versions` action workflow now exercises Alef's current workspace/crate schema and
  proves that a real manifest-version mismatch fails instead of accepting a vacuous smoke test.
- `setup-chrome` now exposes `chrome-path` and adds a stable `google-chrome` alias to `PATH` on
  every platform, including macOS installations whose application binary is not on `PATH`.
- `verify-release-assets` now honors an explicit `GH_REPO` override before the calling workflow's
  `GITHUB_REPOSITORY`; its workflow verifies the current immutable Alef `v0.79.2` release.

## [1.10.0] - 2026-08-30

### Fixed

- `task test` now honors every configured pytest test path instead of overriding collection with
  `tests/`, so the 63 per-action tests are part of the documented release gate. The unit workflow
  also runs when `Taskfile.yml` or `reusable-validate.yml` changes, preventing either gate from
  being modified without executing its regression tests.
- `free-disk-space-linux` additionally prunes dangling Docker images while retaining tagged images
  prepared for later Docker actions. Its workflow now requires at least 512 MiB of reclaimed space
  and still verifies that a pre-pulled tagged image survives cleanup.

### Changed

- This minor release is the supported rollout of the reusable Go 1.26 default introduced in
  v1.9.1, reflecting that the default changes behavior for callers that do not override it.

## [1.9.1] - 2026-08-30

### Fixed

- **`free-disk-space-linux` preserves Docker-based actions prepared by the runner.** Cleanup no
  longer runs `docker system prune`, which could delete the already-pulled cargo-deny action image
  before its step executed. It still removes stopped containers, unused networks and volumes, and
  builder cache without pruning images.

- **CI now runs the per-action test suites it had been silently skipping.** `testpaths` listed only
  the root `tests/`, and the workflow passed `pytest tests/` explicitly, which overrides `testpaths`
  anyway — so the 63 tests under `check-r-package/`, `publish-github-release/` and
  `publish-r-package/` never ran. That is how `test_upload_artifacts` kept asserting an exit code
  the script had stopped returning. Collection needs `--import-mode=importlib`, because every
  `tests/` directory has an `__init__.py` and they otherwise all resolve to the same `tests`
  package. (`pyproject.toml`, `.github/workflows/test-unit.yml`)

### Changed

- `reusable-validate` defaults its optional Go toolchain to 1.26, matching the consumer workspaces
  and preventing golangci-lint from type-checking against a newer standard library than the module
  declares. Callers can still override `go-version` explicitly.

- Type checking runs **Pyrefly**, matching the pre-commit hook in `poly.toml`;
  the CI step mirrors that hook's per-action import search paths.
  (`.github/workflows/test-unit.yml`, `pyproject.toml`, `README.md`)

- `test_upload_artifacts.py` converted from `unittest.TestCase` classes to pytest functions,
  matching `test_ensure_release.py`. (`publish-github-release/tests/test_upload_artifacts.py`)

## [1.9.0] - 2026-08-30

### Changed

- `reusable-validate` installs golangci-lint from its released binary instead of `go install`.
  Resolving the module through `sum.golang.org` failed byte-identically across several days and
  unrelated commits — the same two modules and the same tile paths every time — so it was a
  deterministic failure, not a flake, and retrying never cleared it. The install script is fetched
  at the immutable version tag (`v2.12.2` by default), never at a moving ref such as `master`,
  so an upstream change cannot start running in every consumer's CI without review.

- **BREAKING: `install-alef` no longer silently builds `main` when the pinned version has no release.**
  When the release archive was missing, the action fell back to `cargo install --tag v$version`, and when
  that failed too it fell back to `--branch main` with only an informational log line. Any repo pinning a
  version that was never tagged therefore got an unpinned `main` build while every downstream freshness
  gate reported success — the pin examined nothing. The tag build is still attempted (it covers the
  tag-vs-binary-upload race), but a failure now fails the job with a `::error::` naming the version.
  The old behaviour is available per-call via the new `allow-unreleased: true` input, which builds `main`
  and emits a `::warning::` that the binary is not the requested version.
  (`install-alef/action.yml`, `install-alef/scripts/unix.sh`, `install-alef/scripts/windows.ps1`)

### Added

- **`publish-scoop-manifests` publishes Windows CLI manifests to a Scoop bucket.** New composite
  action that renders Scoop app manifests from per-app templates, substituting the version, tag,
  and the SHA256 of each Windows release asset, then writes them into a checked-out bucket. The
  counterpart of `publish-homebrew-source-formulas`, and deliberately its near-twin so the two
  stay easy to diff — same config/template split, same dry-run zero-SHA behaviour, same "the
  caller commits" contract. Two differences matter. Rendered output is parsed as JSON before it
  is written, so a template that renders malformed JSON fails the step instead of landing in the
  bucket and breaking `scoop update` for every app in it, not just the one being published. And
  Scoop's `autoupdate` blocks contain a literal `$version` that must be written `$$version` in
  the template, because `string.Template` would otherwise substitute the current release's
  version and silently freeze autoupdate on it.
  (`publish-scoop-manifests/action.yml`, `publish-scoop-manifests/scripts/render.py`,
  `publish-scoop-manifests/README.md`, `tests/test_publish_scoop_manifests.py`,
  `.github/workflows/test-publish-scoop-manifests.yml`)

- **`prepare-release-metadata` exposes `release_scoop`.** Consumer pipelines can gate a
  Scoop-bucket publish job the way they already gate `publish-homebrew-formula` on
  `release_homebrew`. Requires an alef build that recognises `scoop` as a release target.
  (`prepare-release-metadata/action.yml`)

- **`reusable-validate` can enforce fixture-backed documentation snippets.** Callers can opt in with
  `check-fixture-snippets: true`; the job installs `alef` through `install-alef@v1` (using the new
  `alef-version` input, default `latest`), generates configured E2E fixture snippets, fails on tracked
  drift, and runs `alef snippets check --strict --cache off`.
  (`.github/workflows/reusable-validate.yml`)

### Fixed

- **`build-php-extension` no longer leaves internal path-deps in the Windows out-of-workspace build.**
  The isolated build copies the binding crate alone, so a sibling `path = "../<core>"` in its manifest
  resolves against the build directory rather than the workspace. The Linux/macOS branch has stripped
  those since 579b492, but the Windows branch runs inline pwsh and never received the equivalent, so
  cargo died on `failed to read <build-dir>\<core>\Cargo.toml (os error 3)` — a `PHP (windows)` job
  failing on its own while every Unix leg of the same matrix passed. The stripping is now a
  `strip-internal-paths.ps1` sibling of `deinherit-workspace.ps1` and runs on both branches; a
  `windows-latest` job asserts its output, and the Linux suite now covers the path-strip it never did.
  (`build-php-extension/action.yml`, `build-php-extension/scripts/strip-internal-paths.ps1`)

- **`check-registry` no longer reports every failed check as "exit code 0" and then crashes on jq.**
  The retry loop used `if alef ...; then return 0; fi` followed by `local exit_code=$?`. An `if` with
  no `else` leaves `$?` at 0 when the condition is false, so a genuine failure was logged as
  "Attempt N failed with exit code 0", and after the retries were exhausted the function returned 0
  with empty stdout. `record_result` then handed that empty string to `jq --argjson`, which exits 2
  with "invalid JSON text passed to --argjson" — turning five HTTP 403s from the GitHub API into a
  red job in alef's v0.66.0 publish run while every real job, including the crates.io publish itself,
  had succeeded. The status is now captured off the command rather than off a consumed `if`, each
  attempt's stdout is buffered so a failed attempt cannot contaminate a later success, and a check
  that cannot be completed or parsed is recorded as `false` (not published) with a `::warning::`
  rather than crashing the step — which is what every caller already assumes, and what keeps a
  transient registry hiccup from stranding a release.
  (`check-registry/action.yml`)

- **`fetch-test-documents` no longer re-downloads the entire corpus whenever `corpus.lock.json` changes.**
  The `actions/cache` step had an exact `key` and no `restore-keys`, so a one-document manifest edit
  invalidated every cache and every job in every consuming repo re-pulled the full selection from the
  bucket — measured at ~420 GiB of GCS egress across ten days and five lock-file edits. The key is now
  `fetch-test-documents-v1-<include-hash>-<manifest-hash>` (include hash leading, so caches stay scoped
  per `include` selection rather than a narrow job restoring and re-saving the whole corpus), with
  `restore-keys` falling back to the include-hash prefix. `fetch.sh` already skipped objects present and
  hash-verified, so a manifest bump is now a delta fetch. New `restore-prefix` output on the cache-key
  step. (`fetch-test-documents/action.yml`, `fetch-test-documents/scripts/compute-cache-key.sh`)

- **`publish-github-release` no longer reports success when its artifact glob matches zero files.**
  `upload_artifacts.py` printed "No artifact files matched, skipping upload" and exited 0 whenever
  `expand_artifact_patterns` returned nothing, so a build that produced no output silently skipped
  the upload and left a release with zero assets reported as a successful publish. An audit of all
  15 call sites across `alef`, `tree-sitter-language-pack`, `liter-llm`, `html-to-markdown`,
  `crawlberg` and this repo found none that can legitimately pass an `artifacts` glob matching
  nothing, so the empty case now exits 1 and names the unmatched pattern. The new `fail-if-empty`
  input (default `"true"`, mirroring `upload-release-assets`) restores the warn-and-continue
  behaviour per call for genuinely optional uploads.
  (`publish-github-release/action.yml`, `publish-github-release/scripts/upload_artifacts.py`)

- **`reusable-validate` installs Node/pnpm and wasm-pack before the strict snippet check.**
  The job set up Rust, Python, Java, Go, Ruby, Dart, Elixir and clang-format but no JavaScript
  toolchain, so `alef snippets check` aborted while preparing a wasm snippet session with
  `before command failed: sh: 1: pnpm: not found` — the session builds the wasm-bindgen package
  through `pnpm run build:all`/`wasm-pack` because the generated `pkg/` is gitignored. Both
  toolchains are now installed via `setup-node-workspace@v1` and `setup-wasm-pack@v1`, gated on
  `check-fixture-snippets` so lint-only callers are unaffected, and ordered after the drift check
  so a `pnpm install` that refreshes `pnpm-lock.yaml` cannot be misreported as generated-file drift.
  (`.github/workflows/reusable-validate.yml`)

- **`publish-npm` no longer reports a package npm accepted as a failed publish.**
  The post-publish presence check polled `registry.npmjs.org` for ~30s and exited 1 when the version
  was not yet readable, but npm's own post-publish notice says a package "may take a few minutes to
  become available". `@xberg-io/liter-llm` 1.17.3 published all six napi platform packages, tripped the
  check on one of them, and exited before the main package was published — leaving `@xberg-io/liter-llm`
  at 1.16.0 with `optionalDependencies` pinning platform versions that only existed at 1.17.3; the same
  race stranded crawlberg 1.3.2's WASM package. The check now polls for a full 5 minutes with capped
  exponential backoff, runs only after every package has been published rather than between publishes,
  and is advisory: a version npm accepted is counted as published and reported with a `::warning::`
  when the read side has not caught up, so it can no longer abort the publishes that follow it. Only
  npm rejecting a publish still fails the step.
  (`publish-npm/scripts/publish.py`)

- **`build-php-extension` no longer leaves workspace inheritance in the manifest it builds out of tree.**
  The Windows branch stripped inheritance with `-replace '^\s*workspace = true\s*$', ''`, which only matches
  the bare form. Alef-generated manifests use the dotted form (`version.workspace = true`), so nothing was
  stripped and cargo failed with "error inheriting `version` from workspace root manifest's
  `workspace.package.version` ... failed to find a workspace root" — every Windows leg of a PHP release.
  Both branches now resolve inheritance against the workspace manifest instead of deleting it: the dotted
  form, the inline-table form (`version = { workspace = true }`) and the bare form are all recognised,
  `[workspace.package]` and `[workspace.dependencies]` values are substituted in, `readme`/`license-file`
  are dropped because they name files left behind at the workspace root, and a form that cannot be resolved
  fails with a message naming the line instead of producing a manifest cargo will reject.
  (`build-php-extension/action.yml`, `build-php-extension/scripts/deinherit-workspace.ps1`,
  `build-php-extension/scripts/build-out-of-workspace.sh`)

- **`build-php-extension` reports a Windows build failure as a build failure.**
  `$ErrorActionPreference = "Stop"` does not abort PowerShell on a native command's non-zero exit, so
  `cargo update` and `cargo build --release` could both fail and the step carried on until `Copy-Item`
  reported the missing `.dll` — a missing-artifact message for what was a manifest-parse error. Every
  native command in the Windows steps now checks `$LASTEXITCODE`, and a build that produces no library
  fails with a message naming the expected path.
  (`build-php-extension/action.yml`)

- **`reusable-check-registries` no longer loses per-registry results to matrix collision.**
  The `check` job declared a job-level `outputs: result: ...` while running under a matrix
  strategy; a matrix job has one output namespace shared by every leg, so every registry's
  result overwrote every other, and only whichever leg happened to finish last survived —
  non-deterministically. Every caller gate built on `fromJson(needs.check-registries.outputs.results).<name>`
  was reading an incomplete map, so a missing key evaluated as not-yet-published regardless of
  the real registry state. Each leg now writes its own result to a uniquely-named artifact, and
  a separate `aggregate` job fans them back in with `jq -s add`, a union over disjoint keys that
  cannot depend on completion order. The per-leg verdict is written with `jq --arg`, not
  `--argjson`: callers compare `fromJson(...).<name> != 'true'`, a string comparison, and
  `--argjson` would have parsed the value into a JSON boolean — GitHub Actions casts a
  boolean/string mismatch to numbers, `true` to `1` and `'true'` to `NaN`, so `true != 'true'`
  is always true and every gate would have failed open again, just via value type instead of
  the collapsed key. A check step that succeeds but sets no `all-exist` output now fails the
  leg loudly instead of writing a silent empty-string verdict, which would have failed open the
  same way.
  (`.github/workflows/reusable-check-registries.yml`, `tests/test_reusable_check_registries.py`)

- **`build-php-extension` no longer corrupts its own `extension-path` output.** The build script's
  stdout is read straight into `$GITHUB_OUTPUT`, but on any crate that inherits `workspace = true`
  it also printed `Stripped workspace inheritance from binding crate Cargo.toml` there. The output
  value then spanned two lines, the second carried no `=`, and the runner rejected the entire file
  command (`Unable to process file command 'output' successfully` / `Invalid format '<path>'`),
  failing every matrix leg of the PHP build. The progress line and the build commands' stdout now
  go to stderr, and the caller keeps only the last stdout line and writes it with the heredoc
  delimiter form, so a stray line can no longer break the write.
  (`build-php-extension/action.yml`, `build-php-extension/scripts/build-out-of-workspace.sh`)

- **`build-python-sdist` split-layout isolation keeps the manifest's README.** The isolated
  single-member workspace copied only the python package dir and the binding crate, so a crate
  carrying `readme.workspace = true` (or a crate-relative `readme = "../../README.md"`) pointed at
  a file that did not exist in the temp tree and maturin failed the whole build with
  `Failed to read Readme specified in Cargo.toml`. The referenced file is now materialized at the
  path the isolated manifest resolves to — inherited paths relative to the workspace root, literal
  paths relative to the crate — so the sdist keeps its real long_description instead of failing or
  shipping an empty description. Nothing is copied when the manifest declares no readme.
  (`build-python-sdist/scripts/build-out-of-workspace.sh`)

- **`wait-for-package` verifies maven against repo1 and accepts `group:artifact`.** The maven check
  queried `search.maven.org/solrsearch`, whose index lags the repository by hours, and it required
  the group as a separate `maven-group-id` — so a caller passing `package: io.xberg:html-to-markdown`
  with no group id burned every attempt reporting "not yet available" for an artifact that was
  already downloadable from Maven Central. The check now resolves the coordinate from either form
  and asks `repo1.maven.org/maven2/<group>/<artifact>/<version>/` directly, which is what consumers
  actually resolve against.
  (`wait-for-package/action.yml`, `wait-for-package/scripts/wait.py`)

- **`wait-for-package` supports the hex, nuget and packagist registries.** All three are passed by
  the generated publish workflows, none had a handler, and the action answered a successful publish
  with `Error: Unsupported registry` and a failed job. `hex` reads `hex.pm/api/packages/<name>`,
  `nuget` the v3 flat container, and `packagist` the `repo.packagist.org` metadata endpoint that
  Composer itself resolves against (accepting both `1.2.3` and `v1.2.3` tags).
  (`wait-for-package/action.yml`, `wait-for-package/scripts/wait.py`)

- **`build-php-extension` and `build-python-sdist` no longer die on macOS runners when the
  binding crate inherits workspace metadata.** Both isolation scripts read `[workspace.package]`
  with `sed -n '/.../,/^\[/p' | head -n -1`. A negative `head` count is a GNU extension; BSD
  `head` answers `head: illegal line count -- -1` and exits 1, which under `set -euo pipefail`
  killed the whole build (seen as every `macos-arm64` PHP job failing while the linux matrix
  passed). Both now use the POSIX `sed '$d'`, which drops the same trailing section header.
  The existing test fixture declared a bare `[workspace]` with no `[workspace.package]`, so the
  affected branch never executed under test; a fixture that does declare it has been added,
  along with a repo-wide guard against `head -n -N` in any shell script.

## [1.8.133] - 2026-08-15

### Added

- **`verify-platform-packages` action.** Asserts that every platform package a napi-style parent
  manifest declares in `optionalDependencies` actually exists: `mode: binaries` (pre-publish) requires
  each declared platform directory to hold a non-empty `*.node` and carry the parent's version, and
  `mode: registry` (post-publish) requires each declared package to resolve on the registry at the
  parent version, reusing `wait-for-package`'s polling and backoff for every name rather than a
  hardcoded subset. The declared set comes from `optionalDependencies` and the expected cardinality
  from `napi.targets` (or an `expected-count` override), so both failure modes behind
  html-to-markdown#459 — `napi create-npm-dirs` materialising a directory for every configured target
  regardless of which build legs ran, and a post-publish gate that named only 2 of 8 packages — fail
  the step. Examined counts are printed on every run, and an empty `optionalDependencies`, a platform
  glob that matches nothing, a declared/discovered set mismatch, or any count mismatch is a hard
  failure rather than a silent pass. (`verify-platform-packages/`,
  `.github/workflows/test-verify-platform-packages.yml`, `tests/test_verify_platform_packages.py`)

## [1.8.124] - 2026-08-07

### Fixed

- **`check-registry` extra-package results now reach the caller.** The action accepted
  `extra-packages` and wrote one `$GITHUB_OUTPUT` key per line, but a composite action
  propagates only the outputs its `outputs:` block declares — and it declared just `exists`.
  Every extra key arrived at the caller as an empty string, so every guard built on one was
  dead: crawlberg's v1.2.1 publish run shows the consuming step evaluating
  `if [[ "false" == "true" && "" == "true" && "" == "true" && "" == "true" ]]`. The extras are
  now folded into two declared outputs — `all-exist` (primary and every extra exist) and
  `results` (a JSON object keyed by `exists` plus every extra key) — and the undeclared bare
  keys are gone. `reusable-check-registries` reports `all-exist` per check instead of `exists`,
  so a check with extra packages no longer reports "published" on the strength of the primary
  package alone. Callers reading `steps.<id>.outputs.<key>` for an extra package must move to
  `all-exist` or `fromJSON(...outputs.results).<key>`.
  (`check-registry/action.yml`, `.github/workflows/reusable-check-registries.yml`,
  `tests/test_check_registry.py`)

- **`fetch-test-documents` works on Windows runners.** The action invoked its scripts via
  `${{ github.action_path }}` inlined into a bash `run:` body; on Windows that expands to
  `D:\a\_actions\...`, whose `\a` and `\_` bash reads as escape sequences, collapsing the path and
  failing with exit 127. It now passes `$GITHUB_ACTION_PATH` through the environment and converts it
  (and `runner.temp`, which has the same problem) with `cygpath` where available.
  (`fetch-test-documents/`)

## [1.8.123] - 2026-08-07

### Added

- **`fetch-test-documents` action.** Materialises binary fixtures from the public
  `xberg-test-documents` GCS bucket into a checked-out `test_documents` submodule, replacing
  `git lfs pull` as the corpus moves to content-addressed storage. Selects a subset via `include`
  glob patterns matched against `corpus.lock.json`, dedupes matched entries by sha256, downloads
  each unique object in parallel (`concurrency`, default 8), verifies every download's checksum,
  and writes it to every path that references it — needing no credentials since the bucket is
  public. Caches the object store via `actions/cache` keyed on the manifest content and normalised
  include patterns, and is safe to run twice in the same job. Adds `test-fetch-test-documents.yml`,
  which exercises the live bucket with no credentials configured so a reintroduced auth requirement
  fails in CI rather than only on fork PRs. (`fetch-test-documents/`,
  `.github/workflows/test-fetch-test-documents.yml`)

## [1.8.122] - 2026-08-06

### Fixed

- **The title validators guide outside contributors instead of failing them.** A non-conforming issue
  or PR title produced a red X and no feedback in the thread itself, and because `apply-label` and
  `add-to-project` both `needs:` the title job, an outside contributor's issue was dropped from
  labeling and off the project board entirely. The hard failure now applies only when
  `author_association` is `OWNER`, `MEMBER` or `COLLABORATOR`; anyone else gets a single guidance
  comment (created once, updated thereafter via a hidden marker), a `needs-triage` label, and a green
  run. Every mutation is best-effort, since a fork PR runs with a read-only `GITHUB_TOKEN` in exactly
  this case and a failed courtesy comment must not restore the red X.
  (`.github/workflows/reusable-validate-issues.yml`, `.github/workflows/reusable-validate-pr.yml`)

## [1.8.121] - 2026-08-06

### Fixed

- **`install-alef` requests the msvc Windows archive.** alef builds its Windows release on
  `windows-latest`, whose default toolchain is msvc, so the `-gnu` asset name this asked for has
  never existed — every Windows run 404'd and fell through to the slower release-API lookup.
  (`install-alef/scripts/windows.ps1`)

## [1.8.120] - 2026-08-06

### Fixed

- **`reusable-validate` resolves the Elixir binding's deps.** poly delegates Elixir formatting to
  `mix format`, which reads the project's `.formatter.exs` — and `import_deps: [:rustler]` there
  needs the deps on disk. Without them `mix format` errors, poly logs a warning and treats the file
  as unchanged, so Elixir drift passes CI unnoticed. Adds a best-effort `mix deps.get` and an
  `elixir-working-directory` input (default `packages/elixir`), mirroring the existing `dart pub get`
  and `uv sync` steps. (`.github/workflows/reusable-validate.yml`)

## [1.8.119] - 2026-08-06

### Fixed

- **`publish-npm` no longer reports a failed publish as a success.** `ALREADY_PUBLISHED_PATTERN`
  matched a bare `already exists`, which also matches Sigstore/Rekor's `entry already exists` and
  other unrelated errors; the skip branch then discarded npm's output, so the real failure left no
  trace. `@xberg-io/html-to-markdown` 3.10.5 and 3.10.6 were both logged as "Package already
  published, skipping" while the registry stayed on 3.10.4 — every platform sub-package advanced
  and the umbrella package did not. The pattern is now limited to npm's version-conflict wording,
  the npm output is always printed on the skip path, and both publish modes confirm the version is
  retrievable from `registry.npmjs.org` before reporting success.
  (`publish-npm/scripts/publish.py`)
- **`reusable-validate` installs the pinned clang-format.** The workflow set up Rust, Python, Java,
  Go, Ruby, Dart, and Elixir but never a C toolchain, so `poly fmt --check` used the runner image's
  clang-format 18 — the exact version 1.8.118 pinned away from. crawlberg's CI Lint failed on three
  generated C# files that are correct under the pinned 22.1.8. Installed unconditionally: an absent
  formatter makes poly skip those files silently, which is how drift reaches `main`.
  (`.github/workflows/reusable-validate.yml`)
- **`publish-gleam` defaults to Gleam 1.18.** `gleam new` resolves `gleam_stdlib` at its latest
  release, which requires a newer compiler than the pinned 1.6 — `gleam build` failed with
  "Incompatible Gleam version", and the dry-run test has been red since at least 2026-08-05.
  (`publish-gleam/action.yml`, `.github/workflows/test-publish-actions.yml`)

### Added

- **`setup-c-cpp-tools` gains an `install-cppcheck` input** (default `true`). Jobs that only need
  clang-format can skip cppcheck, whose Linux path builds from source on a version miss.
  (`setup-c-cpp-tools/action.yml`, `setup-c-cpp-tools/scripts/{linux,macos}.sh`)

## [1.8.118] - 2026-08-05

### Fixed

- **`setup-c-cpp-tools`: clang-format is pinned to one version on every platform.** It came from
  `apt` on Linux and `brew` on macOS, which currently ship 18 and 22. Those disagree about C#
  nullable types — 18 rewrites `object? inner;` to `object ? inner;` — and clang-format's output is
  what `poly fmt --check` compares against, so a tree formatted on macOS failed CI on Linux with no
  way to reproduce it locally (seen on crawlberg, whose CI Lint failed on three generated C# files
  that were already correct). Both platforms now install the PyPI `clang-format` wheel at a pinned
  `clang-format-version` (default `22.1.8`) into a venv, which also avoids PEP 668 on the runners'
  system python. cppcheck was already pinned this way; clang-format was the outlier.
  (`setup-c-cpp-tools/action.yml`, `setup-c-cpp-tools/scripts/{clang-format,linux,macos}.sh`)

### Added

- `test-setup-c-cpp-tools` workflow: asserts both runners resolve the pinned clang-format and that
  a C# nullable type survives a format round-trip.

## [1.8.117] - 2026-08-05

### Fixed

- **`install-task`: resolving `latest` no longer fails on the anonymous API rate limit.** The action
  never passed a token, so `api.github.com` was called unauthenticated at 60 requests/hour per
  runner IP — shared by every job on it. On Windows that was fatal: the script had no retry and no
  fallback, so `Install Task` died with `API rate limit exceeded` (hit on an html-to-markdown Node
  build). A `github-token` input (default `${{ github.token }}`) now authenticates the lookup on
  both platforms, and the Windows script falls back to the credential-free `/releases/latest`
  redirect, downloads the stable asset URL directly instead of reading it from release metadata,
  and retries the download. (`install-task/action.yml`, `install-task/scripts/windows.ps1`)
- **`install-task`: a pinned `version` works on Unix.** `version: "3.51.1"` was passed through
  verbatim, but taskfile.dev's installer and the release URLs both want the git tag, so all six
  attempts failed with `unable to find '3.51.1'`. Only `latest` worked, because resolving it
  already yields a v-prefixed tag. The version is now normalised the same way the Windows script
  has always done. (`install-task/scripts/unix.sh`)

## [1.8.116] - 2026-08-05

### Fixed

- **`setup-rust`: the musl `CC`/linker export no longer defeats zig cross-compilation.** For any
  `*-unknown-linux-musl` target the action exported `CC_<target>`, `AR_<target>` and
  `CARGO_TARGET_<TARGET>_LINKER=musl-gcc`. `cargo-zigbuild` and `cargo-xwin` set those with
  `add_env_if_missing`, so the exported values won and the build linked with `musl-gcc` even when
  the caller had installed zig and asked `napi build -x` for a zig cross-compile. That cannot link a
  musl cdylib — rustc passes `-lgcc_s` and Ubuntu's musl sysroot has no `libgcc_s.so.1` — and for a
  foreign architecture it cannot produce anything at all, since `musl-gcc` is a wrapper around the
  host gcc. Both of html-to-markdown's musl Node bindings failed this way at publish time. Two
  changes: a new `configure-musl-cc` input (default `"true"`, set `"false"` to leave the variables
  to the cross toolchain), and the export is now skipped with a warning when the target
  architecture differs from the runner's. (`setup-rust/action.yml`,
  `setup-rust/scripts/add-target.sh`)

## [1.8.115] - 2026-08-05

### Fixed

- **`reusable-validate`: pyrefly resolves imports against the synced venv.** It type-checks with whatever interpreter it is handed — the runner's system Python — so every third-party import in a binding package read as `missing-import` regardless of what `uv sync` installed. The venv is now put on `PATH`/`VIRTUAL_ENV` after the sync. (`.github/workflows/reusable-validate.yml`)

### Added

- **`reusable-validate`: `python-extra-projects` input.** A binding package outside the root uv workspace has dependencies the root `uv sync` never installs (tree-sitter-language-pack's `packages/python` needs `tree-sitter`). Newline-separated project directories listed here are installed into the venv with `uv pip install -e`. (`.github/workflows/reusable-validate.yml`)

## [1.8.114] - 2026-08-05

### Added

- **`reusable-validate`: Go, Ruby, Dart and Elixir toolchain opt-ins.** The workflow could install only Rust, Python and Java, so the five whole-project checks poly drives that need another toolchain — `golangci-lint`, `rubocop`, `steep`, `dart-analyze`, `credo` — could not run in CI. Consumers worked around that by setting `[lint] workspace = false`, which disabled poly's entire workspace phase and left those five linters running in the git pre-commit hooks only, where CI never saw them. New `setup-go`, `setup-ruby`, `setup-dart` and `setup-elixir` inputs (each with version and working-directory companions) install what those checks need, so the workaround can be removed. (`.github/workflows/reusable-validate.yml`)

### Fixed

- **The issue-title fixtures test the regex that actually ships.** `test-validate.yml` still asserted the unscoped `^(bug|feat|…): .{8,}$` that v1.8.111 replaced, so it would have passed even if the scope support were reverted. Synced to the live regex and added scoped-title cases plus uppercase-scope and empty-scope negatives. (`.github/workflows/test-validate.yml`)

## [1.8.113] - 2026-08-05

### Fixed

- **`Unit tests / lint` is green again.** `lint.select = ["ALL"]` picked up ruff's new `CPY001` (missing copyright notice) on a dependency bump, failing every Python file in the repo — 73 errors. `CPY` is now ignored in `pyproject.toml`, matching what `poly.toml` already did. Also removed the two `# noqa: S310` directives ruff now reports as unused (`RUF100`) and made the boolean release flags of `create_release`/`update_release` keyword-only so they stay under the positional-argument limit (`PLR0917`). (`pyproject.toml`, `publish-github-release/scripts/`, `publish-nuget/scripts/publish.py`)
- **`upload-release-assets`: `remote_asset_size` no longer returns an implicit `Any`.** The size read out of the API payload is now type-narrowed before it is returned, which `pyrefly` rejected. (`upload-release-assets/scripts/upload_assets.py`)

## [1.8.112] - 2026-08-05

### Fixed

- **`upload-release-assets`: a re-uploaded asset no longer fails the job.** The release upload API is not idempotent: when a request reaches GitHub but its response is lost, `gh` retries and the retry returns HTTP 422 `ReleaseAsset.name already exists` even though the asset uploaded correctly — turning a successful publish into a red job (observed on `liter-llm` v1.15.0, where all four C FFI assets were present and `state=uploaded` while the job reported failure). `upload_one` now treats the upload as done when the release reports an asset of the same name whose size matches the local file, and otherwise retries up to three times with backoff before raising. A size mismatch — a genuinely stale asset — still fails. (`upload-release-assets/scripts/upload_assets.py`)

## [1.8.111] - 2026-08-03

### Fixed

- **`reusable-validate-issues`: accept scoped conventional-commit issue titles.** The title regex `^(bug|feat|docs|chore|refactor|test|ci|perf|build): .{8,}$` only permitted a bare `type:` prefix and rejected valid scoped titles like `feat(cli): …`. Added an optional scope group `(\([a-z0-9._-]+\))?` so `type(scope): …` passes while the 8-char minimum body and the type list are unchanged. (`.github/workflows/reusable-validate-issues.yml`)

## [1.8.110] - 2026-08-01

### Fixed

- **`reusable-binstall-verify`: authenticate the GitHub API calls `cargo binstall` makes.** The install job ran `cargo-bins/cargo-binstall` and `cargo binstall` with no `GITHUB_TOKEN` in scope, so its release-asset resolution hit the anonymous 60 req/hr GitHub API limit and 403'd on busy runners — reliably on `aarch64-apple-darwin`, where binstall's retry backoff outlasted the step deadline and failed the whole verify (and thus gated releases). Added a job-level `env: GITHUB_TOKEN: ${{ github.token }}` so both the setup action and the resolve calls authenticate (5000 req/hr). Uses the ambient caller token; needs only the `contents: read` callers already grant, so no consumer or `secrets:` change is required. (`.github/workflows/reusable-binstall-verify.yml`)

## [1.8.109] - 2026-08-01

### Added

- **`reusable-binstall-verify`: new reusable workflow that installs a released CLI via `cargo binstall` and smoke-tests it across a target matrix.** Pairs with `reusable-cli-release.yml` — that workflow uploads the `<asset-prefix><target>` archives, this one proves consumers can `cargo binstall` them from GitHub Releases. Asset-scheme agnostic: the download URL and in-archive binary path come from the consuming crate's `[package.metadata.binstall]`, so it only needs `package-name`, `binary-name`, and `manifest-path`. Inputs also cover a `smoke-command` override (for CLIs whose binary bundles runtime libs binstall does not place), a `targets` override (windows-gnu / reduced matrices), and a `git-url` fallback for CLIs not published to crates.io. (`.github/workflows/reusable-binstall-verify.yml`)

## [1.8.107] - 2026-07-31

### Added

- **`reusable-validate`: `setup-java` input to install a JDK for poly's checkstyle project check.** poly runs `mvn checkstyle:check` as a whole-project check against Java bindings; checkstyle 13.x requires a JDK 21+ while GitHub runners default to 17, so the check died with `UnsupportedClassVersionError` (class file version 65.0 vs 61.0). New opt-in `setup-java` (default `false`) plus `java-version` (default `"21"`) and `java-distribution` (default `"temurin"`) inputs add an `actions/setup-java@v5` step before poly runs. Backward-compatible — callers that don't set `setup-java` are unaffected. (`reusable-validate.yml`)

## [1.8.106] - 2026-07-30

### Fixed

- **`homebrew-build-bottles`: pin `homebrew/core` to match the pinned Linux brew.** The Linux leg pins brew to 6.0.12 (to dodge the 6.0.13 `--build-bottle` regression) but `HOMEBREW_NO_INSTALL_FROM_API=1` makes brew evaluate core formulae from the on-disk `homebrew/core` tap, which `install.sh` clones at latest. Core formulae adopted the `run` install-steps DSL in 6.0.13, which 6.0.12 can't parse, so dependency import (ca-certificates, …) died with `undefined method 'run' for an instance of Homebrew::InstallSteps::DSL` — silently failing **every** Linux bottle after the pin landed (crawlberg v1.0.11/v1.0.12: both Linux legs red → the merge-bottle-DSL job was skipped → the published tap formula was left with `url` at the new version but the bottle block frozen at v1.0.10, so `brew` composed a 404 bottle URL). The Linux path now clones `homebrew/core` at the commit contemporaneous with the brew tag (a blobless shallow clone bounded to a few days around the tag) so on-disk formula syntax matches the running brew, restoring the v1.0.10-era known-good combination. (`homebrew-build-bottles/scripts/build-bottles.sh`)

## [1.8.105] - 2026-07-29

### Removed

- **Removed `setup-openssl` action and `linux-features` input from build actions.** kreuzberg migrated all TLS to pure rustls + OS-native trust stores (ureq platform-verifier, ort tls-rustls), eliminating OpenSSL from the build entirely. The `setup-openssl` action which installed libssl-dev/OpenSSL is no longer used. The `linux-features` input (which passed `kreuzberg/openssl-vendored` to enable OpenSSL vendoring) is removed from all build actions: `build-rust-cli`, `build-rust-ffi`, `build-go-ffi`, `build-java-natives`, `build-csharp-natives`, `build-elixir-natives`, `build-swift-artifactbundle`. The musl builders (Alpine `apk add` lines) no longer install `openssl-dev`. Tests for the removed `linux-features` parameter have been deleted. (`setup-openssl/` action removed entirely, all `*-features` inputs and plumbing removed from 7 build actions + musl builders, `tests/test_build_ffi.py`)

### Added

- **`render-runtime-json` action: render a NuGet `runtime.json` from a `runtime.json.template` before `dotnet pack`.** alef now emits `packages/csharp/<Namespace>/runtime.json.template` (a RID-fallback graph with a literal `{{VERSION}}` placeholder) for every C# binding package, and the consumer's csproj has a `RequireRuntimeJson` target that hard-errors during `dotnet pack` unless a rendered, placeholder-free `runtime.json` sits beside it. The new composite action substitutes the release version for `{{VERSION}}`, asserts the result is placeholder-free valid JSON, and writes it to the template path with the `.template` suffix stripped (or an explicit `output-path`); emits the written path as `rendered-path`. (`render-runtime-json/action.yml`, `render-runtime-json/scripts/render.py`, `tests/test_render_runtime_json.py`)
- **glibc-2.28 floor for gnu-target Linux release artifacts via cargo-zigbuild.** The gnu binaries (CLI, Go/Java/C#/Dart/C FFI, Elixir NIF, Node) build natively on `ubuntu-24.04` and so inherited its glibc 2.39, even though neither the Rust code nor the statically-linked tesseract/leptonica C++ needs symbols that new — excluding RHEL 8/9, Debian 12, Ubuntu 22.04, Amazon Linux 2. Each affected build action gains a `glibc-version` input (`GLIBC_VERSION` env in the script-based ones); when it is set AND the target is `*-linux-gnu`, the action runs `cargo zigbuild --target <triple>.<glibc>` instead of `cargo build` and Zig links against the requested glibc so the artifact runs on older distros. **The input is opt-in (default empty = plain `cargo build`)** so these shared actions stay backward-compatible for every other polyrepo consumer — only callers that also install Zig + `cargo-zigbuild` and pass `glibc-version` (kreuzberg's `publish.yaml` passes `2.28`) change behaviour. Validated locally: a final ELF statically linking tesseract+leptonica reports a max requirement of exactly `GLIBC_2.28`. Because Zig compiles C/C++ with clang, it does not emit GCC-14's `__isoc23_*` symbols (which require glibc ≥2.38), so the `-std=gnu11` workaround the manylinux wheel build needs is unnecessary here. Artifacts still emit to `target/<base-triple>/release` (zigbuild strips the `.glibc` suffix from the output dir), so artifact discovery is unchanged. musl (Alpine), macOS, and Windows targets are untouched (plain `cargo build`). The caller (kreuzberg `publish.yaml`) installs Zig (`setup-zig`) + `cargo-zigbuild` before each gnu job; Node uses napi-rs's Zig cross path via `--use-napi-cross`. (`build-rust-cli/action.yml`, `build-rust-ffi/action.yml`, `build-rust-ffi/scripts/build.py`, `build-go-ffi/scripts/build.py`, `build-java-natives/scripts/{build,musl_builder}.py`, `build-csharp-natives/scripts/{build,musl_builder}.py`, `build-elixir-natives/scripts/{build,musl_builder}.py`, and kreuzberg `.github/workflows/publish.yaml`)

### Fixed

- **`publish-crates`: handle the first-ever publish of a new crate under Trusted Publishing.** crates.io OIDC tokens cannot _create_ a crate that has never been published (`Trusted Publishing tokens do not support creating new crates. Publish the crate manually, first`), which hard-failed the whole release the moment a new crate (e.g. kreuzberg's `kreuzberg-candle-ocr` in v5.0.0) entered the publish list. The script now detects this specific rejection, stops retrying it (retrying never grants the token create permission), records the crate, and lets the remaining crates publish; at end-of-run it fails with one consolidated, actionable summary naming each crate and the exact one-time manual bootstrap (`CARGO_REGISTRY_TOKEN=<classic-token> cargo publish -p <crate> --allow-dirty`). Already-published versions (including an existing rc) still take the idempotent success path. (`publish-crates/scripts/publish.py`)
- **`publish-rubygems`: report the actual `gem spec` command in the failure diagnostic.** On a structurally-invalid gem the diagnostic printed `gem spec --file <name>`, but the `--file` flag was removed in RubyGems 3.3+ and the script already invokes `gem spec <path>` positionally. The misleading text made "invalid gem structure" failures look like a flag/version problem rather than a corrupt archive. Print the real positional command. (`publish-rubygems/scripts/publish.py`)
- **`homebrew-build-bottles`: pin the Linux leg to Homebrew 6.0.12.** Homebrew 6.0.13 regressed `brew install --build-bottle` on Linux — the keg builds (🍺 prints) but the process then exits 1 with the underlying error swallowed, aborting the script under `set -e` before `brew bottle` runs (crawlberg v1.0.11: both Linux bottles red on 6.0.13; 6.0.12 was the last green build, and macOS on 6.0.11 was unaffected). The Linux install path — where brew is freshly installed to latest — now checks out the `6.0.12` tag in the brew repo and sets `HOMEBREW_NO_AUTO_UPDATE=1` instead of `brew update`ing to latest; macOS keeps its preinstalled brew and its `brew update` unchanged. Override via `LINUX_BREW_PIN`. (`homebrew-build-bottles/scripts/build-bottles.sh`)

## [1.8.83] - 2026-06-21

### Fixed

- **`run-api-contract-tests`: support schemathesis 4.x.** The action installed schemathesis unpinned (`latest`), so it silently moved to the 4.x line — where `--request-timeout` is interpreted in **seconds** rather than the milliseconds 3.x used. The action forwards its `request-timeout-ms` input verbatim, so the 30000 ms default became a 30000-second (effectively unbounded) per-request timeout. Convert the ms input to seconds before invoking schemathesis, and pin the default install to `schemathesis>=4,<5` so a future major can't change the CLI contract unannounced. All other flags (`--max-examples`, `--checks` and the standard check names) are unchanged on 4.x. (`run-api-contract-tests/scripts/run.sh`, `run-api-contract-tests/action.yml`)

## [1.8.82] - 2026-06-21

### Fixed

- **`build-python-wheels`: deterministically install the pinned Rust toolchain on macOS.** `CIBW_BEFORE_ALL_MACOS` installed the default `stable` toolchain and relied on a lazy, `rust-toolchain.toml`-driven install of the pinned channel when maturin ran `cargo metadata` — which left the toolchain without a `cargo` proxy (`error: 'cargo' is not installed for the toolchain '1.95-aarch64-apple-darwin'`), failing every macOS wheel build. Now installs rustup with `--default-toolchain none --profile default`, reads the channel from the consumer's `rust-toolchain.toml` at `$GITHUB_WORKSPACE`, and explicitly `rustup toolchain install`s it with the full default profile (so `cargo`/`clippy`/`rustfmt` are present before the build). Falls back to `stable` when no channel is found. (`build-python-wheels/action.yml`)

## [1.8.81] - 2026-06-20

### Fixed

- **`retag-for-republish`: consume a `token` input so republish can move tags.** The action ran its `gh api` tag delete/create with `GH_TOKEN: github.token`, but the default `GITHUB_TOKEN` cannot write git refs (`HTTP 403 Resource not accessible by integration`), so `republish: true` flows failed at "Retag for republish". Add a `token` input (defaults to `github.token` for back-compat) and use it; callers already passing a GitHub App installation token with `contents: write` now succeed. (`retag-for-republish/action.yml`)

## [1.8.80] - 2026-06-20

### Removed

- **`reusable-cli-proxy-publish.yml`: remove the cli-proxy reusable workflow (and its test workflow + fixtures).** It had no consumers: cli-proxy npm publishing now runs inline in each repo's `publish.yaml` via the `publish-npm@v1` composite action, because npm OIDC trusted publishing matches the `job_workflow_ref` and a reusable-workflow call would present the reusable file's name instead of `publish.yaml` (where the trusted publisher is bound). (`.github/workflows/reusable-cli-proxy-publish.yml`, `.github/workflows/test-reusable-cli-proxy-publish.yml`, `tests/fixtures/cli-proxy/`)

### Fixed

- **`publish-npm`: publish the pure-JS umbrella package, not just per-platform sub-packages.** The skip guard treated any `.tgz` without a `.node` member as an empty stub, but the umbrella package consumers install (whose native binaries resolve via `optionalDependencies`) also ships no `.node` of its own — so it was silently skipped and never published, leaving only the per-platform sub-packages on the registry. A stub is now classified as a per-platform package (`os`/`cpu` pinned in its `package.json`) that lacks its prebuilt binary; the umbrella package (no `os`/`cpu`) always publishes. Surfaced by spikard `v0.16.0-rc.2`, whose `@spikard/node` umbrella was missing while its platform packages published; affects every napi-style binding repo. (`publish-npm/scripts/publish.py`, `tests/test_publish_npm.py`)

## [1.8.79] - 2026-06-20

### Added

- **`reusable-cli-proxy-publish.yml`: add reusable workflow to publish cli-proxy npm + PyPI packages.** A `workflow_call` reusable workflow that publishes the thin CLI proxy wrapper packages (npm + PyPI) which download a repo's prebuilt CLI binary at install time. Two independent, separately-gated jobs: an npm job (`publish-npm`, default `true`) delegating to `publish-npm@v1` (OIDC trusted publishing, `access: public`, `provenance: true`); and a pypi job (`publish-pypi`, default `true`, pinned to the `pypi` environment) that runs `uv build` on the proxy package — `publish-pypi@v1` publishes a prebuilt dist and does not build — before delegating to `publish-pypi@v1`. The caller's job needs `permissions: id-token: write` for both registries' OIDC flows. Inputs: `npm-package-dir` (default `cli-proxy/npm`), `pypi-package-dir` (default `cli-proxy/pypi`), `npm-tag` (default `latest`), `publish-npm`/`publish-pypi` (boolean toggles), `dry-run` (default `"false"`), `checkout-ref` (default `""`). (`.github/workflows/reusable-cli-proxy-publish.yml`)

## [1.8.78] - 2026-06-20

### Added

- **`reusable-cli-release.yml`: `extra-cargo-args` passthrough input.** Optional string (default `""`) forwarded verbatim to `build-rust-cli` in all three build jobs (core matrix, `extra-targets`, musl), so feature-gated CLIs can pass e.g. `--features all`. kreuzcrawl ships api/mcp/mcp-http/warc/ai behind `--features all`; without this the reusable workflow would build default-feature binaries (no MCP server, no API). No-op for default-feature consumers such as html-to-markdown. (`.github/workflows/reusable-cli-release.yml`)

## [1.8.77] - 2026-06-20

### Added

- **`reusable-cli-release.yml`: centralized CLI binary build + GitHub Release upload.** A `workflow_call` reusable workflow that builds a standalone Rust CLI across a reliable cross-platform matrix (x64+arm64 linux-gnu, arm64 macOS, x64 Windows) and uploads the archives to the repo's release. The reliable set deliberately excludes the scarce x64-macOS and arm64-Windows runners whose queue starvation previously blocked _all_ CLI uploads — a single stuck leg failed the strict `upload` gate, leaving zero CLI assets on the release (observed on html-to-markdown v3.6.18). musl is a separate `continue-on-error` best-effort job, so its failure never fails the workflow or blocks the core uploads; `upload` runs whenever the core matrix succeeds (`!cancelled() && needs.cli-binaries.result == 'success'`). The upload step also un-drafts the release (`publish-github-release@v1 draft:false`, idempotent) so CLI binaries are never stranded in a draft, and can emit a `<asset-prefix>SHA256SUMS` file (`checksums: true`) for fail-closed verification by CLI proxy packages. Scarcer/flaky platforms (x64 macOS, arm64 Windows) belong in `extra-targets` — a separate `continue-on-error` best-effort matrix that ships when it builds but never blocks the release — rather than `targets`, which is strict-gated. Inputs: `package-name`, `binary-name`, `tag`, `asset-prefix` (default `cli-`), `checkout-ref`, `dry-run`, `build-musl` (default `true`), `checksums` (default `false`), `targets` (core matrix), `extra-targets` (best-effort matrix, default `[]`). (`.github/workflows/reusable-cli-release.yml`)

## [1.8.76] - 2026-06-20

### Fixed

- **`publish-maven`: stream `mvn clean deploy` output live and bound the step with a configurable timeout.** The previous `subprocess.run(..., stdout=PIPE, stderr=STDOUT)` buffered all Maven output and printed it only after the process returned. If the Central Portal hung during publish confirmation and GitHub cancelled the job timeout, the buffered output was lost entirely, leaving zero diagnostic clues. Also, no timeout was set on the subprocess — a stuck Central Portal burn silently until GitHub's ~360min job timeout, producing an opaque "The operation was canceled" failure instead of an actionable error. The fix replaces PIPE capture with `subprocess.Popen(..., bufsize=1)` and a line-by-line reader thread that `print(line, end="", flush=True)` immediately while accumulating for the `is_already_published()` check. A bounded wall-clock timeout (default 1800s = 30min, override via `INPUT_DEPLOY_TIMEOUT`) wraps the deploy; on timeout the process is killed, all streamed output is flushed, and a clear error (with link to <https://central.sonatype.com> deployments) is printed to stderr instead of an opaque GitHub cancellation. Surfaced by tslp `v1.9.0` publish hang. (`publish-maven/scripts/deploy.py`)
- **`build-python-wheels`: wipe `~/.cargo` and `~/.rustup` on macOS before building.** macos-latest runner images preinstall a Rust toolchain whose `bin/cargo-clippy` is not tracked by rustup's component manifest. When maturin's `cargo metadata` runs in a consumer checkout, the consumer's `rust-toolchain.toml` (`channel = "1.95"`, `components = [..., "clippy"]`) makes rustup materialize the pinned toolchain and install the clippy component, which aborts on the untracked binary with `failed to install component 'clippy-preview-aarch64-apple-darwin', detected conflict: 'bin/cargo-clippy'`, failing the wheel build. The `1.8.49` non-wiping pre-install (`ac2ae06`) regressed the earlier `1.8.48` wipe: it staged the default `stable` toolchain (not the pinned `1.95`) and left the stray binary in place, so the conflict reproduced (kreuzcrawl rc.81 macOS wheel job). `CIBW_BEFORE_ALL_MACOS` now wipes both dirs again so the in-cibw rustup owns the entire toolchain state and the pinned install is clean. Guarded by a unit test and a macos-latest integration leg that pins `rust-toolchain.toml`. (`build-python-wheels/action.yml`)

## [1.8.74] - 2026-06-17

### Fixed

- **`setup-elixir`: drop redundant `Install Hex and Rebar` step that pinned `HEX_MIRROR=https://cdn.hex.pm`.** The wrapper previously ran `mix local.hex --force && mix local.rebar --force` after `erlef/setup-beam@v1` had already installed both, hardcoding `HEX_MIRROR=https://cdn.hex.pm`. On arm64 GitHub-hosted runners `cdn.hex.pm` now fails DNS (`getaddrinfo ENOTFOUND cdn.hex.pm`) intermittently, causing every Setup Elixir step to fail at the redundant install even though `setup-beam`'s mirror-fallback logic had already successfully installed hex/rebar via `https://builds.hex.pm`. The wrapper now relies on `setup-beam`'s built-in `install-hex: true` / `install-rebar: true` (which honors the mirror list with proper fallback) and drops the duplicate step entirely. Fixes the rc.55 `Validate (Lint & Format)` CI failure and all downstream Elixir CI jobs on arm64 runners. (`setup-elixir/action.yml`)

## [1.8.73] - 2026-06-17

### Fixed

- **`setup-chrome`: explicitly connect chromium snap interfaces and run a blocking smoke test on linux-arm64.** The intermittent `Content snap command-chain for /snap/chromium/<rev>/gpu-2404/bin/gpu-2404-provider-wrapper not found: ensure slot is connected` abort observed downstream (kreuzcrawl C E2E job) is caused by racy snap interface autoconnect on GitHub-hosted Ubuntu ARM runners. The action now explicitly connects `chromium:{gpu-2404, hardware-observe, process-control, system-observe, mount-observe, network-observe, opengl, audio-*, camera, joystick, removable-media, cups-control, u2f-devices}` (each `|| true` since revisions vary), logs `snap connections chromium` for diagnostics, and replaces the previous `|| true` smoke test with a fail-fast retry loop that validates rendering (`chromium --headless=new --disable-gpu --no-sandbox --use-mock-keychain --dump-dom about:blank | grep -qi '<html'`). Three attempts with linear backoff; `exit 1` on final failure so a broken runner fails this step instead of producing confusing downstream test aborts. Docstring corrected — Chrome for Testing publishes no linux-arm64 build (only linux64), so the prior "downloads Chrome for Testing" claim was inaccurate. (`setup-chrome/action.yml`)

## [1.8.72] - 2026-06-17

### Fixed

- **`publish-crates`: inject `version = "<INPUT_VERSION>"` into every intra-workspace path-dep that lacks one, then restore the manifest after each `cargo publish`.** `cargo publish` validates every `[dependencies]`, `[dev-dependencies]`, and `[build-dependencies]` entry (including `[target.'cfg(...)'.<kind>]` and `[dependencies.<name>]` dotted-table variants) and rejects manifests where a `path = "..."` dep has no `version = "..."` constraint with `error: all dependencies must have a version requirement specified when publishing`. Some manifests deliberately omit the version on a sibling-path dep to work around unrelated build-graph bugs — kreuzberg's `crates/kreuzberg/Cargo.toml` strips it from `kreuzberg-tesseract` (commit `719a626991`) to dodge a maturin sdist "links collision" — which made every `cargo publish -p kreuzberg` fail with that error. The publish script now resolves the manifest path for each crate via `cargo metadata`, scans only dependency sections (skipping `[workspace.dependencies]`, `[features]`, etc.), rewrites every path-only entry idempotently (single-line inline tables, multi-line inline tables, and dotted-table forms), and restores the original bytes on context exit — success, failure, or exception. `workspace = true` entries and deps that already declare `version` are left untouched. Surfaced by kreuzberg `v5.0.0-rc.19`. (`publish-crates/scripts/publish.py`, `tests/test_inject_versions.py`)

- **`setup-elixir`: default `hexpm-mirrors` to cdn.hex.pm to bypass builds.hex.pm OTP 27.2 TLS key_usage_mismatch.** OTP 27.2's stricter TLS validation rejects the certificate chain on `builds.hex.pm` due to a key_usage/extKeyUsage mismatch, causing `mix local.hex --force` and `mix local.rebar --force` to fail with `TLS client: … key_usage_mismatch`. The `erlef/setup-beam@v1` action supports multiple mirrors via the `hexpm-mirrors` input; the new default prioritizes `https://cdn.hex.pm` (uses a compatible cert chain) with `https://builds.hex.pm` as fallback. The action also sets `HEX_MIRROR=https://cdn.hex.pm` on the "Install Hex and Rebar" step to cover the inline `mix local.hex/rebar` calls that bypass the `erlef/setup-beam` step. Callers can override `hexpm-mirrors` to customize the mirror list. Fixes OTP 27.2 test-elixir CI failures in tslp and other Elixir-dependent polyglot repos. (`setup-elixir/action.yml`)

## [1.8.71] - 2026-06-16

### Fixed

- **`publish-github-release/scripts/ensure_release.py`: poll for tag visibility on the git refs API before creating the release.** The v1.8.63 retry-on-404 fix absorbed lag against the release-lookup API, but after its 20×10s retries exhausted the script fell through to `create_release()` unconditionally. When the tag itself had not yet propagated to GitHub's git-refs API (workflow_dispatch racing the tag push), the resulting release pointed at a non-existent ref and the eventual tag push reproduced the original dual-release bug. The script now polls `GET /repos/{owner}/{repo}/git/refs/tags/{tag}` with a 12×5s loop before calling `create_release()`, exits 1 with a clear error if the tag is never visible, and matches the workflow-dispatch → publish → tag-push timing budget (60s) directly. Two new tests cover the success-after-retry and timeout-exits paths; `test_main_retries_exhausted_tag_missing_exits_gap1` was updated to assert the 12-poll budget. (`publish-github-release/scripts/ensure_release.py`, `publish-github-release/tests/test_ensure_release.py`)

## [1.8.70] - 2026-06-16

### Fixed

- **`setup-rust`: install `protoc` on every runner.** Several common crates (`etcd-client`, `tonic`, anything depending on `prost-build`) shell out to `protoc` from their `build.rs`. GitHub-hosted Linux/macOS/Windows runners do not preinstall it, so `cargo build` on a consumer crate panics with `Failed to compile proto files: Could not find protoc`. The new step installs `protobuf-compiler` via apt on Linux, `protobuf` via Homebrew on macOS, and `protoc` via Chocolatey on Windows, skipping if already present. Fixes the v1.6.1 liter-llm `Build CLI binary` failures (etcd-client transitive dep through liter-llm-proxy). (`setup-rust/action.yml`)

## [1.8.69] - 2026-06-14

### Fixed

- **`rewrite-native-deps`: strip `path = "..."` from `[workspace.dependencies]` entries so the sdist's workspace `Cargo.toml` resolves on consumer install.** v1.8.66 added `[patch.*]` stripping for sdist consumers (resolves #390), but missed `[workspace.dependencies]`. cargo eagerly validates every workspace-dependency entry, even when no member uses `workspace = true` for that name. A leftover `path = "crates/<core>"` points at a directory NOT shipped in the sdist (alef publish prepare only ships the binding crate via maturin's manifest-path), so consumer `pip install` of html-to-markdown==3.6.4 on Alpine/musl bails with `failed to read .../crates/<core>/Cargo.toml`. The new step parses `Cargo.toml` after the [patch.*] strip and drops every `path` attribute from `[workspace.dependencies]` entries (both inline-table forms and dotted-table standalone lines), leaving the version so the dep resolves from the registry. Resolves xberg-io/html-to-markdown#402.

## [1.8.68] - 2026-06-14

### Fixed

- **Every `cargo build` / `maturin build` / `cargo zigbuild` / `cargo ndk … build` / `cargo run` / `cargo test` invocation now passes `--locked` (or `CARGO_BUILD_LOCKED=true` for the maturin-wrapped paths).** Previously a `cargo build` invocation without `--locked` silently updates the lockfile to the latest semver-compatible versions before compiling. Combined with the `cargo generate-lockfile` step in `alef publish prepare` (separately fixed in alef), this let broken upstream releases — specifically `brotli-decompressor 5.0.1` and `5.0.2`, whose `alloc-no-stdlib` v2/v3 split trips `error[E0277] StandardAlloc: alloc::Allocator<u8> is not satisfied` — leak into bindings whose committed `Cargo.lock` already pinned the known-good `5.0.0`. This caused kreuzcrawl v0.3.0-rc.60's `Build Elixir NIF (macos-arm64 nif-2.17)` and `Build PHP extension (php8.3 macos-arm64)` jobs to fail despite the source repo's pin being correct.

  Sweep touches: `build-rust-cli/action.yml`, `build-rust-ffi/scripts/build.py` (in `build_cargo_args`), `build-go-ffi/scripts/build.py`, `build-java-natives/scripts/musl_builder.py` (Docker and native build paths), `build-csharp-natives/scripts/musl_builder.py` (Docker and native build paths), `build-android-natives/scripts/build.py` (the `cargo ndk … build` line), `build-dart-package/scripts/build.sh`, `build-swift-package/scripts/build.sh`, `build-swift-artifactbundle/scripts/build.sh` (4 `cargo build` + 2 `cargo zigbuild` + dry-run echoes), `build-ios-xcframework/scripts/build.sh`, `build-zig-package/scripts/build.sh`, `build-gpu-test-binary/scripts/build.sh` (changes `cargo_args=(test -p …)` to include `--locked`), `build-php-extension/action.yml` (Windows path), `build-php-extension/scripts/build-out-of-workspace.sh` (also now seeds `Cargo.lock` from `$WORKSPACE_ROOT/Cargo.lock` before `cargo generate-lockfile` so the out-of-workspace temp build inherits the workspace's pins), `build-python-sdist/scripts/build-out-of-workspace.sh` (same workspace-lock seed before `cargo generate-lockfile` so the lockfile shipped inside the sdist preserves pins on consumer install), `build-python-wheels/action.yml` (adds `CARGO_BUILD_LOCKED=true` to the `CIBW_ENVIRONMENT`, `CIBW_ENVIRONMENT_MACOS`, `CIBW_ENVIRONMENT_WINDOWS` defaults so maturin's nested cargo respects the committed lock inside cibuildwheel containers), `test-java-ffi/action.yml`, `verify-install/scripts/verify.sh` (both `cargo run` invocations).

  `actions/tests/test_build_ffi.py` updated to assert the new `--locked` arg position. Existing `--locked` usages in `setup-android-ndk`, `cargo install`, `cargo-zigbuild` install, and `install-alef/scripts/unix.sh` were already correct and are unchanged. `cargo generate-lockfile` invocations in `build-elixir-hex`, `publish-hex`, and the Windows `build-php-extension` PowerShell path are unchanged — they only generate files for dry-run/staging, not for the publish artifact. `cargo update -p time --precise 0.3.47` in the PHP path stays as an explicit intentional pin.

## [1.8.67] - 2026-06-14

### Fixed

- **`build-python-wheels`: install `numactl-devel` in manylinux containers for ORT aarch64 linker.** ONNX Runtime on `linux-aarch64` links against `libnuma.so.1`, but the AlmaLinux 8 manylinux_2_28 base does not preinstall the dev headers. `CIBW_BEFORE_ALL_LINUX` now passes `numactl-devel` alongside `cmake gcc-c++` to the `$PKG install` line so `cargo build --release` on `aarch64-unknown-linux-gnu` resolves `-lnuma` instead of failing with `/usr/bin/ld: cannot find -lnuma`. Fixes kreuzberg `Rust (ubuntu-24.04-arm)` linker failure observed on CI run 27492590412. (`build-python-wheels/action.yml`)

- **`publish-github-release/scripts/ensure_release.py`: close critical gaps in release-creation safety.** The v1.8.63 retry-on-404 fix absorbed tag-propagation lag but had three vulnerabilities:
  1. **Retry exhaustion without fallback.** After 20×10s retries return 404, the script silently falls through to `create_release`, reproducing the original bug. Now after retries exhaust, the script calls the canonical git-tag endpoint (`GET /repos/{owner}/{repo}/git/refs/tags/{tag}`) and exits with a clear error if the tag doesn't actually exist.
  2. **Unvalidated release creation.** GitHub's POST `/releases` can return `tag_name="untagged-..."` even when the request sends `tag_name="v3.6.2"`. This was the actual root cause of html-to-markdown v3.6.2 (the tag existed but the release was corrupted). Now the script asserts the response `tag_name` matches the request; if not, it immediately PATCHes the release to repair the `tag_name`. If the PATCH also fails to stick, the script exits 1.
  3. **No repair for pre-existing broken drafts.** When a prior workflow run left a broken draft with `name="v3.6.2"` and `tag_name="untagged-..."`, the tag-lookup 404-retries can't find it (because `GET /releases/tags/v3.6.2` requires a working `tag_name`). The script now lists all releases, finds any draft whose `name == tag` and `tag_name` starts with `"untagged-"`, and repairs it in-place via PATCH before creating a new release.

  Tests added to verify retry exhaustion exits cleanly (not silently), POST response validation, and broken-draft repair. Added Gap 2 existing-release path tests: `test_main_release_exists_with_broken_tag_repairs` (lines 395–411) validates tag_name repair via PATCH; `test_main_release_exists_broken_tag_patch_fails_exits_1` (lines 430–440) confirms sys.exit(1) on PATCH failure.

## [1.8.65] - 2026-06-14

### Fixed

- **`build-python-wheels`: fix subshell scope bug that broke `CIBW_BEFORE_ALL_LINUX` on x86_64 manylinux.** The previous `(command -v dnf >/dev/null && PKG=dnf || PKG=yum)` group runs in a subshell, so `PKG` is never set in the parent shell. The next clause then expands `$PKG install -y cmake gcc-c++` as `install -y cmake gcc-c++`, invoking GNU coreutils `install` which exits 1 with `install: invalid option -- 'y'`. Replaced with command substitution: `PKG=$(command -v dnf >/dev/null && echo dnf || echo yum)`. Fixes html-to-markdown v3.6.3 Publish run 27488669093 `Build Python wheels (ubuntu-latest)` failure.

- **`build-python-wheels`: source-build libheif 1.23.0 in manylinux containers.** Ubuntu Noble apt and the AlmaLinux 8 manylinux_2_28 base both ship libheif 1.17.x, but `libheif-sys 5.3+` requires `libheif >= 1.21`. `CIBW_BEFORE_ALL_LINUX` now installs `cmake`, `gcc-c++`, and codec headers (`libde265-devel libaom-devel x265-devel libdav1d-devel`) via dnf/yum, then downloads + compiles + installs libheif 1.23.0 to `/usr/local`. Without this, every Linux wheel build for any kreuzberg consumer fails at the `libheif-sys` build script with `Package 'libheif' has version '1.17.6', required version is '>= 1.21'`. macOS and Windows wheel paths are unchanged.

## [1.8.63] - 2026-06-13

### Fixed

- **`setup-elixir`: normalize `win25-vs2026` ImageOS to `win25` for `erlef/setup-beam@v1`.** GitHub-hosted `windows-latest` runners now report `ImageOS=win25-vs2026` (windows-2025 + Visual Studio 2026), but `erlef/setup-beam@v1` only recognizes the bare label `win25` and aborts with `Tried to map a target OS from env. variable 'ImageOS' (got win25-vs2026), but failed`. The action already rewrote `ubuntu24-arm64` and `ubuntu22-arm64` to their bare counterparts; this extends the rewrite to cover `win25-vs2026 → win25`. Restructured the rewrite as a `case` statement so future runner labels can be added with a single line. Fixes spikard v0.15.6-rc.22 Publish run 27373551984 `Build Elixir NIF (windows-x86_64)` failure → unblocks Hex publish (previously skipped because all Elixir NIF builds had to succeed).

## [1.8.62] - 2026-06-12

### Fixed

- **`publish-zig`: drop `-f` from curl invocation (conflicts with `--fail-with-body`).** The `Upload release asset` step ran `curl -fsSL --fail-with-body ...` against the `/uploads` endpoint. curl 7.76+ rejects this invocation with `curl: option --fail-with-body: is badly used here` because `-f`/`--fail` and `--fail-with-body` are mutually exclusive — they implement different non-2xx failure semantics (`--fail` discards the body, `--fail-with-body` surfaces it). The 1.8.52 + Unreleased draft-aware work added `--fail-with-body` without removing the preexisting `-f`. Use `-sS` (silent + show-errors) instead of `-fsS`; `--fail-with-body` already supplies the non-2xx failure path. Fixes html-to-markdown v3.6.0 Publish run 27423263158 `Publish Zig package metadata` failure.
- **`publish-zig`: address the release by id, not tag, for draft-release support.** `gh release upload <tag>`, `gh release view <tag>`, and `gh release edit <tag>` all resolve the tag via `GET /repos/.../releases/tags/<tag>`, which only returns _published_ releases — drafts 404 regardless of token scope. The publish workflows in xberg-io/* keep the release in draft until the terminal `release-finalize` step, so every `publish-zig` invocation prior to that step failed with `release not found`. The action now (a) resolves `tag → release_id` via the paginated `/repos/.../releases` listing (which surfaces drafts when the calling token has `contents:write`, falling back to `/releases/tags/<tag>` so published-only tokens still work), (b) uploads the asset via `POST https://uploads.github.com/repos/.../releases/{id}/assets` with explicit `--clobber` (DELETE-then-POST) semantics, and (c) computes the Zig content multihash from the _local_ tarball via `zig fetch <path>` — the public release-asset URL 404s for draft assets, and the hash is content-addressed so a local fetch yields the identical hash a consumer would compute against the eventual published URL. Release-notes append now uses `PATCH /repos/.../releases/{id}`. Fixes html-to-markdown v3.6.0-rc.24 Publish run 27400690680 `Publish Zig package metadata` failure. Mirrors the same draft-aware migration applied to `generate-elixir-checksums` and `verify-release-assets` in v1.8.52.
- **`publish-npm`: skip stub packages without `.node` native bindings.** Platform-specific npm package placeholders (e.g., `@kreuzberg/node-linux-arm64-musl` bootstrap stubs created in rc.8) contain only `README.md` and `package.json` with no prebuilt `.node` binary. When npm attempted to publish these empty payloads with `--provenance`, Sigstore transparency-log creation failed with `TLOG_CREATE_ENTRY_ERROR` during the signature generation phase. The script now inspects each `.tgz` tarball, skips any without a `.node` file, and logs the count of skipped stubs. Genuine build failures (missing binaries due to CI issues) are still published so the registry entry exists for diagnostics. Fixes kreuzberg rc.10 Publish run 27193384688 `@kreuzberg/node-linux-arm64-musl` failure.
- **`build-elixir-natives` and `build-php-extension`: force `/MD` CRT for cc-rs MSVC on Windows.** Linking `kreuzberg_nif.dll` and `kreuzberg_php.dll` on `x86_64-pc-windows-msvc` failed with `LNK1319: mismatch detected for 'RuntimeLibrary': MT_StaticRelease vs MD_DynamicRelease`. Root cause: `libkreuzberg_tesseract.rlib` is built by cmake-rs (defaults to `/MD`); `libesaxx_rs.rlib` (transitively via `gliner` → `tokenizers`) is built by cc-rs (defaults to `/MT`). When both rlibs are linked into the same cdylib, the mismatch trips the linker error. Both composites now set `CFLAGS_x86_64_pc_windows_msvc`, `CXXFLAGS_x86_64_pc_windows_msvc`, `CFLAGS_i686_pc_windows_msvc`, and `CXXFLAGS_i686_pc_windows_msvc` to `/MD` in the Windows build steps' `env:` blocks. cc-rs honors target-suffixed env vars only when actually compiling for that target, so non-Windows builds are unaffected. Fixes the recurring rc.7→rc.10 "Build Elixir NIF (windows-x86_64)" and "Build PHP extension (windows-x86_64)" failures.

## [1.8.52] - 2026-06-09

### Fixed

- **`publish-zig`: make release-asset upload idempotent (`--clobber` unconditionally).** Previously `gh release upload` ran without `--clobber` when `update-existing` was not opted in, so reruns of a partially-failed job (e.g. the `zig fetch` CDN-propagation retry budget timed out after a successful upload) aborted with `asset under the same name already exists`. `--clobber` is now unconditional: first upload still creates the asset, and any subsequent rerun cleanly overwrites it. Fixes kreuzcrawl v0.3.0-rc.53 publish run 27221636352 attempt 2 Zig metadata failure.
- **`generate-elixir-checksums`: download NIF assets via authenticated `gh release download` instead of the public CDN URL.** The script hit `https://github.com/<repo>/releases/download/<tag>/<name>` which only resolves for _published_ releases — but the kreuzberg-dev publish workflows keep the release in draft until the terminal `release-finalize` job (which is itself gated on this checksum step), so the public URL always 404'd. `gh release download <tag> --pattern <name>` uses the authenticated GitHub API and works against both draft and published releases. Added a `token` input (defaults to the job's `GITHUB_TOKEN`); pass an App token with `contents:write` to see drafts. 20×10s retry loop preserved for transient API blips. Fixes kreuzcrawl v0.3.0-rc.53 publish run 27221636352 attempt 2 `Publish Elixir Hex package > Generate checksums from GitHub release` 404.
- **`verify-release-assets`: locate releases by tag via `GET /repos/{owner}/{repo}/releases` (handles drafts), falling back to `gh release view <tag>`.** The previous lookup used `gh release view <tag>` exclusively, which calls `GET /releases/tags/<tag>` — that endpoint only finds _published_ releases. Drafts have no real Git tag and were invisible, so verification 404'd while `release-finalize` was blocked behind it. Now lists releases via the paginated API (which returns drafts when the calling token has draft visibility) and matches by `tag_name`; if that returns no match, falls back to `gh release view <tag>` so the action still works against published releases via tokens without draft scope. Fixes kreuzcrawl v0.3.0-rc.53 publish run 27221636352 attempt 2 `Verify release assets` failure.

## [1.8.51] - 2026-06-09

### Fixed

- **`publish-npm`: retry `npm publish` on Sigstore Rekor / transient network errors.** `npm publish --provenance` makes an HTTP call to `https://rekor.sigstore.dev/api/v1/log/entries` to create a transparency-log entry. When Rekor times out or aborts the response mid-fetch, npm returns `TLOG_CREATE_ENTRY_ERROR` and the publish step fails. The previous loop ran a single `npm publish` per tarball with no retry, so one transient Rekor blip failed an entire multi-platform publish (7 of 8 tarballs published, the 8th tripped the publish job). Wrapped the per-tgz publish call with 4× exponential backoff (5s, 10s, 20s, 40s) on `TLOG_CREATE_ENTRY_ERROR`, `error creating tlog entry`, `ETIMEDOUT`, `ECONNRESET`, `ECONNREFUSED`, `EAI_AGAIN`, `socket hang up`, `aborted`, `fetch failed`, and HTTP 5xx. Non-transient failures (auth, schema, already-published) fail immediately. Fixes kreuzberg rc.10 Publish run 27193384688 `kreuzberg-node-linux-arm64-musl-5.0.0-rc.10.tgz` failure.

## [1.8.50] - 2026-06-09

### Fixed

- **`build-csharp-natives`: extend `copy_macos_runtime_deps` search paths to find pyke-ORT prebuilt dylib.** The previous search resolved `dylib_path.parent.parent` (`target/<triple>/`, not the release dir) plus `target/release/` (wrong dir for cross-target builds), so `libonnxruntime.1.24.2.dylib` was never staged into the NuGet `runtimes/osx-arm64/native/` directory. Consumers then failed to load `libkreuzberg_ffi.dylib` with `Library not loaded: @rpath/libonnxruntime.1.24.2.dylib`. Now searches `dylib_path.parent` (release dir + `deps/`), recursively under `release/build/` (where `ort-sys` drops the prebuilt), and the pyke ORT cache (`$XDG_CACHE_HOME/ort.pyke.io/dfbin/`, `~/.cache/ort.pyke.io/dfbin/`, `~/Library/Caches/ort.pyke.io/dfbin/`). Reproduced by kreuzberg rc.10 test_apps smoke C# 8/8 fail.

## [1.8.49] - 2026-06-09

### Fixed

- **`publish-github-release/scripts/upload_artifacts.py`: retry transient SSL/network errors with exponential backoff.** The script uploaded each asset with a single `urllib.request.urlopen` call and exited on any exception. Large assets (~30 MB+) occasionally trigger `ssl.SSLEOFError: EOF occurred in violation of protocol` mid-upload from the GitHub uploads endpoint, which is transient. Now retries 5× with exponential backoff (2s, 4s, 8s, 16s) on `URLError`, `ssl.SSLError`, `ConnectionError`, `TimeoutError`, and HTTP 5xx. Fixes tslp v1.9.0-rc.29 publish run 27192809836 `Build parser-sources bundle` failure.

## [1.8.48] - 2026-06-09

### Fixed

- **`build-python-wheels`: wipe `~/.cargo` and `~/.rustup` before installing rustup on macOS.** macOS-latest runner images preinstall a Rust toolchain. When maturin then triggers `rustup install 1.95` via `rust-toolchain.toml`, rustup finds the partially installed 1.95 toolchain (`bin/cargo-clippy` already present) and rolls the install back with `failed to install component 'clippy-preview-aarch64-apple-darwin', detected conflict: 'bin/cargo-clippy'`. The 1.8.47 fix removed the action's own `dtolnay/rust-toolchain` step, but the runner-image preinstall stayed and reproduced the same conflict in kreuzberg rc.10 Publish run 27193384688 macOS wheel job 80282051523. Now `CIBW_BEFORE_ALL_MACOS` wipes both dirs before sourcing rustup-init, so the in-cibw rustup owns the entire toolchain state.
- **`publish-zig`: extend release-asset CDN propagation retry budget.** Bumped `zig fetch` retries from 8×5s (40s budget) to 20×10s (200s budget). Release dispatches under load have shown the GitHub release-asset CDN (`releases/download/<tag>/<name>` redirect target) answer 404 for >90s after `gh release upload` returns, exceeding the prior budget and failing the action with a misleading "failed after N attempts" error. The new budget absorbs the propagation race without flaking. Fixes kreuzcrawl v0.3.0-rc.52 publish run 27188386957 Zig metadata failure.
- **`build-swift-artifactbundle`: substitute `v__ALEF_SWIFT_VERSION__` placeholder in Package.swift.** Alef's canonical `Package.swift` seed uses two placeholders in the `.binaryTarget` block: `checksum: "__ALEF_SWIFT_CHECKSUM__"` and `url: ".../releases/download/v__ALEF_SWIFT_VERSION__/..."`. The action substituted only the checksum (plus a bogus `__ALEF_SWIFT_BUNDLE_URL__` line that never matched), so the published manifest shipped a literal `v__ALEF_SWIFT_VERSION__` in the URL and SwiftPM downloads 404'd. Added a `package-version` input; when set, the action also runs `sed -i.bak 's|v__ALEF_SWIFT_VERSION__|v${PACKAGE_VERSION}|g'` against the manifest. The second sed now uses `-i.bak` so it works on both macOS BSD sed and GNU sed. Removed the bogus URL-placeholder line. Fixes kreuzcrawl v0.3.0-rc.52 Swift artifactbundle failure.
- **`generate-elixir-checksums`: retry NIF download on 404 to absorb release-asset CDN propagation.** The script downloaded each `libfoo-vX.Y.Z-nif-2.*.so.tar.gz` once and exited on failure. Right after `gh release upload` returns, the `releases/download/<tag>/...` CDN may still 404 for 60–200s, so the Hex publish job failed even though the assets had been uploaded successfully. Now retries 20×10s on HTTP 404 (other HTTP errors and non-HTTP exceptions fail immediately). Fixes kreuzcrawl v0.3.0-rc.52 Publish Elixir Hex failure.
- **`verify-release-assets`: retry `gh release view` on transient failure.** A freshly created release can briefly answer 404 from `gh release view` when the GitHub API hits a stale read replica right after `gh release create` returns — the write has acked but the read replica has not converged. Now retries 20×10s. Same root cause as the publish-zig propagation race. Fixes kreuzcrawl v0.3.0-rc.52 Verify release assets failure (`gh release view failed for tag v0.3.0-rc.52: release not found` despite the release existing).

## [1.8.47] - 2026-06-09

### Fixed

- **`publish-pub`: wire GitHub OIDC token to pub.dev trusted publishing.** `dart pub publish --force` requires OAuth2 credentials when publishing to pub.dev. Added a step to exchange the GitHub OIDC token for pub.dev credentials and write them to `~/.config/dart/pub-credentials.json` before the publish step. Fixes `Authentication failed!` errors in Dart package publish workflows.
- **`build-python-wheels`: remove conflicting macOS Rust toolchain pre-installation.** The action pre-installed Rust via `dtolnay/rust-toolchain@stable`, which conflicted with cibuildwheel's own `CIBW_BEFORE_ALL_MACOS` rustup installation. When both ran, the second rustup would fail with "detected conflict: bin/cargo-clippy" because clippy was already installed by the first. Removed the dtolnay step on macOS; cibuildwheel now handles the full Rust setup. Fixes macOS wheel build failures in rc.8+.
- **`build-python-sdist`: ensure absolute output path for split-layout maturin sdist.** When building split-layout Python packages (pyproject.toml in packages/python/, crate at crates/<name>/Cargo.toml), the script changes directory into the package dir before invoking maturin. If `OUTPUT_DIR` is passed as a relative path, it becomes invalid after the cd. Now converts OUTPUT_DIR to an absolute path before cd. Fixes "Failed to build source distribution, pyproject.toml not found" errors in split-layout sdist builds.

## [1.8.46] - 2026-06-08

### Added

- **`prepare-release-metadata`: declare `release_kotlin_android` output.** alef >= 0.23.43 emits a `release_kotlin_android` field in `release-metadata --json` so consuming workflows can gate their kotlin-android publish jobs (Maven Central via Gradle) the same way `release_kotlin` gates the JVM-only Kotlin package. Without this declaration the value reached `$GITHUB_OUTPUT` but `needs.prepare.outputs.release_kotlin_android` returned empty and the `if:` gate evaluated false, causing every kotlin-android job in kreuzcrawl v0.3.0-rc.50/v0.3.0-rc.51 to skip silently. Companion to the alef 0.23.43 `ALL_RELEASE_TARGETS` addition.

## [1.8.45] - 2026-06-08

### Added

- **`finalize-release`: `go-strip-major-version` input.** Default `true` preserves the existing behavior of stripping a trailing `/vN` (N>=2) segment from `go-module-path` before composing the Go module subdir tag. Set to `false` when `go.mod` lives inside the major-version subdirectory itself (e.g. `packages/go/v5/go.mod`); the tag then becomes `packages/go/v5/{tag}` so Go's module proxy resolves `go.mod` from that subtree. Required by kreuzberg v5 layout, where the Go module sits at `packages/go/v5/go.mod` rather than at the stripped parent. Fixes `missing go.mod at revision v5.0.0-rc.7` resolution failures.

## [1.8.44] - 2026-06-08

### Fixed

- **`build-python-sdist`: drop `-m` from the split-layout `maturin sdist` invocation.** 1.8.42 + 1.8.43 passed `-m <crate>/Cargo.toml` to `maturin sdist`. With `-m`, maturin derives the sdist filename from the Rust crate's `[package].name` (e.g. `kreuzcrawl_py-0.3.0rc50.tar.gz` for crate `kreuzcrawl-py`) instead of pyproject's `[project].name` (`kreuzcrawl`). That tar then uploads to PyPI under the wrong project name and the OIDC publish fails with `400 Non-user identities cannot create new projects` because the Trusted Publisher is registered for `kreuzcrawl`, not `kreuzcrawl_py`. Now matches pre-1.8.39 behavior: `cd <package-dir> && maturin sdist --out <out>`. Maturin resolves `[tool.maturin].manifest-path` from the pyproject relative to `cwd`, so the split layout still works without `-m`. Fixes Publish to PyPI in kreuzcrawl v0.3.0-rc.50 publish run 27119781847 attempt 2.

## [1.8.43] - 2026-06-08

### Fixed

- **`build-python-sdist`: cd into `package-dir` (not workspace root) when invoking maturin for split layouts.** 1.8.42 ran `maturin sdist -m <crate>/Cargo.toml --out <dir>` from `$GITHUB_WORKSPACE`. That picks up the workspace-root `pyproject.toml` when one exists with a different build-backend (e.g. tslp's root pyproject uses `hatchling.build` for tooling). The generated sdist then declared `build-backend = "hatchling.build"`, so the publish smoke step failed `BackendUnavailable: Cannot import 'hatchling.build'`. The script now `cd`s into `package-dir` first so maturin reads its `pyproject.toml` (with `build-backend = "maturin"`), and passes `-m` for the out-of-tree crate path.

## [1.8.42] - 2026-06-08

### Fixed

- **`build-python-sdist`: handle split package layouts (pyproject in `packages/python/`, crate at `crates/<name>/Cargo.toml`).** The 1.8.39 out-of-workspace path assumed `package-dir` always contains a `Cargo.toml`; in monorepos like tslp the Python package lives next to its pyproject only, with the actual Rust crate referenced via `[tool.maturin] manifest-path`. The script now detects the split layout, resolves `manifest-path` from pyproject, and runs `maturin sdist -m <resolved> --out <dir>` directly from the workspace root (skipping the temp-dir copy + workspace-strip + `cargo generate-lockfile`, which can't work when the dir has no Cargo.toml). Fixes Python sdist publish-blocker on tslp rc.26.

## [1.8.41] - 2026-06-08

### Fixed

- **`build-php-extension` (Windows): replace bogus `New-TemporaryDirectory` cmdlet with `New-Item -ItemType Directory`.** The 1.8.39 out-of-workspace PowerShell branch called `New-TemporaryDirectory`, which is not a built-in PowerShell cmdlet (.NET only exposes `New-TemporaryFile`). Every Windows PHP extension job in kreuzberg rc.7 failed with `The term 'New-TemporaryDirectory' is not recognized`. Replaced with `New-Item -ItemType Directory -Path (Join-Path $env:RUNNER_TEMP "build-$([Guid]::NewGuid())")`.

## [1.8.40] - 2026-06-08

### Fixed

- **`install-task`: extend retry budget to ride out GitHub release CDN incidents.** Per commit `a9470f4`. Bumps `max_attempts` from 3 to 6 and initial backoff from 2s to 5s, growing the total retry window from ~14s to ~155s (5+10+20+40+80). The prior budget was too short to outlast typical multi-minute GH releases CDN 504 incidents, which just took out CI Rust, CI Validate, CI Dart, CI Zig, and Publish Rust crates jobs across tslp rc.26. Mirrors the matching tslp `build.rs` `fetch_bytes` retry hardening committed in `tree-sitter-language-pack@3e6de6646`.

## [1.8.39] - 2026-06-08

### Fixed

- **`build-php-extension` + `build-python-sdist`: build out-of-workspace to avoid Cargo `links` conflicts.** Per commit `6c5aed0`. After `rewrite-native-deps` converts path-deps to registry version-deps, Cargo still resolves the workspace dep graph and sees BOTH the registry `kreuzberg-tesseract@<rc>` (via the binding crate) AND the local path `kreuzberg-tesseract` (via `tools/benchmark-harness → kreuzberg → kreuzberg-tesseract`). Both declare `links = "kreuzberg_tesseract"`, violating Cargo's one-package-per-links-key invariant — resolver bails with `failed to select a version for kreuzberg-tesseract`. Each action now copies the binding crate to a tempdir, strips `workspace = true` directives, runs `cargo generate-lockfile` from a clean slate, builds in isolation, then copies artifacts back to `$GITHUB_WORKSPACE/target/release/`. Fixes 13 publish-blocker jobs across kreuzberg rc.4 + rc.5 (Python sdist + all 12 PHP × {8.2, 8.3, 8.4} × {linux-x86_64, linux-arm64, macos-arm64, windows-x86_64}).
- **`publish-npm`: pass `--force` to `npm publish` to allow first-publish of new scoped subpackages.** Per commit `9dbae75`. npm CLI v11+ validates scoped package names before publishing; a brand-new platform subpackage (e.g. `@kreuzberg/node-linux-arm64-musl@<rc>`) trips a 404 on the pre-publish metadata lookup because the registry has no prior version. `--force` bypasses that check while leaving server-side integrity and version-conflict enforcement intact.
- **`publish-rubygems`: use positional gemfile arg for `gem spec` (RubyGems 3.3+ dropped `--file`).** Per commit `901855b`. The prior fix added `--file <path>`, but RubyGems 3.3 removed the flag — newer toolchains failed with `invalid option: --file`. Reverted to `gem spec <gemfile>` positional form, which works across RubyGems 3.x.

## [1.8.36] - 2026-06-07

### Fixed

- **`publish-maven`: write settings.xml with literal credentials to bypass env-resolution 403.** Per commit `74299ae`: `deploy.py` now writes a temp `settings.xml` with the literal username/password (XML-escaped, chmod 0600, `-s <file>` passed to mvn). Fixes Sonatype Central HTTP 403 on RC.46/RC.47 where `${env.MAVEN_USERNAME}` / `${env.MAVEN_PASSWORD}` placeholders silently resolved to empty strings.

### Changed

- `prek autoupdate` + `uv sync --upgrade`: bump `xberg-io/pre-commit-hooks` rev pin to `v2.1.6`; refresh dev dependencies.

## [1.8.35] - 2026-06-07

### Added

- **`check-registry`: retry alef CLI with exponential backoff (5 attempts, 2s/4s/8s/16s).** Per commit `089bdc4`. Absorbs transient registry-existence-check 5xx responses during the prepare stage.

### Fixed

- `swift-artifactbundle`: parameterize `binary-target-name` (commit `8e36532`).
- `ai-rulez`: regenerate manifest to include `commit-procedure.mdc` (commit `0246c3b`).

## [1.8.34] - 2026-06-06

### Fixed

- Drop `x86_64-apple-ios` from Dart iOS XCFramework matrix (commit `cd60600`); pyke ORT has no prebuilt artifact for that triple.

## [1.8.33] - 2026-06-05

### Fixed

- **`build-elixir-natives`: rename macOS NIF `.dylib` to `.so` in upload archive.** `rustler_precompiled 0.9.0`'s `lib_name_with_ext/2` hardcodes `.so` for every non-Windows consumer-side download URL (no `.dylib` branch exists). Previously, macOS NIFs were uploaded as `libkreuzcrawl_nif-v...-aarch64-apple-darwin.dylib.tar.gz` but the Hex publish step's `mix rustler_precompiled.download` tried `…aarch64-apple-darwin.so.tar.gz` → 404 → exit 1. Split `lib_extension` into `cargo_lib_extension` (filesystem extension Cargo writes — keeps `.dylib` for finding the file in `target/<triple>/release/`) and `asset_extension` (extension RustlerPrecompiled expects in the download URL — always `.so` for non-Windows). Renames `libkreuzcrawl_nif.dylib` → `…aarch64-apple-darwin.so` inside the tarball; Erlang loads NIFs by contents, not filename. Fixes `Publish Elixir Hex package` on RC.41+.

## [1.8.32] - 2026-06-05

### Fixed

- **`setup-node-workspace`: install pnpm via `npm install -g pnpm@10` after Node setup.** Both `pnpm/action-setup@v6` paths (`standalone: true` and default) route through `@pnpm/exe`, whose SEA-built binary fails on Intel macOS (`@pnpm/exe does not ship a working binary for Intel macOS (darwin-x64) due to an upstream Node.js SEA bug`) and requires `npm` on PATH on ARM Linux (`spawn npm ENOENT` before `actions/setup-node` ever ran because pnpm setup was first). Pinning to v10 did not help — the SEA breakage affects `@pnpm/exe@10` and `@pnpm/exe@11` equally. Reorder steps so `actions/setup-node@v6` runs first (provides Node + npm on every platform, including ARM Linux), then install pnpm with `npm install --global pnpm@10` (the JS package — uses the system Node.js, no SEA). Drops the `cache: pnpm` setup-node hint since pnpm isn't yet installed at that point. Fixes Node bindings publish on `x86_64-apple-darwin` and `aarch64-unknown-linux-gnu`.

## [1.8.31] - 2026-06-05

### Fixed

- **`setup-node-workspace`: suppress `packageManager` read when pinning pnpm version.** When `pnpm/action-setup@v6` sees both a `version` input and a `packageManager` field in `package.json`, it errors `ERR_PNPM_BAD_PM_VERSION: Multiple versions of pnpm specified` and aborts. Set `package_json_file: .pnpm-action-skip-packagemanager` (a non-existent path) so the action ignores the `packageManager` field and unconditionally honors the `version: "10"` input. Local dev keeps its `packageManager: pnpm@11.5.1` pin in `package.json`.

## [1.8.30] - 2026-06-05

### Fixed

- **`setup-node-workspace`: pin pnpm to 10.x for Intel macOS SEA bug.** `@pnpm/exe` 11+ ships a broken SEA binary for Intel macOS (darwin-x64): the upstream Node.js SEA bug surfaces as `npm error @pnpm/exe does not ship a working binary for Intel macOS` during `pnpm/action-setup`, killing the install before any job code runs. Pinned `version: "10"` to dodge the SEA-broken 11.x binaries. Upstream: pnpm/pnpm#11423, nodejs/node#62893. Lockfile 9.0 is forward/backward compatible between pnpm 10 and 11, so CI on 10 stays compatible with local dev on 11.5.1. (Superseded by v1.8.32 — the SEA bug affects v10 too.)

## [1.8.29] - 2026-06-05

### Fixed

- **`publish-crates`: line-buffer Python stdout in `publish.py`.** GitHub Actions captures the script's stdout block-buffered, so per-crate `Publishing …`, `Published …`, and index-poll progress lines are silently dropped when the job is cancelled by `timeout-minutes`. Adding `sys.stdout.reconfigure(line_buffering=True)` (and the same for stderr) at module top makes the captured log reflect what actually executed before a cancel, which is the only way to diagnose a 30-minute publish that returned no log output between two stderr-only `WARNING: … not visible in crates.io index after 600s` lines. No behavioural change to publishing itself.

## [1.8.28] - 2026-06-05

### Fixed

- **`lint-docs`: harden `prek` installer against GitHub API rate-limit 403s.** The previous `Install prek` step in `lint-docs/action.yml` called `curl -s https://api.github.com/repos/j178/prek/releases/latest` unauthenticated with no retries. When the runner hit GitHub's anonymous rate limit (observed `curl: (22) The requested URL returned error: 403`), `set -euo pipefail` propagated the empty `VERSION` into the download URL and the step crashed. Switched to authenticated `gh api repos/j178/prek/releases/latest --jq '.tag_name'` (with `GH_TOKEN: ${{ github.token }}`), wrapped in a 3-attempt retry loop with a `PREK_FALLBACK_VERSION=v0.4.4` final fallback. Download is also retried 3× via `curl --retry 3 --retry-delay 2` plus an outer attempt loop. Eliminates the flaky 403 failure mode for `CI Docs` on busy runner shards.

- **`build-ruby-gem`: replace `rustc --print host-triple` with `host-tuple` on Windows.** rustc 1.95 renamed `--print host-triple` to `--print host-tuple`; the diagnostic step on the Windows path used the old form and failed `Process completed with exit code 1`, taking down the Ruby gem publish for `windows-x64`.

## [1.8.27] - 2026-06-05

### Fixed

- **`setup-node-workspace`: enable pnpm standalone install.** `pnpm/action-setup@v6` defaults to a `npm`-based self-installer that fails with `spawn npm ENOENT` on GitHub-hosted ARM Linux runners (Node/npm are not preinstalled). Setting `standalone: true` makes the action download the pnpm binary directly without requiring npm on PATH. Fixes Node bindings publish on `aarch64-unknown-linux-gnu`.

## [1.8.26] - 2026-06-05

### Fixed

- **`setup-onnx-runtime`: repair broken script paths.** v1.8.24 shipped the action referencing scripts at the kreuzberg-internal path layout `scripts/ci/actions/setup-onnx-runtime/<file>.sh`, but the actual scripts were copied into the action subdirectory at `setup-onnx-runtime/scripts/<file>.sh`. The action invocations now failed immediately. Fixed all 3 occurrences (linux.sh, macos.sh, windows.ps1) to use the GHA-canonical `${{ github.action_path }}/scripts/<file>.sh` expression, which correctly resolves to the action's directory regardless of the consumer's checkout layout.

- **`setup-tesseract-cache`: repair broken script paths.** v1.8.24 shipped the action referencing scripts at the kreuzberg-internal path layout `scripts/ci/actions/setup-tesseract-cache/<file>.sh`, but the actual scripts were copied into the action subdirectory at `setup-tesseract-cache/scripts/<file>.sh`. The action invocations now failed immediately. Fixed all 4 occurrences (clean-dirs.sh, setup-dirs.sh, clean-target-cache.sh, set-outputs.sh) to use the GHA-canonical `${{ github.action_path }}/scripts/<file>.sh` expression, which correctly resolves to the action's directory regardless of the consumer's checkout layout.

- **`setup-tesseract-cache/scripts/clean-dirs.sh`: harden against unset vars (SC2115).** The `rm -rf` commands did not guard against unset `cache_dir_prefix` or `label` vars, creating a risk of inadvertent root deletion if either var failed to resolve. Added `${var:?message}` guards to all `rm -rf` calls; script now fails fast with a clear error if required parameters are missing.

- **`.github/workflows/test-setup-go-cgo-env.yml`: add required inputs.** v1.8.25 made `ffi-crate-dir` and `ffi-lib-name` required inputs to `setup-go-cgo-env`, but the test workflow was calling the action without passing them. Added `with: { ffi-crate-dir: "crates/kreuzberg-ffi", ffi-lib-name: "kreuzberg_ffi" }` to satisfy the action contract; the test now passes actionlint validation.

### Added

- **`test-setup-onnx-runtime.yml`: new test workflow.** Validates the `setup-onnx-runtime` action on Linux and macOS (workflow_dispatch + path trigger). Verifies that ONNX Runtime libraries are downloaded and staged to the requested `dest-dir` without errors.

- **`test-setup-tesseract-cache.yml`: new test workflow.** Validates the `setup-tesseract-cache` action on Linux (workflow_dispatch + path trigger). Creates a fixture Cargo.toml, invokes the action, and verifies cache directory creation and outputs (cache-dir, cache-enabled, docker-options).

## [1.8.25] - 2026-06-05

### Changed

- **`build-go-ffi`: make `crate-name` and `header-path` required inputs.** Drops kreuzberg-specific defaults (`default: "kreuzberg-ffi"` and `default: "crates/kreuzberg-ffi/include/kreuzberg.h"`). Callers must now explicitly pass these inputs for all consumers.

- **`setup-go-cgo-env`: make `ffi-crate-dir` and `ffi-lib-name` required inputs.** Drops kreuzberg defaults (`default: "crates/kreuzberg-ffi"` and `default: "kreuzberg_ffi"`). Callers must now explicitly specify FFI library paths.

- **`build-elixir-natives`: make `nif-crate-name` and `nif-crate-path` required inputs.** Drops kreuzberg defaults (`default: "kreuzberg_nif"` and `default: "packages/elixir/native/kreuzberg_nif"`). Callers must now explicitly pass NIF crate metadata.

- **`build-dart-package`: make `package-dir` and `crate-name` required inputs.** Drops kreuzberg defaults (`default: "packages/dart"` and `default: "kreuzberg-dart"`). Callers must now explicitly pass package directory and crate name.

- **`build-java-natives`: make `crate-name` required input.** Drops kreuzberg default (`default: "kreuzberg-ffi"`). Callers must now explicitly specify the FFI crate to build.

## [1.8.24] - 2026-06-05

### Added

- **`setup-onnx-runtime`: new composite action.** Upstream the kreuzberg-local action for downloading and staging ONNX Runtime libraries. Accepts parameterized `dest-dir` (required), `ort-version` (required), `arch-id` (optional), and `strategy` (optional). Provides Linux, macOS, and Windows platform-specific setup scripts. (`setup-onnx-runtime/action.yml`, `setup-onnx-runtime/scripts/{linux.sh,macos.sh,windows.ps1}`)

- **`setup-tesseract-cache`: new composite action.** Upstream the kreuzberg-local action for managing tesseract build caches per architecture. Requires parameterized `label`, `cache-dir-prefix`, and `tesseract-crate-toml` inputs (no kreuzberg-specific defaults). Handles cache setup/cleanup, per-target cleanup, and Docker environment configuration. (`setup-tesseract-cache/action.yml`, `setup-tesseract-cache/scripts/{setup-dirs.sh,clean-dirs.sh,clean-target-cache.sh,set-outputs.sh}`)

## [1.8.23] - 2026-06-04

### Added

- **`build-swift-artifactbundle`: substitute Package.swift checksum placeholders.** When building a Swift artifact bundle from a Rust FFI library, the wrapper Package.swift often needs the tarball checksum and/or URL to be filled in before distribution. Set the `package-manifest-path` input to the path of Package.swift relative to the action's working directory; the action will substitute all occurrences of `__ALEF_SWIFT_CHECKSUM__` and `__ALEF_SWIFT_BUNDLE_URL__` with the resolved checksum. The substituted manifest path is returned in the `package-manifest-updated` output for consumers to upload to GitHub Release or commit to version control. (`build-swift-artifactbundle/action.yml`, `build-swift-artifactbundle/scripts/build.sh`, `tests/test_build_swift_artifactbundle.sh`)

### Fixed

- **`build-node-napi`: verify platform-specific .node binary is staged before tarball packing.** The "napi artifacts" step of build-node-napi outputs platform-specific `.node` binaries into each platform's subdirectory (e.g., `prebuilds/darwin-arm64/node.node`). However, if the build completes without errors but the binary ends up in an unexpected location, the packing step silently creates a tarball missing the binary — downstream consumers then get extraction failures or "Cannot find module" errors. A new verification step now confirms the `.node` file exists in the platform subdirectory before packing; if missing, the action fails fast with a clear error message. Surfaced by kreuzberg rc.12 where darwin-arm64 binding build succeeded but the prebuilt binary was missing from the tarball. (`build-node-napi/action.yml`, `.github/workflows/test-build-node-napi.yml`)

- **`build-go-ffi`: document Go generate consumer contract and html-to-markdown usage.** The build-go-ffi action produces platform-specific FFI libraries (libfoo_ffi.so, libfoo_ffi.dylib, foo_ffi.dll) and C headers in a tarball archive. Go binding consumers consume these via `go generate` using a standardized filename pattern: `{lib-name}-{rust-target}.tar.gz` downloaded from the parent repo's GitHub Release. Added comprehensive README documenting the archive layout contract, usage flow, and a concrete html-to-markdown example showing correct crate names (html-to-markdown-core vs libhtml2md), header paths, and integration patterns. (`build-go-ffi/README.md`)

- **`publish-packagist`: exit non-zero if polling timeout occurs after webhook trigger.** The publish-packagist action triggers a Packagist webhook and polls until the new version appears. On timeout, the prior behavior was to exit 0 with a warning, allowing the workflow to continue even though the package was not actually published — downstream release workflows would then fail silently or with confusing errors when consumers tried to `composer require` the unavailable version. Now exits with status 1 on polling timeout, blocking the release workflow and surfacing the failure. Also enhanced with prerelease detection (rc, alpha, beta, dev suffixes) and Packagist stability constraint diagnostics to aid debugging of why a release didn't appear. (`publish-packagist/action.yml`, `publish-packagist/scripts/publish.py`)

## [1.8.22] - 2026-06-04

### Added

- **`publish-zig`: multi-platform packaging mode (`multi-platform-ffi-dir`).** When a consumer
  has FFI libraries pre-built for several Rust target triples and wants a single Zig tarball
  that `zig fetch --save` resolves on any supported host, set `multi-platform-ffi-dir` to a
  dir laid out per Rust RID (`linux-x64/<libs>`, `osx-arm64/<libs>`, `win-x64/<libs>`, plus a
  shared `include/<header>` dir). The action copies each RID's libraries into
  `<working-directory>/lib/<canonical-target-triple>/`, patches `build.zig.zon` `.paths` to
  allowlist `lib` and `include` (otherwise `zig fetch` consumers cannot see them), and
  overwrites `build.zig` with a `ridDir(target)` switch that resolves the correct
  `lib/<rid>` subdir from Zig's compile-time target. Two new required inputs
  (`module-name`, `ffi-lib-name`) parameterise the rewritten module export and
  `linkSystemLibrary` call. Mutually exclusive with `use-alef-package`. Closes the
  regression where downstream `zig fetch` consumers compiled the in-tree `build.zig`
  pointing at workspace-relative `../../target/release` and failed with
  `unable to find dynamic system library` errors. (`publish-zig/action.yml`,
  `publish-zig/README.md`, `.github/workflows/test-publish-actions.yml`)

### Fixed

- **`build-rust-ffi`: verify macOS dylib install_name was actually rewritten.** The "Fix macOS dylib install_name" step
  calls `install_name_tool -id @rpath/<name>.dylib <path>` to replace the absolute build-path `LC_ID_DYLIB` with an
  `@rpath`-relative one for portability. However, `install_name_tool` can silently fail in edge cases (read-only
  filesystem, permission issues, corrupted binary) without returning a non-zero exit code, resulting in dylibs being
  distributed to consumers with the broken absolute path still embedded. The script now verifies the fix by running
  `otool -D` after the rewrite and confirming the new `@rpath` install_name is present; if not, it exits with an
  error and logs the actual install_name for debugging. (`build-rust-ffi/scripts/fix_dylib_install_name.py`)

## [1.8.18] - 2026-06-01

### Fixed

- **`setup-elixir`: normalize `ImageOS` on arm64 runners so `erlef/setup-beam@v1` resolves.** On
  `ubuntu-24.04-arm` GitHub-hosted runners the runtime `ImageOS=ubuntu24-arm64` is not in the
  set the action recognises (`ubuntu22`, `ubuntu24`, `win*`, `macos*`), so it fails with
  `Tried to map a target OS from env. variable 'ImageOS' (got ubuntu24-arm64), but failed`.
  The composite now rewrites `ImageOS` to the non-suffixed form (`ubuntu24`/`ubuntu22`) before
  invoking `setup-beam`, restoring CI Lint on h2m's arm64 validator job.
  (`setup-elixir/action.yml`)

## [1.8.17] - 2026-06-01

### Fixed

- **`rewrite-native-deps`: strip workspace `[patch.*]` sections so consumer sdist builds resolve registry deps.**
  `alef publish prepare --lang …` correctly rewrites the binding crate's path-dep on the core crate to a registry
  version-dep, but it leaves any workspace-root `[patch.crates-io] core = { path = "..." }` (or other `[patch.*]`)
  untouched. When a consumer unpacks the sdist on a fresh machine the path no longer exists, but the patch override
  still wins over the registry dep — Cargo bails with `failed to read crates/<core>/Cargo.toml: No such file or
  directory`. The action now strips the entire `[patch.*]` block from the workspace `Cargo.toml` as a post-step;
  `[patch]` sections are workspace/dev affordances with no meaning in a published source distribution. Resolves
  xberg-io/html-to-markdown#390 (Alpine/musl `pip install` failure on every release since 3.5.1).
  (`rewrite-native-deps/action.yml`)

## [1.8.16] - 2026-05-29

### Fixed

- **`setup-chrome`: warm snapd + retry `snap install chromium` on linux-arm64.** Snapd on GitHub-hosted `ubuntu-*-arm` runners is frequently not fully seeded when the first `snap install` runs, which makes the install fail with the generic `error: cannot perform the following tasks:` and aborts the workflow. The action now starts `snapd.service`/`snapd.socket`, waits for `snap wait system seed.loaded`, and retries `snap install chromium --classic` up to 5 times with linear backoff (5/10/15/20s), re-warming snapd between attempts. Surfaced by kreuzcrawl `9be6b203b` CI E2E (python) on linux-arm64. (`setup-chrome/action.yml`)

## [1.8.6] - 2026-05-27

### Fixed

- **`publish-zig`: retry `zig fetch` through the release-asset propagation race.** The "Resolve Zig hash + URLs" step ran `zig fetch` against `releases/download/<tag>/<name>` immediately after the "Upload release asset" step returned. A freshly uploaded GitHub release asset can briefly answer `404 Not Found` from the asset CDN (the redirect target) until propagation completes, so the fetch failed non-deterministically — passing when propagation happened to be fast, failing when it lagged. The fetch now retries up to 8 times with a 5s backoff (≈40s ceiling), and the secondary SHA-256 `curl` gained `--retry 3 --retry-delay 2 --retry-all-errors` for the same reason. Surfaced by spikard v0.15.6-rc.9 Publish Release "Publish Zig metadata" (`zig fetch failed ... bad HTTP response code: '404 Not Found'` ~140ms after `Asset uploaded successfully`). (`publish-zig/action.yml`)

## [1.8.5] - 2026-05-27

### Added

### Changed

### Fixed

- **`setup-node-workspace`: honor `frozen-lockfile: false` by passing `--no-frozen-lockfile`.** pnpm defaults `frozen-lockfile=true` in CI, so the action's prior logic — which only _added_ `--frozen-lockfile` when the input was `"true"` and otherwise passed no flag — still ran a frozen install in CI, silently ignoring `frozen-lockfile: false`. napi-rs workspaces whose main package pins platform `optionalDependencies` at a not-yet-published version (the release under test) cannot record those specifiers in the lockfile, so a frozen install fails with `ERR_PNPM_OUTDATED_LOCKFILE`. The action now passes `--no-frozen-lockfile` when the input is not `"true"`. Surfaced by spikard v0.15.6-rc.8 CI Rust/Validate (Setup Node). (`setup-node-workspace/action.yml`)
- **`build-ruby-gem`: switch the Windows linker to `lld` to handle rustc's brace-expanded archive args.** Recent mingw-w64-ucrt toolchain bumps (gcc 16.x) ship an `ld.exe` that does not brace-expand the `{libfoo,libbar,...}.rlib` shorthand rustc emits for cdylib link lines. The result is `ld.exe: cannot find  ■: No such file or directory` (mojibake of the literal `{`) and a failed Ruby gem build on x64-mingw-ucrt. The Windows install step now also installs `mingw-w64-ucrt-x86_64-lld`, and the compile step exports `CARGO_TARGET_X86_64_PC_WINDOWS_GNU_RUSTFLAGS='-C link-arg=-fuse-ld=lld'`. (The target-prefixed env var is required because rb-sys's cargo invocation does not propagate plain `RUSTFLAGS` to rustc — verified in kreuzcrawl rc.32 Publish Release job 77937367149, where the original `RUSTFLAGS` export was set but never reached the gcc command line.) Surfaced by kreuzcrawl v0.3.0-rc.31 Publish Release job 77914103699.
- **`install-alef`: pass `--force` to the `cargo install` source-build fallback.** When the release binary is missing (the tag-vs-binary-upload race) and the fallback runs on a runner that already has `alef` installed (cached image or a prior step), `cargo install` aborted with "binary `alef` already exists in destination". The unix and Windows fallbacks now use `--force` to overwrite, making installation idempotent. Surfaced via `check-registry` failing in consumer publish workflows.
- **`build-elixir-hex`: gate Cargo.lock generation on dry-run.** The "Generate Cargo.lock" step now only runs when `inputs.dry-run == 'true'`, which is the intended behavior when a dry-run publish bypasses the rewrite step (before the core crate is on crates.io). Previously the step always ran unconditionally, which was inconsistent with the documented workflow and failed the test assertion.

### Deprecated

### Removed

### Security

## [1.8.2] - 2026-05-26

### Fixed

- `publish-zig`: surface zig fetch + zig init stderr on failure. The "Resolve Zig hash + URLs" step captured both zig init and zig fetch output but suppressed stderr via `2>/dev/null` redirection, and the output capture itself was hidden in a subshell `$(...)` that exited silently on non-zero return when `set -e -o pipefail` was in effect. This left no diagnostic when zig commands failed — operators saw only the trailing "did not produce a hash" error with no root cause. The step now captures both stdout and stderr, runs each zig command with `set +e` to preserve the exit code, and prints the full captured output when failures occur, surfacing network timeouts, invalid URLs, corrupted tarballs, or zig toolchain errors.

- `build-elixir-natives`: pass `--manifest-path` through to musl docker `cargo build`. Elixir NIF crates often declare their own `[workspace]` block to escape the parent workspace, so `cargo -p <crate>` from the workspace root cannot find them. The non-musl native build path already passes `--manifest-path`; the musl docker path was missing it, causing aarch64-linux-musl builds to fail with `error: package ID specification 'kreuzberg_nif' did not match any packages`. The container mount at `/src` maps the host repo root, so the host path is converted to an in-container path before passing to cargo — preserving the path-translation contract expected by the build isolation.

## [1.8.1] - 2026-05-26

### Fixed

- **`homebrew-build-bottles`: strip stale bottle blocks before `brew install --build-bottle`.** A pre-existing formula can carry `bottle do … end` blocks left OUTSIDE its `class … end` body (historical GoReleaser output, or older merges that appended at end-of-file). Homebrew then fails to even load the formula with `undefined method 'bottle' for module Formulary::FormulaNamespace…`, so `brew install --build-bottle` dies before a fresh bottle can be built — and because the bottle merge step is gated on a successful build, the companion fix in `homebrew-merge-bottles` (1.7.2) could never run, leaving the malformed formula deadlocked across releases. The build action now drops every bottle block from the freshly tapped formula clone before building (building a bottle needs none); `homebrew-merge-bottles` re-adds one block inside the class afterwards. No-op for formulas with no bottle blocks. (`homebrew-build-bottles/scripts/build-bottles.sh`)

## [1.8.0] - 2026-05-25

### Added

- **`setup-node-workspace`: add optional `registry-url` input** to support npm registry authentication. When set (e.g., `https://registry.npmjs.org/`), the input is passed through to `actions/setup-node@v6`, which configures `.npmrc` with the registry and allows OIDC or static token auth. Default is empty (no registry override). (`setup-node-workspace/action.yml`)

### Fixed

- **`setup-rust`: fix "rustc is not installed for toolchain" on macOS-arm64.** When a bare toolchain channel (e.g., `1.95`) without an architecture triple is passed, the action now expands it to the runner's actual architecture-OS triple (e.g., `1.95-aarch64-apple-darwin` on macOS-arm64) before passing to `actions-rust-lang/setup-rust-toolchain@v1`. Previously, bare channels were passed as-is, which defaulted to x86_64 even on arm64 runners, causing "not installed for" failures when maturin or cargo tried to use the toolchain. (`setup-rust/action.yml`)

- `publish-zig`: the `Upload release asset` step ran `gh release upload` with no `GH_TOKEN`, so the upload failed ("set the GH_TOKEN environment variable") whenever the caller didn't set it on the step. Added a `token` input (default `${{ github.token }}`) wired into the upload and release-notes steps, so the action is self-sufficient like the sibling `upload-release-assets`/`publish-github-release` actions.

## [1.7.2] - 2026-05-25

### Fixed

- **`homebrew-merge-bottles`: strip ALL existing bottle blocks (any scope) before inserting fresh one.** Old GoReleaser-bootstrapped formulas (e.g. `xberg-io/tap/alef`) accreted `bottle do … end` blocks at file-level scope — outside the `class < Formula … end` body. `brew bottle` then failed with `undefined method 'bottle' for module Formulary::FormulaNamespace…` because the DSL call lives where no Formula receiver is bound. The merge script previously replaced only the _first_ matched block (`count=1`) and required a trailing `\n` after the closing `end` (so trailing-without-newline blocks were missed). Now: regex matches `end(?:\n|\Z)` (covers trailing block without newline), and the replace step strips _every_ bottle block in the file before inserting one fresh block immediately after the `license` line — guaranteed inside the class. Triple+ blank lines from the strip are collapsed. (`homebrew-merge-bottles/scripts/merge-bottles.sh`)

## [1.7.1] - 2026-05-25

### Added

- `run-test-apps`: composite action to verify a published binding by running its e2e fixture suite against the registry-installed version. Installs alef-cli, the target language toolchain, overrides the version pin in alef.toml, and invokes `alef test-apps generate` + `alef test-apps run`. Reports per-language pass/fail and uploads test-run logs as artifacts on failure.

### Fixed

- `run-test-apps`: preserve the `alef test-apps run` exit code through the `| tee` log redirect via `set -o pipefail` + `${PIPESTATUS[0]}`. Previously `tee`'s exit code (always 0) masked failing suites as passes. Also fail loudly on tomlkit install errors instead of silently degrading to an `ImportError`.
- `publish-zig`: accept enum-literal `.name` in `build.zig.zon` for Zig 0.14+ compatibility (Zig 0.14 changed the manifest schema so `.name = .foo` replaces the old `.name = "foo"` syntax).

## [1.6.12] - 2026-05-25

### Fixed

- `build-csharp-natives`, `build-java-natives`, `build-elixir-natives`: inject
  `RUSTFLAGS="-C target-feature=-crt-static"` into the Alpine Docker build for
  `*-linux-musl` targets. The default musl rust toolchain enables `+crt-static`,
  which silently drops the `cdylib` crate type with
  `warning: dropping unsupported crate type cdylib for target *-linux-musl`,
  leaving no `.so` for the staging step to find. Disabling `crt-static` restores
  cdylib output while keeping the bin/staticlib crate types working. The merged
  `env_vars` dict still wins, so callers can override.

### Removed

- `publish-swift`: remove the metadata-only Swift Package Index ping action.
  Swift packages are distributed directly from Git tags, so downstream release
  workflows should keep package build/smoke checks and drop SPI ping jobs.

## [1.6.11] - 2026-05-25

### Fixed

- `build-elixir-natives`: resolve the built NIF library's release directory from
  `cargo metadata`'s `target_directory` instead of assuming `<crate>/target`. The
  NIF crate builds into its own `target/` only when its `Cargo.toml` is a
  standalone workspace; when its path-deps (or the `rewrite-native-deps`
  prepublish step) make it a member of the parent workspace — or when
  `CARGO_TARGET_DIR`/`.cargo/config.toml` redirect it — the lib lands in the
  parent's `target/`, so the crate-relative assumption (v1.6.x) failed with
  `built NIF library not found`. Now queried from cargo, with a crate-local
  fallback when `cargo metadata` is unavailable.

## [1.6.10] - 2026-05-25

### Fixed

- `verify-package-contents`: accept a directory as `artifact-path` and iterate
  over all supported archive types inside it. Previously the script only accepted
  a single archive file; kreuzberg's publish workflow passes `dist/` directories
  containing multiple `.whl` and `.tar.gz` files, causing the script to fail with
  `Unsupported artifact extension: dist`. The script now detects whether `artifact-path`
  is a file or directory, finds all archives matching supported extensions (`.whl`,
  `.jar`, `.nupkg`, `.zip`, `.tar.gz`, `.tgz`, `.crate`, `.gem`, `.tar`) via recursive
  glob, verifies each archive, and aggregates results. Single-file callers remain
  backward compatible. Fixes v5.0.0-rc.1 publish-pypi verification blocking.
- `build-elixir-natives`: fix release directory lookup for NIF crates with
  workspace Cargo.toml. When the NIF crate declares its own `[workspace]`
  section, cargo writes the compiled library to `<crate-path>/target/<triple>/release/`
  instead of the repository root `target/<triple>/release/`. The script now
  resolves the release directory relative to `nif_crate_path` rather than the
  repository root, fixing failures on Windows (and potentially other platforms)
  when the NIF crate has its own workspace configuration.
- `build-csharp-natives`, `build-java-natives`, `build-elixir-natives`: fix
  musl linker detection in Alpine container. The `rust:1-alpine3.21` image is
  itself musl-based, so plain `gcc` produces musl-linked binaries. However,
  `rustc` was defaulting to the linker binary `musl-gcc`, which does not exist
  in the container, causing builds to fail with `error: linker \`musl-gcc\` not
  found`. Set `CARGO_TARGET_<TARGET>_LINKER=gcc` as a target-specific env var
  in the inline docker build command so rustc routes to the available linker.

## [1.6.5] - 2026-05-25

### Added

- `package-php-pie`: `dry-run` input that passes `--dry-run` through to `alef
  publish package`. In dry-run mode alef short-circuits before the
  `assert_no_member_path_deps` validation, so the binding crate's `Cargo.toml`
  does not need to be rewritten to registry version-deps (which is impossible
  before the core crate is on crates.io). The action gracefully exits without
  producing an archive when `dry-run: true`; callers must gate their downstream
  `upload-artifact` on the same dry-run flag. Closes the last chicken-and-egg
  gap in the source-build publish path: previously a dry-run that left path
  deps unrewritten (correct, since the version is not yet published) would
  fail the path-dep assertion inside `alef publish package`.

## [1.6.4] - 2026-05-24

### Fixed

- `lint-docs`: fix prek binary extraction from tarball. The `Install prek` step
  downloaded the tarball correctly but extracted it to the wrong path: the prek
  release tarball has structure `prek-<target>/prek`, but the extraction command
  was unpacking directly to `$HOME/.local/bin`, resulting in `$HOME/.local/bin/prek-<target>/prek`.
  Added `--strip-components=1` to tar so the binary lands at `$HOME/.local/bin/prek`
  as expected. Fixes CI docs runs failing with `chmod: cannot access /home/runner/.local/bin/prek`.

## [1.6.3] - 2026-05-24

### Fixed

- `lint-docs`: install `prek` (pre-commit wrapper) before running `task docs:lint:prose`, which
  internally invokes `prek run textlint`. The action previously installed Task, lychee, and
  textlint, but omitted prek, causing exit code 127 (command not found) when docs:lint:prose
  ran prek hooks on the prose linter.

## [1.6.2] - 2026-05-24

### Fixed

- `build-python-wheels`: case-insensitively compare `runner.arch` when
  deciding whether to set `CARGO_TARGET_AARCH64_UNKNOWN_LINUX_GNU_LINKER`.
  `runner.arch` resolves to `ARM64` (uppercase) on GitHub-hosted arm64
  runners, so the previous lowercase compare always missed and the
  linker override was never emitted into `CIBW_ENVIRONMENT`. Python
  wheel builds on `ubuntu-24.04-arm` failed inside the manylinux
  container with `error: linker \`aarch64-linux-gnu-gcc\` not found`
  because cargo defaulted to the cross-compiler binary name even on
  native arm64. The compare now lowercases the value first so the
  override fires on every arm64-on-Linux runner.

## [1.6.1] - 2026-05-24

### Fixed

- `build-csharp-natives`, `build-java-natives`, `build-elixir-natives`:
  switch musl Docker image from `alpine:3.21` to `rust:1-alpine3.21`. The
  bare alpine image lacks `rustup` and `cargo`, so the in-container
  `rustup target add ...` call returned exit code 127 and aborted every
  musl native build. `rust:1-alpine3.21` ships with the toolchain
  pre-installed; the existing `apk add` line still provides the C build
  deps the cdylib link step needs.

## [1.6.0] - 2026-05-24

### Added

- `publish-hex`: new optional input `tarball-path` accepts a pre-built Hex
  source tarball (.tar) from `build-elixir-hex@v1`, allowing publish without
  rebuilding. When set, publishes the tarball directly via `mix hex.publish
  package <tarball-path>` instead of rebuilding from source. Preserves
  dry-run and idempotency (already-published) handling.

## [1.5.1] - 2026-05-24

### Fixed

- `build-elixir-natives`: build the NIF crate named by `nif-crate-name` instead
  of the hardcoded `kreuzberg_nif`. The musl/alpine build rewrite left a literal
  `cargo build -p kreuzberg_nif` in `scripts/build.py`, so every consumer whose
  crate is not named `kreuzberg_nif` (e.g. `spikard_nif`) failed with cargo exit 101. Added a unit test asserting the configured crate name is threaded through.

## [1.5.0] - 2026-05-24

### Removed

- `build-homebrew-bottle`: removed the synthetic single-binary bottle action.
  Use `homebrew-build-bottles` for real Homebrew bottles generated by `brew`.
- `publish-homebrew`: removed the legacy single-formula bottle updater. Use
  `publish-homebrew-source-formulas` for formula rendering and
  `homebrew-merge-bottles` for bottle DSL updates.

## [1.4.0] - 2026-05-24

### Added

- `publish-homebrew-source-formulas`: New composite action for rendering one or
  more Homebrew formulas from per-formula `.rb.tmpl` templates with `${tag}` /
  `${version}` / per-asset `${<sha_key>}` substitution, downloading release
  tarballs via `gh release download` and computing their SHA256 digests.
  Tolerant of dry-run releases: when
  `dry-run: true` and an asset is missing, it substitutes the zero-SHA
  placeholder + emits a warning so dry-run pipelines can still render and diff
  formulas before the real release exists. Replaces the per-repo
  `scripts/publish/update-homebrew-formula.sh` boilerplate (e.g.
  html-to-markdown's 184-line dual-formula updater) with a thin shared
  invocation + a JSON config + templates. Ships with a
  `test-publish-homebrew-source-formulas` integration workflow exercising the
  dry-run placeholder path end-to-end. Surfaced by html-to-markdown
  3.5.0-rc.2 publish dry-run, where the inline script failed at
  `gh release download` with "release not found" against the synthesized
  dry-run tag — blocking the entire bottle pipeline (which `needs` the
  formula update to succeed) from exercising even in dry-run mode.

## [1.3.1] - 2026-05-24

### Fixed

- `build-ruby-gem`: Added a `dry-run` input that, when `true`, skips the embedded
  `rewrite-native-deps` step — closing the last gap in the source-build action
  family (now consistent with `build-elixir-natives`, `build-elixir-hex`,
  `build-php-extension`, `build-python-sdist`). Source-build Ruby gem builds in
  publish dry-run mode now succeed without requiring the rc version to be on
  crates.io. Surfaced during the v1.4.0-rc.31 publish dry-run audit, which
  showed three call sites (Ruby native-gem, Elixir NIF, Ruby source-gem) using
  the un-gated `rewrite-native-deps` directly in liter-llm's `publish.yaml`.

## [1.3.0] - 2026-05-24

### Added

- `build-elixir-hex`: New composite action — the Hex source-package analog of
  `build-python-sdist` / `build-ruby-gem`. It rewrites the Rustler NIF crate's
  workspace path-dependencies to registry version-dependencies (via
  `rewrite-native-deps`, default-on) and then runs `mix hex.build`, so the
  published tarball compiles standalone on a consumer machine instead of failing
  on missing workspace paths. On `dry-run: true` it skips the rewrite (the rc
  version is not yet on crates.io) and falls back to `cargo generate-lockfile`
  in the NIF crate directory so the `mix.exs` `files` list still finds the
  required `<nif-crate-path>/Cargo.lock`. Replaces the hand-rolled inline
  `mix deps.get` + `mix hex.build` step across the polyglot repos and bakes in
  the dependency rewrite so it cannot be omitted. Ships with a
  `test-build-elixir-hex` integration workflow that exercises the dry-run
  lockfile fallback path end-to-end against a Rustler fixture. Surfaced by
  html-to-markdown 3.5.0-rc.2 publish dry-run, which failed in `mix hex.build`
  with `Missing files: native/html_to_markdown_nif/Cargo.lock` because the
  ungenerated lockfile (gitignored) was never produced by an inline step.

## [1.2.1] - 2026-05-24

### Fixed

- `build-php-extension`, `build-python-sdist`: Added a `dry-run` input that, when
  `true`, skips the embedded `rewrite-native-deps` step. Dry-run publish workflows
  run before the core `liter-llm` crate is on crates.io, so the rewrite's
  `--require-registry` lookup hard-failed (`failed to select a version for the
  requirement liter-llm = "^X.Y.Z-rc.N"`) and blocked the entire PHP PIE matrix
  (and would do the same for the Python sdist build) from going green in dry-run.
  Mirrors the existing `dry-run` guard on `build-elixir-natives`. Surfaced in
  liter-llm v1.4.0-rc.31 publish dry-run.

## [1.2.0] - 2026-05-24

### Added

- `build-python-sdist`: New composite action — the python-sdist analog of
  `build-ruby-gem`. It rewrites the binding crate's workspace path-dependencies to
  registry version-dependencies (via `rewrite-native-deps`, default-on) and then runs
  `maturin sdist`, so the source distribution compiles standalone on a consumer machine
  instead of failing on missing workspace paths. Supports both package-dir mode
  (`cd <package-dir> && maturin sdist`) and manifest-path mode (`maturin sdist -m
  <Cargo.toml>`), a `maturin-version` pin (default `>=1.5,<2.0`), and writes the sdist to
  a repo-relative or absolute `output-dir`. Replaces the hand-rolled inline `maturin
  sdist` step across the polyglot repos and bakes in the dependency rewrite so it cannot
  be omitted. Ships with a `test-build-python-sdist` integration workflow.

## [1.1.0] - 2026-05-24

### Added

- `rewrite-native-deps`: New composite action that rewrites a source-build language package's workspace path-dependencies to registry version-dependencies via `alef publish prepare --lang <lang> [--require-registry]`. Source-build packages (Ruby gem, Python sdist, Elixir NIF, PHP extension, Swift) ship a `Cargo.toml` whose core-crate deps point at workspace paths that no longer exist once the package is unpacked on a consumer machine — breaking `gem install`, source `pip install`, and SPM builds. The action strips those paths and pins the published version so the shipped manifest resolves. Requires alef >= 0.19.0. Inputs: `lang` (required, comma-separated), `alef-version` (default `latest`), `require-registry` (default `true`), `working-directory` (default `.`). The `lang` value is charset-validated before reaching the CLI.

### Changed

- `build-ruby-gem`, `build-php-extension`, `build-elixir-natives`: Run `rewrite-native-deps` before the native build by default, so the artifacts these actions produce resolve their core-crate dependencies from the registry rather than the workspace. New inputs `rewrite-native-deps` (default `true`) and `alef-version` (default `latest`); set `rewrite-native-deps: false` to build against the local workspace in non-release CI. The Elixir build additionally skips the rewrite on `dry-run`. Because the rewrite passes `--require-registry`, the core crates must already be published to the registry when these actions run during a release.
- Bumped dev dependencies (`uv.lock`) and pre-commit hook revisions (`xberg-io/pre-commit-hooks` v1.1.13 → v1.1.18, `ruff-pre-commit` v0.15.13 → v0.15.14).

### Fixed

- `publish-github-release`: Replaced the stale `build_create_flags` tests (the gh-CLI flag helper was removed when the action moved to the GitHub REST API) with tests that assert the `create_release()` REST payload and endpoint.
- `publish-npm`: Hoisted the `SETUP_NODE_PLACEHOLDER` sentinel to a module-level constant (ruff `N806`).
- `detect-private-key`: Excluded `CHANGELOG.md` and `publish-maven/action.yml`, whose only matches are documentation references to the `-----BEGIN PGP PRIVATE KEY BLOCK-----` armor header, not real keys.
- Applied `ruff-format` and `rumdl` formatting to previously-undrifted scripts and READMEs.

## [1.0.9] - 2026-05-24

### Fixed

- `publish-npm`: Auto-upgrade npm CLI to v11+ before publish when the host npm is older. OIDC trusted publishing requires npm v11.5.1+; Node 22 (currently the LTS default in `actions/setup-node@v6`) ships npm 10.9.x, which falls through to classic-token auth and surfaces as `ENEEDAUTH … This command requires you to be logged in` when no static `NODE_AUTH_TOKEN` is configured. The action now runs `npm install -g npm@latest` before invoking the publish script when `npm --version | cut -d. -f1 < 11`. No-op on hosts that already ship npm 11+. Surfaced in liter-llm v1.4.0-rc.30 publish runs (`Publish Node packages`, `Publish WASM package`) — the v1.0.8 placeholder-strip got us past the setup-node sentinel, only for npm 10 to refuse OIDC.

## [1.0.8] - 2026-05-24

### Fixed

- `publish-npm`: Treat `NODE_AUTH_TOKEN='XXXXX-XXXXX-XXXXX-XXXXX'` as unset for OIDC purposes. `actions/setup-node@v6` exports the literal 23-char placeholder string `XXXXX-XXXXX-XXXXX-XXXXX` as `NODE_AUTH_TOKEN` (see `authutil.ts`'s `core.exportVariable('NODE_AUTH_TOKEN', process.env.NODE_AUTH_TOKEN || 'XXXXX-XXXXX-XXXXX-XXXXX')`) whenever the caller hasn't already set the env var. The placeholder is intended as a sentinel that lets `.npmrc`'s `_authToken=${NODE_AUTH_TOKEN}` resolve to something non-empty so npm doesn't complain about a missing token at config-read time — but at publish time, npm sends that literal placeholder string to the registry as the real auth credential and the registry returns `404 Not Found` (shadowing OIDC trusted publishing). The script now treats the placeholder the same as "unset": it pops the env var, strips `_authToken=` lines from `.npmrc`, and lets npm CLI v11+ exchange the GHA OIDC token automatically. Surfaced in liter-llm v1.4.0-rc.30 publish runs (`Publish Node packages`, `Publish WASM package`) which kept 404'ing after `NODE_AUTH_TOKEN` was removed from the workflow's `env:` blocks — setup-node was still injecting the placeholder.

## [1.0.7] - 2026-05-24

### Fixed

- `publish-npm`: Strip `_authToken=` lines from EVERY candidate `.npmrc` (`$NPM_CONFIG_USERCONFIG`, `$HOME/.npmrc`, and `$PWD/.npmrc`) regardless of the value's form when `NODE_AUTH_TOKEN` is unset. The v1.0.6 fix targeted the wrong file — `actions/setup-node@v6` writes the placeholder line to `$NPM_CONFIG_USERCONFIG=/home/runner/work/_temp/.npmrc`, not `$HOME/.npmrc`. Because `Path.home() / ".npmrc"` was the only path probed when `NPM_CONFIG_USERCONFIG` happened to be unset on that environment fork, the strip silently no-op'd and the `_authToken=${NODE_AUTH_TOKEN}` placeholder line stayed in the actual `.npmrc` that `npm publish` read. The script now walks all three locations, prints which one it acted on, and additionally relaxes the matcher to strip ANY `_authToken=...` line on the empty-token path — we're committing to OIDC trusted publishing in that branch, so any leftover `_authToken` line would shadow OIDC. Adds diagnostic logging so future regressions surface without needing log forensics.

## [1.0.6] - 2026-05-24

### Fixed

- `publish-npm`: Strip `//<registry>/:_authToken=${NODE_AUTH_TOKEN}` placeholder lines from `.npmrc` (in addition to the post-expansion empty form `_authToken=`). `actions/setup-node@v6` writes the literal placeholder string `_authToken=${NODE_AUTH_TOKEN}` to `.npmrc` and defers env-var expansion to npm CLI at read time. When the caller's job doesn't set `NODE_AUTH_TOKEN` (because they're relying on OIDC trusted publishing), npm expands the placeholder to an empty token at PUT time → `404 Not Found` from the npm registry, with no fallback to OIDC. The previous `_strip_empty_npm_auth_token` only matched the post-expansion empty case (`=` then EOL); the new regex also matches the unexpanded `=${NODE_AUTH_TOKEN}` form so OIDC trusted publishing actually takes over. Surfaced in liter-llm v1.4.0-rc.30 publish run 26339094710 (`Publish Node packages` and `Publish WASM package` both 404'd after provenance signing succeeded — trusted publisher config on npmjs.org was correct, the line was just shadowing OIDC).

## [1.0.5] - 2026-05-23

### Fixed

- `publish-hex`: Treat Hex.pm's `inserted_at: can only modify a release up to one hour after publication` error as a success-equivalent skip. Hex allows in-place re-uploads only within a one-hour window after the first publish; after that, a re-run of the same version (e.g. when retrying a partial publish run that failed on a sibling registry) returns the validation error above with non-zero exit. The release is already live on hex.pm, so the action now matches this string in the same skip-grep as `already published` / `version already exists`. Surfaced in liter-llm v1.4.0-rc.30 publish run 26339094710 (`liter_llm 1.4.0-rc.30` had been on hexpm since the first publish dispatch hours earlier).

## [1.0.4] - 2026-05-23

### Fixed

- `upload-release-assets`: forward `GITHUB_TOKEN` (or `INPUT_TOKEN`) into the `gh release upload` subprocess as `GH_TOKEN` so the call authenticates. The composite step's `${{ secrets.GITHUB_TOKEN }}` was already available in `os.environ`, but `gh` only looks at `GH_TOKEN` and its keyring (which is empty on hosted runners), so the upload returned `HTTP 401: Bad credentials`. Surfaced in liter-llm v1.4.0-rc.30 publish run 26337912364 (Upload PHP extension assets job).

## [1.0.3] - 2026-05-23

### Fixed

- `wait-for-package` (pypi): try both the as-given SemVer version (`1.4.0-rc.30`) AND the PEP 440-normalized form (`1.4.0rc30`) when polling PyPI's JSON endpoint. PyPI's API only resolves the canonical PEP 440 form (`/pypi/<pkg>/1.4.0rc30/json` returns 200 while `/pypi/<pkg>/1.4.0-rc.30/json` returns 404), so callers passing the SemVer-form tag downstream saw `not found on pypi after 20 attempts` even though the package was successfully published. Surfaced in liter-llm v1.4.0-rc.30 publish run 26336349972 — `Verify install Python` job failed after 16 min of polls while `liter-llm@1.4.0rc30` had been live on PyPI the entire time. The new `_pep440_normalize` helper covers `rc/alpha/beta/a/b` prereleases and the unchanged-on-release case.

## [1.0.2] - 2026-05-23

### Fixed

- `setup-gradle`: Bump default `gradle-version` from `"8.11"` to `"8.13"`. Android Gradle Plugin 8.13.0 (consumed by alef-emitted `packages/kotlin-android/build.gradle.kts`) refuses to apply on Gradle <8.13 with `Minimum supported Gradle version is 8.13. Current version is 8.11.` Surfaced as tslp CI Mobile `kotlin-android AAR check` failures across all four ABIs after the alef 0.18.0 regen.

## [1.0.1] - 2026-05-23

### Added

- `install-alef`: Cache the installed alef binary inside the composite action via `actions/cache@v4`, keyed on host triple + resolved version. Cache hits skip the download/build entirely. For `version: main`, the cache key embeds the current `xberg-io/alef` HEAD commit's short SHA, so a new main commit invalidates the cache automatically.
- `install-alef`: New `scripts/resolve.sh` factored out of `unix.sh` — resolves `latest`/`main`/tag to a stable cache key and install ref before any download/build runs, so the cache lookup can fire before the slow path.
- `setup-php`: Add `tools` input to install global PHP tools (phpstan, psalm, composer, etc.) via shivammathur/setup-php
- `setup-maven`: Add `java-version` input (default `"21"`) to install Java via `actions/setup-java`
- `setup-gradle`: Add `java-version` input (default `"21"`) to install Java via `actions/setup-java`

### Changed

- `install-alef`: On release-binary download failure, the source-build fallback (`cargo install --git --tag v<X.Y.Z> --locked alef-cli`) now writes the produced binary into the cache, so subsequent jobs in the same workflow that share the cache key skip the cargo build entirely. Previously every job re-built from source whenever the release assets were late.
- `install-alef`: PATH wiring moved out of the platform install scripts into the composite action itself so it runs on cache hits too.

### Fixed

- `install-alef`: Source-build fallback now invokes `cargo install ... alef` (the single crate produced by alef's post-restructure workspace) instead of the removed `alef-cli` crate. Surfaced as the v0.18.0 release-publish failure when the release-binary download path missed the cache, fell through to `cargo install --git --tag v0.18.0 --locked alef-cli`, and crates.io returned `could not find 'alef-cli' in https://github.com/xberg-io/alef?branch=main with version '*'`. Updates both `scripts/unix.sh` (Linux/macOS) and `scripts/windows.ps1` to reference the current crate name.
- `publish-crates`: Increase sparse-index propagation timeouts so heavy workspace publishes (e.g. alef's 29-crate run) don't fail when crates.io's CDN lags. `INDEX_POLL_TIMEOUT_SECONDS` 300→600, `PUBLISH_RETRY_ATTEMPTS` 6→10, `PUBLISH_RETRY_DELAY_SECONDS` 30→60. Previous budget (5min wait + 6×30s retries = 8min total) was exhausted on alef v0.17.35 at slot 21/29 (`alef-backend-kotlin-android` couldn't see freshly-published `alef-backend-kotlin` in the index). New budget gives 20min total per dependent — covers observed real-world propagation tail.
- `publish-pypi`: Skip the `uv publish` invocation when the discovered version is already on the registry. The action's `scripts/publish.py` now parses the project name + version from the dist filenames (wheel-name spec + sdist tarball-name spec), queries the PyPI JSON API (`<base>/pypi/<name>/<version>/json`, auto-derived from `repository-url`), and emits `version_published=true` to `$GITHUB_OUTPUT` when the version is already present — gating both the `setup-uv` and `uv publish` steps. Previously, force-republishing a tag failed with `400 File already exists` because PyPI's API is immutable; the action now treats that as a success-equivalent skip. New output: `skipped` (true when version was already published).
- `publish-maven`: Run `actions/setup-java@v5` so the central publishing plugin can resolve credentials from `~/.m2/settings.xml`. Previously the action ran only `setup-maven`, leaving no `<server>` entry in the user's settings.xml — `mvn deploy` failed with `Unable to get publisher server properties for server id: ossrh: Cannot invoke "org.apache.maven.settings.Server.clone()" because "server" is null`. setup-java writes a `<server id="${server-id}">` block keyed on `MAVEN_USERNAME` / `MAVEN_PASSWORD` env vars (which callers already pass to the publish step), so the publishing-plugin resolves them transparently. New inputs: `setup-java` (default `true`), `java-version` (default `25`, matches the current LTS used by spikard), `java-distribution` (default `temurin`), `server-id` (default `ossrh`, matches the alef-generated `<publishingServerId>`).
- `finalize-release`: Set `GH_REPO` env var so `gh release view`/`edit` resolve the target repo without needing a local git checkout. The finalize job typically runs without `actions/checkout` (no source code needed), so previously `gh` had no git remote to auto-detect from and silently fell back to a 404 — `Release v0.15.2 not found` even though the release was visible to anyone with the URL. The retry-loop fix from the earlier patch was masking this misconfiguration; with `GH_REPO` set, the first attempt now succeeds.
- `publish-maven`, `publish-maven-gradle`: Replace the armor-header prefix grep with an unconditional try-armored-then-try-base64 import. GitHub Actions log-masks any substring that matches a registered secret, including the literal `-----BEGIN PGP PRIVATE KEY BLOCK-----` pattern in the script when the secret value begins with that header — visible in logs as `if echo "$MAVEN_GPG_PRIVATE_KEY" | head -1 | grep -q "***"`. The masking is display-only, but the prefix detection itself was also brittle to leading/trailing whitespace or CR characters. The new approach pipes the raw value to `gpg --batch --import` first, falls back to `base64 -d | gpg --batch --import`, and surfaces the actual gpg stderr in the failure message so future format mismatches are diagnosable.
- `publish-nuget`: Fix three protocol bugs in the OIDC trusted-publishing token exchange — endpoint was `/api/v2/OidcToken` (now `/api/v2/token`), audience was `nuget` (now `https://www.nuget.org`), and the OIDC token was being sent in the JSON body (now sent as `Authorization: Bearer <token>` with the request body carrying `{"username": "<nuget-user>", "tokenType": "ApiKey"}`). Matches the protocol used by the official `NuGet/login@v1` action. New required input `nuget-user` (or env `INPUT_NUGET_USER`) carries the nuget.org profile name; OIDC fails fast with a clear error if unset.
- `publish-rubygems`: Recover the rubygems push credential from `BUNDLE_GEM__PUSH_KEY` (and `RUBYGEMS_API_KEY`) when `GEM_HOST_API_KEY` is empty. `rubygems/configure-rubygems-credentials@v2` exports all three env vars, but the caller's step-level `GEM_HOST_API_KEY: ${{ secrets.RUBYGEMS_API_KEY }}` with an empty secret shadows the value, so `gem push` saw an empty key and got back `Access Denied`. The fallback uses whichever non-empty var is available and passes it explicitly to the child process.
- `publish-maven`: Import the `MAVEN_GPG_PRIVATE_KEY` into the keyring before invoking `mvn deploy`. Previously the action passed `MAVEN_GPG_PASSPHRASE` through but never imported the key, so `maven-gpg-plugin` failed with `gpg: no default secret key: No secret key` whenever the caller workflow hadn't run `setup-java@v5` with `gpg-private-key`. Accepts both armored OpenPGP and base64-encoded armored (auto-detected). Step is skipped when `MAVEN_GPG_PRIVATE_KEY` is unset, so callers that already imported via `setup-java` remain compatible.
- `publish-maven-gradle`: Accept base64-encoded GPG private keys in addition to armored PGP format — auto-detects format and decodes as needed to handle secrets stored base64-encoded to avoid newline corruption.
- `finalize-release`: Retry release lookup up to 6 times with 5s sleep between attempts to handle propagation race where release was created but API hasn't caught up yet.
- `reusable-validate-issues`: Soft-fail project-board add when token lacks org-level Projects: write scope
- `install-alef`: `resolve.sh` no longer aborts the workflow when the GitHub Commits/Releases API request fails or returns no matching JSON. The intended fallback (`resolved_version=main` / explicit error on `latest`) now runs because `set -e`/`pipefail` are scoped narrowly around the curl pipeline.
- `publish-swift`: Skip the "Verify tag is fetchable" check during dry-runs. The dry-run mode is exercised before the tag is pushed, so requiring the tag on origin always fails. The check still runs for real publishes.
- `publish-hex`: Run `mix deps.get` (and install `rebar` locally) before `mix hex.publish`. Without this, the publish step failed with `Unchecked dependencies for environment dev: ex_doc, rustler_precompiled, credo, rustler — the dependency is not available, run "mix deps.get"`.
- `publish-pypi`: Switch from `pypa/gh-action-pypi-publish@release/v1` to `uv publish --trusted-publishing automatic`. The pypa action's `create-docker-action.py` reads `GITHUB_ACTION_REPOSITORY`, which inside a composite is the composite's repo (`xberg-io/actions`), so it tries to pull `ghcr.io/xberg-io/actions:v1` and fails with `denied`. `uv publish` performs the OIDC token exchange in-process — no Docker.
- `publish-npm`: Strip empty `NODE_AUTH_TOKEN` env and `_authToken=` lines from `.npmrc` before invoking `npm publish`. When a caller writes `NODE_AUTH_TOKEN: ${{ secrets.NPM_TOKEN }}` and the secret is undefined, the previous behavior forced classic-token auth with an empty token and 404'd at the registry PUT. With this fix, an empty token triggers npm CLI v11+ OIDC trusted publishing automatically.
- `publish-rubygems`: Invoke `rubygems/configure-rubygems-credentials@v2.0.0` when `GEM_HOST_API_KEY` is empty/unset and not in dry-run. This exchanges the GHA OIDC token for a short-lived RubyGems credential, enabling trusted publishing without a static API key. Classic API-key flow is preserved when the secret is set.

### Deprecated

### Removed

### Security
