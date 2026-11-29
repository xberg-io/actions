# setup-onnx-runtime-gpu

Stage the GPU/CUDA build of ONNX Runtime under `$RUNNER_TEMP` and export `ORT_DYLIB_PATH` + `LD_LIBRARY_PATH` for downstream steps. Companion to the CPU-only `setup-onnx-runtime` action — kept separate so callers explicitly opt into CUDA payloads.

## Sources

github.com/microsoft/onnxruntime release downloads have returned 404 since 2026-11-18, so they are no source. The action downloads the `Microsoft.ML.OnnxRuntime.Gpu.Linux` NuGet package and, when that download fails or does not match its pin, the `onnxruntime-gpu` PyPI wheel. Both artifacts are pinned by SHA-256 in [`scripts/checksums.sha256`](scripts/checksums.sha256) and checked before anything is unpacked. A version without both pins fails before any download.

| Source | Pin                                                                                                                                                                                         |
| ------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| NuGet  | SHA-256 of the package whose SHA-512 matches `packageHash` in its catalog entry, from `https://api.nuget.org/v3/registration5-gz-semver2/microsoft.ml.onnxruntime.gpu.linux/<version>.json` |
| PyPI   | `digests.sha256` of the cp312 manylinux wheel from `https://pypi.org/pypi/onnxruntime-gpu/<version>/json`                                                                                   |

Set `ORT_GPU_CHECKSUMS_FILE` to a trusted manifest of the same format to stage a version this action does not pin.

Pinned versions: 1.24.4 and 1.32.0. Any other version, including 1.24.2, fails before any download unless `ORT_GPU_CHECKSUMS_FILE` pins it (1.24.2 has no `onnxruntime-gpu` PyPI wheel to fall back to).

| Version | CUDA | The CUDA execution provider needs                                                                                                                          |
| ------- | ---- | ---------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1.24.4  | 12   | `libcudart.so.12`, `libcublas.so.12`, `libcublasLt.so.12`, `libcurand.so.10`, `libcufft.so.11`, `libcudnn.so.9` and an NVIDIA driver that supports CUDA 12 |
| 1.32.0  | 13   | `libcudart.so.13`, `libcublas.so.13`, `libcublasLt.so.13`, `libcurand.so.10`, cuDNN 9 for CUDA 13 and an NVIDIA driver that supports CUDA 13               |

## Inputs

| Name       | Required | Default         | Description                                                                |
| ---------- | -------- | --------------- | -------------------------------------------------------------------------- |
| `version`  | yes      |                 | ORT version with committed pins: `1.24.4` (CUDA 12) or `1.32.0` (CUDA 13). |
| `platform` | no       | `linux-x64-gpu` | Platform identifier; `linux-x64-gpu` is the only supported platform.       |

## Outputs

| Name      | Description                                       |
| --------- | ------------------------------------------------- |
| `lib-dir` | Absolute path to the staged ORT `lib/` directory. |

## Example

```yaml
- uses: xberg-io/actions/setup-onnx-runtime-gpu@v1
  with:
    version: "1.32.0"
```
