# OpenAI API · Python 实验

这里放 [Ray Wong 的 OpenAI API 系列](https://imraywong.com/blog/?series=AI+Agent&subseries=OpenAI+API+Ref)配套代码。每个目录都是独立的 Python 工程，包含脚本、锁定的依赖、测试和示例输出。

## 选择实验

| 目录与运行说明 | 先运行这个脚本 | 看结果 |
|---|---|---|
| [001 第一个请求](001-first-api-call/) | [01_hello.py](001-first-api-call/01_hello.py) | [响应、用量与估算费用](001-first-api-call/demo-output.txt) |
| [002 指令、选模型和预算](002-instructions-models-tokens/) | [01_instructions_and_params.py](002-instructions-models-tokens/01_instructions_and_params.py) | [两款模型的工单对照](002-instructions-models-tokens/demo-output.txt) |
| [003 流式输出](003-responses-streaming/) | [01_basic_stream.py](003-responses-streaming/01_basic_stream.py) | [首段延迟与截断](003-responses-streaming/demo-output.txt) |
| [004 多轮对话与压缩](004-conversations-and-compaction/) | [01_previous_response_id.py](004-conversations-and-compaction/01_previous_response_id.py) | [三种历史传递方式](004-conversations-and-compaction/demo-output.txt) |
| [005 结构化输出与学习助手](005-structured-outputs-exercise/) | [01_parse_pydantic.py](005-structured-outputs-exercise/01_parse_pydantic.py) | [工单和 JSON 复习卡](005-structured-outputs-exercise/demo-output.txt) |

## 安装与离线测试

使用 Python 3.14 和 [uv](https://docs.astral.sh/uv/getting-started/installation/)。首次同步依赖需要联网。下面的测试无需 API Key，也不会调用 OpenAI。

```sh
git clone https://github.com/sisyphuswxg/openai-dev-learning-notes.git
cd openai-dev-learning-notes/001-first-api-call
uv sync --locked
SKIP_LIVE_TESTS=1 uv run --locked pytest -q
```

切换实验时进入对应目录，再执行一次 `uv sync --locked`。每个目录的 `README.md` 都从仓库根目录开始给出命令。

## 配置密钥

在 [OpenAI 控制台](https://platform.openai.com/api-keys) 创建项目密钥，确认项目已开通 [API 计费](https://help.openai.com/en/articles/9039756-managing-billing-for-chatgpt-and-the-api-platform)。已配置 `OPENAI_API_KEY` 的终端可跳过这一步。

在 macOS 的 zsh 中逐行执行。运行第一行后粘贴密钥并按回车，输入内容不会显示。

```zsh
read -rs "OPENAI_API_KEY?API Key: "
printf '\n'
export OPENAI_API_KEY
[[ -n "$OPENAI_API_KEY" ]] && echo "已配置"
```

变量只对当前终端及其子进程生效。请勿把密钥写入脚本或提交到仓库。

## 运行真实请求

在上面的 001 目录运行。每个脚本都会发送输入并产生用量，请使用虚构数据。

```sh
uv run --locked python 01_hello.py
uv run --locked python 02_inspect_response.py
```

想试试多轮助手，在同一个终端继续运行。输入问题后可以追问，输入 `q` 结束。已有同名文件时请更换输出路径。

```sh
cd ../005-structured-outputs-exercise
uv sync --locked
uv run --locked python 03_stage1_study_assistant.py --interactive --output review-card.json
```

已配置密钥时，直接运行 `uv run --locked pytest -q` 也会执行付费联调。004 会创建和清理专用测试会话。各目录的 `demo-output.txt` 和 `pytest-output.txt` 保留当次运行结果，实际回答、用量、延迟及[价格](https://developers.openai.com/api/docs/pricing)可能变化。
