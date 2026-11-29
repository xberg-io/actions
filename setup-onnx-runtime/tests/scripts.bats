#!/usr/bin/env bats

setup() {
	bats_load_library xberg-bats
	xberg_setup
	SCRIPT_DIR="$(cd "$BATS_TEST_DIRNAME/../scripts" && pwd)"
	export RUNNER_TEMP="$BATS_TEST_TMPDIR/tmp"
	export GITHUB_WORKSPACE="$BATS_TEST_TMPDIR/work"
	mkdir -p "$RUNNER_TEMP" "$GITHUB_WORKSPACE"
	unset ORT_CHECKSUMS_FILE RUSTFLAGS LD_LIBRARY_PATH LIBRARY_PATH
	xberg_stub curl 'printf "%s\n" "$*" >>"$XBERG_TRACE"; exit 93'
}

downloads() {
	grep -v -e '--version' "$XBERG_TRACE"
}

@test "should_copy_cached_linux_runtime_and_write_system_link_outputs" {
	local root="$RUNNER_TEMP/onnxruntime/onnxruntime-linux-x64-1.20.0/lib"
	mkdir -p "$root"
	printf 'runtime\n' >"$root/libonnxruntime.so.1.20.0"
	ln -s libonnxruntime.so.1.20.0 "$root/libonnxruntime.so.1"
	ln -s libonnxruntime.so.1 "$root/libonnxruntime.so"
	run "$SCRIPT_DIR/linux.sh" 1.20.0 ort x64 system
	xberg_assert_status 0
	xberg_assert_output "Cache hit: Using cached ONNX Runtime 1.20.0"
	xberg_assert_file "$GITHUB_WORKSPACE/ort/libonnxruntime.so.1" 'runtime'
	xberg_assert_github_env "ORT_LIB_LOCATION=$root
ORT_PREFER_DYNAMIC_LINK=1
ORT_SKIP_DOWNLOAD=1
ORT_STRATEGY=system
ORT_DYLIB_PATH=$root/libonnxruntime.so
LD_LIBRARY_PATH=$root:$GITHUB_WORKSPACE/ort:
LIBRARY_PATH=$root:$GITHUB_WORKSPACE/ort:
RUSTFLAGS=-L $root"
	xberg_assert_trace_empty
}

@test "should_point_ort_dylib_path_at_the_runtime_never_the_providers_library" {
	local root="$RUNNER_TEMP/onnxruntime/onnxruntime-linux-x64-1.20.0/lib"
	mkdir -p "$root"
	printf 'providers\n' >"$root/libonnxruntime_providers_shared.so"
	printf 'runtime\n' >"$root/libonnxruntime.so"
	run "$SCRIPT_DIR/linux.sh" 1.20.0 ort x64 system
	xberg_assert_status 0
	[ "$(sed -n 's/^ORT_DYLIB_PATH=//p' "$GITHUB_ENV")" = "$root/libonnxruntime.so" ]
}

@test "should_fail_without_exports_when_the_linux_runtime_has_no_unversioned_name" {
	local root="$RUNNER_TEMP/onnxruntime/onnxruntime-linux-x64-1.20.0/lib"
	mkdir -p "$root"
	printf 'providers\n' >"$root/libonnxruntime_providers_shared.so"
	run "$SCRIPT_DIR/linux.sh" 1.20.0 ort x64 system
	xberg_assert_status 1
	xberg_assert_output_contains 'libonnxruntime.so missing from the staged ONNX Runtime'
	xberg_assert_github_env ''
}

@test "should_return_error_when_linux_arch_id_is_unsupported" {
	run "$SCRIPT_DIR/linux.sh" 1.20.0 ort sparc
	xberg_assert_status 1
	xberg_assert_output "Unsupported Linux arch-id: sparc"
	xberg_assert_trace_empty
}

