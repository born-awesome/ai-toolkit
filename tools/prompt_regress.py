#!/usr/bin/env python3
"""提示词回归测试：改提示词之前，先跑一遍固定用例，别把原来好用的输出改坏。

用例文件是 JSONL，一行一个用例：
  {"name": "问候", "prompt": "用一句话打招呼",
   "expect_contains": ["你好"], "expect_not_contains": ["抱歉"],
   "expect_regex": "^.{1,50}$", "expect_json_keys": ["title"]}

两种跑法：
  1. 在线：调 OpenAI 兼容接口（密钥只读环境变量 LLM_API_KEY）
     python tools/prompt_regress.py cases.jsonl --base-url https://api.deepseek.com/v1 --model deepseek-chat
  2. 离线回放：拿之前存下来的模型输出逐条核对，不联网、不花钱
     python tools/prompt_regress.py cases.jsonl --responses outputs.jsonl
     outputs.jsonl 一行一条 {"name": "问候", "output": "你好，今天过得怎么样？"}

加 --baseline baseline.json 把本次结果和上次存的基线对比，
新失败的用例会单独标出来；--save-baseline 把本次结果存成新基线。
退出码：全部通过 0，有失败 1，方便挂到脚本/CI 里。
纯标准库，本地运行。
"""
import argparse
import json
import os
import re
import sys
import urllib.request


def load_jsonl(path):
    rows = []
    with open(path, encoding="utf-8") as f:
        for i, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError as e:
                raise SystemExit(f"{path} 第 {i} 行不是合法 JSON: {e}")
    return rows


def check_case(case, output):
    """返回失败原因列表，空列表 = 通过。"""
    reasons = []
    if output is None:
        return ["没有拿到输出"]
    for s in case.get("expect_contains", []):
        if s not in output:
            reasons.append(f"缺少应包含的文字: {s!r}")
    for s in case.get("expect_not_contains", []):
        if s in output:
            reasons.append(f"出现了不该有的文字: {s!r}")
    pattern = case.get("expect_regex")
    if pattern and not re.search(pattern, output, re.S):
        reasons.append(f"不符合正则: {pattern}")
    keys = case.get("expect_json_keys", [])
    if keys:
        try:
            obj = json.loads(output)
        except json.JSONDecodeError:
            reasons.append("输出不是合法 JSON")
        else:
            if not isinstance(obj, dict):
                reasons.append("输出 JSON 不是对象")
            else:
                for k in keys:
                    if k not in obj:
                        reasons.append(f"JSON 缺少字段: {k}")
    return reasons


def call_model(base_url, model, prompt, timeout=60):
    key = os.environ.get("LLM_API_KEY", "")
    body = json.dumps({
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0,
    }).encode("utf-8")
    req = urllib.request.Request(
        base_url.rstrip("/") + "/chat/completions",
        data=body,
        headers={"Content-Type": "application/json",
                 "Authorization": f"Bearer {key}"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return data["choices"][0]["message"]["content"]


def run(cases, get_output):
    results = []
    for case in cases:
        name = case.get("name", case.get("prompt", "")[:20])
        try:
            output = get_output(case)
        except Exception as e:  # 接口报错也算该用例失败，不中断整批
            results.append({"name": name, "passed": False,
                            "reasons": [f"调用失败: {e}"], "output": None})
            continue
        reasons = check_case(case, output)
        results.append({"name": name, "passed": not reasons,
                        "reasons": reasons, "output": output})
    return results


def main(argv=None):
    p = argparse.ArgumentParser(description="提示词回归测试")
    p.add_argument("cases", help="用例 JSONL 文件")
    p.add_argument("--responses", help="离线回放：已存的模型输出 JSONL")
    p.add_argument("--base-url", help="OpenAI 兼容接口地址，如 https://api.deepseek.com/v1")
    p.add_argument("--model", help="模型名")
    p.add_argument("--baseline", help="上次基线 JSON，对比出新失败的用例")
    p.add_argument("--save-baseline", help="把本次结果存成基线 JSON")
    args = p.parse_args(argv)

    cases = load_jsonl(args.cases)
    if not cases:
        raise SystemExit("用例文件是空的")

    if args.responses:
        saved = {r["name"]: r.get("output") for r in load_jsonl(args.responses)}
        get_output = lambda case: saved.get(case.get("name"))
    elif args.base_url and args.model:
        get_output = lambda case: call_model(args.base_url, args.model, case["prompt"])
    else:
        raise SystemExit("二选一：--responses 离线回放，或 --base-url + --model 在线跑")

    results = run(cases, get_output)

    baseline = {}
    if args.baseline and os.path.exists(args.baseline):
        with open(args.baseline, encoding="utf-8") as f:
            baseline = {r["name"]: r["passed"] for r in json.load(f)}

    failed = 0
    for r in results:
        mark = "PASS" if r["passed"] else "FAIL"
        extra = ""
        if baseline.get(r["name"]) and not r["passed"]:
            extra = "  ← 新失败（基线里是通过的）"
        print(f"[{mark}] {r['name']}{extra}")
        for reason in r["reasons"]:
            print(f"       {reason}")
        if not r["passed"]:
            failed += 1

    print(f"\n共 {len(results)} 条，通过 {len(results) - failed}，失败 {failed}")

    if args.save_baseline:
        with open(args.save_baseline, "w", encoding="utf-8") as f:
            json.dump([{"name": r["name"], "passed": r["passed"]} for r in results],
                      f, ensure_ascii=False, indent=2)
        print(f"基线已存到 {args.save_baseline}")

    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
