# 在 8 GiB 显卡上测 Qwen4 35B 的缓存和算子融合

[English](basalt.md) · **简体中文** · [首页](../README.zh-CN.md)

## 先看工作负载

Windows 笔记本，i7-13650HX，24 GB RAM，RTX 4060 Laptop 8 GiB。[Basalt RTX40 v0.3.20](https://github.com/FahadAlAlawi/Basalt-RTX40/tree/3f264bd2ce4de8a6a1c548f5478ee3c6b24f3e47)，SC117 GSQ-RCO IQ3_XXS，模型包 SHA256 为 6C22848EF2544514E63B8FE0537E75604972FA3DCAD5DEBA29B7822B5C98776D。max-running 1、max-context 65536、INT8 KV、DFlash2 严格验证窗口 8、prefill 8192、adapt-every 4、prompt-cache 3、checkpoint-pool-mib 512、ple-row-cache 65536、ram-reserve-mib 1536，自动选择 13 个工作线程。测试思考关闭，其他应用照常运行。参考 [engine-tuning-kit](https://github.com/1314521gjy/engine-tuning-kit/tree/54ce0cc398690451c25be5548e5336b2d5ea2902) 的投机解码与分层思路，以下为本机数据。

| 指标中位数 | A 原极速 | B 根检查点 256 | C 再关后缀复制 |
|---|---:|---:|---:|
| 普通生成，token/s | 86.0 | 82.3 | 81.9 |
| 固定系统消息首问首字，ms | 880 | 1030 | 1027 |
| 后五问首字，ms | 809 | 213 | 204 |
| 后五问复用 token | 0 | 1424 | 1424 |
| 六问总耗时，ms | 5240 | 2440 | 2374 |
| 数字答案严格匹配 | 18/18 | 17/18 | 18/18 |

B 只改 prompt-cache-root 从 2048 到 256。C 在 B 上设置 suffix-draft 0，保留 DFlash2。固定系统消息反复使用时才有明显收益。首问更慢，普通生成没有改善。B 有一次输出了背景记录，初筛原版也出现过同类错误。样本不足以证明关闭复制提高质量。不要据此替换所有场景的默认配置。

[普通请求 B](basalt-chat.csv) · [普通请求 C](basalt-chat-copy-off.csv) · [前缀 B](basalt-prefix.csv) · [前缀 C](basalt-prefix-copy-off.csv) · [初筛与拒绝项](basalt-screen.csv)

## 复现与限制

从仓库根目录运行。第一条只输出请求 JSON。经本机授权客户端逐次发送。每轮新进程，执行 warm、cn、code、repeat，再依次 root0 至 root5。root 请求每次只发相同系统消息和一个新问题。Python 3.12，seed 823，普通输出上限 256，温度 0.75。基准 A 与 B 启动顺序为 A1 B1 B2 A2 A3 B3，随后追加 C1 C2 C3，C 与 A 共享对照，时间漂移可能影响差异。普通请求从引擎记录生成时间，首字与总耗时来自客户端。前缀测试每次输入 1447 token，status 表示传输是否成功，另核对答案。初筛每行依次三例，第二行 base 是同进程第二轮。初筛 a2 与 A2 在 Windows 同名，独立记录被覆盖，未计入汇总。

~~~sh
python examples/basalt-rtx40/requests.py cn
python skills/llm-perfpilot/scripts/compare.py examples/basalt-chat-copy-off.csv
python skills/llm-perfpilot/scripts/prefix.py examples/basalt-prefix-copy-off.csv
~~~

基准与 B3、C3 另测 qa、sustain、long。三者在 65049 token 输入下都找回三个数字，B3 和 C3 带键名，未通过只输出值的格式要求。三者的 JSON 值正确但带代码围栏。基准持续生成 1200 token 为 71.9 token/s。初筛关闭草稿约 60–63 token/s。四种 draft-vocab 大小均因缺少 head_i8 而被拒绝，不能视为有效跑分。

## 单独检验算子融合

在干净源码副本上使用 [补丁](basalt-rtx40/norm-q81.patch)，保留[原项目许可](basalt-rtx40/LICENSE)。开发者命令行环境使用 MSVC 14.44、CUDA 13.0.2 和 Ninja。

~~~sh
git apply --check /path/to/norm-q81.patch
git apply /path/to/norm-q81.patch
cmake -S . -B build -G Ninja -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=OFF -DBASALT_MODELS=qwen4exp -DBASALT_PYTHON_ENV=OFF -DBASALT_CUDA_RUNPATH=OFF -DCMAKE_CUDA_ARCHITECTURES=89
cmake --build build --target basalt -j 5
~~~

限定 DFlash2 单路、宽度 2048、完整词表路径。归一化后的 FP32 值直接量化为 Q8_1，选择器仍使用 BF16。设置环境变量 BASALT_ORIGINAL_NORM=1 可切回原路径，取消该变量打开融合。每次切换须重启并核对引擎日志。其他形状和多路批次保持原实现。

[CUDA 测试](basalt-rtx40/probe.cu) 对比 1–8 行、带或不带首行跳过，12 组输入共 180 次，两份输出逐字节一致。[四次微基准](basalt-rtx40/kernel.csv) 每次按相同种子重复，交替测量 CUDA Graph，每个计时样本 50 次操作 × 100 次重放。七行不跳过时，各轮原路径中位数 3.25–4.57 微秒，融合后 2.09–2.84 微秒。编译负载与 GPU 频率可能波动。

前四次局部测速使用独立提取的归一化代码和引擎量化库。另用完整构建的库复核 180 组结果。将 probe.cu 放入源码根目录后，在该目录运行下列命令。

~~~sh
nvcc -std=c++20 -arch=sm_89 -O3 -DNOMINMAX -DBASALT_ARCH_BELOW_SM90=1 -DBASALT_CUDA_CC=89 -DNDEBUG -Xcompiler=/Zc:__cplusplus,/Zc:preprocessor,/MT,/utf-8,/EHsc -Iinclude probe.cu build/window_gemm.lib build/kernels.lib build/kernels_cpu.lib build/core.lib build/platform.lib build/kernels_tile.lib -o probe.exe
.\probe.exe
~~~

[同一可执行文件开关融合的 18 条对照](basalt-fusion.csv)。以原路径、融合、融合、原路径、原路径、融合的顺序重启，逐轮 warm、cn、code、repeat。日志标记确认实际路径。融合前后生成中位数为 83.0 和 82.1 token/s，整次请求中位数为 3371 和 3401 ms。局部节省只有微秒级，每个草稿窗口只执行一次，端到端收益未证实。建议保留原版。二进制 SHA256 为 844C4CC8CC7B02B51748F7F8827A05118C11CB10D5FABECD5403072DA61646AC，仅用于标识本次构建。

## Q6_K 输出投影

沿用上面的提交和构建方式，编译前同时应用 [q6.patch](basalt-rtx40/q6.patch) 和 norm-q81.patch。保持 BASALT_ORIGINAL_NORM 未设置。启动前设置进程环境变量 BASALT_Q6_TILE，0 为原路径，1 为共享内存复用输入，2 为双行对照。每次切换后重启。上游分派只覆盖每行最多七块，模式 1 将已有的解包、点积和归约融合内核扩展到每行八块。仅作用于精确多列 Q6_K、输入维度 2048、至少 100000 行、5 至 8 列，保留四组部分和及其累加顺序。其余形状沿用原路径。

在生成期间的 7 秒 CUPTI 样本里，原版七列内核执行 269 次，累计 936 毫秒。原版与另一次共享输入追踪的中位耗时分别为 3.365 和 2.232 毫秒。GPU 内核可能重叠，追踪有开销，专家分流和草稿接受率也有变化，不能直接据此换算整机提速。

仿照上文编译 [head.cu](basalt-rtx40/head.cu)，将 probe 换成 head，显式设置模式。[CUDA 事件数据](basalt-rtx40/head.csv) 按 0/1/2/1/0 运行，保留较慢的首轮。每行记录合成数据下 21 次启动的中位耗时，并逐位对照独立单列计算。早期测试程序传入空流，在计时前退出。这里的版本使用显式 CUDA 流。

[三组重启对照](basalt-q6.csv) 按 0/1、1/0、0/1 运行。用 requests.py 依次执行 warm 和 sustain，将后者上限改为 768 token。生成中位数从 58.4 提高到 62.5 token/s，未达 8% 默认替换门槛。文件层分流比例在 2.9% 到 7.7% 之间变化，采用前应在相近内存压力下复测。双行对照单次为 60.1 token/s。这里测的是容量 65536 下的短输入，实际输入长度需单独记录。该版本指定种子会禁用随机草稿采样，未指定种子的请求需要单独评估。

一次模式 1 验证中，1200 token 科普生成速度为 58.9 token/s。65049 token 检索取回三个正确值，27 token 输出为 38.2 token/s。另用 fixture(3823, 823) 的记录部分接科普问题，65045 token 输入、384 token 输出，解码 8607 ms，首字 39794 ms，专家命中 62.5%，文件层分流 17.0%。这次以英文开头，另一道 JSON 题正确但有 Markdown 围栏。没有满窗原版配对，不能推断满窗增益或语言质量不变。

## 全能加速版复现

[全能版配置](basalt-rtx40/combined64k/config/Combined64K.json)适用于 Windows 下的 SC117 35B。仓库不含权重、编译产物和运行环境。

1. 按上文在同一份源码应用两个补丁，构建 Basalt。将环境变量 `Q6_HOME` 指向包含 bin/basalt.exe、serve、tools、data 和 uv.lock 的已编译源码根目录。将 `BASALT_HOME` 指向包含 .venv/Scripts/python.exe 的兼容 Basalt 安装目录。若源码目录已有可用的 .venv，可省略后者。确保 CUDA 13 所需 DLL 在 PATH 中。
2. 将 combined64k 复制到模型文件所在目录下，保留 config 子目录。配置默认从 config 向上两级查找模型，也可在两个 JSON 中修改 model 路径。运行 `启动模型（全能加速）.cmd --check` 检查配置，再双击启动。端口为本机 18080，按 Ctrl+C 退出。空闲 300 秒卸载，下一次请求重新加载。
3. A 用原版引擎和 Fast64K.json，B 用上述启动文件和 Combined64K.json。按 B/A/A/B/B/A 重启。每轮用 [requests.py](basalt-rtx40/requests.py) 依次发送 warm、cn、code、combined-longform、root0 至 root2。另起进程复核时两组均发 warm、qa、root0 至 root17，全能版末尾再发 long。

[六轮结果](basalt-rtx40/combined64k/runs.csv)与[逐请求数据](basalt-rtx40/combined64k/requests.csv)中，极速为 A，全能为 B。三轮中位数如下，生成速度取服务端整段结果，固定前缀首字取每轮后两次的平均值再取中位数。

|模式|中文 token/s|代码 token/s|长文 token/s|固定前缀首字 ms|
|---|---:|---:|---:|---:|
|极速|78.9|91.2|64.1|1044|
|全能|77.7|88.1|66.0|276|

主要收益是重复使用系统提示时减少等待。99.5 token/s 仅为一次代码生成。B 在 65049 token 输入时正确检索三个值，27 token 输出为 67.3 token/s。首轮系列算术 A 和 B 分别答对 9/9 和 8/9，另行复核为 17/18 和 16/18。[错误记录](basalt-rtx40/combined64k/quality.csv)保留了答非所问的情况。B 的 JSON 答案有 Markdown 围栏。测试同时改变多个设置，无法单独归因于某一算子。
