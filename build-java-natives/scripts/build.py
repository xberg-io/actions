#!/usr/bin/env python3
"""Build a Rust FFI crate for one target and stage the library for Java Panama FFM packaging.

Stages at: {output-dir}/native/{classifier}/{lib-prefix}{lib-name}.{ext}

For musl targets (e.g., *-linux-musl), builds inside an Alpine container to avoid
host linker incompatibilities. For other targets, builds natively on the host.

Inputs (env vars):
    INPUT_TARGET: Rust target triple (required)
    INPUT_CRATE_NAME: cargo package name (default xberg-ffi)
    INPUT_LIB_NAME: library base name (default = crate-name with - → _)
    INPUT_CLASSIFIER: Maven classifier (required), e.g. linux-x86_64
    INPUT_OUTPUT_DIR: staging root (default dist/java-natives)
    INPUT_DRY_RUN: "true" to skip cargo build (default false)
"""

from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path

from musl_builder import build_or_fallback

# A dry run still stages at the real path so the action's outputs stay usable, so the payload has
# to be what distinguishes it. It is nonempty and self-describing rather than zero bytes, and
# carries no ELF/Mach-O/PE magic, which is what stage-java-natives rejects it on. ~keep
DRY_RUN_PLACEHOLDER = b"build-java-natives dry-run placeholder -- not a shared library\n"


def library_filename(lib_name: str, target: str) -> str:
    if "windows" in target:
        return f"{lib_name}.dll"
    if "apple" in target or "darwin" in target:
        return f"lib{lib_name}.dylib"
    return f"lib{lib_name}.so"


def cargo_release_dir(target: str) -> Path:
    return Path("target") / target / "release"


def run_cargo_build(crate_name: str, target: str, glibc_version: str = "") -> None:
    """Build using musl Docker builder for musl targets, zigbuild for gnu targets, native otherwise."""
    build_or_fallback(crate_name, target, glibc_version=glibc_version)


def write_github_output(name: str, value: str) -> None:
    sink = os.environ.get("GITHUB_OUTPUT", "")
    line = f"{name}={value}\n"
    if sink:
        with Path(sink).open("a", encoding="utf-8") as handle:
            handle.write(line)
    else:
        sys.stdout.write(line)


def ensure_input(name: str, value: str) -> str:
    if not value:
        print(f"Error: {name} is required", file=sys.stderr)
        sys.exit(1)
    return value


def main() -> None:
    target = ensure_input("INPUT_TARGET", os.environ.get("INPUT_TARGET", ""))
    classifier = ensure_input("INPUT_CLASSIFIER", os.environ.get("INPUT_CLASSIFIER", ""))
    crate_name = os.environ.get("INPUT_CRATE_NAME", "xberg-ffi") or "xberg-ffi"
    lib_name = os.environ.get("INPUT_LIB_NAME", "") or crate_name.replace("-", "_")
    output_dir = Path(os.environ.get("INPUT_OUTPUT_DIR", "") or "dist/java-natives")
    dry_run = os.environ.get("INPUT_DRY_RUN", "false").lower() == "true"
    glibc_version = os.environ.get("INPUT_GLIBC_VERSION", "")

    lib_filename = library_filename(lib_name, target)
    staging_dir = output_dir / "native" / classifier
    staged_lib = staging_dir / lib_filename

    if dry_run:
        print("[build-java-natives] dry-run: skipping cargo build")
        print(f"  target:      {target}")
        print(f"  classifier:  {classifier}")
        print(f"  lib:         {lib_filename}")
        print(f"  staging-dir: {staging_dir}")
        print(f"  library:     {staged_lib}")
        if glibc_version:
            print(f"  glibc-version: {glibc_version}")
        staging_dir.mkdir(parents=True, exist_ok=True)
        staged_lib.write_bytes(DRY_RUN_PLACEHOLDER)
        write_github_output("library-path", str(staged_lib.resolve()))
        write_github_output("staging-dir", str(staging_dir.resolve()))
        return

    run_cargo_build(crate_name, target, glibc_version)

    release_dir = cargo_release_dir(target)
    source_lib = release_dir / lib_filename
    if not source_lib.is_file():
        print(f"Error: built library not found at {source_lib}", file=sys.stderr)
        sys.exit(1)

    staging_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source_lib, staged_lib)

    print(f"[build-java-natives] staged: {staged_lib.resolve()}")

    write_github_output("library-path", str(staged_lib.resolve()))
    write_github_output("staging-dir", str(staging_dir.resolve()))


if __name__ == "__main__":
    main()
