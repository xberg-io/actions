import os
import subprocess
from pathlib import Path

import yaml

_ACTION = Path(__file__).resolve().parents[1] / "publish-zig" / "action.yml"

_STUB_GH = """#!/usr/bin/env bash
printf '%s\\n' "$*" >>"$GH_CALLS"
case "$*" in
  *"releases/7/assets"*) printf '%s' "$GH_ASSET_LISTING" ;;
  *"Accept: application/octet-stream"*) printf 'published-bytes' ;;
esac
"""


_STUB_ZIG = """#!/usr/bin/env bash
if [[ "$1" == "fetch" ]]; then
  printf 'hash-of-%s\\n' "$(cat "$2")"
fi
"""

_STUB_SHA256SUM = """#!/usr/bin/env bash
printf 'sha-of-%s  %s\\n' "$(cat "$1")" "$1"
"""


def _step(step_id: str) -> dict:
    action = yaml.safe_load(_ACTION.read_text())
    return next(step for step in action["runs"]["steps"] if step.get("id") == step_id)


def _run(tmp_path: Path, step_id: str, stubs: dict[str, str], **variables: str) -> str:
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir(exist_ok=True)
    for name, body in stubs.items():
        stub = bin_dir / name
        stub.write_text(body)
        stub.chmod(0o755)
    output = tmp_path / f"{step_id}-output"
    output.touch()
    env = dict(
        os.environ,
        PATH=f"{bin_dir}{os.pathsep}{os.environ['PATH']}",
        GITHUB_REPOSITORY="example/project",
        GITHUB_OUTPUT=str(output),
        RUNNER_TEMP=str(tmp_path),
        TAG="v1.0.0",
        TARBALL_PATH_FALLBACK=str(tmp_path / "pkg-v1.0.0.tar.gz"),
        TARBALL_NAME_FALLBACK="pkg-v1.0.0.tar.gz",
        TARBALL_PATH_ALEF="",
        TARBALL_NAME_ALEF="",
        TARBALL_PATH_MULTI="",
        TARBALL_NAME_MULTI="",
        USE_ALEF="false",
        MULTI_FFI_DIR="",
        **variables,
    )
    script = _step(step_id)["run"]
    result = subprocess.run(["bash", "-c", script], env=env, capture_output=True, text=True, check=False)
    assert result.returncode == 0, result.stdout + result.stderr
    return output.read_text()


def _upload(tmp_path: Path, listing: str, update_existing: str) -> tuple[list[str], str]:
    tarball = tmp_path / "pkg-v1.0.0.tar.gz"
    tarball.write_bytes(b"rebuilt-bytes")
    calls = tmp_path / "calls"
    output = _run(
        tmp_path,
        "upload",
        {"gh": _STUB_GH},
        GH_CALLS=str(calls),
        GH_ASSET_LISTING=listing,
        RELEASE_ID="7",
        UPDATE_EXISTING=update_existing,
    )
    return calls.read_text().splitlines(), output


def _uploads(calls: list[str]) -> list[str]:
    return [call for call in calls if call.startswith("release upload")]


def test_should_keep_the_published_asset_when_update_existing_is_false(tmp_path):
    calls, output = _upload(tmp_path, "11 uploaded", "false")
    assert _uploads(calls) == []
    assert [call for call in calls if "DELETE" in call] == []
    assert (tmp_path / "pkg-v1.0.0.tar.gz").read_bytes() == b"published-bytes"
    assert output == ""


def test_should_report_the_hashes_of_the_kept_asset(tmp_path):
    _upload(tmp_path, "11 uploaded", "false")

    output = _run(
        tmp_path,
        "resolve",
        {"zig": _STUB_ZIG, "sha256sum": _STUB_SHA256SUM},
        DRY_RUN="false",
        PKG_NAME="pkg",
        GITHUB_SERVER_URL="https://github.example",
    )

    assert output.splitlines() == [
        "tarball-url=https://github.example/example/project/releases/download/v1.0.0/pkg-v1.0.0.tar.gz",
        "zig-hash=hash-of-published-bytes",
        "tarball-sha256=sha-of-published-bytes",
        "package-name=pkg",
    ]
    assert _step("resolve")["env"]["TARBALL_PATH_FALLBACK"] == "${{ steps.package.outputs.tarball-path }}"


def test_should_replace_the_published_asset_when_update_existing_is_true(tmp_path):
    calls, output = _upload(tmp_path, "11 uploaded", "true")
    assert "api -X DELETE repos/example/project/releases/assets/11" in calls
    assert _uploads(calls) == [
        f"release upload v1.0.0 {tmp_path}/pkg-v1.0.0.tar.gz#pkg-v1.0.0.tar.gz --repo example/project --clobber"
    ]
    assert output == ""


def test_should_replace_a_partial_asset_without_clobbering(tmp_path):
    calls, _ = _upload(tmp_path, "11 starter", "false")
    assert "api -X DELETE repos/example/project/releases/assets/11" in calls
    assert _uploads(calls) == [
        f"release upload v1.0.0 {tmp_path}/pkg-v1.0.0.tar.gz#pkg-v1.0.0.tar.gz --repo example/project"
    ]
