# Local inference tuning guide

**English** · [简体中文](guide.zh-CN.md) · [Agent workflow](../SKILL.md)

[Inventory](#inventory) · [Measurement](#measure) · [Tuning](#tune) · [Verification](#verify)

<a id="inventory"></a>
## 1. Set the target and inspect the machine

Pick a real workload and its most important outcome. For chat, measure sustained generation and first-token delay. For document analysis, prioritize time to a useful answer on a fresh long prompt. For serving, define a concurrency level and latency budget, then compare total completed tokens per second within that budget. Separate model load time from request latency.

Write down what must stay fixed. Start with the same weights, quantization, tokenizer, chat template, maximum context, KV precision, reasoning budget, tools, vision support and output limits. Agree on quality thresholds before seeing the performance results.

| Inspect | Record |
| --- | --- |
| GPU or accelerator | Architecture, actual free memory under normal load, memory bandwidth, clocks, power and thermal behavior |
| CPU and RAM | Physical and logical cores, performance cores, instruction sets, memory channels, available RAM and paging |
| Storage and links | Model drive, disk throughput during inference, host-to-device bandwidth and multi-device topology |
| Runtime | OS, driver, backend, build, launch method, container limits, configuration source and actual startup log |

On Windows, check shared GPU memory and the system commit limit as well as physical memory. On unified-memory devices, count CPU and GPU allocations against the same pool. On multi-GPU systems, inspect each device independently.

Use the installed executable's help, model metadata and startup log to discover controls. For a desktop app, identify the underlying backend and precedence of UI settings, environment variables and saved arguments. For a managed API, limit the search to exposed controls and mark server internals unknown.

When online, search the official repository for the exact build, model, accelerator and symptom. Compare release notes, reproducible issues and independent measurements. Record links and differences in power, RAM, quantization, prompt length, cached tokens, concurrency and reasoning. Treat a faster report as a hypothesis. Verify any command against the local version before running it.

<a id="measure"></a>
## 2. Build a paired benchmark

1. Save a private copy and fingerprint of the active configuration. Use an isolated test port or the engine's benchmark mode. Keep services local and retain authentication where required.
2. Fix input text, sampling, seed where supported, output cap, concurrency and cache state. Record actual token counts. Keep cold starts, warm requests, fresh prompts and prefix reuse in separate groups. Warm up each configuration equally.
3. Choose representative cases. For example, try 128 input tokens for chat, 1.5K for code or analysis, 4K and 10K for documents, then 32K if supported. Test 95–98% of the context limit with room for the template, reasoning and answer. Use a ten-turn conversation to measure reuse.
4. Alternate configurations, for example A–B–B–A, and repeat until each case has at least three trials per configuration. Use five to ten for close results. Capture failures and worst cases. If output ends early, report the actual length. Never pad a result with invented tokens.

### Metrics

| Metric | Definition |
| --- | --- |
| TTFT | Milliseconds from sending the request to the first non-empty streamed token. State whether reasoning counts. |
| Prefill | Fresh input tokens divided by measured prompt processing seconds. Exclude reused tokens. |
| Decode | Generated tokens divided by engine-reported generation seconds. For client-only streams, use (tokens − 1) / seconds between first and last token and label separately. |
| Total latency | Request start to final response, including queueing and overhead. Report model loading separately. |
| Capacity | Completed work per wall-clock second at fixed concurrency, plus latency percentiles when enough samples exist. |

Capture peak VRAM, host RAM, disk reads, utilization, clocks, cache hits and accepted/proposed drafts when exposed. Record unknown values as missing. A rate measured with different tokenizers may correspond to a different amount of text.

### CSV contract

Copy [runs.csv](../templates/runs.csv) once per A/B comparison. Use plain UTF-8 and one row per attempted request.

- `config` is `baseline` or `candidate`. `workload` identifies the suite and mode. `case_id` identifies the same input on both sides. `trial` is a positive integer.
- `input_tokens` includes reused tokens. `reused_tokens` must be known to calculate fresh prefill. Use zero only for a verified fresh request. If reuse is unknown, leave both reuse and prefill timing blank.
- `output_tokens` and `decode_ms` are positive for completed generation. Use the engine's paired token count and time. Optional `prefill_ms`, `ttft_ms` and `total_ms` are positive when available. Leave unavailable timings empty.
- `status` is `ok`, `error`, `oom`, `timeout` or `invalid`. Mark wrong answers or truncated inputs invalid. Failed rows require only identifiers and status.

From the skill directory run `python scripts/compare.py PATH_TO_CSV`. The script reports medians over requests within each workload, giving every row equal weight. Speedup uses candidate/baseline for rates and baseline/candidate for latency. Values above 1 favor the candidate. It flags unmatched inputs, failed trials and unequal output lengths. Inspect the separate [report](../templates/report.md) before choosing a winner. The CSV alone cannot establish quality or identical hardware conditions.

<a id="tune"></a>
## 3. Diagnose and tune

State a prediction and one measurable signal for every change. Start with the symptom that costs the user the most time.

| Symptom | Check | First experiment |
| --- | --- | --- |
| Long delay before output | Queueing, cold loads, fresh tokens, prefill time | Separate loading, then sweep prompt chunk size |
| Low GPU activity and heavy disk reads | File-backed weights, faults and expert misses | Compare file mapping with a bounded resident cache |
| More CPU threads reduce speed | Memory bandwidth, core placement and contention | Test physical cores and performance cores separately |
| Sudden slowdown as VRAM fills | Shared memory, transfer volume, allocator failures | Lower offload or expert allocation one step |
| Repeated prompts still slow | Prefix identity, template changes, evictions | Replay an identical prefix and inspect reused tokens |
| Long chats degrade | Attention time, KV residency, paging | Test KV placement at the same context and precision |
| Drafting slows output | Acceptance, verification cost, lost cache capacity | Compare off, short windows and a compatible alternative |
| Extra GPUs yield little gain | Transfers, synchronization, imbalance | Compare single-device speed with supported split modes |
| Fast at first, then slower | Temperature, clocks, queues, memory growth | Repeat under sustained normal use |

### Search in stages

**Memory placement.** Subtract runtime workspace, KV, drafter and a measured safety margin from available accelerator memory. Avoid counting an allocation twice. For dense models, compare full offload when it fits with partial layer offload. For MoE, prioritize hot experts on the GPU, then compare pageable RAM, pinned RAM and mapped files for the remainder. Track disk reads and hit rates. Reduce pinning after locked-memory failures and verify multiple fresh launches. On unified memory, monitor total pressure and swap.

**Compute.** Compare automatic scheduling, physical cores, performance cores alone and one fewer worker if the main thread also computes. Check NUMA locality where relevant. Try supported attention kernels, operator fusion, graph capture and asynchronous transfers separately. For hybrid models, inspect the recurrent state as well as attention buffers. For multimodal workloads, time encoding and text generation separately with identical media.

**Context and batching.** Compare automatic sizing with supported prompt chunks such as 512, 1024, 2048 and 4096. Increase only while memory and latency allow. Test paging, dynamic allocation, KV offload and prefix reuse at fixed precision and logical capacity. Verify that earlier tokens remain accessible. For servers vary continuous batching and concurrency independently.

**Drafting.** Compare plain decoding with supported MTP, DFlash, EAGLE, external draft models or prompt lookup. Verify model compatibility, vocabulary, source and checksum before adding weights. Prefer target-verified decoding. Test window sizes such as 2, 4 and 6 within engine limits. Check actual draft acceptance and net latency, including the memory displaced by the drafter. Validate reasoning, tool arguments and JSON again.

**Interactions.** Keep the best two or three settings per stage. Recheck combinations that share memory, especially prompt chunks, expert cache and drafting. Stop when repeated improvements fall within normal variation. Prefer more resource headroom for close results. Report the best measured configuration for this workload.

### Where engines expose controls

| Runtime family | Look for |
| --- | --- |
| llama.cpp and desktop wrappers such as Ollama or LM Studio | Offloaded layers, CPU threads, batch and microbatch, KV type, prompt cache, effective backend |
| Strata and other hybrid MoE runtimes | Expert placement, residency, worker pool, prefill borrowing, draft mode |
| vLLM and SGLang | Scheduler, memory pool, prefix reuse, chunked prefill, parallelism, speculative configuration |
| MLX and unified-memory runtimes | Working set, cache limits, quantized kernels, swap pressure |
| ExLlamaV2 and TensorRT-LLM | Supported formats, compiled profiles, attention kernels, cache allocation, device split |

<a id="verify"></a>
## 4. Verify, deploy and roll back

- Repeat the same quality checks on both configurations. Include arithmetic with known answers, code with isolated unit tests, structured output and required tools. Use multiple seeds for sampled tasks. Report coverage and regressions.
- Place unique labels near the start, middle and end of separate long inputs. Check exact answers, actual token counts and truncation logs. One successful retrieval tests one position.
- Aim for three independent starts, ten consecutive requests, a long generation, a multi-turn session and a sustained run under typical background load. Record omissions. Reject crashes, memory exhaustion, silent context loss and broken required capabilities.
- Rank passing candidates by the primary metric and confirm trade-offs against user limits. For a difference below 5%, a practical default is to prefer the more stable configuration unless repeated measurements justify the gain.
- For an authorized deployment, compare the live file to the saved fingerprint. Reconcile concurrent edits before writing. Back up, apply only tested changes, restart when safe and repeat a smoke test. If validation fails, restore the backup and check service health. Document the current state and remove temporary services.

Return the [report](../templates/report.md) with commands, evidence, effective settings and a recovery path.
