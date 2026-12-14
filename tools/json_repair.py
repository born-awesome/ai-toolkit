#!/usr/bin/env python3
"""从大模型输出里提取并修复 JSON。

模型经常把 JSON 包在 ```json 代码块里、前后加废话、尾巴留逗号，
直接 json.loads 就报错。这个工具帮你把真正的 JSON 抠出来、修好、
格式化输出。纯标准库，本地运行。

用法:
    python json_repair.py 模型输出.txt
    python json_repair.py 模型输出.txt --out result.json
    echo '好的，结果是 {"a": 1,}' | python json_repair.py -
"""
import argparse
import json
import re
import sys


def extract_json(text):
    """从一段文本里找出第一个完整的 JSON 对象或数组并解析。"""
    # 先剥掉 markdown 代码块标记
    text = re.sub(r"```(?:json)?", "", text)
    starts = [i for i, ch in enumerate(text) if ch in "{["]
    decoder = json.JSONDecoder()
    for i in starts:
        snippet = text[i:]
        try:
            obj, _ = decoder.raw_decode(snippet)
            return obj
        except json.JSONDecodeError:
            pass
        # 修尾逗号再试
        fixed = re.sub(r",\s*([}\]])", r"\1", snippet)
        try:
            obj, _ = decoder.raw_decode(fixed)
            return obj
        except json.JSONDecodeError:
            continue
    raise ValueError("没找到能解析的 JSON")


def main():
    ap = argparse.ArgumentParser(description="提取并修复大模型输出的 JSON")
    ap.add_argument("file", help="文本文件路径，- 表示从标准输入读")
    ap.add_argument("--out", help="输出文件，不填则打印到屏幕")
    ap.add_argument("--compact", action="store_true", help="压缩成一行输出")
    args = ap.parse_args()

    text = sys.stdin.read() if args.file == "-" else open(
        args.file, encoding="utf-8", errors="replace").read()
    try:
        obj = extract_json(text)
    except ValueError as e:
        print(f"失败: {e}", file=sys.stderr)
        sys.exit(1)
    out = json.dumps(obj, ensure_ascii=False,
                     indent=None if args.compact else 2)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(out + "\n")
        print(f"已写入 {args.out}")
    else:
        print(out)


if __name__ == "__main__":
    main()
