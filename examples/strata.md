# What changed on an 8 GB laptop GPU?

**English** · [简体中文](strata.zh-CN.md) · [Home](../README.md) · [18 measurements](strata.csv)

## Observation

A short chat benchmark produced a median **19.6 → 55.3 tokens/s** over nine requests per configuration. During the baseline run the engine reported insufficient available RAM for parking some conversations. The candidate kept about 9.2 GiB of expert weights in pageable memory and used a different drafter. Several settings changed together, so these numbers measure their combined effect under the observed system load.

The machine ran Windows with an RTX 4060 Laptop GPU (8 GB), i7-13650HX and 24 GB DDR5-4800. Strata's CUDA q4_lite engine was version 0.1.83. The target was a Qwen4-35B-A3B GSQ-RCO IQ3_XXS abliterated GGUF build. Both configurations used a 65,536-token limit, INT8 KV, a 16,384-token resident KV window and a 512 MiB VRAM reserve setting.

| Effective choice | Baseline | Candidate |
| --- | --- | --- |
| Expert storage | File mapping | Resident experts in pageable RAM |
| Requested expert cache | 1,664 | 1,856 |
| Prefill chunk setting | Automatic | 4,096 |
| CPU workers | Automatic | 5 plus the host thread |
| Drafting | MTP, window 2 | DFlash2, requested window 6, confidence 0.35 |

The candidate used `--resident-experts`, `STRATA_RESIDENT_PIN=0` and `STRATA_RESIDENT_HEADROOM_GIB=3` for this model. The engine reported 2,119 effective GPU slots and loaded [DFlash2](https://huggingface.co/RadixArk/Qwen4-35B-A3B-Dflash2) without MTP. The requested cache size and effective slot count differ. Check both when reproducing.

## How to read the comparison

Run `python skills/llm-perfpilot/scripts/compare.py examples/strata.csv` from the repository root. Each response generated 100 tokens with zero prefix reuse. The three short prompts in Strata's bundled `tools/ab_engine.py` cover merging sorted lists, explaining a refrigerator and language-learning tips. Strata's short chat client ran them three times in that order with temperature zero and thinking disabled for those requests. The model's default thinking setting remained on.

The CSV contains engine timings. For example, the first candidate generated 100 tokens in 1,400 ms, or 71.4 tokens/s. Each configuration ran in a separate session after warm-up and two other requests. Sessions were sequential, without randomized alternation. The baseline overlapped a download, and memory pressure varied. The reported 2.82× ratio is descriptive. For a controlled replication, stop transfers and alternate both configurations under matched load. TTFT and end-to-end timings for the short suite are unavailable.

## Other checks

- **Thinking enabled.** A separate 10,175-token prompt with 160 output tokens took 15.05 s on the baseline and 8.88 s on the candidate. Decode was 22.1 and 54.5 tokens/s respectively. These are individual observations.
- **Context.** The candidate retrieved a label placed near the middle of a 64,290-token input. This covers one position and one prompt.
- **Quality.** Both configurations answered three small checks correctly, covering arithmetic, identifier extraction and Python output. Broader reasoning and tool use remain unverified.
- **Stability.** Earlier pinned-memory variants failed to allocate staging memory on repeated starts. The pageable candidate completed three independent starts. The engine still warned about low VRAM. Test with realistic background applications before deploying.

The [community DFlash2 report](https://github.com/Niko1221/Strata/issues/9389) and [no-MTP experiment](https://github.com/Niko1221/Strata/issues/8677) suggested alternatives to try. Their hardware and workloads differ from this example.
