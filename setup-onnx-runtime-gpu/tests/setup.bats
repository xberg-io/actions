#!/usr/bin/env bats

setup() {
	bats_load_library xberg-bats
	xberg_setup
	SCRIPT="$BATS_TEST_DIRNAME/../scripts/setup.sh"
	BIN="$XBERG_STUB_BIN"
	export RUNNER_TEMP="$BATS_TEST_TMPDIR/tmp"
	mkdir -p "$RUNNER_TEMP"
	unset ORT_GPU_CHECKSUMS_FILE LD_LIBRARY_PATH
	export INPUT_VERSION=1.32.0 INPUT_PLATFORM=linux-x64-gpu
	xberg_stub curl 'printf "%s\n" "$*" >>"$XBERG_TRACE"; exit 93'
}

runtime_root() {
	printf '%s/onnxruntime/onnxruntime-linux-x64-gpu-%s' "$RUNNER_TEMP" "${1:-1.32.0}"
}

downloads() {
	grep -v -e '--version' "$XBERG_TRACE"
}

@test "should_reuse_cached_gpu_runtime_and_write_library_outputs" {
	local lib
	lib="$(runtime_root 1.20.0)/lib"
	mkdir -p "$lib"
	touch "$lib/libonnxruntime.so.1.20.0"
	ln -s libonnxruntime.so.1.20.0 "$lib/libonnxruntime.so"
	printf '%s\n' '#!/usr/bin/env bash' 'echo "listed: $*"' >"$BIN/ls"
	chmod +x "$BIN/ls"
	export INPUT_VERSION=1.20.0
	run "$SCRIPT"
	xberg_assert_status 0
	xberg_assert_lines \
		"Reusing cached ONNX Runtime at $(runtime_root 1.20.0)" \
		"ONNX Runtime GPU libraries staged at $lib" \
		"listed: -la $lib/libonnxruntime.so $lib/libonnxruntime.so.1.20.0"
	xberg_assert_github_env "ORT_DYLIB_PATH=$lib/libonnxruntime.so
LD_LIBRARY_PATH=$lib:"
	xberg_assert_github_output "lib-dir=$lib"
	xberg_assert_trace_empty
}

@test "should_fail_without_exports_when_cached_runtime_has_no_unversioned_library" {
	local lib
	lib="$(runtime_root)/lib"
	mkdir -p "$lib"
	touch "$lib/libonnxruntime_providers_shared.so"
	run "$SCRIPT"
	xberg_assert_status 1
	xberg_assert_output_contains "$lib/libonnxruntime.so missing from the staged ONNX Runtime"
	xberg_assert_github_env ''
	xberg_assert_github_output ''
}

@test "should_return_error_when_gpu_runtime_version_is_empty" {
	run env -u INPUT_VERSION "$SCRIPT"
	xberg_assert_status 1
	xberg_assert_output "$SCRIPT: line 4: INPUT_VERSION: INPUT_VERSION is required"
}

@test "should_reject_unsupported_platform_before_downloading" {
	export INPUT_PLATFORM=linux-aarch64-gpu
	run "$SCRIPT"
	xberg_assert_status 1
	xberg_assert_output 'Unsupported ONNX Runtime GPU platform: linux-aarch64-gpu (supported: linux-x64-gpu)'
	xberg_assert_trace_empty
	xberg_assert_github_env ''
}

