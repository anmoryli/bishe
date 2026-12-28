"""复查缺少目标动作的训练记录，统计长度和末尾动作。"""
from collections import Counter
import json
from check_sources import fetch, ROOT

with fetch("0.2.2/seq2seq_data") as z:
    results = {}
    for i, verb in enumerate(("clean", "heat", "cool"), 3):
        rows = json.loads(z.read(f"seq2seq_data/tw_alfred_seq2seq_train_task{i}_hc.json"))["data"]
        # 判断整条轨迹是否出现过目标动作，观察文本中提到的目标不算。
        missed = [r for r in rows if not any(s["action"].startswith(verb + " ") for s in r["steps"])]
        results[verb] = {
            "条数": len(missed),
            "轨迹长度分布": Counter(len(r["steps"]) for r in missed),
            "末尾命令分布": Counter(r["steps"][-1]["action"].split()[0] for r in missed),
            "首例": missed[0]["g"],
            "最后四步": [s["action"] for s in missed[0]["steps"][-4:]],
        }

path = ROOT / "数据" / "核对-缺少目标动作.json"
text = json.dumps(results, ensure_ascii=False, indent=2) + "\n"
if path.exists():
    if path.read_text(encoding="utf-8") != text:
        raise ValueError("统计结果与存档不一致")
else:
    with path.open("x", encoding="utf-8") as f:
        f.write(text)
print(text)
