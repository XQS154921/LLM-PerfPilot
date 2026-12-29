"""Emit one synthetic request as JSON. No network access."""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "skills/llm-perfpilot/scripts"))
from context_probe import fixture

cn = "请用中文详细解释为什么天空是蓝色的，并给出三个生活中的光学现象。"
cases = {
    "warm": ("What is 3+4? Answer with one digit.", 16, 0),
    "cn": (cn, 256, 0.75),
    "code": ("请用Python实现一个带超时过期的线程安全LRU缓存，并给出完整测试用例。", 256, 0.75),
    "repeat": (cn + "再解释日落。", 256, 0.75),
    "qa": ("计算 37*29，并将北京和东京中日本的首都填入 city。只输出 JSON，键为 product 和 city。", 80, 0),
    "sustain": ("请详细解释光学、电磁学和量子物理的联系，写一篇三千字以上的中文科普文章，举出十个具体实例。", 1200, 0.75),
    "long": (fixture(3823, 823)[0], 128, 0),
}
cases["combined-longform"] = (cases["sustain"][0], 512, 0.75)
for turn in range(18):
    cases[f"root{turn}"] = (f"{turn + 20} times 11? Reply only with the result.", 16, 0)


def request(key):
    text, limit, temp = cases[key]
    messages = []
    if key.startswith("root"):
        records = fixture(82, 47)[0].split("Return only")[0]
        messages.append(dict(role="system", content="Answer concisely. Background records for reference only:\n" + records))
    messages.append(dict(role="user", content=text))
    return dict(model="qwen4-35b", messages=messages, seed=823, temperature=temp,
                max_tokens=limit, stream=True, stream_options=dict(include_usage=True),
                chat_template_kwargs=dict(enable_thinking=False))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", choices=cases)
    print(json.dumps(request(parser.parse_args().case)))
