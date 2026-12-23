#!/usr/bin/env python3
"""密钥与隐私扫描：发文件、推仓库、把日志贴给 AI 之前，先扫一遍有没有漏进去的钥匙。

能认出来的（只报位置和种类，绝不把原值打出来）：
  - Telegram bot token、OpenAI 风格 sk- 密钥、GitHub token、AWS Access Key
  - 私钥头（-----BEGIN ... PRIVATE KEY-----）、Bearer 令牌
  - 代码/配置里写死的 api_key / secret / token / password 赋值
加 --pii 还会扫中国大陆手机号和邮箱。

用法：
  python tools/secret_scan.py ./my-project          # 扫文件夹
  python tools/secret_scan.py 日志.txt 配置.json      # 扫单个/多个文件
  python tools/secret_scan.py ./my-project --pii     # 连手机号、邮箱一起扫
  python tools/secret_scan.py 日志.txt --redact-dir 脱敏后/   # 另外写一份打码副本

某一行确认是假的（比如文档里的示例），在该行加上注释 secret-scan: allow 即可跳过。
退出码：没扫到 0，扫到 1，方便挂到脚本/CI 里当门禁。
纯标准库，本地运行，不联网。
"""
import argparse
import os
import re
import sys

# (种类, 正则)；正则只匹配疑似原值本身，报告时一律打码
PATTERNS = [
    ("Telegram bot token", re.compile(r"\b\d{8,10}:[A-Za-z0-9_-]{35}\b")),
    ("OpenAI 风格密钥", re.compile(r"\bsk-(?:proj-)?[A-Za-z0-9_-]{20,}\b")),
    ("GitHub token", re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{36,}\b"
                                  r"|\bgithub_pat_[A-Za-z0-9_]{22,}\b")),
    ("AWS Access Key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("私钥", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----")),
    ("Bearer 令牌", re.compile(r"\bBearer\s+[A-Za-z0-9._-]{20,}\b")),
    ("写死的密钥赋值", re.compile(
        r"(?i)\b(?:api[_-]?key|access[_-]?token|secret|token|password|passwd)"
        r"\s*[:=]\s*['\"]([^'\"]{8,})['\"]")),
]
PII_PATTERNS = [
    ("手机号", re.compile(r"(?<!\d)1[3-9]\d{9}(?!\d)")),
    ("邮箱", re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")),
]
# 赋值里这些一看就是占位符，不算漏
PLACEHOLDERS = ("your", "xxx", "example", "placeholder", "changeme",
                "<", "${", "os.environ", "getenv", "****", "123456")
SKIP_DIRS = {".git", "__pycache__", "node_modules", ".venv", "venv"}
SKIP_EXTS = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".mp3", ".mp4",
             ".zip", ".gz", ".pdf", ".exe", ".dll", ".pyc", ".ico"}
MAX_BYTES = 2 * 1024 * 1024


def mask(value):
    """打码：只留头尾各一小截，够认出是哪串、认不出原值。"""
    if len(value) <= 8:
        return value[:2] + "***"
    return value[:4] + "***" + value[-2:]


def scan_text(text, pii=False):
    """返回 [(行号, 种类, 打码后的样子)]，同一处只报一次。"""
    patterns = PATTERNS + (PII_PATTERNS if pii else [])
    findings = []
    for lineno, line in enumerate(text.splitlines(), 1):
        if "secret-scan: allow" in line:
            continue
        seen_spans = []
        for kind, pat in patterns:
            for m in pat.finditer(line):
                value = m.group(1) if m.groups() and m.group(1) else m.group(0)
                if kind == "写死的密钥赋值" and any(
                        p in value.lower() for p in PLACEHOLDERS):
                    continue
                if any(m.start() < end and start < m.end()
                       for start, end in seen_spans):
                    continue
                seen_spans.append(m.span())
                findings.append((lineno, kind, mask(value)))
    return findings


def redact_text(text, pii=False):
    """把扫到的原值替换成 [已脱敏:种类]，其余原样。"""
    patterns = PATTERNS + (PII_PATTERNS if pii else [])
    out_lines = []
    for line in text.splitlines(keepends=True):
        if "secret-scan: allow" in line:
            out_lines.append(line)
            continue
        for kind, pat in patterns:
            def repl(m, kind=kind):
                if kind == "写死的密钥赋值":
                    value = m.group(1)
                    if any(p in value.lower() for p in PLACEHOLDERS):
                        return m.group(0)
                    return m.group(0).replace(value, f"[已脱敏:{kind}]")
                return f"[已脱敏:{kind}]"
            line = pat.sub(repl, line)
        out_lines.append(line)
    return "".join(out_lines)


def iter_files(paths):
    for path in paths:
        if os.path.isfile(path):
            yield path, os.path.basename(path)
        elif os.path.isdir(path):
            for root, dirs, names in os.walk(path):
                dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
                for name in sorted(names):
                    full = os.path.join(root, name)
                    if os.path.splitext(name)[1].lower() in SKIP_EXTS:
                        continue
                    yield full, os.path.relpath(full, path)
        else:
            raise SystemExit(f"找不到: {path}")


def main(argv=None):
    ap = argparse.ArgumentParser(description="扫描文件/文件夹里漏进去的密钥与隐私")
    ap.add_argument("paths", nargs="+", help="要扫的文件或文件夹")
    ap.add_argument("--pii", action="store_true", help="连手机号、邮箱一起扫")
    ap.add_argument("--redact-dir", help="把打码后的副本写到这个文件夹（原文件不动）")
    args = ap.parse_args(argv)

    total = 0
    scanned = 0
    for full, rel in iter_files(args.paths):
        try:
            if os.path.getsize(full) > MAX_BYTES:
                continue
            with open(full, encoding="utf-8", errors="strict") as f:
                text = f.read()
        except (OSError, UnicodeDecodeError):
            continue
        scanned += 1
        for lineno, kind, masked in scan_text(text, pii=args.pii):
            print(f"{full}:{lineno}  {kind}  {masked}")
            total += 1
        if args.redact_dir:
            dest = os.path.join(args.redact_dir, rel)
            os.makedirs(os.path.dirname(dest) or ".", exist_ok=True)
            with open(dest, "w", encoding="utf-8") as f:
                f.write(redact_text(text, pii=args.pii))
    if total:
        print(f"\n扫了 {scanned} 个文件，发现 {total} 处疑似密钥/隐私，"
              f"发出去之前先处理掉（原值没有打出来）。")
        return 1
    print(f"扫了 {scanned} 个文件，没发现疑似密钥"
          + ("或隐私。" if args.pii else "（加 --pii 可连手机号、邮箱一起扫）。"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