@test "committed_manifest_should_pin_the_nuget_package_and_one_pypi_wheel_for_every_documented_version" {
	python3 - "$BATS_TEST_DIRNAME/.." "$BATS_TEST_DIRNAME/../../.github/workflows/test-setup-onnx-runtime-gpu.yml" <<'PYTHON'
from collections import Counter
from pathlib import Path
import re
import sys

action = Path(sys.argv[1])
versions = set(re.findall(r'version: "([0-9.]+)"', Path(sys.argv[2]).read_text()))
versions.update(re.findall(r'version: "([0-9.]+)"', (action / "README.md").read_text()))
assert versions, "no documented version found"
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
        assert name.startswith("onnxruntime_gpu-") and name.endswith(".whl"), line
        assert url.startswith("https://files.pythonhosted.org/packages/") and url.endswith("/" + name), line
        wheels.append((name, rid))
    else:
        assert re.fullmatch(r"microsoft\.ml\.onnxruntime\.gpu\.linux\.[0-9.]+\.nupkg", fields[1]), line
assert all(count == 1 for count in names.values()), names
for version in versions:
    assert names[f"microsoft.ml.onnxruntime.gpu.linux.{version}.nupkg"] == 1, version
    matching = [n for n, rid in wheels if rid == "linux-x64" and n.startswith(f"onnxruntime_gpu-{version}-")]
    assert len(matching) == 1, (version, matching)
print(f"{len(names)} pins checked for {sorted(versions)}")
PYTHON
}

# Writes a NuGet package and a PyPI wheel fixture, a manifest pinning both, and a curl that serves
# them. ORT_NUGET_MODE and ORT_PYPI_MODE pick ok, fail (exit 22) or tamper for each source.
prepare_sources() {
	local version="${1:-1.32.0}" package_sum wheel_sum
	export ORT_FIXTURE_PACKAGE="$BATS_TEST_TMPDIR/package.nupkg"
	export ORT_FIXTURE_WHEEL="$BATS_TEST_TMPDIR/runtime.whl"
	export ORT_GPU_CHECKSUMS_FILE="$BATS_TEST_TMPDIR/trusted.sha256"
	export ORT_NUGET_MODE=ok ORT_PYPI_MODE=ok
	ORT_WHEEL="onnxruntime_gpu-$version-cp312-cp312-manylinux_2_28_x86_64.whl"
	python3 - "$ORT_FIXTURE_PACKAGE" "$ORT_FIXTURE_WHEEL" "$version" <<'PYTHON'
import sys
import zipfile

package, wheel, version = sys.argv[1:]
with zipfile.ZipFile(package, "w") as archive:
    archive.writestr("runtimes/linux-x64/native/libonnxruntime.so", "nuget runtime\n")
    archive.writestr("runtimes/linux-x64/native/libonnxruntime_providers_cuda.so", "nuget cuda\n")
    archive.writestr("runtimes/linux-x64/native/libonnxruntime_providers_shared.so", "nuget providers\n")
    archive.writestr("runtimes/linux-arm64/native/libonnxruntime.so", "wrong runtime\n")
    archive.writestr("buildTransitive/native/include/onnxruntime_c_api.h", "header\n")
with zipfile.ZipFile(wheel, "w") as archive:
    archive.writestr(f"onnxruntime/capi/libonnxruntime.so.{version}", "pypi runtime\n")
    archive.writestr("onnxruntime/capi/libonnxruntime_providers_cuda.so", "pypi cuda\n")
    archive.writestr("onnxruntime/capi/libonnxruntime_providers_shared.so", "pypi providers\n")
    archive.writestr("onnxruntime/capi/onnxruntime_pybind11_state.so", "python extension\n")
PYTHON
	package_sum="$(shasum -a 256 "$ORT_FIXTURE_PACKAGE")"
	wheel_sum="$(shasum -a 256 "$ORT_FIXTURE_WHEEL")"
	{
		printf '%s  microsoft.ml.onnxruntime.gpu.linux.%s.nupkg\n' "${package_sum%% *}" "$version"
		printf '%s  %s  linux-x64  https://files.pythonhosted.org/packages/aa/bb/%s\n' "${wheel_sum%% *}" "$ORT_WHEEL" "$ORT_WHEEL"
	} >"$ORT_GPU_CHECKSUMS_FILE"
	xberg_stub curl \
		'printf "%s\n" "$*" >>"$XBERG_TRACE"' \
		'case "$*" in *--version*) exit 0 ;; *api.nuget.org*) mode="$ORT_NUGET_MODE" fixture="$ORT_FIXTURE_PACKAGE" ;; *files.pythonhosted.org*) mode="$ORT_PYPI_MODE" fixture="$ORT_FIXTURE_WHEEL" ;; *) exit 92 ;; esac' \
		'[ "$mode" != fail ] || exit 22' \
		'while [ "$#" -gt 0 ]; do if [ "$1" = -o ]; then if [ "$mode" = tamper ]; then printf "tampered\n" >"$2"; else cp "$fixture" "$2"; fi; exit; fi; shift; done' \
		'exit 91'
}

