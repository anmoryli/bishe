"""只复算教材中的假设数据。用 Python 标准库，结果写到新的运行目录。"""
import json
import random
from itertools import product
from math import comb
from pathlib import Path
from statistics import mean

SEED = 20261228
REPEATS = 10000


def exact_p(wins, losses):
    # 两种选法结果相同的任务不提供方向信息。平局时双侧概率最多为 1。
    n = wins + losses
    return min(1.0, 2 * sum(comb(n, k) for k in range(min(wins, losses) + 1)) / 2**n)


def interval(differences):
    # 每次抽整项任务，保留该任务两种选法之间的差值。
    rng = random.Random(SEED)
    n = len(differences)
    samples = sorted(sum(rng.choices(differences, k=n)) / n for _ in range(REPEATS))
    return [samples[249], samples[9749]]


def credit(y0, a, b, ab, revised):
    # 甲先加、乙先加各算一遍。最后一次回复的改动单独计分。
    ma, mb = ab - b, ab - a
    return {"移除甲的损失": ma, "移除乙的损失": mb,
            "甲的份额": (a - y0 + ma) / 2, "乙的份额": (b - y0 + mb) / 2,
            "交互项": ab - a - b + y0, "调整收益": revised - ab,
            "严格互补": (y0, a, b, ab) == (0, 0, 0, 1)}


def sensitivity(a1, a2, b1, b2):
    # 两条建议各重复两次，跨建议有四种配对，同一建议有两种配对。
    cross = mean(int(x != y) for x in (a1, a2) for y in (b1, b2))
    same = mean([int(a1 != a2), int(b1 != b2)])
    return cross, same, cross - same


def verify():
    for base, a, b, ab, revised in product((0, 1), repeat=5):
        c = credit(base, a, b, ab, revised)
        assert c["甲的份额"] + c["乙的份额"] == ab - base
        assert c["甲的份额"] == credit(base, b, a, ab, revised)["乙的份额"]
        assert c["调整收益"] + ab == revised
        assert c["严格互补"] == (base + a + b == 0 and ab == 1)
    assert exact_p(0, 0) == exact_p(7, 7) == 1
    assert abs(exact_p(20, 5) - 0.004077315330505371) < 1e-12
    assert interval([0, 0]) == [0, 0]
    assert sensitivity(1, 1, 0, 0) == (1, 0, 1)
    assert sensitivity(1, 0, 1, 0) == (0.5, 1, -0.5)
    # 穷举独立重复的所有结果，核对扣除波动后的期望。
    for p, q in product((0, 0.25, 0.5, 1), repeat=2):
        expectation = 0
        for bits in product((0, 1), repeat=4):
            weight = 1
            for bit, prob in zip(bits, (p, p, q, q)):
                weight *= prob if bit else 1 - prob
            expectation += weight * sensitivity(*bits)[2]
        assert abs(expectation - (p - q)**2) < 1e-12


def main():
    verify()
    # 下列例子彼此独立。每个数字都是人为设定，未调用环境或模型。
    pairs = [(1, 1)] * 35 + [(0, 1)] * 20 + [(1, 0)] * 5 + [(0, 0)] * 40
    d = [b - a for a, b in pairs]
    cases = {"互补": [0,0,0,1,1], "重复": [0,1,1,1,1], "甲独立": [0,1,0,1,1],
             "乙干扰": [0,1,0,0,1], "原本成功": [1,1,1,1,1], "阻止退步": [1,0,0,1,1]}
    result = {"来源": "教学假设数据", "种子": SEED, "重采样次数": REPEATS,
              "配对": {"随机成功率": mean(a for a, b in pairs), "相似成功率": mean(b for a, b in pairs),
                     "翻转率": mean(map(abs, d)), "净提升": mean(d), "区间": interval(d),
                     "双侧精确概率": exact_p(d.count(1), d.count(-1))},
              "替换": {"两条建议成功率": [0.8, 0.4], "跨建议翻转": 0.8*0.6+0.2*0.4,
                     "同建议翻转": round(0.8*0.2+0.4*0.6, 8), "额外翻转": round((0.8-0.4)**2, 8)},
              "五次回放": {k: {"输入": v, **credit(*v)} for k, v in cases.items()}}
    root = Path(__file__).resolve().parents[1]
    index = max([int(x.name[4:]) for x in root.glob("run-[0-9]*")], default=0) + 1
    folder = root / f"run-{index:03d}"
    folder.mkdir()
    with (folder / "复算-教学示例.json").open("x", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print(folder.name, result["配对"])


if __name__ == "__main__":
    main()
