#!/usr/bin/env python3
"""把长文本切成小块，方便喂给大模型 / 做 RAG 知识库。

按段落和句子边界切，不硬生生截断一句话；块之间可带重叠，
避免上下文在切口处断掉。纯标准库，本地运行。

用法:
    python text_chunker.py 小说.txt --size 1000 --overlap 100 --out chunks/
    python text_chunker.py 小说.txt --size 500          # 只看切几块，不写文件
"""
import argparse
import os
import re


def split_sentences(text):
    """按段落再按句末标点切句，保留标点。"""
    parts = []
    for para in re.split(r"\n\s*\n", text):
        para = para.strip()
        if not para:
            continue
        for s in re.split(r"(?<=[。！？!?…])\s*", para):
            s = s.strip()
            if s:
                parts.append(s)
    return parts


def chunk_text(text, size=1000, overlap=100):
    """把文本切成每块约 size 字符，块间重叠 overlap 字符。"""
    sentences = split_sentences(text)
    chunks, cur = [], ""
    for s in sentences:
        if len(s) > size:  # 超长单句硬切
            if cur:
                chunks.append(cur)
                cur = ""
            for i in range(0, len(s), size):
                chunks.append(s[i:i + size])
            continue
        if len(cur) + len(s) > size and cur:
            chunks.append(cur)
            cur = cur[-overlap:] + s if overlap else s
        else:
            cur += s
    if cur:
        chunks.append(cur)
    return chunks


def main():
    ap = argparse.ArgumentParser(description="长文本切块（喂大模型 / RAG）")
    ap.add_argument("file", help="文本文件路径")
    ap.add_argument("--size", type=int, default=1000, help="每块字符数（默认 1000）")
    ap.add_argument("--overlap", type=int, default=100, help="块间重叠字符数（默认 100）")
    ap.add_argument("--out", help="输出目录，不填则只打印统计")
    args = ap.parse_args()

    with open(args.file, encoding="utf-8", errors="replace") as f:
        text = f.read()
    chunks = chunk_text(text, args.size, args.overlap)
    print(f"原文 {len(text)} 字符，切成 {len(chunks)} 块"
          f"（每块约 {args.size} 字符，重叠 {args.overlap}）")
    if args.out:
        os.makedirs(args.out, exist_ok=True)
        for i, c in enumerate(chunks, 1):
            with open(os.path.join(args.out, f"chunk_{i:04d}.txt"),
                      "w", encoding="utf-8") as f:
                f.write(c)
        print(f"已写入 {args.out}/chunk_0001.txt … chunk_{len(chunks):04d}.txt")


if __name__ == "__main__":
    main()