@test "should_stage_the_verified_nuget_package_as_the_release_layout" {
	local root
	root="$(runtime_root)"
	prepare_sources
	run "$SCRIPT"
	xberg_assert_status 0
	xberg_assert_output_contains 'microsoft.ml.onnxruntime.gpu.linux.1.32.0.nupkg: SHA-256 verified'
	xberg_assert_output_contains 'Staged ONNX Runtime GPU 1.32.0 (linux-x64) from NuGet'
	xberg_assert_file "$root/lib/libonnxruntime.so.1.32.0" 'nuget runtime'
	xberg_assert_file "$root/lib/libonnxruntime_providers_cuda.so" 'nuget cuda'
	xberg_assert_file "$root/lib/libonnxruntime_providers_shared.so" 'nuget providers'
	[ "$(readlink "$root/lib/libonnxruntime.so.1")" = libonnxruntime.so.1.32.0 ]
	[ "$(readlink "$root/lib/libonnxruntime.so")" = libonnxruntime.so.1 ]
	xberg_assert_file "$root/include/onnxruntime_c_api.h" 'header'
	xberg_assert_github_env "ORT_DYLIB_PATH=$root/lib/libonnxruntime.so
LD_LIBRARY_PATH=$root/lib:"
	xberg_assert_github_output "lib-dir=$root/lib"
	[ "$(downloads | wc -l | tr -d '[:space:]')" = 1 ]
	downloads | grep -Fq -e '--proto =https --proto-redir =https --connect-timeout 30 --max-time 900 --retry 5 --retry-delay 5 --retry-max-time 900 --retry-all-errors -fsSL'
	downloads | grep -Fq 'https://api.nuget.org/v3-flatcontainer/microsoft.ml.onnxruntime.gpu.linux/1.32.0/microsoft.ml.onnxruntime.gpu.linux.1.32.0.nupkg'
	[ -z "$(compgen -G "$RUNNER_TEMP/onnxruntime-gpu-stage.*" || true)" ]
}

@test "should_fall_back_to_the_verified_pypi_wheel_when_the_nuget_download_fails" {
	local root
	root="$(runtime_root)"
	prepare_sources
	export ORT_NUGET_MODE=fail
	run "$SCRIPT"
	xberg_assert_status 0
	xberg_assert_output_contains 'NuGet download of microsoft.ml.onnxruntime.gpu.linux.1.32.0.nupkg failed; using the PyPI wheel'
	xberg_assert_output_contains "$ORT_WHEEL: SHA-256 verified"
	xberg_assert_output_contains 'Staged ONNX Runtime GPU 1.32.0 (linux-x64) from PyPI'
	xberg_assert_file "$root/lib/libonnxruntime.so.1.32.0" 'pypi runtime'
	xberg_assert_file "$root/lib/libonnxruntime_providers_cuda.so" 'pypi cuda'
	xberg_assert_file "$root/lib/libonnxruntime_providers_shared.so" 'pypi providers'
	[ "$(readlink "$root/lib/libonnxruntime.so")" = libonnxruntime.so.1 ]
	xberg_assert_file_absent "$root/lib/onnxruntime_pybind11_state.so"
	xberg_assert_file "$root/lib/libonnxruntime.so" 'pypi runtime'
	[ "$(downloads | wc -l | tr -d '[:space:]')" = 2 ]
	downloads | sed -n 1p | grep -Fq 'api.nuget.org/'
	downloads | sed -n 2p | grep -Fq "https://files.pythonhosted.org/packages/aa/bb/$ORT_WHEEL"
}

