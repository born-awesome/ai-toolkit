#!/usr/bin/env python3
"""给 AI Agent 用的本地长期记忆本：记、搜、列、删。

记忆存在一个 JSONL 文件里，一行一条，带标签和时间。
不用数据库不用联网，拷走文件记忆就跟着走。纯标准库。

用法:
    python agent_memory.py add "用户喜欢短句回复" --tags 偏好,风格
    python agent_memory.py search 短句
    python agent_memory.py list --tag 偏好
    python agent_memory.py export --out memory.md
"""
import argparse
import json
import os
import time

DEFAULT_FILE = os.environ.get("AGENT_MEMORY_FILE", "agent_memory.jsonl")


def load(path=DEFAULT_FILE):
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def add(text, tags=None, path=DEFAULT_FILE):
    entry = {"id": int(time.time() * 1000), "text": text,
             "tags": tags or [], "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    return entry


def search(keyword, path=DEFAULT_FILE):
    kw = keyword.lower()
    return [e for e in load(path)
            if kw in e["text"].lower()
            or any(kw in t.lower() for t in e.get("tags", []))]


def main():
    ap = argparse.ArgumentParser(description="Agent 本地记忆本")
    ap.add_argument("--file", default=DEFAULT_FILE, help="记忆文件路径")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("add"); p.add_argument("text")
    p.add_argument("--tags", default="", help="逗号分隔的标签")
    p = sub.add_parser("search"); p.add_argument("keyword")
    p = sub.add_parser("list"); p.add_argument("--tag", default="")
    p = sub.add_parser("export"); p.add_argument("--out", default="memory.md")
    args = ap.parse_args()

    if args.cmd == "add":
        e = add(args.text, [t for t in args.tags.split(",") if t], args.file)
        print(f"已记住 #{e['id']}: {e['text']}")
    elif args.cmd == "search":
        hits = search(args.keyword, args.file)
        for e in hits:
            print(f"[{e['time']}] {e['text']}  标签:{','.join(e['tags'])}")
        print(f"共 {len(hits)} 条")
    elif args.cmd == "list":
        entries = load(args.file)
        if args.tag:
            entries = [e for e in entries if args.tag in e.get("tags", [])]
        for e in entries:
            print(f"[{e['time']}] {e['text']}  标签:{','.join(e['tags'])}")
        print(f"共 {len(entries)} 条")
    elif args.cmd == "export":
        lines = ["# Agent 记忆\n"]
        for e in load(args.file):
            lines.append(f"- [{e['time']}] {e['text']}"
                         + (f"（{','.join(e['tags'])}）" if e["tags"] else ""))
        with open(args.out, "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
        print(f"已导出 {args.out}")


if __name__ == "__main__":
    main()
