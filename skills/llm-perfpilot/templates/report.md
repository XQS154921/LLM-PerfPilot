# Inference tuning report

**English** · [简体中文](report.zh-CN.md)

## Decision

- Workload, primary metric, acceptance thresholds and protected capabilities
- Decision (keep baseline / propose candidate / deployed / rolled back)
- Remaining uncertainty and trade-offs

## Reproduction

- OS, driver, devices, RAM, available memory, storage, thermal and power conditions
- Engine build, model revision, format, tokenizer, template and effective settings
- Commands, workload IDs, seed, sampling, context, reasoning, cache state and concurrency
- Comparable sources and relevant differences
- Private CSV location and configuration IDs

## Measurements

| Workload | Metric and unit | Baseline median | Candidate median | Worst case | Trials and failures |
| --- | --- | --- | --- | --- | --- |
| | | | | | |

- Prediction, setting changed, effective value, observation and interpretation for each experiment
- Peak GPU and host memory, disk reads, cache hits, draft acceptance and throttling

## Acceptance

| Check | Evidence | Pass / fail / untested |
| --- | --- | --- |
| Quality and required features | | |
| Context capacity and retrieval | | |
| Independent starts and sustained load | | |
| Post-deployment verification | | |

- Backup identifier, restore steps, current live state and cleanup
