# LLM-PerfPilot

**English** · [简体中文](README.zh-CN.md)

A field guide and a portable agent skill for tuning local LLM inference. Find out why a model feels slow, change one thing at a time, and keep the fastest configuration that passes your quality and stability checks.

[Open the guide](skills/llm-perfpilot/references/guide.md) · [Run with an agent](skills/llm-perfpilot/SKILL.md) · [Inspect a real benchmark](examples/strata.md) · [Single-request MoE and long-context checks](skills/llm-perfpilot/references/basalt.md) · [Basalt fusion and prefix tests](examples/basalt.md)

## Default agent search

The [agent instructions](skills/llm-perfpilot/SKILL.md) call for a thorough search within user constraints. Review 11 routes, combine promising settings, then check quality, long context and sustained performance. Switch routes when one parameter stops helping. Respect explicit time limits and plan-only requests.

[Search and stopping rules](skills/llm-perfpilot/references/search.md) · [Ledger](skills/llm-perfpilot/templates/search.csv) · [Coverage checker](skills/llm-perfpilot/scripts/audit.py)

From the repository root run `python skills/llm-perfpilot/scripts/audit.py PRIVATE_DIR/search.csv`. The empty template should list outstanding work and exit nonzero. This checks records without starting a model or certifying global optimality.

## Where to start

| What you notice | What to measure first |
| --- | --- |
| A long pause before the first word | Time to first token, queue time, fresh prompt tokens and prefill speed |
| Slow generation after the first word | Decode tokens/s, memory bandwidth, CPU offload and disk reads |
| Slowdown as the chat grows | KV placement, cache reuse and paging at a fixed context length |
| Fast benchmark, unstable daily use | Independent starts, background memory pressure and sustained clocks |

The workflow applies to dense, mixture-of-experts (MoE), hybrid and multimodal models. Use it with the controls exposed by your installed engine, including llama.cpp, Ollama, LM Studio, Strata, vLLM, SGLang, MLX, ExLlamaV2 or TensorRT-LLM. The repository includes a benchmark comparison script. You or an agent run inference through your own engine.

## Give the task to an agent

Open the repository in an agent workspace and paste this prompt. For an agent that supports skills, you can also copy the entire [llm-perfpilot folder](skills/llm-perfpilot) into its skills directory. Keep the references, templates and script together.

```text
Read skills/llm-perfpilot/SKILL.md and follow it for my local inference setup.
Optimize interactive generation while preserving context capacity, weights,
KV precision, reasoning settings and existing features. Establish a baseline.
Use temporary configs for experiments. Report measured changes, failures,
quality checks and a rollback plan. Leave my live config untouched for review.
```

To authorize deployment, replace the last sentence with “Back up the active configuration, apply the fastest passing candidate, verify it after a restart and restore the backup if it fails.”

## Check the numbers

From the repository root, run the bundled example with Python 3.9+ and its standard library.

```sh
python skills/llm-perfpilot/scripts/compare.py examples/strata.csv
```

The [worked example](examples/strata.md) compares nine short responses per configuration on an 8 GB laptop GPU. Median decode rose from **19.6 to 55.3 tokens/s**. The example separates short chat with thinking off from long prompts with thinking on. Treat these as observations from one machine.

For your own test, copy the [CSV header](skills/llm-perfpilot/templates/runs.csv) and [report template](skills/llm-perfpilot/templates/report.md) to a private working directory. The [measurement guide](skills/llm-perfpilot/references/guide.md#measure) explains the fields and comparison rules.

## Contributing

Include engine version, model format, hardware, workload, effective settings, repeated results and failures. Remove secrets, local paths, private prompts and machine identifiers before sharing. See [AGENTS.md](AGENTS.md) for repository conventions.

[MIT License](LICENSE)
