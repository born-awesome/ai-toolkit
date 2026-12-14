# AI 配套小工具合集

用大模型（ChatGPT、Claude、DeepSeek、通义等）时顺手的小工具，
纯 Python 标准库，不用装依赖，全部本地运行，不上传你的文件。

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

## 说明

- 需要 Python 3.8 以上，Windows / macOS / Linux 都能跑。
- 全部本地运行，不联网、不上传。
- 有问题或想要新工具，欢迎提 Issue。