@test "should_copy_cached_macos_runtime_and_write_system_link_outputs" {
	local root="$RUNNER_TEMP/onnxruntime/onnxruntime-osx-arm64-1.20.0/lib"
	mkdir -p "$root"
	touch "$root/libonnxruntime.1.dylib"
	run "$SCRIPT_DIR/macos.sh" 1.20.0 ort arm64 system
	xberg_assert_status 0
	xberg_assert_lines 'Using macOS ONNX Runtime arch: arm64' 'Cache hit: Using cached ONNX Runtime 1.20.0'
	[ -f "$GITHUB_WORKSPACE/ort/libonnxruntime.1.dylib" ]
	[ "$(grep '^ORT_DYLIB_PATH=' "$GITHUB_ENV")" = "ORT_DYLIB_PATH=$root/libonnxruntime.1.dylib" ]
	xberg_assert_trace_empty
}

@test "should_stage_the_last_x86_64_macos_release_whatever_version_is_requested" {
	local root="$RUNNER_TEMP/onnxruntime/onnxruntime-osx-x86_64-1.23.2/lib"
	mkdir -p "$root"
	touch "$root/libonnxruntime.1.23.2.dylib"
	run "$SCRIPT_DIR/macos.sh" 1.32.0 ort x64 system
	xberg_assert_status 0
	xberg_assert_lines 'Using macOS ONNX Runtime arch: x86_64' 'Cache hit: Using cached ONNX Runtime 1.23.2'
	[ "$(grep '^ORT_DYLIB_PATH=' "$GITHUB_ENV")" = "ORT_DYLIB_PATH=$root/libonnxruntime.1.23.2.dylib" ]
}

@test "should_return_error_when_macos_arch_id_is_unsupported" {
	run "$SCRIPT_DIR/macos.sh" 1.20.0 ort ppc
	xberg_assert_status 1
	xberg_assert_output "Unsupported macOS arch-id: ppc"
}

@test "committed_manifest_should_pin_every_platform_for_the_default_and_tested_versions" {
	python3 - "$BATS_TEST_DIRNAME/.." "$BATS_TEST_DIRNAME/../../.github/workflows/test-setup-onnx-runtime.yml" <<'PYTHON'
from collections import Counter
from pathlib import Path
import re
import sys

action = Path(sys.argv[1])
default, = re.findall(r'(?m)^  ort-version:\n(?:    [^\n]*\n)*?    default: "([^"]+)"$', (action / "action.yml").read_text())
intel, = re.findall(r'(?m)^  ort_version="([^"]+)"$', (action / "scripts/macos.sh").read_text())
versions = {default, *re.findall(r'ort-version: "([0-9.]+)"', Path(sys.argv[2]).read_text())}
names = Counter()
wheels = []
for line in (action / "scripts/checksums.sha256").read_text().splitlines():
    if not line.strip() or line.lstrip().startswith("#"):
        continue
    fields = line.split()
    assert len(fields) in (2, 4), line
    assert re.fullmatch(r"[a-f0-9]{64}", fields[0]), line
    names[fields[1]] += 1
    if len(fields) == 4:
        _, name, rid, url = fields
        assert name.startswith("onnxruntime-") and name.endswith(".whl"), line
        assert url.startswith("https://files.pythonhosted.org/packages/") and url.endswith("/" + name), line
        wheels.append((name, rid))
    else:
        assert re.fullmatch(r"microsoft\.ml\.onnxruntime\.[0-9.]+\.nupkg", fields[1]), line
assert all(count == 1 for count in names.values()), names
for version in versions | {intel}:
    assert names[f"microsoft.ml.onnxruntime.{version}.nupkg"] == 1, version
wanted = [(version, rid) for version in versions for rid in ("linux-x64", "linux-arm64", "osx-arm64")]
wanted.append((intel, "osx-x64"))
for version, rid in wanted:
    matching = [name for name, row_rid in wheels if row_rid == rid and name.startswith(f"onnxruntime-{version}-")]
    assert len(matching) == 1, (version, rid, matching)
print(f"{len(names)} pins checked for {sorted(versions | {intel})}")
PYTHON
}

