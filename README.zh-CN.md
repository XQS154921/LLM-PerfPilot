# LLM-PerfPilot

[English](README.md) · **简体中文**

一份本地大模型推理优化指南，也是一套可移植的 Agent 技能。先查清模型慢在哪里，每次验证一项改动，再从质量和稳定性都达标的配置中选出最快的一组。

[阅读完整指南](skills/llm-perfpilot/references/guide.zh-CN.md) · [让 Agent 执行](skills/llm-perfpilot/SKILL.zh-CN.md) · [查看实测案例](examples/strata.zh-CN.md) · [单并发 MoE 与长上下文验收](skills/llm-perfpilot/references/basalt.zh-CN.md) · [Basalt 算子融合与缓存实测](examples/basalt.zh-CN.md)

## Agent 默认搜索范围

使用 [Agent 入口](skills/llm-perfpilot/SKILL.zh-CN.md) 时，默认在用户约束内深入搜索。逐项检查 11 条路线，组合复测领先方案，再对照质量、长上下文和持续性能。某个参数不再提速时换方向。用户限定时长或只要方案时遵从用户要求。

[搜索与停止条件](skills/llm-perfpilot/references/search.zh-CN.md) · [搜索表](skills/llm-perfpilot/templates/search.csv) · [覆盖检查脚本](skills/llm-perfpilot/scripts/audit.py)

在仓库根目录运行 `python skills/llm-perfpilot/scripts/audit.py 私有目录/search.csv`。空表应列出待测项并返回非零。脚本检查记录，不启动模型，也不判定全局最优。

## 从现象入手

| 你遇到的问题 | 优先测什么 |
| --- | --- |
| 发出消息后很久才出现第一个字 | 首个 token 延迟、排队时间、新读入的 token 数和预填充速度 |
| 开始回答后逐字生成很慢 | 生成速度、内存带宽、CPU 卸载和磁盘读取 |
| 对话越长越慢 | 在相同上下文长度下比较 KV 存放位置、缓存复用和换页 |
| 单次跑分快，日常使用不稳定 | 多次独立启动、后台内存压力和持续负载下的频率 |

这套方法覆盖稠密模型、混合专家模型（MoE）、混合架构及多模态模型。使用 llama.cpp、Ollama、LM Studio、Strata、vLLM、SGLang、MLX、ExLlamaV2 或 TensorRT-LLM 时，以本机版本实际提供的选项为准。仓库提供结果对比脚本，推理测试由你或 Agent 调用本机引擎执行。

## 交给 Agent 执行

在 Agent 工作区打开仓库，粘贴下面的提示词。支持加载技能的 Agent 也可以直接安装整个 [llm-perfpilot 目录](skills/llm-perfpilot)，请一起保留参考文档、模板和脚本。

```text
读取 skills/llm-perfpilot/SKILL.zh-CN.md，按其中的步骤优化我的本地推理环境。
优先提升交互式生成速度，保留上下文容量、主模型权重、KV 精度、思考设置和现有功能。
先测基准，所有实验使用临时配置。报告实测变化、失败项、质量检查和回退方案。
保留当前正式配置，等我查看结果。
```

如需授权直接应用，可把最后一句换成“备份正式配置，应用通过验证的最快候选，重启后复测，失败时恢复备份。”

## 复核实测数据

在仓库根目录运行下面的命令。需要 Python 3.9 或更高版本，仅使用标准库。

```sh
python skills/llm-perfpilot/scripts/compare.py examples/strata.csv
```

[实测案例](examples/strata.zh-CN.md)对比了一台 8 GB 显存笔记本在两套配置下各九次短聊的结果。生成速度中位数从 **19.6 提升到 55.3 token/s**。案例分别列出了关闭思考的短聊和开启思考的长输入测试，数值仅代表这台设备上的观测。

自己测试时，将 [CSV 表头](skills/llm-perfpilot/templates/runs.csv) 和 [报告模板](skills/llm-perfpilot/templates/report.zh-CN.md) 复制到本地私有工作目录。[测量指南](skills/llm-perfpilot/references/guide.zh-CN.md#measure)解释了字段含义和比较条件。

## 贡献实测

请注明引擎版本、模型格式、硬件、工作负载、实际生效参数、多次测量值和失败记录。公开前移除密钥、本机路径、私人提示词和设备标识。仓库维护约定见 [AGENTS.md](AGENTS.md)。

[MIT 许可证](LICENSE)
