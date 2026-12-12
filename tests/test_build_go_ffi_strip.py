"""Tests for build-go-ffi's LTO-strip handoff.

The action must sanitize the static archive before it copies it into the
staging tree, and it must run the shipped shell stripper rather than any
host-cached copy.
"""

from __future__ import annotations

import importlib.util
import subprocess
from pathlib import Path

import pytest

_SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "build-go-ffi" / "scripts"
_STRIPPER = _SCRIPTS_DIR / "strip_lto_bitcode.sh"


def _load_build():
    spec = importlib.util.spec_from_file_location("go_ffi_build", _SCRIPTS_DIR / "build.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


build = _load_build()


def test_stripper_is_shipped() -> None:
    assert _STRIPPER.is_file()
    assert _STRIPPER.stat().st_mode & 0o111


def test_strip_runs_the_shipped_script(monkeypatch, tmp_path: Path) -> None:
    archive = tmp_path / "libdemo.a"
    archive.write_bytes(b"!<arch>\n")
    calls: list[list[str]] = []

    def fake_run(cmd, **kwargs):
        calls.append(list(cmd))
        return subprocess.CompletedProcess(cmd, 0, "", "")

    monkeypatch.setattr(build.subprocess, "run", fake_run)

    build.strip_lto_bitcode(archive)

    assert calls == [["bash", str(_STRIPPER), str(archive)]]


def test_strip_failure_propagates(monkeypatch, tmp_path: Path) -> None:
    archive = tmp_path / "libdemo.a"
    archive.write_bytes(b"!<arch>\n")

    def fake_run(cmd, **kwargs):
        raise subprocess.CalledProcessError(1, cmd)

    monkeypatch.setattr(build.subprocess, "run", fake_run)

    with pytest.raises(subprocess.CalledProcessError):
        build.strip_lto_bitcode(archive)


def test_main_strips_before_staging(monkeypatch, tmp_path: Path) -> None:
    target = "x86_64-unknown-linux-gnu"
    release = tmp_path / "target" / target / "release"
    release.mkdir(parents=True)
    (release / "libdemo.so").write_bytes(b"shared")
    (release / "libdemo.a").write_bytes(b"!<arch>\n")
    header = tmp_path / "demo.h"
    header.write_text("int demo(void);\n")

    monkeypatch.setenv("INPUT_TARGET", target)
    monkeypatch.setenv("INPUT_CRATE_NAME", "demo")
    monkeypatch.setenv("INPUT_LIB_NAME", "demo")
    monkeypatch.setenv("INPUT_HEADER_PATH", str(header))
    monkeypatch.setenv("INPUT_OUTPUT_DIR", str(tmp_path / "dist"))
    monkeypatch.setenv("INPUT_DRY_RUN", "false")

    order: list[str] = []
    monkeypatch.setattr(build, "run_cargo_build", lambda *args, **kwargs: "m")
    monkeypatch.setattr(build, "cargo_release_dir", lambda _target: release)
    monkeypatch.setattr(build, "strip_lto_bitcode", lambda _path: order.append("strip"))
    monkeypatch.setattr(build, "stage_artifacts", lambda *args: order.append("stage"))
    monkeypatch.setattr(build, "create_archive", lambda *args: order.append("archive"))
    monkeypatch.setattr(build, "compute_sha256", lambda _path: "deadbeef")
    monkeypatch.setattr(build, "write_github_output", lambda *args: None)

    build.main()

    assert order == ["strip", "stage", "archive"]


def test_strip_rewrites_an_msvc_lib_without_a_shell(monkeypatch, tmp_path: Path) -> None:
    """A Windows runner's `bash` may be the uninstalled WSL stub, not Git Bash."""
    archive = tmp_path / "demo.lib"
    archive.write_bytes(b"!<arch>\n")
    calls: list[list[str]] = []

    def fake_run(cmd, **kwargs):
        calls.append(list(cmd))
        return subprocess.CompletedProcess(cmd, 0, "", "")

    monkeypatch.setattr(build.subprocess, "run", fake_run)

    build.strip_lto_bitcode(archive)

    assert calls == [[build.sys.executable, str(_SCRIPTS_DIR / "strip_coff_bitcode.py"), str(archive)]]
    assert all("bash" not in call for call in calls)
