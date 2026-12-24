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


def _upload(tmp_path: Path, listing: str, update_existing: str) -> tuple[list[str], str]:
    action = yaml.safe_load(_ACTION.read_text())
    step = next(step for step in action["runs"]["steps"] if step.get("id") == "upload")
    stub = tmp_path / "bin" / "gh"
    stub.parent.mkdir()
    stub.write_text(_STUB_GH)
    stub.chmod(0o755)
    tarball = tmp_path / "pkg-v1.0.0.tar.gz"
    tarball.write_bytes(b"rebuilt-bytes")
    calls = tmp_path / "calls"
    output = tmp_path / "output"
    output.touch()
    env = dict(
        os.environ,
        PATH=f"{stub.parent}{os.pathsep}{os.environ['PATH']}",
        GH_CALLS=str(calls),
        GH_ASSET_LISTING=listing,
        GITHUB_REPOSITORY="example/project",
        GITHUB_OUTPUT=str(output),
        RUNNER_TEMP=str(tmp_path),
        TAG="v1.0.0",
        RELEASE_ID="7",
        TARBALL_PATH_FALLBACK=str(tarball),
        TARBALL_NAME_FALLBACK=tarball.name,
        TARBALL_PATH_ALEF="",
        TARBALL_NAME_ALEF="",
        TARBALL_PATH_MULTI="",
        TARBALL_NAME_MULTI="",
        UPDATE_EXISTING=update_existing,
        USE_ALEF="false",
        MULTI_FFI_DIR="",
    )
    result = subprocess.run(["bash", "-c", step["run"]], env=env, capture_output=True, text=True, check=False)
    assert result.returncode == 0, result.stdout + result.stderr
    return calls.read_text().splitlines(), output.read_text()


def _uploads(calls: list[str]) -> list[str]:
    return [call for call in calls if call.startswith("release upload")]


def test_should_keep_the_published_asset_when_update_existing_is_false(tmp_path):
    calls, output = _upload(tmp_path, "11 uploaded", "false")
    published = tmp_path / "published-zig-asset" / "pkg-v1.0.0.tar.gz"
    assert _uploads(calls) == []
    assert [call for call in calls if "DELETE" in call] == []
    assert published.read_bytes() == b"published-bytes"
    assert output == f"tarball-path={published}\n"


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
