# setup-onnx-runtime

Stage the CPU build of ONNX Runtime for bindings on Linux, macOS and Windows, copy its libraries into `dest-dir` and export the `ORT_*`, linker and loader variables that `ort` reads.

## Sources

github.com/microsoft/onnxruntime release downloads have returned 404 since 2026-11-18, so they are no source. Every artifact is pinned by SHA-256 in [`scripts/checksums.sha256`](scripts/checksums.sha256) and checked before anything is unpacked; a version without its pins fails before any download.

| Runner        | First source                     | Fallback                  |
| ------------- | -------------------------------- | ------------------------- |
| Linux x64     | `Microsoft.ML.OnnxRuntime` NuGet | `onnxruntime` cp312 wheel |
| Linux arm64   | `Microsoft.ML.OnnxRuntime` NuGet | `onnxruntime` cp312 wheel |
| macOS arm64   | `Microsoft.ML.OnnxRuntime` NuGet | `onnxruntime` cp312 wheel |
| macOS x64     | `Microsoft.ML.OnnxRuntime` NuGet | `onnxruntime` cp312 wheel |
| Windows x64   | `Microsoft.ML.OnnxRuntime` NuGet | none                      |
| Windows arm64 | `Microsoft.ML.OnnxRuntime` NuGet | none                      |

- The NuGet pin is the SHA-256 of the package whose SHA-512 matches `packageHash` in its catalog entry, from `https://api.nuget.org/v3/registration5-gz-semver2/microsoft.ml.onnxruntime/<version>.json`.
- The PyPI pin is `digests.sha256` from `https://pypi.org/pypi/onnxruntime/<version>/json`.
- Windows has no fallback: the PyPI wheel ships no `onnxruntime.lib` import library to link against.
- macOS x64 always stages 1.23.2, the last release Microsoft built for x86_64 macOS, whatever `ort-version` says.

Set `ORT_CHECKSUMS_FILE` to a trusted manifest of the same format to stage a version this action does not pin.

## Inputs

| Name          | Required | Default  | Description                                                                                                       |
| ------------- | -------- | -------- | ----------------------------------------------------------------------------------------------------------------- |
| `ort-version` | no       | `1.32.0` | ONNX Runtime version with committed pins.                                                                         |
| `dest-dir`    | yes      |          | Directory, absolute or relative to the workspace, that receives the libraries.                                    |
| `arch-id`     | no       | runner   | `x64` or `arm64`.                                                                                                 |
| `strategy`    | no       | `system` | `system` exports the `ort` dynamic-link variables; `bundled` leaves `ORT_STRATEGY` and `ORT_SKIP_DOWNLOAD` unset. |

## Example

```yaml
- uses: xberg-io/actions/setup-onnx-runtime@v1
  with:
    dest-dir: crates/my-binding
```
