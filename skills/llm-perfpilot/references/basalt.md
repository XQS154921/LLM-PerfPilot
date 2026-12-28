# Single-request MoE tuning and long-context validation

**English** · [简体中文](basalt.zh-CN.md)

Follow the [search and stopping rules](search.md). Fix the user's capacity, quality and foreground latency requirements first. Treat the numbers below as observations from one laptop or experimental starting points. Retest on each device. Check local help for equivalent controls on other engines.

## Reading the measurements

The [SC117 profiles, report and raw speed table](https://github.com/XQS154921/Local-LLM-Profiles/tree/3dc68ff97527ccf58283606f816e558c54895331/models/qwen4/sc117-35b-a3b-gsq-rco-iq3-xxs-abliterated/lenovo-83jj-rtx4060-8gb) cover Qwen4 35B A3B on Basalt 0.3.20, RTX 4060 Laptop 8 GiB and 24 GB RAM. One slot, 65,536 tokens, INT8 KV, DFlash2 window 8, prefill 8192 and adapt-every 4. Use INT8 only if already enabled or authorized.

- The first three short strict/initial rows in speed.csv decoded at 65.1–70.3 tokens/s. Row four had 65,012 input and 128 output tokens, 55.4 tokens/s decode, 26.0 s to first token and successful retrieval. This single long run lacks replication and sustained-load evidence.
- In relaxed/warm2, request 2 reused 42 tokens and request 3 reused zero. Group by observed reuse. Incomplete pairing across strict and relaxed runs prevents attributing a speedup to relaxation. Relaxed drafting can change the output distribution. Require separate approval and validation. Keep strict verification by default.

## Experiment order

1. **Check effective settings.** Verify the loaded package, hash, tokenizer, draft head and logs. Check MTP survival after conversion. Verify CPU instructions and backend support. Test available kernels when AVX-512 is absent. Fix max-running=1 and verify slot count. Track workers and request concurrency separately.
2. **Locate waits.** Separate load, fresh long prefill, decode and prefix reuse. Align expert hits, SSD bytes read, PCIe traffic, hard faults, VRAM and latency per request. Expert hit rate alone cannot predict SSD bytes. For heavy reads compare expert residency and RAM headroom. Back off on paging. Leave HDD backups in place and record the actual loading drive.
3. **Retest interactions.** Screen individually then cross the two leaders per axis. Compare automatic, 4 and 7 workers with chunks of 1024, 4096 and 8192. Separate first-token latency and decode. Compare drafting off and supported windows 2, 4 and 8, remeasuring available expert cache each time. Cross window with cache adaptation interval (default, 4). Record accepted/proposed tokens, verification cost and effective decode. Remove one change at a time. If long inputs regress, check how KV, checkpoints and row cache compete with experts.
4. **Deliver modes.** Rank speed profiles by median sustained decode. For office use, time a foreground task alone and alongside inference. Enforce the agreed latency limit. Try reserving 4096 MiB RAM and 2048 MiB VRAM with 60 s idle unload, or 3072 and 1280 MiB with 300 s for balance. Lower priority only for owned workers. Measure reclaimed resources and first-token latency after reload. Reservations alone cannot guarantee responsiveness.
5. **Test launchers.** From different working directories with spaces and Chinese characters, test startup, duplicate launch, port collision, switching, stopping and recovery. Verify process ownership and model identity, protect active requests and retain the original config and runnable rollback command. Check the effective mode with a request after launch. Record failures and missing evidence in the private search ledger.

## Offline long-context probe

Run from the skill directory. The first command prints a JSON request. The second checks a saved non-streaming chat completion. The standard-library script makes no network calls.

~~~sh
python scripts/context_probe.py --rows 4500 --seed 823
python scripts/context_probe.py --rows 4500 --seed 823 --response reply.json --minimum 65000 --capacity 65536 --reserve 512
~~~

- Generate and check with the same Python version. Save the request privately, add the actual model and fixed sampling parameters, and send through an authorized local client. Save only the UTF-8 response body as reply.json. Keep answers out of the instructions.
- Calibrate rows in both commands with the actual tokenizer and template to reach 65,000–65,024 input tokens including formatting, leaving 512 for reasoning and output. For other capacities adjust minimum, capacity, reserve and the request limit together. Repeat with at least three seeds using identical requests within each pair.
- Exit 0 requires reported counts within budget, normal termination and exact retrieval from the start, middle and end. Exit 1 signals a failed check and 2 invalid arguments or data. Keep failures and check engine logs for truncation, reuse and actual processing. Diagnose formatting errors separately from missing content. Retrieval cannot establish that every token was processed. Test task quality and sustained performance separately.
