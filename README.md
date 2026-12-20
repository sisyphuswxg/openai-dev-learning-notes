# OpenAI 开发学习笔记

用 Python 写第一个 OpenAI API 请求，一步步做出一个能边回答、边接收追问，最后导出 JSON 复习卡的命令行助手。

这个仓库写给会用 Python、第一次系统接触 OpenAI API 的开发者。每篇都有可独立运行的工程、实测输出、分级练习和参考答案。你可以从第一篇开始，也可以带着当前的问题直接查表。

**[从 001 开始](https://github.com/sisyphuswxg/openai-dev-learning-notes/blob/main/docs/openai-001-first-api-call-20261217.md) · [先看阶段项目](https://github.com/sisyphuswxg/openai-dev-learning-notes/blob/main/docs/openai-005-structured-outputs-exercise-20261218.md) · [查看助手的真实输出](https://github.com/sisyphuswxg/openai-dev-learning-notes/blob/main/005-structured-outputs-exercise/demo-output.txt)**

## 第一阶段 · 从请求到应用

一条工单只写了“登录失败”。模型却把它润色成“已修复登录失败”。怎么发现这个问题、纠正它，再让程序能处理这种不确定性？前五篇围绕这个例子展开。

| 教程 | 你将亲手做的实验 | 配套工程 |
|---|---|---|
| [001 · 第一个 API 请求](https://github.com/sisyphuswxg/openai-dev-learning-notes/blob/main/docs/openai-001-first-api-call-20261217.md) | 展开响应，解释两句长度相近的回答为什么费用不同 | [请求和计费](https://github.com/sisyphuswxg/openai-dev-learning-notes/tree/main/001-first-api-call) |
| [002 · 指令、选模型和预算](https://github.com/sisyphuswxg/openai-dev-learning-notes/blob/main/docs/openai-002-instructions-models-tokens-20261218.md) | 固定输入改规则，在相同工单上比较两款模型，超限时阻止生成 | [对照实验](https://github.com/sisyphuswxg/openai-dev-learning-notes/tree/main/002-instructions-models-tokens) |
| [003 · 流式输出](https://github.com/sisyphuswxg/openai-dev-learning-notes/blob/main/docs/openai-003-responses-streaming-20261218.md) | 边收边打印，测首段延迟，识别一段被截断的回答 | [事件与计时](https://github.com/sisyphuswxg/openai-dev-learning-notes/tree/main/003-responses-streaming) |
| [004 · 多轮与压缩](https://github.com/sisyphuswxg/openai-dev-learning-notes/blob/main/docs/openai-004-conversations-and-compaction-20261218.md) | 用随机编号验证上下文，读写临时会话，核对压缩前后的用量 | [会话实验](https://github.com/sisyphuswxg/openai-dev-learning-notes/tree/main/004-conversations-and-compaction) |
| [005 · 结构化输出与阶段项目](https://github.com/sisyphuswxg/openai-dev-learning-notes/blob/main/docs/openai-005-structured-outputs-exercise-20261218.md) | 把工单解析成 Python 对象，写一个能导出复习卡的助手 | [结构化数据与助手](https://github.com/sisyphuswxg/openai-dev-learning-notes/tree/main/005-structured-outputs-exercise) |

## 先跑起来

安装 [uv](https://docs.astral.sh/uv/getting-started/installation/)，准备 Python 3.14。每个示例目录都有独立的 `pyproject.toml` 和 `uv.lock`，请在对应目录运行命令。

```sh
git clone https://github.com/sisyphuswxg/openai-dev-learning-notes.git
cd openai-dev-learning-notes/001-first-api-call
uv sync --locked
SKIP_LIVE_TESTS=1 uv run --locked pytest -q
```

最后一行只跑离线测试，跳过真实接口。第一次安装依赖可能需要联网。没有 API Key 也能查看各目录的 `demo-output.txt`、修改本地函数和做离线练习。

### 发送真实请求

在 [OpenAI 控制台](https://platform.openai.com/api-keys) 创建密钥，按 [001 的环境准备步骤](https://github.com/sisyphuswxg/openai-dev-learning-notes/blob/main/docs/openai-001-first-api-call-20261217.md) 在当前终端设置 `OPENAI_API_KEY`。示例会把输入发送到 OpenAI，建议先用仓库里的虚构数据。请勿提交密钥、私人日记或真实工单。API [单独计费](https://help.openai.com/en/articles/9039756-managing-billing-for-chatgpt-and-the-api-platform)。

```sh
uv run --locked python 01_hello.py
uv run --locked python 02_inspect_response.py --model gpt-6-luna
```

如果模型不可用，可先运行 002 的模型目录示例检查项目权限。真实回答、用量和耗时随模型、输入和网络变化。文章注明了验证日期，价格以 [官方价格表](https://developers.openai.com/api/docs/pricing) 为准。

### 直接体验阶段项目

从 `001-first-api-call` 切换到第五篇。每输入一个问题就能看到流式回答。输入 `q` 结束，助手把本次对话整理成复习卡，最多接收三个问题。

```sh
cd ../005-structured-outputs-exercise
uv sync --locked
uv run --locked python 03_stage1_study_assistant.py --interactive --output review-card.json
```

试着问“如何区分输出片段和完整回答？”，再追问“用刚才的例子给我出道题”。已有同名文件时，请指定新路径。直接退出不会生成卡片。

## 复现实验

- 每篇目录的 `README.md` 列出脚本、可选参数与注意事项。`tests/` 验证关键行为，`pytest-output.txt` 保留通过记录。
- 在任一篇目录执行 `uv run --locked pytest -q`。已设置密钥且未设置 `SKIP_LIVE_TESTS=1` 时，会调用真实接口并产生用量。004 还会创建并清理专用临时会话。
- 测试关注响应结构、任务事实和边界条件。复现实验时，优先比较这些条件，生成的句子无需逐字一致。

## 后续计划

全系列计划 45 篇，当前已发布 001–005。后续依次学习多模态与工具、可靠性与性能、向量和实时语音、Agents、批处理与评测、平台治理，最后用一个综合项目串联。

这是个人学习笔记。接口细节可对照 [官方快速入门](https://developers.openai.com/api/docs/quickstart) 和 [API Reference](https://developers.openai.com/api/reference/overview)。
