"""核对官方三个数据包。只读取训练任务，输出汇总和一条样例。"""
import hashlib
import io
import json
import subprocess
import zipfile
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = "https://github.com/alfworld/alfworld/releases/download/"
PACKS = {
    "0.2.2/seq2seq_data": "6f6159a668648443c29151053dd3ec05b51123a44f3f4ace019a5d699fe10b06",
    "0.2.2/json_2.1.1_json": "25171f16e20ad7b048c47275c45b0babf3aa1cbab29cec97387922350a9844bc",
    "0.4.2/json_2.1.3_tw-pddl": "5df77ea759f2211a4106082839ddbbb790f1ba4e7d097ed732cf453f72aa36cf",
}
SAMPLE = "pick_clean_then_place_in_recep-Bowl-None-Fridge-21/trial_T20190909_014336_206275"


def fetch(name):
    # 校验版本，确保三份文件都来自清单中记录的发布包。
    print("读取", name, flush=True)
    data = subprocess.check_output(["curl", "-fsSL", "--retry", "2", "--max-time", "180", BASE + name + ".zip"])
    if hashlib.sha256(data).hexdigest() != PACKS[name]:
        raise ValueError("数据包校验失败：" + name)
    return zipfile.ZipFile(io.BytesIO(data))


def inspect(seq, meta, game):
    result = {"数据包": PACKS, "训练轨迹": {}}
    for i in range(1, 7):
        rows = json.loads(seq.read(f"seq2seq_data/tw_alfred_seq2seq_train_task{i}_hc.json"))["data"]
        counts = Counter()
        matched = set()
        for row in rows:
            # 按来源关联，两个序列的动作编号无需相同。
            key = row["g"]
            folder = "json_2.1.1/train/" + key + "/"
            if folder + "traj_data.json" not in meta.NameToInfo or folder + "game.tw-pddl" not in game.NameToInfo:
                counts["缺文件"] += 1
                continue
            matched.add(key)
            t = json.loads(meta.read(folder + "traj_data.json"))
            g = json.loads(game.read(folder + "game.tw-pddl"))
            actions = [step["action"] for step in row["steps"]]
            walk = g["walkthrough"]
            counts["已关联"] += 1
            counts["可解标记"] += int(bool(g["solvable"]))
            counts["有参考动作"] += int(bool(walk))
            counts["动作序列完全相同"] += int(actions == walk)
            # 每条轨迹每类动作最多计一次。这里只看命令是否出现，不推断执行效果。
            for verb in ("clean", "heat", "cool"):
                positions = [j for j,a in enumerate(actions) if a.startswith(verb + " ")]
                if positions:
                    counts[verb] += 1
                    counts[verb + "前一步为移动"] += int(any(j and actions[j-1].startswith("go to ") for j in positions))
            if key == SAMPLE:
                result["样例"] = {"来源": key, "目标": row["task"], "参数": t["pddl_params"],
                    "高层计划": [x["discrete_action"]["action"] for x in t["plan"]["high_pddl"]],
                    "文本训练动作": actions, "参考动作": walk, "游戏字段": list(g),
                    "训练步骤字段": list(row["steps"][0]), "观察包含历史分隔符": "[SEP]" in row["steps"][-1]["obs"]}
        result["训练轨迹"][i] = {"记录数": len(rows), "唯一来源": len({x["g"] for x in rows}),
            "已关联来源": len(matched), **counts}
    return result


if __name__ == "__main__":
    report = inspect(*(fetch(name) for name in PACKS))
    output = ROOT / "数据" / "核对-官方训练轨迹.json"
    # 每次复核只比对，保留第一次的统计结果。
    content = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if output.exists():
        if output.read_text(encoding="utf-8") != content:
            raise ValueError("统计结果与存档不一致")
    else:
        with output.open("x", encoding="utf-8") as f:
            f.write(content)
    print(content)

