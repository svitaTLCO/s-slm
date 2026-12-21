# Intel Iris Xe inference through the llama.cpp OpenVINO backend

Investigation into why `qwen3.5-4b` (Q4_K_M) was slow and produced garbage text
when served through the llama.cpp OpenVINO backend on an Intel Iris Xe iGPU.
It started as a serving check for the paired benchmark worker (2026-12-16) and
runs on Windows; nothing here is used by the rest of the repository.

## Setup

- Hardware: Intel i7-1185G7 with Iris Xe graphics (shared memory), Windows host.
- llama.cpp build b13373 (commit `677fdb7db2d8805896a99f1227a249238c710da5`),
  upstream release archives: `win-cpu-x64`, `win-vulkan-x64`,
  `win-openvino-2026.5.1-x64`.
- OpenVINO 2026.5.1.23908.
- Model: `qwen3.5-4b-q4_k_m.gguf` (33 offloadable layers). Control model:
  `llama3.2-3b-instruct-q4_0.gguf`.
- A local clone of llama.cpp at the same commit was built with
  `-DGGML_OPENVINO=ON` (`windows/build-ov.bat`). The clone has no local
  changes: there is no patch in this directory because none was written.

Binaries, models and the Visual Studio installer are not tracked.

## Result so far

The garbage output is tied to **partial offload** in the OpenVINO build, not to
the GPU device, the compiled-model cache or the model file.

Controlled runs on 2026-12-21 (`windows/full-offload.ps1`, identical command,
only `--n-gpu-layers` and the OpenVINO device change):

| Device | `--n-gpu-layers` | Log line | Output | Generation |
|---|---:|---|---|---:|
| OpenVINO CPU | 33 | `offloaded 33/33 layers` | clean | 3.7 tok/s |
| OpenVINO GPU | 33 | `offloaded 33/33 layers` | clean | 5.7 tok/s |
| OpenVINO CPU | 32 | `offloaded 32/33 layers` | garbage (`PAs theessa the`) | 0.6 tok/s |

Result files: `windows/results/full_cpu_ngl33.*`, `full_gpu_ngl33.*`,
`full_cpu_ngl32.*`. Each is a single 32-token run with Ollama idle but running
on the same host, so the rates are indicative only. The GPU run logs
`GGML_OPENVINO_DEVICE=GPU (selected) - Intel(R) Iris(R) Xe Graphics`.

Every earlier garbage run used 0, 1 or 32 of 33 layers
(`abE-cli-ovl32-lv4.err`, `bs2_r2v.err`, `bs4_r4.err`). The one earlier clean
OpenVINO run (`ab-ov.txt`) passed no `--n-gpu-layers` flag.

For comparison, `final-bench.json` (2026-12-17) measured 5.1–6.2 tok/s on the
native CPU build and 3.6–4.6 tok/s on Vulkan with the same model.

## GPU generation speed (2026-12-21)

With all 33 layers offloaded, `qwen3.5-4b` generates at about 5–6 tok/s on the
Iris Xe. Measurements use `windows/gpu-profile.ps1` (`llama-cli`,
`GGML_OPENVINO_PROFILING=1`, median of the per-step `OV raw infer time`,
first steps discarded). Single runs; run-to-run spread is roughly ±10%.

| Model / setting | Executed graph nodes | Median step | Rate |
|---|---:|---:|---:|
| `qwen3.5-4b` Q4_K_M, defaults | 3069 | 190 ms | 5.2 tok/s |
| `qwen3.5-4b`, `GGML_OPENVINO_REQUANT_KQUANT=q4_asym64_all` | not measured | 158 ms | 6.3 tok/s |
| `qwen3.5-4b`, `GGML_OPENVINO_REQUANT_KQUANT=q4_sym128_all` | not measured | 174 ms | 5.8 tok/s |
| `qwen3.5-4b`, `GGML_OPENVINO_DISABLE_PAGED_GDN=1` | not measured | 175 ms | 5.7 tok/s |
| `qwen3.5-4b`, `GGML_OPENVINO_KV_SLICE=0` | not measured | 193 ms | 5.2 tok/s |
| `qwen3.5-4b`, `GGML_OPENVINO_GPU_KV_ROUND_UP=0` | not measured | 216 ms | 4.6 tok/s |
| `llama3.2-3b` Q4_K_M, defaults | 617 | 73 ms | 13.8 tok/s |

