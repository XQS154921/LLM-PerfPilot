# Qwen4 35B caching and kernel fusion on an 8 GiB GPU

**English** · [简体中文](basalt.zh-CN.md) · [Home](../README.md)

## Choose the workload first

Windows laptop, i7-13650HX, 24 GB RAM, RTX 4060 Laptop 8 GiB. [Basalt RTX40 v0.3.20](https://github.com/FahadAlAlawi/Basalt-RTX40/tree/3f264bd2ce4de8a6a1c548f5478ee3c6b24f3e47), SC117 GSQ-RCO IQ3_XXS, pack SHA256 6C22848EF2544514E63B8FE0537E75604972FA3DCAD5DEBA29B7822B5C98776D. Settings were max-running 1, max-context 65536, INT8 KV, DFlash2 strict window 8, prefill 8192, adapt-every 4, prompt-cache 3, checkpoint-pool-mib 512, ple-row-cache 65536, ram-reserve-mib 1536 and 13 automatically selected workers. Thinking disabled for these tests. Normal background applications stayed open. The drafting and tiering experiments draw on [engine-tuning-kit](https://github.com/1314521gjy/engine-tuning-kit/tree/54ce0cc398690451c25be5548e5336b2d5ea2902). All measurements below are local.

| Median metric | A original | B root 256 | C also disable suffix lookup |
|---|---:|---:|---:|
| Ordinary decode, tokens/s | 86.0 | 82.3 | 81.9 |
| Fixed system message, first TTFT, ms | 880 | 1030 | 1027 |
| Next five TTFT, ms | 809 | 213 | 204 |
| Reused tokens on follow-ups | 0 | 1424 | 1424 |
| Six requests total, ms | 5240 | 2440 | 2374 |
| Exact numeric answers | 18/18 | 17/18 | 18/18 |

B changes only prompt-cache-root from 2048 to 256. C adds suffix-draft 0, keeping DFlash2. The clear benefit was on repeated system messages. The first request cost more and ordinary decoding did not improve. B returned a background record once. The initial baseline screen also showed this error. This sample cannot establish a quality benefit from disabling suffix lookup. Keep general defaults separate.

[Chat B](basalt-chat.csv) · [Chat C](basalt-chat-copy-off.csv) · [Prefix B](basalt-prefix.csv) · [Prefix C](basalt-prefix-copy-off.csv) · [Screen and refusals](basalt-screen.csv)

## Reproduction and limitations

Run from the repository root. The first command emits a JSON request only. Send requests individually with an authorized local client. Start a fresh process per trial. Send warm, cn, code, repeat, then root0 through root5. Each root request contains just the identical system message and one new question. Python 3.12, seed 823, ordinary output limit 256, temperature 0.75. Launch order A1 B1 B2 A2 A3 B3, then C1 C2 C3. C shares A controls, so time drift may affect differences. Decode timings are from the engine. First token and total timings are client-side. Prefix inputs each contain 1447 tokens. Status tracks transport success. Review answer flags separately. Screen rows each cover three ordered tasks. The second base row repeats in process. Windows treated screening a2 and A2 as the same filename. The overwritten screening record was omitted.

~~~sh
python examples/basalt-rtx40/requests.py cn
python skills/llm-perfpilot/scripts/compare.py examples/basalt-chat-copy-off.csv
python skills/llm-perfpilot/scripts/prefix.py examples/basalt-prefix-copy-off.csv
~~~

The baseline, B3 and C3 also ran qa, sustain and long. All recovered three numbers at 65049 input tokens. B3 and C3 included keys and failed the values-only format check. All three JSON results had correct values inside code fences. Baseline sustained generation was 71.9 tokens/s over 1200 tokens. The no-drafting screen yielded roughly 60–63 tokens/s. All four draft-vocab sizes were refused due to the missing head_i8. They have no valid speed measurements.

## Test fusion independently

Apply the [patch](basalt-rtx40/norm-q81.patch) in a clean checkout. Retain the [upstream license](basalt-rtx40/LICENSE). Use a developer shell with MSVC 14.44, CUDA 13.0.2 and Ninja.

~~~sh
git apply --check /path/to/norm-q81.patch
git apply /path/to/norm-q81.patch
cmake -S . -B build -G Ninja -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=OFF -DBASALT_MODELS=qwen4exp -DBASALT_PYTHON_ENV=OFF -DBASALT_CUDA_RUNPATH=OFF -DCMAKE_CUDA_ARCHITECTURES=89
cmake --build build --target basalt -j 5
~~~

The change targets the single-request DFlash2 full-vocabulary path at width 2048. Quantize normalized FP32 values directly to Q8_1 while retaining BF16 for the selector. Set BASALT_ORIGINAL_NORM=1 to restore the original path. Unset it to enable fusion. Restart and check engine logs on each change. Other shapes and multi-request batches keep the original path.

The [CUDA probe](basalt-rtx40/probe.cu) covers 1–8 rows, with and without skipping the first row, across 12 input sets. Both outputs matched byte for byte in all 180 comparisons. [Four microbenchmark runs](basalt-rtx40/kernel.csv) repeated the same seed, alternating CUDA graph timings with 50 operations × 100 replays per sample. For seven rows without skipping, run medians ranged from 3.25–4.57 microseconds originally and 2.09–2.84 after fusion. Build load and GPU clocks can vary.

The first four microbenchmarks used isolated normalization code and the engine quantization library. The full build libraries passed the same 180 comparisons. Copy probe.cu to the source root and run there.

~~~sh
nvcc -std=c++20 -arch=sm_89 -O3 -DNOMINMAX -DBASALT_ARCH_BELOW_SM90=1 -DBASALT_CUDA_CC=89 -DNDEBUG -Xcompiler=/Zc:__cplusplus,/Zc:preprocessor,/MT,/utf-8,/EHsc -Iinclude probe.cu build/window_gemm.lib build/kernels.lib build/kernels_cpu.lib build/core.lib build/platform.lib build/kernels_tile.lib -o probe.exe
.\probe.exe
~~~

[18 requests toggling fusion in one binary](basalt-fusion.csv). Restart in original, fused, fused, original, original, fused order and run warm, cn, code, repeat. Log markers confirmed dispatch. Median decode went from 83.0 to 82.1 tokens/s and median request time from 3371 to 3401 ms. Microsecond savings occur once per draft window. The experiment shows no end-to-end gain. Keep the stock engine. Binary SHA256 844C4CC8CC7B02B51748F7F8827A05118C11CB10D5FABECD5403072DA61646AC identifies this build only.

## Q6_K output projection

Use the same commit and build above. Apply [q6.patch](basalt-rtx40/q6.patch) alongside norm-q81.patch before compiling. Leave BASALT_ORIGINAL_NORM unset. Set BASALT_Q6_TILE in the server process environment before launch. Mode 0 keeps the reference, 1 selects shared input staging, 2 is a two-row control. Restart between modes. For exact multi-column Q6_K with 2048 inputs, at least 100000 rows and 5–8 columns, mode 1 extends the existing fused unpack, dot product and reduction kernel to eight blocks per row. The upstream dispatch stops at seven blocks. This preserves the four partial sums and their order. Other shapes retain the original dispatch.

In a seven-second CUPTI sample during generation, the seven-column reference kernel ran 269 times for 936 ms in total. The median was 3.365 ms versus 2.232 ms for staging in a separate trace. These are GPU durations. Kernel overlap, tracing overhead, routing and draft acceptance prevent direct extrapolation to user throughput.

Build [head.cu](basalt-rtx40/head.cu) like probe.cu above, substituting head for probe. Set the mode explicitly. [CUDA event results](basalt-rtx40/head.csv) in order 0/1/2/1/0 include the slower first run. Each row reports the median of 21 launches with synthetic data and a bitwise comparison to independent single-column calls. An initial harness used an invalid null stream and aborted before timing. The published probe uses an explicit stream.

[Three paired restarts](basalt-q6.csv), modes 0/1, 1/0, 0/1. Run warm then sustain from requests.py with sustain capped at 768 tokens. Median decode rose from 58.4 to 62.5 tok/s, below the 8% promotion threshold. File-tier routing varied from 2.9 to 7.7 percent, so repeat under matched memory pressure before adopting. The two-row control reached 60.1 tok/s in one run. This comparison measures short input at 65536 capacity. Record the actual prompt length separately. Fixed seed disables stochastic drafting on this revision. Evaluate unseeded requests separately.

One mode 1 check generated 1200 science tokens at 58.9 tok/s. Retrieval with 65049 input tokens returned all three values in 27 tokens at 38.2 tok/s. Appending the science question to the records from fixture(3823, 823) gave 65045 input and 384 output tokens in 8607 ms of decode, 39794 ms to first token, 62.5% expert hits and 17.0% file-tier routing. This answer began in English. A separate correct JSON answer had Markdown fences. These unpaired checks establish neither a near-capacity speedup nor unchanged language quality.

## Reproduce the combined profile

[Combined settings](basalt-rtx40/combined64k/config/Combined64K.json) target SC117 35B on Windows. Supply the weights, binaries and runtime locally.

1. Build Basalt with both patches above in the same tree. Set `Q6_HOME` to the built source root containing bin/basalt.exe, serve, tools, data and uv.lock. Set `BASALT_HOME` to the compatible installation containing .venv/Scripts/python.exe. Omit the latter if the source tree has a working .venv. Ensure CUDA 13 DLLs are on PATH.
2. Copy combined64k into the directory containing the model file and retain its config subdirectory. The JSON files resolve the model two levels above config. Adjust both model paths if needed. Run `启动模型（全能加速）.cmd --check` to validate, then double-click the launcher. It listens locally on port 18080. Ctrl+C stops it. After 300 idle seconds the next request reloads the model.
3. A uses the stock engine with Fast64K.json. B uses the launcher with Combined64K.json. Restart in B/A/A/B/B/A order. Send warm, cn, code, combined-longform and root0 through root2 from [requests.py](basalt-rtx40/requests.py) per run. In fresh recheck processes send warm, qa and root0 through root17 to each arm, then long to B.

In [six runs](basalt-rtx40/combined64k/runs.csv) and [request data](basalt-rtx40/combined64k/requests.csv), 极速 denotes A and 全能 denotes B. Medians across three runs use server decode rates and each run’s mean time to first content for the two repeated prefixes.

|Mode|Chinese tok/s|Code tok/s|Long form tok/s|Repeated prefix ms|
|---|---:|---:|---:|---:|
|A|78.9|91.2|64.1|1044|
|B|77.7|88.1|66.0|276|

Repeated system prompts saw the largest gain. Only one code sample reached 99.5 tok/s. B retrieved all three values at 65049 input tokens and generated 27 tokens at 67.3 tok/s. Initial arithmetic scores were 9/9 for A and 8/9 for B. Rechecks scored 17/18 and 16/18. [Quality records](basalt-rtx40/combined64k/quality.csv) include off-topic answers. B wrapped JSON in Markdown fences. Multiple settings changed together, so this comparison cannot isolate a kernel effect.
