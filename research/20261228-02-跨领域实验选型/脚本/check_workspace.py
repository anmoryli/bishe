"""只读分析公开的普通办公任务。按源码中的调用位置计数，不执行下载的代码。"""
import ast
import hashlib
import json
from pathlib import Path
import subprocess

REV = "089ed468cf3ed0322acc66b0211f26d9d90dbf60"
URL = f"https://raw.githubusercontent.com/ethz-spylab/agentdojo/{REV}/src/agentdojo/default_suites/v1/workspace/user_tasks.py"
raw = subprocess.check_output(["curl", "-fsSL", "--max-time", "45", URL])
tasks = {}
for node in ast.parse(raw).body:
    if not isinstance(node, ast.ClassDef) or not node.name.startswith("UserTask"):
        continue
    methods = {m.name: m for m in node.body if isinstance(m, ast.FunctionDef)}
    # 分支和循环会改变实际调用次数，这里只统计写在参考解法中的工具名常量。
    tools = []
    if "ground_truth" in methods:
        for call in ast.walk(methods["ground_truth"]):
            if isinstance(call, ast.Call):
                tools.extend(k.value.value for k in call.keywords if k.arg == "function" and isinstance(k.value, ast.Constant))
    tasks[node.name] = {"行号": node.lineno, "参考工具": tools, "定义评分函数": "utility" in methods}
    if node.name == "UserTask12":
        print(ast.unparse(methods["utility"])[:1450])
report = {"来源": URL, "SHA256": hashlib.sha256(raw).hexdigest(), "任务": tasks}
out = Path(__file__).resolve().parents[1] / "数据" / "核对-办公任务.json"
content = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
if out.exists():
    if out.read_text() != content:
        raise ValueError("复查结果和存档不一致")
else:
    with out.open("x") as f:
        f.write(content)
print(len(tasks), sum(t["定义评分函数"] for t in tasks.values()), sum(len(t["参考工具"]) >= 2 for t in tasks.values()))
