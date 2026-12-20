# 003 流式输出里，哪一刻才算回答完成？

[实测输出](demo-output.txt) · [测试记录](pytest-output.txt)

## 在仓库根目录开始

```sh
cd 003-responses-streaming
uv sync --locked
SKIP_LIVE_TESTS=1 uv run --locked pytest -q
```

使用 Python 3.14 和 uv。以上测试无需密钥。运行以下示例前，请先在当前终端[设置 `OPENAI_API_KEY`](../README.md#配置密钥)。脚本使用虚构数据，调用真实 API 会产生用量。

## 实验顺序

| 运行命令 | 对照源码 | 观察重点 |
|---|---|---|
| `uv run --locked python 01_basic_stream.py` | [打开脚本](01_basic_stream.py) | 看正文逐段出现 |
| `uv run --locked python 02_stream_events_and_metrics.py` | [打开脚本](02_stream_events_and_metrics.py) | 核对首段、总耗时、增量计数和最终正文 |
| `uv run --locked python 02_stream_events_and_metrics.py --limit 20` | [打开脚本](02_stream_events_and_metrics.py) | 保持任务相同，观察截断与终态 |
| `uv run --locked python 03_beta_stream_check.py` | [打开脚本](03_beta_stream_check.py) | 可选的 Beta 入口对照 |

每条命令发一次请求。[事件观察器](stream_metrics.py)记录第一个非空文本增量和流结束时间。输出记录中的延迟只代表单次测量。第三条命令预期会显示“预览不可用”。

## 验证记录

2026-12-20 执行 `uv run --locked pytest -q -rA`。[测试集](tests/test_lesson003.py) 中 5 个离线用例、2 个联调用例通过。未提供密钥或设置 `SKIP_LIVE_TESTS=1` 时，联调用例会跳过。

[自测与练习参考答案](ANSWERS.md)