Findings:

- Host-side backend overhead is about 3 ms per token; the time is inside the
  OpenVINO infer call.
- The per-primitive profile of one decode step
  (`windows/results/profile_qwen35_gpu/step8.csv`, `GGML_OPENVINO_PROFILING=2`)
  shows the GPU executing for about 102 ms of a 188 ms step. Weight
  multiplications (`FullyConnectedCompressed`) cover 92 ms of that; the
  GatedDeltaNet kernels cover under 4 ms.
- The remaining ~86 ms per step has no primitive running on the GPU. The graph
  executes 2820 nodes besides the 249 weight multiplications; 975 of them
  report no device time (shape and index bookkeeping such as `ShapeOf`,
  `Range`, `Gather`, `Parameter`).
- The 92 ms of weight multiplication matches what the 3B control predicts when
  scaled by file size (73 ms × 2.46 GiB / 1.87 GiB ≈ 96 ms), so that part
  behaves as memory-bound.
- None of the backend switches tried removes the idle time. Requantizing to
  4-bit (`q4_asym64_all`) gives about 15% by shrinking the weights; it changes
  the weights and its effect on output quality has not been measured.

Interpretation (not yet proven by an experiment that removes the overhead):
the gap to the 3B control comes mostly from the number of small operations per
token in the Qwen3.5 graph, not from GatedDeltaNet compute or from the GPU
itself. If the idle time were removed, a step would take about 100 ms
(about 10 tok/s) on this hardware.

`llama-bench` reported 2.8 tok/s for generation on the same build
(`bench_gpu_default.json`); the difference from `llama-cli` is unexplained.

## Hypotheses

| Hypothesis | Status | Evidence |
|---|---|---|
| Partial offload of this hybrid architecture corrupts state | Supported | Table above |
| Dynamic-dimension warnings on the conv-state view | Refuted | Present in clean and garbage runs alike |
| Compiled-model cache collision | Refuted | `bs4_nocache.txt` is still garbage |
| A single GatedDeltaNet layer is mistranslated | Not supported | `bs4_r4.err`: with `ngl=1` only the output layer was offloaded |
| The GGUF file or shared ggml graph is broken | Refuted | Native CPU and Vulkan builds are clean on the same file |
| Paged GatedDeltaNet GPU kernel is wrong | Not needed to explain the garbage; untested | `windows/bs4-gpu-nopaged.ps1` was never run |

## Open work

1. Find which nodes cause the idle time: compare the node list of a Qwen3.5
   step with the 3B control, and test a build where the decode graph has
   static shapes (`GGML_OPENVINO_FORCE_STATIC` currently fails with
   `inp_pos not found in cgraph`).
2. Check whether a newer llama.cpp build or OpenVINO release changes the node
   count per step.
3. Measure output quality with `q4_asym64_all` before using it.
4. Find why a 32/33 split fails. `llama3.2` survives a partial split, so the
   cause is specific to the recurrent/hybrid layers.
5. Explain the `llama-bench` versus `llama-cli` difference.
6. Decide whether the paired benchmark worker should move from Ollama to a
   fully offloaded OpenVINO `llama-server`.

## Layout

- `windows/` — PowerShell and batch scripts, run from
  `C:\Progetti\llama-server-iris`; several expect the toolchain and the
  compiled-model cache on drive `H:`. `windows/README.md` describes the
  original Vulkan server test.
- `windows/results/` — raw outputs and logs of every run.
- `scratch/` — console captures and GGUF inspection scripts. The first three
  `gguf_*.py` scripts fail while parsing the tensor table and are kept only as
  a record.

Upstream sources consulted during the investigation are referenced by commit
or tag instead of being copied: llama.cpp `677fdb7` (`ggml/src/ggml-openvino/`,
`src/models/qwen35.cpp`, `src/models/delta-net-base.cpp`) and OpenVINO
`2026.5.1` (GatedDeltaNet operation and CPU node).
