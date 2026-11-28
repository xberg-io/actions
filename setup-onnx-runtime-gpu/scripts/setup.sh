#!/usr/bin/env bash
set -euo pipefail

version="${INPUT_VERSION:?INPUT_VERSION is required}"
platform="${INPUT_PLATFORM:-linux-x64-gpu}"
script_dir="$(CDPATH='' cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
# A custom version needs a trusted manifest with its NuGet package and PyPI wheel digests. ~keep
checksums="${ORT_GPU_CHECKSUMS_FILE:-$script_dir/checksums.sha256}"

case "$platform" in
linux-x64-gpu) rid="linux-x64" ;;
*)
  echo "Unsupported ONNX Runtime GPU platform: $platform (supported: linux-x64-gpu)" >&2
  exit 1
  ;;
esac

export RUNNER_TEMP="${RUNNER_TEMP:-/tmp}"
ort_dir="$RUNNER_TEMP/onnxruntime"
ort_name="onnxruntime-${platform}-${version}"

if [[ ! -d "$ort_dir/$ort_name" ]]; then
  echo "Downloading ONNX Runtime ${version} (${platform})"
  bash "$script_dir/stage-runtime.sh" "$version" "$rid" "$ort_dir/$ort_name" "$checksums"
else
  echo "Reusing cached ONNX Runtime at $ort_dir/$ort_name"
fi

ort_lib="$ort_dir/$ort_name/lib"
if [[ ! -e "$ort_lib/libonnxruntime.so" ]]; then
  echo "ERROR: $ort_lib/libonnxruntime.so missing from the staged ONNX Runtime" >&2
  exit 1
fi
echo "ORT_DYLIB_PATH=${ort_lib}/libonnxruntime.so" >>"$GITHUB_ENV"
echo "LD_LIBRARY_PATH=${ort_lib}:${LD_LIBRARY_PATH:-}" >>"$GITHUB_ENV"
echo "lib-dir=${ort_lib}" >>"$GITHUB_OUTPUT"

echo "ONNX Runtime GPU libraries staged at ${ort_lib}"
ls -la "${ort_lib}"/libonnxruntime*.so*
