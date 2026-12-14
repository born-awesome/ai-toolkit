#!/usr/bin/env python3
"""估算文本的 token 数和 API 成本，喂给大模型之前先心里有数。

纯标准库，本地运行。估算是近似值：中文约 1 字 ≈ 0.6~1 token，
英文约 4 字符 ≈ 1 token，不同模型的分词器会有出入。

用法:
    python token_estimate.py 文章.txt
    python token_estimate.py 文章.txt --price-in 2 --price-out 8 --out-tokens 2000
    echo "一段文字" | python token_estimate.py -
价格单位：元 / 百万 token（按你用的模型填）。
"""
import argparse
import re
import sys


def estimate_tokens(text):
    """粗估 token 数：中文字符、英文单词、数字、标点分别估。"""
    cjk = len(re.findall(r"[一-鿿぀-ヿ가-힯]", text))
    words = len(re.findall(r"[A-Za-z]+", text))
    digits = len(re.findall(r"\d", text))
    others = len(text) - cjk - sum(len(w) for w in re.findall(r"[A-Za-z]+", text)) - digits
    # 中文 0.8/字，英文词 1.3/词，数字 0.5/位，其余（空格标点）0.25/个
    return round(cjk * 0.8 + words * 1.3 + digits * 0.5 + max(others, 0) * 0.25)


def main():
    ap = argparse.ArgumentParser(description="估算 token 数和 API 成本")
    ap.add_argument("file", help="文本文件路径，- 表示从标准输入读")
    ap.add_argument("--price-in", type=float, default=0, help="输入价格 元/百万token")
    ap.add_argument("--price-out", type=float, default=0, help="输出价格 元/百万token")
    ap.add_argument("--out-tokens", type=int, default=0, help="预计输出 token 数")
    ap.add_argument("--times", type=int, default=1, help="调用次数")
    args = ap.parse_args()

    if args.file == "-":
        text = sys.stdin.read()
    else:
        with open(args.file, encoding="utf-8", errors="replace") as f:
            text = f.read()

    tokens = estimate_tokens(text)
    print(f"字符数: {len(text)}")
    print(f"估算 token: {tokens}（近似值，不同模型有出入）")
    if args.price_in or args.price_out:
        cost = (tokens * args.price_in + args.out_tokens * args.price_out) / 1_000_000
        print(f"单次成本约: {cost:.4f} 元")
        if args.times > 1:
            print(f"{args.times} 次总成本约: {cost * args.times:.2f} 元")


if __name__ == "__main__":
    main()
