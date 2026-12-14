#!/usr/bin/env python3
"""把一个项目文件夹打包成一份 Markdown，整份喂给 AI 看代码。

自动跳过 .git、图片、压缩包等二进制和超大文件，按 token 预算
从小文件开始装，装不下的列清单说明。纯标准库，本地运行。

用法:
    python context_pack.py ./my-project --budget 30000 --out context.md
    python context_pack.py ./my-project --ext .py,.md
"""
import argparse
import os

SKIP_DIRS = {".git", "__pycache__", "node_modules", ".venv", "venv", "dist", "build"}
TEXT_EXTS = {".py", ".js", ".ts", ".tsx", ".jsx", ".md", ".txt", ".json",
             ".yaml", ".yml", ".toml", ".ini", ".cfg", ".html", ".css",
             ".sh", ".bat", ".sql", ".go", ".rs", ".java", ".c", ".cpp", ".h"}


def collect(root, exts=None, max_file_kb=200):
    """收集可打包的文本文件，返回 [(相对路径, 内容)]，按大小升序。"""
    exts = exts or TEXT_EXTS
    found = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for name in filenames:
            if os.path.splitext(name)[1].lower() not in exts:
                continue
            path = os.path.join(dirpath, name)
            if os.path.getsize(path) > max_file_kb * 1024:
                continue
            try:
                with open(path, encoding="utf-8") as f:
                    content = f.read()
            except (UnicodeDecodeError, OSError):
                continue
            found.append((os.path.relpath(path, root), content))
    return sorted(found, key=lambda x: len(x[1]))


def pack(root, budget_chars=120000, exts=None):
    """在字符预算内打包，返回 (markdown, 已装文件, 未装文件)。"""
    files = collect(root, exts)
    parts = [f"# 项目上下文: {os.path.basename(os.path.abspath(root))}\n"]
    used, included, skipped = len(parts[0]), [], []
    for rel, content in files:
        block = f"\n## {rel}\n\n```\n{content}\n```\n"
        if used + len(block) > budget_chars:
            skipped.append(rel)
            continue
        parts.append(block)
        used += len(block)
        included.append(rel)
    if skipped:
        parts.append("\n## 未装入（超预算）\n" + "\n".join(f"- {s}" for s in skipped))
    return "".join(parts), included, skipped


def main():
    ap = argparse.ArgumentParser(description="项目打包成 AI 上下文")
    ap.add_argument("root", help="项目文件夹")
    ap.add_argument("--budget", type=int, default=30000,
                    help="token 预算（粗估 1 token≈4 字符，默认 30000）")
    ap.add_argument("--ext", help="只要这些扩展名，如 .py,.md")
    ap.add_argument("--out", default="context.md", help="输出文件")
    args = ap.parse_args()
    exts = {e if e.startswith(".") else "." + e
            for e in args.ext.split(",")} if args.ext else None
    md, included, skipped = pack(args.root, args.budget * 4, exts)
    with open(args.out, "w", encoding="utf-8") as f:
        f.write(md)
    print(f"装入 {len(included)} 个文件，跳过 {len(skipped)} 个，"
          f"输出 {args.out}（{len(md)} 字符）")


if __name__ == "__main__":
    main()
