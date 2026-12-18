---
name: llm-perfpilot
description: Tune local LLM inference, diagnose slow prefill or decode, compare engine settings, and check long-context performance without silently trading away quality. 用于本地大模型推理调优、首字延迟与生成速度排查、长上下文验证。
---

# LLM-PerfPilot

**English** · [简体中文](SKILL.zh-CN.md)

Use paths relative to this skill folder. Respond in the user's language. For Chinese tasks, follow the [Chinese instructions](SKILL.zh-CN.md) once and read only the matching references.

1. **Define success.** Record the workload, primary metric, constraints and whether the user requested a review or deployment. Preserve the model, tokenizer, maximum context, KV precision, reasoning settings and features by default. If the user only wants a plan, return the plan before running anything.
2. **Inspect.** Identify the running engine, exact build, configuration source, effective arguments, hardware and available memory. Compare installed help with version-matched docs and comparable benchmarks when online. Use [inventory](references/guide.md#inventory). Finish with a list of supported changes and a reproducible baseline command.
3. **Measure.** Copy [runs.csv](templates/runs.csv) and [report.md](templates/report.md) to a private workspace. Follow [measurement rules](references/guide.md#measure). Use synthetic or user-approved data. Run at least three matched trials and keep failures. If local execution is unavailable, return a runnable test plan and mark all estimates unmeasured.
4. **Experiment.** Use the [diagnostic table and search order](references/guide.md#tune). State a prediction before changing each setting. Work on temporary copies, avoid conflicting with live requests and stop only the test services you started. Verify effective settings after every launch. Discard unsupported, ignored and unstable variants.
5. **Compare.** Run `python scripts/compare.py PATH_TO_CSV` with Python 3.9+ or compute the same per-workload medians manually. Use `baseline` and `candidate` as the two labels in each comparison file. Keep a mapping from each file to the exact configuration. Repeat close results in reverse order.
6. **Qualify.** Follow [release checks](references/guide.md#verify). Record quality outcomes, context actually processed, cold starts, sustained performance, resource peaks and regressions. Keep the baseline when no candidate meets all required checks.
7. **Deliver.** Fill the report with evidence and limitations. Apply only within the user's authorization. For deployment, back up the active file, verify it has not changed during testing, apply the winner and verify after restart. Restore the backup on failure and report the outcome. Keep secrets and private inputs local.
