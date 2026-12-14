#!/usr/bin/env python3
"""一键生成 Agent 技能（Skill）文件夹骨架。

现在主流 AI 编程工具都支持给 Agent 装技能：一个文件夹加一份
SKILL.md 说明书。这个工具帮你把骨架搭好，你只填内容。
纯标准库，本地运行。

用法:
    python skill_scaffold.py 视频剪辑 --desc "按台词切分视频片段并合并"
    python skill_scaffold.py my-skill --desc "What it does" --out skills/
"""
import argparse
import os
import re

TEMPLATE = """---
name: {name}
description: {desc}
---

# {title}

## 什么时候用
<!-- 写清触发场景：用户说什么话、做什么事时启用这个技能 -->

## 步骤
1. <!-- 第一步做什么，先检查什么 -->
2. <!-- 第二步 -->
3. <!-- 交付前怎么验证结果 -->

## 注意事项
- <!-- 容易踩的坑 -->
- <!-- 不能做的事（删除、付款、对外发送等先确认） -->

## 示例
<!-- 给一个完整的输入 → 输出例子 -->
"""


def slugify(name):
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return slug or "my-skill"


def scaffold(name, desc, out="."):
    slug = slugify(name)
    folder = os.path.join(out, slug)
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, "SKILL.md")
    if os.path.exists(path):
        raise FileExistsError(f"{path} 已存在，不覆盖")
    with open(path, "w", encoding="utf-8") as f:
        f.write(TEMPLATE.format(name=slug, desc=desc, title=name))
    return path


def main():
    ap = argparse.ArgumentParser(description="生成 Agent 技能骨架")
    ap.add_argument("name", help="技能名（英文自动转小写连字符）")
    ap.add_argument("--desc", required=True, help="一句话说明这个技能干什么")
    ap.add_argument("--out", default=".", help="输出目录")
    args = ap.parse_args()
    path = scaffold(args.name, args.desc, args.out)
    print(f"已生成 {path}，打开把注释处填上就能用")


if __name__ == "__main__":
    main()