@test "should_fall_back_to_the_pypi_wheel_when_the_nuget_package_fails_verification" {
	prepare_sources
	export ORT_NUGET_MODE=tamper
	run "$SCRIPT"
	xberg_assert_status 0
	xberg_assert_output_contains 'SHA-256 mismatch for microsoft.ml.onnxruntime.gpu.linux.1.32.0.nupkg'
	xberg_assert_output_contains 'failed verification; using the PyPI wheel'
	xberg_assert_file "$(runtime_root)/lib/libonnxruntime.so.1.32.0" 'pypi runtime'
	[ "$(downloads | wc -l | tr -d '[:space:]')" = 2 ]
}

@test "should_fail_without_staging_when_the_pypi_wheel_fails_verification" {
	prepare_sources
	export ORT_NUGET_MODE=fail ORT_PYPI_MODE=tamper
	run "$SCRIPT"
	xberg_assert_status 1
	xberg_assert_output_contains "SHA-256 mismatch for $ORT_WHEEL"
	xberg_assert_github_env ''
	[ ! -e "$(runtime_root)" ]
}

@test "should_fail_without_exports_when_both_downloads_fail" {
	prepare_sources
	export ORT_NUGET_MODE=fail ORT_PYPI_MODE=fail
	run "$SCRIPT"
	xberg_assert_status 22
	xberg_assert_github_env ''
	[ ! -e "$(runtime_root)" ]
	[ "$(downloads | wc -l | tr -d '[:space:]')" = 2 ]
	[ "$(downloads | grep -c 'github.com' || true)" = 0 ]
	[ -z "$(compgen -G "$RUNNER_TEMP/onnxruntime-gpu-stage.*" || true)" ]
}

@test "should_stage_the_cuda_12_release_1_24_4_from_either_source" {
	local root
	root="$(runtime_root 1.24.4)"
	export INPUT_VERSION=1.24.4
	prepare_sources 1.24.4
	run "$SCRIPT"
	xberg_assert_status 0
	xberg_assert_output_contains 'Staged ONNX Runtime GPU 1.24.4 (linux-x64) from NuGet'
	xberg_assert_file "$root/lib/libonnxruntime.so.1.24.4" 'nuget runtime'
	[ "$(readlink "$root/lib/libonnxruntime.so.1")" = libonnxruntime.so.1.24.4 ]
	downloads | grep -Fq 'https://api.nuget.org/v3-flatcontainer/microsoft.ml.onnxruntime.gpu.linux/1.24.4/microsoft.ml.onnxruntime.gpu.linux.1.24.4.nupkg'

	rm -rf "$root"
	: >"$GITHUB_ENV"
	: >"$XBERG_TRACE"
	export ORT_NUGET_MODE=fail
	run "$SCRIPT"
	xberg_assert_status 0
	xberg_assert_output_contains 'Staged ONNX Runtime GPU 1.24.4 (linux-x64) from PyPI'
	xberg_assert_file "$root/lib/libonnxruntime.so.1.24.4" 'pypi runtime'
	xberg_assert_file "$root/lib/libonnxruntime_providers_cuda.so" 'pypi cuda'
	[ "$(readlink "$root/lib/libonnxruntime.so")" = libonnxruntime.so.1 ]
	downloads | sed -n 2p | grep -Fq "https://files.pythonhosted.org/packages/aa/bb/$ORT_WHEEL"
	xberg_assert_github_env "ORT_DYLIB_PATH=$root/lib/libonnxruntime.so
LD_LIBRARY_PATH=$root/lib:"
}

