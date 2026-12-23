# AI 配套小工具合集

用大模型（ChatGPT、Claude、DeepSeek、通义等）时顺手的小工具，
纯 Python 标准库，不用装依赖，全部本地运行，不上传你的文件。

*AI / LLM utilities in pure Python (stdlib only, runs locally): token
estimator, text chunker, JSON repair, prompt templates, project context
packer, agent memory, batch LLM calls, agent skill scaffold, prompt
regression testing, secret & privacy scanner.*

## 工具列表

### 1. Token 与成本估算 `tools/token_estimate.py`
喂长文给模型之前，先估算 token 数和 API 花费。

```bash
python tools/token_estimate.py 文章.txt --price-in 2 --price-out 8 --out-tokens 2000
```

### 2. 长文本切块 `tools/text_chunker.py`
把小说、文档切成小块，方便分段喂给模型或做 RAG 知识库。
按句子边界切，块间带重叠，上下文不断。

```bash
python tools/text_chunker.py 小说.txt --size 1000 --overlap 100 --out chunks/
```

### 3. JSON 提取修复 `tools/json_repair.py`
模型输出的 JSON 常包着代码块、前后带废话、尾巴留逗号，
这个工具把真正的 JSON 抠出来修好。

```bash
python tools/json_repair.py 模型输出.txt --out result.json
```

### 4. 提示词模板 `tools/prompt_template.py`
常用提示词存成模板，`{{变量}}` 占位，每次填值复用。
`prompts/` 里有现成模板：短视频口播稿、商品文案、长文总结。

```bash
python tools/prompt_template.py prompts/短视频口播稿.txt --var 主题=减肥 --var 时长=60 --var 风格=幽默
```

### 5. 项目上下文打包 `tools/context_pack.py`
把整个项目文件夹打包成一份 Markdown 整份喂给 AI，自动跳过二进制和超大文件，按 token 预算装。

```bash
python tools/context_pack.py ./my-project --budget 30000 --out context.md
```

### 6. Agent 本地记忆本 `tools/agent_memory.py`
给 AI Agent 的长期记忆：记、搜、列、导出，一个 JSONL 文件带走。

```bash
python tools/agent_memory.py add "用户喜欢短句回复" --tags 偏好
python tools/agent_memory.py search 短句
```

### 7. 批量调用大模型 `tools/llm_batch.py`
CSV 一列问题逐行问模型、结果写回，断点续跑。兼容 OpenAI 格式接口（DeepSeek、通义、Kimi、本地 Ollama 都行），密钥只读环境变量。

```bash
python tools/llm_batch.py questions.csv --base-url https://api.deepseek.com/v1 --model deepseek-chat
```

### 8. Agent 技能脚手架 `tools/skill_scaffold.py`
一键生成技能文件夹和 SKILL.md 骨架，给 AI 编程工具装新本事。

```bash
python tools/skill_scaffold.py my-skill --desc "这个技能干什么"
```

### 9. 提示词回归测试 `tools/prompt_regress.py`
改提示词之前先跑一遍固定用例，别把原来好用的输出改坏。
用例写成 JSONL（应包含/不应包含/正则/JSON 字段），
可以在线调 OpenAI 兼容接口，也可以离线回放存下来的输出；
还能存基线，下次自动标出新失败的用例。

```bash
python tools/prompt_regress.py cases.jsonl --responses outputs.jsonl
python tools/prompt_regress.py cases.jsonl --base-url https://api.deepseek.com/v1 --model deepseek-chat --save-baseline baseline.json
```

### 10. 密钥与隐私扫描 `tools/secret_scan.py`
发文件、推仓库、把日志贴给 AI 之前，先扫一遍有没有漏进去的钥匙：
Telegram bot token、sk- 密钥、GitHub token、AWS Key、私钥、写死的
api_key/password 赋值都能认；只报位置和种类，原值打码不外露。
加 `--pii` 连手机号、邮箱一起扫；`--redact-dir` 另外写一份打码副本。

```bash
python tools/secret_scan.py ./my-project
python tools/secret_scan.py 日志.txt --pii --redact-dir 脱敏后/
```

## 说明

- 需要 Python 3.8 以上，Windows / macOS / Linux 都能跑。
- 默认本地运行、不上传；批量调用、提示词回归的在线模式只在你主动填接口时才联网。
- 有问题或想要新工具，欢迎提 Issue。
