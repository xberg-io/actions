#!/usr/bin/env bash
# Stages Microsoft's CUDA build of ONNX Runtime in the release archive layout (lib/, plus include/
# from NuGet) from the Microsoft.ML.OnnxRuntime.Gpu.Linux NuGet package, else from the
# onnxruntime-gpu PyPI wheel. Both artifacts must be pinned before anything is downloaded, and only
# verified bytes are unpacked.
# github.com/microsoft/onnxruntime has returned 404 since 2026-11-18, so its archives are no source. ~keep
set -euo pipefail

ort_version="${1:?ort-version required}"
rid="${2:?NuGet runtime identifier required}"
ort_root="${3:?destination root required}"
checksums="${4:?checksum manifest required}"
script_dir="$(CDPATH='' cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"

if [[ ! "$ort_version" =~ ^[A-Za-z0-9]([A-Za-z0-9._-]*[A-Za-z0-9])?$ ]]; then
  echo "Invalid ONNX Runtime version: $ort_version" >&2
  exit 1
fi
# Microsoft.ML.OnnxRuntime.Gpu.Linux ships only runtimes/linux-x64. ~keep
case "$rid" in
linux-x64) ;;
*)
  echo "Unsupported ONNX Runtime GPU runtime identifier: $rid" >&2
  exit 1
  ;;
esac

package_id="microsoft.ml.onnxruntime.gpu.linux"
package="${package_id}.${ort_version}.nupkg"
bash "$script_dir/verify-archive.sh" "$package" "$checksums" --known
# Wheel rows carry the runtime identifier and the PyPI file URL after the digest and name. ~keep
wheels="$(awk -v prefix="onnxruntime_gpu-${ort_version}-" -v rid="$rid" '
  { sub(/\r$/, "") }
  $3 == rid && index($2, prefix) == 1 && $2 ~ /\.whl$/ { print $2, $4 }
' "$checksums")"
if [ -z "$wheels" ] || [ "$(printf '%s\n' "$wheels" | wc -l | tr -d '[:space:]')" != 1 ]; then
  printf 'Expected exactly one pinned PyPI wheel for ONNX Runtime GPU %s (%s)\n' "$ort_version" "$rid" >&2
  exit 1
fi
wheel="${wheels%% *}"
wheel_url="${wheels#* }"
case "$wheel_url" in
"https://files.pythonhosted.org/packages/"*"/$wheel") ;;
*)
  printf 'Pinned PyPI wheel %s has an unexpected URL: %s\n' "$wheel" "$wheel_url" >&2
  exit 1
  ;;
esac
bash "$script_dir/verify-archive.sh" "$wheel" "$checksums" --known

work="$(mktemp -d "${RUNNER_TEMP:?RUNNER_TEMP required}/onnxruntime-gpu-stage.XXXXXX")"
trap 'rm -rf "$work"' EXIT
# Curl before 7.71 lacks the retry-all-errors option (manylinux_2_28 ships 7.61). ~keep
curl_options=(--proto '=https' --proto-redir '=https' --connect-timeout 30 --max-time 900 --retry 5 --retry-delay 5 --retry-max-time 900)
if curl --retry-all-errors --version >/dev/null 2>&1; then
  curl_options+=(--retry-all-errors)
fi

# Runner images are not guaranteed to ship unzip; python3 reads the same members. ~keep
extract() {
  local archive="$1" destination="$2"
  shift 2
  if command -v unzip >/dev/null 2>&1; then
    unzip -q "$archive" "${@/%/*}" -d "$destination"
  else
    python3 - "$archive" "$destination" "$@" <<'PYTHON'
import sys
import zipfile

package, destination, *prefixes = sys.argv[1:]
with zipfile.ZipFile(package) as archive:
    for member in archive.namelist():
        if member.startswith(tuple(prefixes)):
            archive.extract(member, destination)
PYTHON
  fi
}

fetch_nuget() {
  if ! curl "${curl_options[@]}" -fsSL -o "$work/$package" \
    "https://api.nuget.org/v3-flatcontainer/${package_id}/${ort_version}/${package}"; then
    echo "::warning::NuGet download of $package failed; using the PyPI wheel" >&2
    return 1
  fi
  if ! bash "$script_dir/verify-archive.sh" "$work/$package" "$checksums"; then
    echo "::warning::NuGet package $package failed verification; using the PyPI wheel" >&2
    return 1
  fi
}

tree="$work/tree"
mkdir -p "$tree/lib"
if fetch_nuget; then
  origin="NuGet"
  # The GPU package keeps its headers under buildTransitive/, not build/. ~keep
  extract "$work/$package" "$work/package" "runtimes/$rid/native/" "buildTransitive/native/include/"
  mkdir -p "$tree/include"
  cp "$work/package/buildTransitive/native/include/"* "$tree/include/"
  cp "$work/package/runtimes/$rid/native/"*.so "$tree/lib/"
  mv "$tree/lib/libonnxruntime.so" "$tree/lib/libonnxruntime.so.$ort_version"
else
  origin="PyPI"
  curl "${curl_options[@]}" -fsSL -o "$work/$wheel" "$wheel_url"
  bash "$script_dir/verify-archive.sh" "$work/$wheel" "$checksums"
  extract "$work/$wheel" "$work/wheel" "onnxruntime/capi/libonnxruntime"
  capi="$work/wheel/onnxruntime/capi"
  cp "$capi/libonnxruntime.so.$ort_version" "$tree/lib/"
  for library in "$capi"/libonnxruntime_providers_*.so; do
    if [ -e "$library" ]; then cp "$library" "$tree/lib/"; fi
  done
fi

# The release archives name the real library by version and point the short names at it.
# Linking records the SONAME libonnxruntime.so.1, so it must resolve too. ~keep
ln -s "libonnxruntime.so.$ort_version" "$tree/lib/libonnxruntime.so.1"
ln -s libonnxruntime.so.1 "$tree/lib/libonnxruntime.so"

mkdir -p "$(dirname "$ort_root")"
rm -rf "$ort_root"
mv "$tree" "$ort_root"
echo "Staged ONNX Runtime GPU ${ort_version} (${rid}) from ${origin}"