@test "committed_manifest_should_pin_1_24_4_from_both_sources" {
	local manifest="$BATS_TEST_DIRNAME/../scripts/checksums.sha256"
	grep -Eq '^[a-f0-9]{64}  microsoft\.ml\.onnxruntime\.gpu\.linux\.1\.24\.4\.nupkg$' "$manifest"
	grep -Eq '^[a-f0-9]{64}  onnxruntime_gpu-1\.24\.4-cp312-cp312-manylinux_[0-9_a-z.]+x86_64\.whl  linux-x64  https://files\.pythonhosted\.org/packages/' "$manifest"
	export INPUT_VERSION=1.24.2
	run "$SCRIPT"
	xberg_assert_status 1
	xberg_assert_output_contains 'Expected exactly one pinned SHA-256 for microsoft.ml.onnxruntime.gpu.linux.1.24.2.nupkg'
	xberg_assert_trace_empty
}

@test "should_refuse_a_version_without_pins_before_any_download" {
	export INPUT_VERSION=9.9.9
	run "$SCRIPT"
	xberg_assert_status 1
	xberg_assert_output_contains 'Expected exactly one pinned SHA-256 for microsoft.ml.onnxruntime.gpu.linux.9.9.9.nupkg'
	xberg_assert_trace_empty
	xberg_assert_github_env ''
	[ ! -e "$RUNNER_TEMP/onnxruntime" ]
}

@test "should_refuse_a_pinned_nuget_package_without_a_pinned_wheel_before_any_download" {
	prepare_sources
	sed -i.bak '/\.whl/d' "$ORT_GPU_CHECKSUMS_FILE"
	run "$SCRIPT"
	xberg_assert_status 1
	xberg_assert_output_contains 'Expected exactly one pinned PyPI wheel for ONNX Runtime GPU 1.32.0 (linux-x64)'
	xberg_assert_trace_empty
}

@test "should_refuse_a_pinned_wheel_without_a_pinned_nuget_package_before_any_download" {
	prepare_sources
	sed -i.bak '/\.nupkg/d' "$ORT_GPU_CHECKSUMS_FILE"
	run "$SCRIPT"
	xberg_assert_status 1
	xberg_assert_output_contains 'Expected exactly one pinned SHA-256 for microsoft.ml.onnxruntime.gpu.linux.1.32.0.nupkg'
	xberg_assert_trace_empty
}

@test "should_refuse_a_wheel_pinned_to_a_url_outside_pypi_before_any_download" {
	prepare_sources
	sed -i.bak "s#https://files.pythonhosted.org/packages/aa/bb/#https://mirror.invalid/#" "$ORT_GPU_CHECKSUMS_FILE"
	run "$SCRIPT"
	xberg_assert_status 1
	xberg_assert_output_contains "Pinned PyPI wheel $ORT_WHEEL has an unexpected URL"
	xberg_assert_trace_empty
}

@test "should_extract_with_python3_when_unzip_is_missing" {
	local bin tool path root
	root="$(runtime_root)"
	prepare_sources
	bin="$BATS_TEST_TMPDIR/no-unzip-bin"
	mkdir -p "$bin"
	for tool in bash env dirname mktemp mkdir cp mv ln rm cat sed grep awk tr wc ls shasum sha256sum python3 chmod readlink; do
		path="$(command -v "$tool" || true)"
		[ -z "$path" ] || ln -s "$path" "$bin/$tool"
	done
	cp "$XBERG_STUB_BIN/curl" "$bin/curl"
	PATH="$bin" run "$SCRIPT"
	[ -z "$(PATH="$bin" command -v unzip || true)" ]
	xberg_assert_status 0
	xberg_assert_file "$root/lib/libonnxruntime.so.1.32.0" 'nuget runtime'
	xberg_assert_file "$root/include/onnxruntime_c_api.h" 'header'

	rm -rf "$root"
	: >"$GITHUB_ENV"
	export ORT_NUGET_MODE=fail
	PATH="$bin" run "$SCRIPT"
	xberg_assert_status 0
	xberg_assert_file "$root/lib/libonnxruntime.so.1.32.0" 'pypi runtime'
}
