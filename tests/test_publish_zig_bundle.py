import os
import subprocess
import tarfile
from pathlib import Path

import yaml

_ACTION = Path(__file__).resolve().parents[1] / "publish-zig" / "action.yml"


def _package(tmp_path, *, external_soname=False):
    action = yaml.safe_load(_ACTION.read_text())
    step = next(step for step in action["runs"]["steps"] if step.get("id") == "package-multi")
    package = tmp_path / "package"
    natives = tmp_path / "natives"
    package.mkdir()
    (package / "build.zig").write_text('const std = @import("std");\n')
    (package / "build.zig.zon").write_text('.{\n    .paths = .{\n        "src",\n    },\n}\n')
    (package / "src").mkdir()
    (package / "src" / "sample.zig").write_text('pub const c = @import("c");\n')
    (natives / "include").mkdir(parents=True)
    (natives / "include" / "sample.h").write_text("int sample_version(void);\n")
    for rid, library in (
        ("linux-x64", "libsample_ffi.so"),
        ("linux-arm64", "libsample_ffi.so"),
        ("osx-arm64", "libsample_ffi.dylib"),
        ("osx-x64", "libsample_ffi.dylib"),
    ):
        (natives / rid).mkdir()
        (natives / rid / library).write_bytes(b"platform-library")
    linux_x64 = natives / "linux-x64"
    (linux_x64 / "libsample_runtime.so.1.2.3").write_bytes(b"versioned-runtime-library")
    (linux_x64 / "libsample_runtime.so.1").symlink_to("libsample_runtime.so.1.2.3")
    if external_soname:
        outside = tmp_path / "natives-sibling"
        outside.mkdir()
        (outside / "outside.so.1.2.3").write_bytes(b"unstaged-library")
        (linux_x64 / "outside-target").symlink_to("../../natives-sibling/outside.so.1.2.3")
        (linux_x64 / "outside.so.1").symlink_to("outside-target")
    (natives / "win-x64").mkdir()
    (natives / "win-x64" / "sample_ffi.dll").write_bytes(b"shared-library")
    (natives / "win-x64" / "sample_ffi.lib").write_bytes(b"import-or-static-library")
    env = dict(
        os.environ,
        WORKING_DIR=str(package),
        FFI_DIR=str(natives),
        MODULE_NAME="sample",
        FFI_LIB_NAME="sample_ffi",
        PKG_NAME="sample",
        TAG="v1.0.0",
        RUNNER_TEMP=str(tmp_path),
        GITHUB_OUTPUT=str(tmp_path / "output"),
        FFI_HEADER_PATH="",
    )
    result = subprocess.run(["bash", "-c", step["run"]], env=env, capture_output=True, text=True, check=False)
    assert result.returncode == 0, result.stdout + result.stderr
    (tmp_path / "log").write_text(result.stdout)
    return package


def test_should_expose_translated_c_module_in_distributed_build(tmp_path):
    package = _package(tmp_path)
    rendered = (package / "build.zig").read_text()
    assert 'b.path("include/sample.h")' in rendered
    assert 'module.addImport("c", translate_c.createModule());' in rendered
    assert (package / "include" / "sample.h").read_text() == "int sample_version(void);\n"


def test_should_panic_in_generated_build_for_intel_macos(tmp_path):
    rendered = (_package(tmp_path) / "build.zig").read_text()
    assert '.x86_64 => @panic("Intel macOS is not supported"),' in rendered
    assert '"x86_64-darwin"' not in rendered


def test_should_warn_and_leave_out_a_staged_intel_macos_library(tmp_path):
    package = _package(tmp_path)
    assert not (package / "lib" / "x86_64-darwin").exists()
    assert "::warning::Ignoring osx-x64: Intel macOS is not supported" in (tmp_path / "log").read_text()


def test_should_bundle_windows_link_library_alongside_dll(tmp_path):
    package = _package(tmp_path)
    library = package / "lib" / "x86_64-windows-msvc" / "sample_ffi.lib"
    assert library.is_file(), "Windows link library was silently dropped"
    assert library.read_bytes() == b"import-or-static-library"


def test_should_preserve_libraries_for_every_supported_target(tmp_path):
    package = _package(tmp_path)
    libraries = package / "lib"
    observed = {
        path.relative_to(libraries).as_posix(): path.read_bytes() for path in libraries.rglob("*") if path.is_file()
    }
    assert observed == {
        "x86_64-linux-gnu/libsample_ffi.so": b"platform-library",
        "x86_64-linux-gnu/libsample_runtime.so.1": b"versioned-runtime-library",
        "x86_64-linux-gnu/libsample_runtime.so.1.2.3": b"versioned-runtime-library",
        "aarch64-linux-gnu/libsample_ffi.so": b"platform-library",
        "aarch64-darwin/libsample_ffi.dylib": b"platform-library",
        "x86_64-windows-msvc/sample_ffi.dll": b"shared-library",
        "x86_64-windows-msvc/sample_ffi.lib": b"import-or-static-library",
    }


def test_should_archive_linux_soname_symlink_as_library_bytes(tmp_path):
    _package(tmp_path)
    with tarfile.open(tmp_path / "sample-v1.0.0.tar.gz") as archive:
        members = {member.name.removeprefix("./"): member for member in archive.getmembers()}
        for name in ("libsample_runtime.so.1", "libsample_runtime.so.1.2.3"):
            member = members[f"lib/x86_64-linux-gnu/{name}"]
            assert member.isfile()
            library = archive.extractfile(member)
            assert library is not None
            with library:
                assert library.read() == b"versioned-runtime-library"


def test_should_exclude_soname_aliases_outside_staged_artifacts(tmp_path):
    package = _package(tmp_path, external_soname=True)
    assert not (package / "lib" / "x86_64-linux-gnu" / "outside.so.1").exists()
    with tarfile.open(tmp_path / "sample-v1.0.0.tar.gz") as archive:
        members = {member.name.removeprefix("./") for member in archive.getmembers()}
    assert "lib/x86_64-linux-gnu/outside.so.1" not in members
    assert "lib/x86_64-linux-gnu/libsample_runtime.so.1" in members
