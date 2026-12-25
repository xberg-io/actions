import os
import subprocess
from pathlib import Path

import pytest
import yaml

_ACTION = Path(__file__).resolve().parents[1] / "build-node-napi" / "action.yml"


@pytest.mark.parametrize(
    ("value", "code", "calls"),
    [
        ("true", 0, "install --frozen-lockfile --filter ./crates/demo...\n"),
        ("false", 0, "install --no-frozen-lockfile --filter ./crates/demo...\n"),
        ("yes", 1, ""),
    ],
)
def test_should_pass_the_requested_lockfile_mode_to_pnpm(tmp_path: Path, value: str, code: int, calls: str):
    action = yaml.safe_load(_ACTION.read_text())
    assert action["inputs"]["frozen-lockfile"]["default"] == "false"
    step = next(step for step in action["runs"]["steps"] if step.get("name") == "Install pnpm workspace deps")
    assert step["env"]["FROZEN_LOCKFILE"] == "${{ inputs.frozen-lockfile }}"
    stub = tmp_path / "pnpm"
    stub.write_text('#!/usr/bin/env bash\necho "$*" >>"$PNPM_CALLS"\n')
    stub.chmod(0o755)
    log = tmp_path / "calls"
    log.touch()
    env = dict(
        os.environ,
        PATH=f"{tmp_path}{os.pathsep}{os.environ['PATH']}",
        PNPM_CALLS=str(log),
        CRATE_DIR="crates/demo",
        FROZEN_LOCKFILE=value,
    )
    result = subprocess.run(["bash", "-c", step["run"]], env=env, capture_output=True, text=True, check=False)
    assert result.returncode == code, result.stdout + result.stderr
    assert log.read_text() == calls
