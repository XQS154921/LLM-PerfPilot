# Search and stopping rules

**English** · [简体中文](search.zh-CN.md) · [Agent instructions](../SKILL.md)

## From baseline to combinations

1. **Set criteria first.** Record the objective, context floor, concurrency, permitted changes to precision and quality, resource limits, time and authorization. Preserve capabilities by default. Repeat the baseline to estimate variation. Define a useful improvement above that noise before screening. Judge latency and throughput separately. Attach workloads and output lengths to speed targets. Without a target, optimize for the task and explain trade-offs.
2. **Cover the routes.** Copy the [ledger](../templates/search.csv) and [report](../templates/report.md) into a private workspace. Prioritize the bottleneck using the [diagnostic table](guide.md#tune), then check the remaining routes. Compare each applicable branch to the incumbent. For numeric settings, try defaults, neighbors on both sides and safe boundaries, then narrow the step. Record effective values. Ignored settings and fallbacks cannot count as wins. One short probe can reveal failures but cannot decide close results or establish a winner.
3. **Combine and isolate.** Keep two or three competitive settings per direction, including options with more memory headroom. Combine settings that compete for resources, then remove one at a time. For example, after MTP consumes VRAM, retest automatic placement and neighboring CPU expert layer counts, then cross decode threads, batch threads, microbatch and draft length. Revisit individual losses when the bottleneck changes. Document incompatible pairs without forcing them to run.
4. **Follow the new bottleneck.** Remeasure resource use and latency each round. Test a distinct hypothesis. Search near the leader, then restart from another route or runner-up. Reset the count after meaningful gains while keeping the original baseline. Report the leader, failures and next experiment. A target hit, local plateau or first gain alone does not end the search unless the user requested a target-based stop.

## Account for every route

| step | Branches to check when applicable and authorized |
|---|---|
| backend | Device enumeration, drivers, runtime, build, CPU fallback, desktop overrides and installed compatible backends |
| placement | Full and partial offload, device splits, mapping, locked memory, headroom, shared VRAM and paging |
| experts | Automatic and manual MoE placement, first vs last layers, hot expert cache, hits and transfer costs. Preserve routing and active expert count |
| threads | Separate decode and batch sweeps, performance cores, affinity, polling, NUMA and sustained throttling |
| kernels | Attention implementations, fusion, graphs, repacking and asynchronous transfers |
| batch | Batch and microbatch, chunked prefill and scheduling at fixed concurrency |
| kv | Cache placement, paging and capacity. Require permission for precision changes. Check long input and truncation |
| reuse | Separate fresh and warm prefixes, multi-turn behavior, checkpoints, eviction and RAM cost |
| mtp | Native or separate MTP, model variant, tokenizer, engine build, provenance and hashes. Compare permitted precisions and windows such as 2, 3, 4, 6 |
| external | Check small draft models, EAGLE and DFlash individually. Failure of one does not eliminate the others |
| lookup | N-gram and prompt lookup on natural chat, code and repetition separately. Check that proposals occurred |

For each route, include settings, results, rejection reasons and gaps for all applicable branches in the evidence. Stay within authorization for downloads, spending, production changes and capability trade-offs. Test only exposed controls on hosted APIs. Continue independent routes when blocked. Do not gain speed by silently reducing reasoning, context or concurrency.

## Confirmation and quality

- Use [paired trials](guide.md#measure) to alternate finalists against the original baseline and strongest alternative. Run at least three trials per case per arm, five to ten in reverse order for close results. Match inputs, output budgets, template, seeds, sampling, warmup and cache state. Separate short and sustained outputs. Prefill, aggregate throughput and repetitive peaks cannot substitute for single-stream decode.
- Include a no-draft control. Record proposals, acceptances, verification cost, peak memory and end-to-end time. Hold expert and KV placement fixed to isolate drafting, then test the complete configuration. When comparing draft precision, change only the draft file. Use challenging scored questions, code tests and structured output. Separate correct-to-wrong changes, recoveries, loops, timeouts and truncations. Repeat discrepancies and raise output limits symmetrically. Wording differences alone do not establish errors. Small samples cannot prove losslessness. Separate thinking modes and qualify the requested one.
- Run [release checks](guide.md#verify). Reject candidates exceeding the agreed quality loss, test runners-up and continue searching. Keep the baseline if none qualify. Never substitute untested combinations or deploy failed candidates.

## Ledger and completion

Keep the header. Each `evidence` field names a nonempty file relative to the ledger directory, inside the workspace. Record a conclusion or rationale in `finding`. Duplicate refine rows for new rounds and keep stop last. Quote CSV fields containing commas.

- Use `tested`, `excluded` (demonstrably inapplicable or outside scope) or `failed` (attempted, diagnosed and feasible fixes exhausted). Use `pending` for outstanding work and `blocked` for unresolved obstacles. Do not disguise blocks as exclusions.
- Mark `combine` as `tested`. Use `excluded` only when a single measured route cannot be combined. For mutually exclusive routes use `incompatible` with evidence of the conflict.
- Append a chronological `refine` row per round, marked `gain` or `flat`. After coverage and interaction tests, require two distinct consecutive rounds below the predefined improvement threshold and no outstanding high-potential hypothesis before `stop=plateau`. Save separate evidence for both. For a fully enumerated finite space, list candidates and exclusions, then mark both the last round and stop as `exhausted` without redundant rounds.
- Mark `confirm` as `pass` and link final paired data in [runs.csv](../templates/runs.csv) format. Index other comparisons and failed runs separately in the report. Mark `quality`, `context` and `sustain` as `pass` with evidence for each. Mark failed gates `blocked` and resume search. Never invent evidence.
- Run `python scripts/audit.py PRIVATE_DIR/search.csv` from the skill directory. Exit 0 checks structure and paired trials only. Review evidence, noise, performance and quality yourself. On nonzero exit, address actionable gaps. Stop affected work on user cancellation, budget exhaustion, missing access or environmental limits. Return partial results, gaps and a reproducible next command. If nothing qualifies, report failures and retain the baseline without forcing a pass. Limit claims to the best measured configuration on this device and workload.

### Ledger excerpt (fictional, partial)

```csv
step,status,evidence,finding
experts,tested,experts.md,Tested automatic placement and neighboring layer counts
combine,tested,cross.md,Rescanned placement and microbatch with drafting enabled
refine,gain,round1.md,Combination reduced latency and passed quality screening
refine,flat,round2.md,Neighboring microbatches stayed within noise
refine,flat,round3.md,Restart from runner-up offload found no further gain
```

This excerpt lacks other routes and qualification rows and will fail the audit. A gain in round three would restart the search from the new leader.
