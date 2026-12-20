# 001 第一个 OpenAI API 请求

[查看实测输出](demo-output.txt) · [查看测试记录](pytest-output.txt)

[博客初版](https://imraywong.com/blog/post-20261217-dxha5/)用解释 HTTP API 的例子。当前脚本用一条虚构的日记 App 开发记录，练习发送请求、检查回答和估算费用。只看结果或做离线练习不需要 API Key。

## 准备

在仓库根目录执行以下两行。[uv](https://docs.astral.sh/uv/getting-started/installation/) 会按 `uv.lock` 准备 Python 3.14 环境和项目依赖。

```sh
cd 001-first-api-call
uv sync --locked
```

从这里开始留在 `001-first-api-call/`。想先验证环境，可以运行离线测试。

```sh
SKIP_LIVE_TESTS=1 uv run --locked pytest -q
```

## 运行真实示例

先在当前终端[配置密钥](../README.md#配置密钥)。下面每个脚本都会把输入发送到 OpenAI 并产生用量。请使用虚构记录。

| 脚本 | 每次运行的请求数 | 观察什么 |
|---|---:|---|
| [01_hello.py](01_hello.py) | 1 | 输出是否保留了故障的触发条件与修复结果 |
| [02_inspect_response.py](02_inspect_response.py) | 1 | 状态、模型 ID、条目类型、Token 与估算费用 |
| [03_verify_stateless.py](03_verify_stateless.py) | 3 | 同一客户端中，提问时有无随机编号的区别 |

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

[费用函数](cost_helper.py)采用 2026-12-20 的 [Standard 短上下文价格](https://developers.openai.com/api/docs/pricing)。仅适用于本课的普通纯文本请求。换模型或服务档位、使用缓存或工具时，请重新核价。

## 运行完整测试

已配置密钥且未设置 `SKIP_LIVE_TESTS=1` 时，下面的命令还会使用 `gpt-5.4-mini` 及其日期快照各发一次短请求。没有密钥时，这两项会跳过。

```sh
uv run --locked pytest -q -rA
```

[测试源码](tests/test_lesson001.py)按用量验证费用，用本地构造的 SDK 对象检查多块文本的拼接，并用真实 API 核对返回结构。每次得到的措辞、编号和用量可能变化。

[自测与练习参考答案](ANSWERS.md)
