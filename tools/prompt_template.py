#!/usr/bin/env python3
"""提示词模板渲染：模板里写 {{变量}}，运行时填值。

把常用提示词存成模板文件，每次换个主题/人物/产品就能复用，
不用每次手改一大段。纯标准库，本地运行。

用法:
    python prompt_template.py 模板.txt --var 主题=减肥 --var 风格=幽默
    python prompt_template.py 模板.txt --vars vars.json
    python prompt_template.py 模板.txt --list        # 看模板里有哪些变量
"""
import argparse
import json
import re
import sys

PATTERN = re.compile(r"\{\{\s*([^{}]+?)\s*\}\}")


def list_vars(template):
    seen = []
    for name in PATTERN.findall(template):
        if name not in seen:
            seen.append(name)
    return seen


def render(template, values):
    missing = [v for v in list_vars(template) if v not in values]
    if missing:
        raise KeyError("缺少变量: " + "、".join(missing))
    return PATTERN.sub(lambda m: str(values[m.group(1).strip()]), template)


def main():
    ap = argparse.ArgumentParser(description="提示词模板渲染")
    ap.add_argument("file", help="模板文件路径")
    ap.add_argument("--var", action="append", default=[],
                    help="变量赋值，如 --var 主题=减肥，可多次")
    ap.add_argument("--vars", help="JSON 文件，里面是变量字典")
    ap.add_argument("--list", action="store_true", help="只列出模板变量")
    args = ap.parse_args()

    with open(args.file, encoding="utf-8") as f:
        template = f.read()
    if args.list:
        print("模板变量:", "、".join(list_vars(template)) or "（无）")
        return
    values = {}
    if args.vars:
        with open(args.vars, encoding="utf-8") as f:
            values.update(json.load(f))
    for item in args.var:
        if "=" not in item:
            print(f"变量格式不对: {item}（应为 名字=值）", file=sys.stderr)
            sys.exit(1)
        k, v = item.split("=", 1)
        values[k.strip()] = v
    try:
        print(render(template, values))
    except KeyError as e:
        print(f"失败: {e.args[0]}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
