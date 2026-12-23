# LLM-PerfPilot

## Run an optimization · 执行优化

- For inference tuning, load [SKILL.md](skills/llm-perfpilot/SKILL.md). 中文任务读取 [SKILL.zh-CN.md](skills/llm-perfpilot/SKILL.zh-CN.md)。Read only one language.
- Follow the skill relative to its own directory. Keep benchmark artifacts and machine-specific settings outside the repository. 在技能目录下解析相对路径，实测产物和本机配置留在仓库外。
- For benchmarks, follow the skill's search and stopping rules and run the coverage audit before delivery. 实测按技能的搜索和停止条件执行，交付前检查覆盖情况。

## Edit this repository · 维护仓库

- Pair each English guide with its `.zh-CN.md` version. Keep language switches, section anchors, units and examples aligned. 英中文档同步维护，保持切换链接、锚点、单位和示例一致。
- Keep `skills/llm-perfpilot/` self-contained. Standard library only. 技能目录应能单独复制使用，脚本只依赖标准库。
- Run `python -m unittest discover -s tests` and `python skills/llm-perfpilot/scripts/compare.py examples/strata.csv` from the repo root. Run documentation checks without starting an inference server. 从仓库根目录运行这两条验证命令，检查文档无需加载模型。
- Publish only sanitized, traceable measurements. Keep failed runs visible and mark missing data. 只发布已脱敏、可追溯的数据，保留失败记录并标明缺失项。