# Writes a NuGet package and a PyPI wheel fixture, a manifest pinning both, and a curl that serves
# them. ORT_NUGET_MODE and ORT_PYPI_MODE pick ok, fail (exit 22) or tamper for each source.
prepare_sources() {
	local rid="$1" version="$2" platform="$3" package_sum wheel_sum
	export ORT_FIXTURE_PACKAGE="$BATS_TEST_TMPDIR/package.nupkg"
	export ORT_FIXTURE_WHEEL="$BATS_TEST_TMPDIR/runtime.whl"
	export ORT_CHECKSUMS_FILE="$BATS_TEST_TMPDIR/trusted.sha256"
	export ORT_NUGET_MODE=ok ORT_PYPI_MODE=ok
	ORT_WHEEL="onnxruntime-$version-cp312-cp312-$platform.whl"
	python3 - "$ORT_FIXTURE_PACKAGE" "$ORT_FIXTURE_WHEEL" "$rid" "$version" <<'PYTHON'
import sys
import zipfile

package, wheel, rid, version = sys.argv[1:]
with zipfile.ZipFile(package, "w") as archive:
    if rid.startswith("osx-"):
        archive.writestr(f"runtimes/{rid}/native/libonnxruntime.dylib", "nuget runtime\n")
    else:
        archive.writestr(f"runtimes/{rid}/native/libonnxruntime.so", "nuget runtime\n")
        archive.writestr(f"runtimes/{rid}/native/libonnxruntime_providers_shared.so", "nuget providers\n")
    archive.writestr("runtimes/linux-other/native/libonnxruntime.so", "wrong runtime\n")
    archive.writestr("build/native/include/onnxruntime_c_api.h", "header\n")
with zipfile.ZipFile(wheel, "w") as archive:
    if rid.startswith("osx-"):
        archive.writestr(f"onnxruntime/capi/libonnxruntime.{version}.dylib", "pypi runtime\n")
    else:
        archive.writestr(f"onnxruntime/capi/libonnxruntime.so.{version}", "pypi runtime\n")
        archive.writestr("onnxruntime/capi/libonnxruntime_providers_shared.so", "pypi providers\n")
    archive.writestr("onnxruntime/capi/onnxruntime_pybind11_state.so", "python extension\n")
PYTHON
	package_sum="$(shasum -a 256 "$ORT_FIXTURE_PACKAGE")"
	wheel_sum="$(shasum -a 256 "$ORT_FIXTURE_WHEEL")"
	{
		printf '%s  microsoft.ml.onnxruntime.%s.nupkg\n' "${package_sum%% *}" "$version"
		printf '%s  %s  %s  https://files.pythonhosted.org/packages/aa/bb/%s\n' "${wheel_sum%% *}" "$ORT_WHEEL" "$rid" "$ORT_WHEEL"
	} >"$ORT_CHECKSUMS_FILE"
	xberg_stub curl \
		'printf "%s\n" "$*" >>"$XBERG_TRACE"' \
		'case "$*" in *--version*) exit 0 ;; *api.nuget.org*) mode="$ORT_NUGET_MODE" fixture="$ORT_FIXTURE_PACKAGE" ;; *files.pythonhosted.org*) mode="$ORT_PYPI_MODE" fixture="$ORT_FIXTURE_WHEEL" ;; *) exit 92 ;; esac' \
		'[ "$mode" != fail ] || exit 22' \
		'while [ "$#" -gt 0 ]; do if [ "$1" = -o ]; then if [ "$mode" = tamper ]; then printf "tampered\n" >"$2"; else cp "$fixture" "$2"; fi; exit; fi; shift; done' \
		'exit 91'
}

@test "should_stage_the_verified_linux_nuget_package_as_the_release_layout" {
	local root="$RUNNER_TEMP/onnxruntime/onnxruntime-linux-aarch64-1.32.0"
	prepare_sources linux-arm64 1.32.0 manylinux_2_28_aarch64
	run "$SCRIPT_DIR/linux.sh" 1.32.0 output arm64
	xberg_assert_status 0
	xberg_assert_output_contains 'microsoft.ml.onnxruntime.1.32.0.nupkg: SHA-256 verified'
	xberg_assert_output_contains 'Staged ONNX Runtime 1.32.0 (linux-arm64) from NuGet'
	xberg_assert_file "$root/lib/libonnxruntime.so.1.32.0" 'nuget runtime'
	[ "$(readlink "$root/lib/libonnxruntime.so.1")" = libonnxruntime.so.1.32.0 ]
	[ "$(readlink "$root/lib/libonnxruntime.so")" = libonnxruntime.so.1 ]
	xberg_assert_file "$root/include/onnxruntime_c_api.h" 'header'
	xberg_assert_file "$GITHUB_WORKSPACE/output/libonnxruntime_providers_shared.so" 'nuget providers'
	[ "$(sed -n 's/^ORT_DYLIB_PATH=//p' "$GITHUB_ENV")" = "$root/lib/libonnxruntime.so" ]
	[ "$(downloads | wc -l | tr -d '[:space:]')" = 1 ]
	downloads | grep -Fq -e '--proto =https --proto-redir =https --connect-timeout 30 --max-time 900 --retry 5 --retry-delay 5 --retry-max-time 900 --retry-all-errors -fsSL'
	downloads | grep -Fq 'https://api.nuget.org/v3-flatcontainer/microsoft.ml.onnxruntime/1.32.0/microsoft.ml.onnxruntime.1.32.0.nupkg'
}

