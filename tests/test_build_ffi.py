import importlib.util
import json
import os
import subprocess
from pathlib import Path

import pytest

_SCRIPT_PATH = Path(__file__).resolve().parents[1] / "build-rust-ffi" / "scripts" / "build.py"


def _import_script(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


build_mod = _import_script("build", _SCRIPT_PATH)


def test_build_cargo_args_default():
    args = build_mod.build_cargo_args(
        crate_name="mylib",
        manifest_path="",
        build_profile="release",
        features="",
        target="",
        verbose=True,
        additional_flags="",
    )
    assert args == ["build", "--locked", "--package", "mylib", "--release", "-vv"]


def test_build_cargo_args_with_manifest():
    args = build_mod.build_cargo_args(
        crate_name="mylib",
        manifest_path="/path/to/Cargo.toml",
        build_profile="release",
        features="",
        target="",
        verbose=True,
        additional_flags="",
    )
    assert args[:4] == ["build", "--locked", "--manifest-path", "/path/to/Cargo.toml"]
    assert "--package" not in args
    assert "--release" in args
    assert "-vv" in args


def test_build_cargo_args_debug_profile():
    args = build_mod.build_cargo_args(
        crate_name="mylib",
        manifest_path="",
        build_profile="dev",
        features="",
        target="",
        verbose=False,
        additional_flags="",
    )
    assert "--release" not in args
    assert "-vv" not in args


def test_build_cargo_args_with_features():
    args = build_mod.build_cargo_args(
        crate_name="mylib",
        manifest_path="",
        build_profile="release",
        features="serde,json",
        target="",
        verbose=False,
        additional_flags="",
    )
    assert "--features" in args
    assert args[args.index("--features") + 1] == "serde,json"


def test_build_cargo_args_with_target():
    args = build_mod.build_cargo_args(
        crate_name="mylib",
        manifest_path="",
        build_profile="release",
        features="",
        target="x86_64-unknown-linux-gnu",
        verbose=False,
        additional_flags="",
    )
    assert "--target" in args
    assert args[args.index("--target") + 1] == "x86_64-unknown-linux-gnu"


def test_build_cargo_args_with_gnu_target_and_glibc_version():
    args = build_mod.build_cargo_args(
        crate_name="mylib",
        manifest_path="",
        build_profile="release",
        features="",
        target="x86_64-unknown-linux-gnu",
        verbose=False,
        additional_flags="",
        glibc_version="2.28",
    )
    assert "--target" in args
    assert args[args.index("--target") + 1] == "x86_64-unknown-linux-gnu.2.28"


def test_build_cargo_args_with_non_gnu_target_ignores_glibc_version():
    args = build_mod.build_cargo_args(
        crate_name="mylib",
        manifest_path="",
        build_profile="release",
        features="",
        target="aarch64-apple-darwin",
        verbose=False,
        additional_flags="",
        glibc_version="2.28",
    )
    assert "--target" in args
    assert args[args.index("--target") + 1] == "aarch64-apple-darwin"


def test_build_cargo_args_with_additional_flags():
    args = build_mod.build_cargo_args(
        crate_name="mylib",
        manifest_path="",
        build_profile="release",
        features="",
        target="",
        verbose=False,
        additional_flags="--cfg feature=foobar",
    )
    assert "--cfg" in args
    assert "feature=foobar" in args


def test_build_cargo_args_deduplicates_locked_additional_flag():
    args = build_mod.build_cargo_args(
        crate_name="mylib",
        manifest_path="",
        build_profile="release",
        features="",
        target="",
        verbose=False,
        additional_flags="--locked --locked",
    )
    assert args.count("--locked") == 1


def test_build_cargo_args_no_verbose():
    args = build_mod.build_cargo_args(
        crate_name="mylib",
        manifest_path="",
        build_profile="release",
        features="",
        target="",
        verbose=False,
        additional_flags="",
    )
    assert "-vv" not in args


def test_assemble_cargo_cmd_plain_build():
    cmd = build_mod.assemble_cargo_cmd(["build", "--locked", "--release"], use_zigbuild=False)
    assert cmd == ["cargo", "build", "--locked", "--release"]


def test_assemble_cargo_cmd_static_metadata_build():
    cmd = build_mod.assemble_cargo_cmd(
        ["build", "--locked", "--package", "mylib", "--release"],
        use_zigbuild=False,
        capture_static_metadata=True,
    )
    assert cmd == [
        "cargo",
        "rustc",
        "--locked",
        "--package",
        "mylib",
        "--release",
        "--lib",
        "--",
        "--print",
        "native-static-libs",
    ]


def test_assemble_cargo_cmd_zigbuild_drops_build_subcommand():
    cmd = build_mod.assemble_cargo_cmd(
        ["build", "--locked", "--release", "--target", "x86_64-unknown-linux-gnu.2.28"],
        use_zigbuild=True,
    )
    assert cmd == ["cargo", "zigbuild", "--locked", "--release", "--target", "x86_64-unknown-linux-gnu.2.28"]
    assert "build" not in cmd


def test_parse_native_static_libs_uses_last_record():
    output = "note: native-static-libs: -lold\nwarning: x\nnative-static-libs: -lpthread -ldl -lm\n"
    assert build_mod.parse_native_static_libs(output) == "-lpthread -ldl -lm"


def test_parse_native_static_libs_returns_none_without_record():
    assert build_mod.parse_native_static_libs("Compiling mylib") is None


def test_parse_native_static_libs_rejects_empty_record():
    assert build_mod.parse_native_static_libs("native-static-libs:   ") is None


def test_validate_inputs_with_manifest(tmp_path):
    manifest = tmp_path / "Cargo.toml"
    manifest.write_text("[package]")
    build_mod.validate_inputs("mylib", str(manifest))


def test_validate_inputs_missing_manifest(tmp_path):
    missing = tmp_path / "nonexistent" / "Cargo.toml"
    with pytest.raises(SystemExit) as exc_info:
        build_mod.validate_inputs("mylib", str(missing))
    assert exc_info.value.code == 1


def test_validate_inputs_standard_crate(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    crate_dir = tmp_path / "crates" / "mylib"
    crate_dir.mkdir(parents=True)
    (crate_dir / "Cargo.toml").write_text("[package]")
    build_mod.validate_inputs("mylib", "")


def test_validate_inputs_missing_crate(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    with pytest.raises(SystemExit) as exc_info:
        build_mod.validate_inputs("noexist", "")
    assert exc_info.value.code == 1


def test_find_library_exact_match(tmp_path):
    (tmp_path / "libfoo.so").write_bytes(b"\x7fELF")
    result = build_mod.find_library(tmp_path, "foo")
    assert result == tmp_path / "libfoo.so"


def test_find_library_dylib(tmp_path):
    (tmp_path / "libfoo.dylib").write_bytes(b"\xcf\xfa\xed\xfe")
    result = build_mod.find_library(tmp_path, "foo")
    assert result == tmp_path / "libfoo.dylib"


def test_find_library_dll(tmp_path):
    (tmp_path / "foo.dll").write_bytes(b"MZ")
    result = build_mod.find_library(tmp_path, "foo")
    assert result == tmp_path / "foo.dll"


def test_find_library_fallback(tmp_path):
    (tmp_path / "other_name.so").write_bytes(b"\x7fELF")
    result = build_mod.find_library(tmp_path, "foo")
    assert result is not None
    assert result.suffix == ".so"


def test_find_library_none(tmp_path):
    result = build_mod.find_library(tmp_path, "foo")
    assert result is None


def test_find_library_hyphens_to_underscores(tmp_path):
    (tmp_path / "libmy_crate.so").write_bytes(b"\x7fELF")
    result = build_mod.find_library(tmp_path, "my-crate")
    assert result == tmp_path / "libmy_crate.so"


def test_find_static_library_unix(tmp_path):
    expected = tmp_path / "libmy_crate.a"
    expected.write_bytes(b"!<arch>\n")
    assert build_mod.find_static_library(tmp_path, "my-crate") == expected


def test_find_static_library_windows(tmp_path):
    expected = tmp_path / "my_crate.lib"
    expected.write_bytes(b"archive")
    assert build_mod.find_static_library(tmp_path, "my-crate") == expected


def test_write_native_static_libs(tmp_path):
    result = build_mod.write_native_static_libs(tmp_path, "-lpthread -ldl")
    assert result == tmp_path / "native-static-libs.txt"
    assert result.read_text() == "-lpthread -ldl\n"


def test_diagnose_build_failure_link_errors(capsys):
    log = "compiling...\nerror: linking failed\nsome other line"
    build_mod.diagnose_build_failure(log)
    captured = capsys.readouterr()
    assert "Linking errors detected" in captured.out


def test_diagnose_build_failure_missing_deps(capsys):
    log = "compiling...\ncould not find crate `serde`\nsome other line"
    build_mod.diagnose_build_failure(log)
    captured = capsys.readouterr()
    assert "Missing dependencies detected" in captured.out


def test_full_target_dir_release():
    config = build_mod.BuildConfig(
        crate_name="mylib",
        features="",
        target="",
        build_profile="release",
        verbose=False,
        additional_flags="",
        manifest_path="",
        disable_sccache=False,
        cargo_target_dir="",
        glibc_version="",
    )
    result = build_mod._full_target_dir(config)
    assert result == Path("target/release")


def test_full_target_dir_debug():
    config = build_mod.BuildConfig(
        crate_name="mylib",
        features="",
        target="",
        build_profile="dev",
        verbose=False,
        additional_flags="",
        manifest_path="",
        disable_sccache=False,
        cargo_target_dir="",
        glibc_version="",
    )
    result = build_mod._full_target_dir(config)
    assert result == Path("target/debug")


def test_full_target_dir_with_target():
    config = build_mod.BuildConfig(
        crate_name="mylib",
        features="",
        target="aarch64-unknown-linux-gnu",
        build_profile="release",
        verbose=False,
        additional_flags="",
        manifest_path="",
        disable_sccache=False,
        cargo_target_dir="",
        glibc_version="",
    )
    result = build_mod._full_target_dir(config)
    assert result == Path("target/aarch64-unknown-linux-gnu/release")


def test_full_target_dir_uses_the_workspace_target_of_a_member_manifest(tmp_path, monkeypatch):
    manifest = tmp_path / "bindings" / "ffi" / "Cargo.toml"
    calls = []

    def fake_run(cmd, **_kwargs):
        calls.append(cmd)
        stdout = json.dumps({"target_directory": str(tmp_path / "target")})
        return subprocess.CompletedProcess(cmd, 0, stdout=stdout, stderr="")

    monkeypatch.setattr(build_mod.subprocess, "run", fake_run)
    monkeypatch.setenv("CRATE_NAME", "mylib")
    monkeypatch.setenv("MANIFEST_PATH", str(manifest))
    monkeypatch.setenv("TARGET", "aarch64-unknown-linux-gnu")
    monkeypatch.delenv("BUILD_PROFILE", raising=False)
    monkeypatch.delenv("CARGO_TARGET_DIR", raising=False)

    result = build_mod._full_target_dir(build_mod.BuildConfig.from_env())

    assert result == tmp_path / "target" / "aarch64-unknown-linux-gnu" / "release"
    assert calls == [["cargo", "metadata", "--no-deps", "--format-version", "1", "--manifest-path", str(manifest)]]


def test_full_target_dir_fails_when_cargo_cannot_read_the_manifest(monkeypatch, capsys):
    def fake_run(cmd, **_kwargs):
        return subprocess.CompletedProcess(cmd, 101, stdout="", stderr="bad manifest")

    monkeypatch.setattr(build_mod.subprocess, "run", fake_run)
    monkeypatch.setenv("MANIFEST_PATH", "missing/Cargo.toml")
    monkeypatch.delenv("CARGO_TARGET_DIR", raising=False)

    with pytest.raises(SystemExit) as excinfo:
        build_mod._full_target_dir(build_mod.BuildConfig.from_env())

    assert excinfo.value.code == 1
    assert capsys.readouterr().err == "Error: cargo metadata failed for 'missing/Cargo.toml':\nbad manifest\n"


def test_full_target_dir_custom_dir():
    config = build_mod.BuildConfig(
        crate_name="mylib",
        features="",
        target="",
        build_profile="release",
        verbose=False,
        additional_flags="",
        manifest_path="",
        disable_sccache=False,
        cargo_target_dir="custom",
        glibc_version="",
    )
    result = build_mod._full_target_dir(config)
    assert result == Path("custom/release")


def test_build_env_disables_sccache(monkeypatch):
    monkeypatch.setenv("RUSTC_WRAPPER", "sccache")
    monkeypatch.setenv("CARGO_BUILD_RUSTC_WRAPPER", "sccache")
    config = build_mod.BuildConfig(
        crate_name="mylib",
        features="",
        target="",
        build_profile="release",
        verbose=False,
        additional_flags="",
        manifest_path="",
        disable_sccache=True,
        cargo_target_dir="",
        glibc_version="",
    )
    env = build_mod._build_env(config)
    assert env["RUSTC_WRAPPER"] == ""
    assert env["CARGO_BUILD_RUSTC_WRAPPER"] == ""
    assert env["SCCACHE_GHA_ENABLED"] == "false"


def test_build_env_keeps_sccache(monkeypatch):
    monkeypatch.setenv("RUSTC_WRAPPER", "sccache")
    config = build_mod.BuildConfig(
        crate_name="mylib",
        features="",
        target="",
        build_profile="release",
        verbose=False,
        additional_flags="",
        manifest_path="",
        disable_sccache=False,
        cargo_target_dir="",
        glibc_version="",
    )
    env = build_mod._build_env(config)
    assert env.get("RUSTC_WRAPPER") == "sccache"


def test_write_github_output(tmp_path, monkeypatch):
    output_file = tmp_path / "github_output.txt"
    output_file.touch()
    monkeypatch.setenv("GITHUB_OUTPUT", str(output_file))

    lib_path = tmp_path / "libmylib.so"
    lib_path.write_bytes(b"\x7fELF")
    target_dir = tmp_path / "target" / "release"

    static_path = tmp_path / "libmylib.a"
    static_path.write_bytes(b"!<arch>\n")
    metadata_path = tmp_path / "native-static-libs.txt"
    metadata_path.write_text("-lpthread\n")

    build_mod._write_github_output(lib_path, static_path, metadata_path, target_dir)

    content = output_file.read_text()
    assert f"library-path={lib_path}" in content
    assert f"shared-library-path={lib_path}" in content
    assert f"static-library-path={static_path}" in content
    assert f"native-static-libs-path={metadata_path}" in content
    assert f"target-dir={target_dir}" in content


def test_write_github_output_no_lib(tmp_path, monkeypatch):
    output_file = tmp_path / "github_output.txt"
    output_file.touch()
    monkeypatch.setenv("GITHUB_OUTPUT", str(output_file))

    target_dir = tmp_path / "target" / "release"
    build_mod._write_github_output(None, None, None, target_dir)

    content = output_file.read_text()
    assert "library-path=\n" in content
    assert "shared-library-path=\n" in content
    assert "static-library-path=\n" in content
    assert "native-static-libs-path=\n" in content
    assert f"target-dir={target_dir}" in content


def test_build_config_from_env(monkeypatch):
    monkeypatch.setenv("CRATE_NAME", "my-ffi")
    monkeypatch.setenv("FEATURES", "serde")
    monkeypatch.setenv("TARGET", "x86_64-unknown-linux-gnu")
    monkeypatch.setenv("BUILD_PROFILE", "release")
    monkeypatch.setenv("VERBOSE", "false")
    monkeypatch.setenv("ADDITIONAL_FLAGS", "--cfg test")
    monkeypatch.setenv("MANIFEST_PATH", "/some/Cargo.toml")
    monkeypatch.setenv("DISABLE_SCCACHE", "false")
    monkeypatch.setenv("CARGO_TARGET_DIR", "/tmp/cargo")
    monkeypatch.setenv("REQUIRE_STATIC", "true")
    config = build_mod.BuildConfig.from_env()

    assert config.crate_name == "my-ffi"
    assert config.features == "serde"
    assert config.target == "x86_64-unknown-linux-gnu"
    assert config.build_profile == "release"
    assert config.verbose is False
    assert config.additional_flags == "--cfg test"
    assert config.manifest_path == "/some/Cargo.toml"
    assert config.disable_sccache is False
    assert config.cargo_target_dir == "/tmp/cargo"
    assert config.require_static is True


def _fake_cargo_that_colors(bin_dir: Path) -> Path:
    """Install a cargo that records its CARGO_TERM_COLOR and prints the note with color codes when it is always."""
    seen = bin_dir / "seen-color"
    cargo = bin_dir / "cargo"
    cargo.write_text(
        "#!/bin/sh\n"
        f'printf %s "$CARGO_TERM_COLOR" > "{seen}"\n'
        'if [ "$CARGO_TERM_COLOR" = "always" ]; then\n'
        "  printf '\\033[1m\\033[92mnote\\033[0m: native-static-libs: -lpthread -ldl -lm\\033[0m\\n'\n"
        "else\n"
        "  printf 'note: native-static-libs: -lpthread -ldl -lm\\n'\n"
        "fi\n",
        encoding="utf-8",
    )
    cargo.chmod(0o755)
    return seen


def test_static_metadata_capture_ignores_caller_cargo_color(tmp_path, monkeypatch):
    seen = _fake_cargo_that_colors(tmp_path)
    monkeypatch.setenv("PATH", f"{tmp_path}:{os.environ['PATH']}")
    monkeypatch.setenv("CARGO_TERM_COLOR", "always")

    log = build_mod._run_cargo_build(["build"], dict(os.environ), capture_static_metadata=True)

    assert build_mod.parse_native_static_libs(log) == "-lpthread -ldl -lm"
    assert seen.read_text(encoding="utf-8") == "never"


def test_plain_build_keeps_caller_cargo_color(tmp_path, monkeypatch):
    seen = _fake_cargo_that_colors(tmp_path)
    monkeypatch.setenv("PATH", f"{tmp_path}:{os.environ['PATH']}")
    monkeypatch.setenv("CARGO_TERM_COLOR", "always")

    log = build_mod._run_cargo_build(["build"], dict(os.environ))

    assert "\x1b[" in log
    assert seen.read_text(encoding="utf-8") == "always"
