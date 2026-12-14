#!/usr/bin/env python3
"""批量调用大模型 API：CSV 里一列问题，逐行问、逐行存结果。

兼容 OpenAI 格式的接口（OpenAI、DeepSeek、通义、Kimi、本地 Ollama 等
都支持）。断点续跑：中途断了重跑，已完成的行自动跳过。
API 密钥只从环境变量读，绝不写进文件。纯标准库。

用法:
    set LLM_API_KEY=你的密钥        (Windows) / export LLM_API_KEY=... (Mac/Linux)
    python llm_batch.py questions.csv --base-url https://api.deepseek.com/v1 --model deepseek-chat
CSV 格式: 第一行表头，必须有 prompt 列；结果写回同一文件新增 result 列。
"""
import argparse
import csv
import json
import os
import sys
import time
import urllib.request


def call_llm(base_url, api_key, model, prompt, timeout=120):
    """调用 OpenAI 兼容的 chat/completions，返回回复文本。"""
    body = json.dumps({
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
    }).encode("utf-8")
    req = urllib.request.Request(
        base_url.rstrip("/") + "/chat/completions", data=body,
        headers={"Content-Type": "application/json",
                 "Authorization": f"Bearer {api_key}"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return data["choices"][0]["message"]["content"]


def run(csv_path, base_url, api_key, model, delay=0.5, retries=2):
    with open(csv_path, newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    if not rows or "prompt" not in rows[0]:
        raise ValueError("CSV 必须有 prompt 列")
    done = 0
    for i, row in enumerate(rows, 1):
        if row.get("result"):
            continue
        last_err = None
        for attempt in range(retries + 1):
            try:
                row["result"] = call_llm(base_url, api_key, model, row["prompt"])
                last_err = None
                break
            except Exception as e:  # 网络/接口错误重试
                last_err = e
                time.sleep(2 * (attempt + 1))
        if last_err:
            row["result"] = f"[失败: {last_err}]"
        done += 1
        print(f"{i}/{len(rows)} 完成")
        # 每行落盘，断了不丢
        fieldnames = list(rows[0].keys())
        if "result" not in fieldnames:
            fieldnames.append("result")
        with open(csv_path, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=fieldnames)
            w.writeheader()
            w.writerows(rows)
        time.sleep(delay)
    return done


def main():
    ap = argparse.ArgumentParser(description="批量调用大模型 API")
    ap.add_argument("csv", help="CSV 文件（需有 prompt 列）")
    ap.add_argument("--base-url", default="https://api.openai.com/v1")
    ap.add_argument("--model", required=True, help="模型名")
    ap.add_argument("--delay", type=float, default=0.5, help="每行间隔秒数")
    args = ap.parse_args()
    api_key = os.environ.get("LLM_API_KEY", "")
    if not api_key:
        print("请先设置环境变量 LLM_API_KEY", file=sys.stderr)
        sys.exit(1)
    n = run(args.csv, args.base_url, api_key, args.model, args.delay)
    print(f"本次处理 {n} 行，结果已写回 {args.csv}")


if __name__ == "__main__":
    main()