@test "should_stage_the_verified_macos_nuget_package_as_the_release_layout" {
	local root="$RUNNER_TEMP/onnxruntime/onnxruntime-osx-arm64-1.32.0"
	prepare_sources osx-arm64 1.32.0 macosx_14_0_arm64
	run "$SCRIPT_DIR/macos.sh" 1.32.0 output arm64
	xberg_assert_status 0
	xberg_assert_output_contains 'Staged ONNX Runtime 1.32.0 (osx-arm64) from NuGet'
	xberg_assert_file "$root/lib/libonnxruntime.1.32.0.dylib" 'nuget runtime'
	[ "$(readlink "$root/lib/libonnxruntime.1.dylib")" = libonnxruntime.1.32.0.dylib ]
	xberg_assert_file "$GITHUB_WORKSPACE/output/libonnxruntime.dylib" 'nuget runtime'
}

@test "should_fall_back_to_the_verified_pypi_wheel_when_the_nuget_download_fails" {
	local root="$RUNNER_TEMP/onnxruntime/onnxruntime-linux-x64-1.32.0"
	prepare_sources linux-x64 1.32.0 manylinux_2_28_x86_64
	export ORT_NUGET_MODE=fail
	run "$SCRIPT_DIR/linux.sh" 1.32.0 output x64
	xberg_assert_status 0
	xberg_assert_output_contains 'NuGet download of microsoft.ml.onnxruntime.1.32.0.nupkg failed; using the PyPI wheel'
	xberg_assert_output_contains "$ORT_WHEEL: SHA-256 verified"
	xberg_assert_output_contains 'Staged ONNX Runtime 1.32.0 (linux-x64) from PyPI'
	xberg_assert_file "$root/lib/libonnxruntime.so.1.32.0" 'pypi runtime'
	xberg_assert_file_absent "$root/lib/onnxruntime_pybind11_state.so"
	xberg_assert_file "$GITHUB_WORKSPACE/output/libonnxruntime.so" 'pypi runtime'
	[ "$(downloads | wc -l | tr -d '[:space:]')" = 2 ]
	downloads | sed -n 2p | grep -Fq "https://files.pythonhosted.org/packages/aa/bb/$ORT_WHEEL"
}

@test "should_fall_back_to_the_macos_pypi_wheel_when_the_nuget_package_fails_verification" {
	local root="$RUNNER_TEMP/onnxruntime/onnxruntime-osx-x86_64-1.23.2"
	prepare_sources osx-x64 1.23.2 macosx_13_0_x86_64
	export ORT_NUGET_MODE=tamper
	run "$SCRIPT_DIR/macos.sh" 1.32.0 output x64
	xberg_assert_status 0
	xberg_assert_output_contains 'SHA-256 mismatch for microsoft.ml.onnxruntime.1.23.2.nupkg'
	xberg_assert_output_contains 'Staged ONNX Runtime 1.23.2 (osx-x64) from PyPI'
	xberg_assert_file "$root/lib/libonnxruntime.1.23.2.dylib" 'pypi runtime'
	[ "$(readlink "$root/lib/libonnxruntime.dylib")" = libonnxruntime.1.23.2.dylib ]
}

