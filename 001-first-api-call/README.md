# 001 第一个 OpenAI API 请求

[阅读教程](https://github.com/sisyphuswxg/openai-dev-learning-notes/blob/main/docs/openai-001-first-api-call-20261217.md) · [查看实测输出](https://github.com/sisyphuswxg/openai-dev-learning-notes/blob/main/001-first-api-call/demo-output.txt) · [查看测试记录](https://github.com/sisyphuswxg/openai-dev-learning-notes/blob/main/001-first-api-call/pytest-output.txt)

用一条虚构的日记 App 开发记录，练习发送请求、检查回答和估算费用。所有命令都从本课目录运行。只看结果或做离线练习不需要 API Key。

## 准备

在仓库根目录执行以下两行。[uv](https://docs.astral.sh/uv/getting-started/installation/) 会按 `uv.lock` 准备 Python 3.14 环境和项目依赖。

```sh
cd 001-first-api-call
uv sync --locked
```

从这里开始留在 `001-first-api-call/`。想先验证环境，可以运行离线测试，或输入 `uv run --locked python` 进入交互模式，粘贴文中的本地练习。

```sh
SKIP_LIVE_TESTS=1 uv run --locked pytest -q
```

## 运行真实示例

先按[正文](https://github.com/sisyphuswxg/openai-dev-learning-notes/blob/main/docs/openai-001-first-api-call-20261217.md)在当前终端配置 `OPENAI_API_KEY`。下面每个脚本都会把输入发送到 OpenAI 并产生用量。请使用虚构记录。

| 脚本 | 每次运行的请求数 | 观察什么 |
|---|---:|---|
| [01_hello.py](https://github.com/sisyphuswxg/openai-dev-learning-notes/blob/main/001-first-api-call/01_hello.py) | 1 | 输出是否保留了故障的触发条件与修复结果 |
| [02_inspect_response.py](https://github.com/sisyphuswxg/openai-dev-learning-notes/blob/main/001-first-api-call/02_inspect_response.py) | 1 | 状态、模型 ID、条目类型、Token 与估算费用 |
| [03_verify_stateless.py](https://github.com/sisyphuswxg/openai-dev-learning-notes/blob/main/001-first-api-call/03_verify_stateless.py) | 3 | 同一客户端中，提问时有无随机编号的区别 |

```sh
uv run --locked python 01_hello.py
uv run --locked python 02_inspect_response.py
uv run --locked python 03_verify_stateless.py
```

要做对照实验，在第二个脚本上一次只改一个条件。`--help` 列出选项，不会发请求。

```sh
uv run --locked python 02_inspect_response.py --help
uv run --locked python 02_inspect_response.py --model gpt-6-luna
uv run --locked python 02_inspect_response.py --note "已修复切换网络后登录失败的问题"
```

[费用函数](https://github.com/sisyphuswxg/openai-dev-learning-notes/blob/main/001-first-api-call/cost_helper.py)采用 2026-12-20 的 [Standard 短上下文价格](https://developers.openai.com/api/docs/pricing)。仅适用于本课的普通纯文本请求。换模型或服务档位、使用缓存或工具时，请重新核价。

## 运行完整测试

已配置密钥且未设置 `SKIP_LIVE_TESTS=1` 时，下面的命令还会使用 `gpt-5.4-mini` 及其日期快照各发一次短请求。没有密钥时，这两项会跳过。

```sh
uv run --locked pytest -q -rA
```

[测试源码](https://github.com/sisyphuswxg/openai-dev-learning-notes/blob/main/001-first-api-call/tests/test_lesson001.py)按用量验证费用，用本地构造的 SDK 对象检查多块文本的拼接，并用真实 API 核对返回结构。每次得到的措辞、编号和用量可能变化。

## 001 修订记录

2026-12-20 重写《第一个 OpenAI API 请求》。覆盖密钥与 SDK、HTTP 请求和响应、模型别名与快照、正文提取、Token 费用和独立请求的上下文。三个脚本共验证 9 次真实请求，另有 10 个离线测试和 2 个联调测试通过。
