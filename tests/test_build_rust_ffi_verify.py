import os
import subprocess
import sys
from pathlib import Path

_SCRIPT = Path(__file__).resolve().parents[1] / "build-rust-ffi" / "scripts" / "verify.py"


def _verify(library_path: str, target_dir: Path) -> subprocess.CompletedProcess[str]:
    env = dict(os.environ, LIBRARY_PATH=library_path, TARGET_DIR=str(target_dir))
    return subprocess.run([sys.executable, str(_SCRIPT)], env=env, capture_output=True, text=True, check=False)


def test_should_fail_when_the_library_is_missing(tmp_path: Path):
    library = tmp_path / "libdemo.so"
    result = _verify(str(library), tmp_path)
    assert result.returncode == 1
    assert result.stderr == f"Error: library artifact not found: {library}\n"


def test_should_fail_when_the_build_reported_no_library_path(tmp_path: Path):
    result = _verify("", tmp_path)
    assert result.returncode == 1
    assert result.stderr == "Error: library artifact not found: (no library path)\n"


def test_should_pass_when_the_library_exists(tmp_path: Path):
    library = tmp_path / "libdemo.so"
    library.write_bytes(b"library")
    result = _verify(str(library), tmp_path)
    assert result.returncode == 0
    assert f"Library artifact verified: {library}" in result.stdout