@test "should_fail_without_staging_when_the_pypi_wheel_fails_verification" {
	prepare_sources linux-x64 1.32.0 manylinux_2_28_x86_64
	export ORT_NUGET_MODE=fail ORT_PYPI_MODE=tamper
	run "$SCRIPT_DIR/linux.sh" 1.32.0 output x64
	xberg_assert_status 1
	xberg_assert_output_contains "SHA-256 mismatch for $ORT_WHEEL"
	xberg_assert_github_env ''
	[ ! -e "$RUNNER_TEMP/onnxruntime/onnxruntime-linux-x64-1.32.0" ]
	[ ! -e "$GITHUB_WORKSPACE/output" ]
}

@test "should_fail_without_exports_when_both_downloads_fail" {
	prepare_sources linux-x64 1.32.0 manylinux_2_28_x86_64
	export ORT_NUGET_MODE=fail ORT_PYPI_MODE=fail
	run "$SCRIPT_DIR/linux.sh" 1.32.0 output x64
	xberg_assert_status 22
	xberg_assert_github_env ''
	[ "$(downloads | wc -l | tr -d '[:space:]')" = 2 ]
	[ "$(downloads | grep -c 'github.com' || true)" = 0 ]
	[ -z "$(compgen -G "$RUNNER_TEMP/onnxruntime-stage.*" || true)" ]
}

@test "should_refuse_a_version_without_pins_before_any_download" {
	run "$SCRIPT_DIR/linux.sh" 9.9.9 output x64
	xberg_assert_status 1
	xberg_assert_output_contains 'Expected exactly one pinned SHA-256 for microsoft.ml.onnxruntime.9.9.9.nupkg'
	xberg_assert_trace_empty
	xberg_assert_github_env ''
	[ ! -e "$RUNNER_TEMP/onnxruntime" ]
}

@test "should_refuse_a_pinned_nuget_package_without_a_pinned_wheel_before_any_download" {
	prepare_sources linux-x64 1.32.0 manylinux_2_28_x86_64
	sed -i.bak '/\.whl/d' "$ORT_CHECKSUMS_FILE"
	run "$SCRIPT_DIR/linux.sh" 1.32.0 output x64
	xberg_assert_status 1
	xberg_assert_output_contains 'Expected exactly one pinned PyPI wheel for ONNX Runtime 1.32.0 (linux-x64)'
	xberg_assert_trace_empty
}

@test "should_refuse_a_wheel_pinned_to_a_url_outside_pypi_before_any_download" {
	prepare_sources linux-x64 1.32.0 manylinux_2_28_x86_64
	sed -i.bak "s#https://files.pythonhosted.org/packages/aa/bb/#https://mirror.invalid/#" "$ORT_CHECKSUMS_FILE"
	run "$SCRIPT_DIR/linux.sh" 1.32.0 output x64
	xberg_assert_status 1
	xberg_assert_output_contains "Pinned PyPI wheel $ORT_WHEEL has an unexpected URL"
	xberg_assert_trace_empty
}

@test "should_extract_with_python3_when_unzip_is_missing" {
	local bin tool path stage_root="$BATS_TEST_TMPDIR/ort-root"
	prepare_sources linux-x64 1.32.0 manylinux_2_28_x86_64
	bin="$BATS_TEST_TMPDIR/no-unzip-bin"
	mkdir -p "$bin"
	for tool in bash env dirname mktemp mkdir cp mv ln rm cat sed grep awk tr wc shasum sha256sum python3 chmod; do
		path="$(command -v "$tool" || true)"
		[ -z "$path" ] || ln -s "$path" "$bin/$tool"
	done
	cp "$XBERG_STUB_BIN/curl" "$bin/curl"
	[ -z "$(PATH="$bin" command -v unzip || true)" ]
	PATH="$bin" run "$SCRIPT_DIR/stage-runtime.sh" 1.32.0 linux-x64 "$stage_root" "$ORT_CHECKSUMS_FILE"
	xberg_assert_status 0
	xberg_assert_file "$stage_root/lib/libonnxruntime.so.1.32.0" 'nuget runtime'
	xberg_assert_file "$stage_root/include/onnxruntime_c_api.h" 'header'

	export ORT_NUGET_MODE=fail
	PATH="$bin" run "$SCRIPT_DIR/stage-runtime.sh" 1.32.0 linux-x64 "$stage_root" "$ORT_CHECKSUMS_FILE"
	xberg_assert_status 0
	xberg_assert_file "$stage_root/lib/libonnxruntime.so.1.32.0" 'pypi runtime'
}
