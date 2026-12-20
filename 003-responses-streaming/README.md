# 03 流式输出与响应事件

[运行记录](demo-output.txt) · [测试记录](pytest-output.txt) · [自测与练习参考答案](ANSWERS.md)

## 两次都看见“登录失败”，都能保存吗？

用相同的文字模拟两次回复，只有末尾通知不同。比较两次结果的最后一行，第一次可以核对全文，第二次只能保留预览。

从仓库根目录开始。使用 Python 3.14 和 uv，首次安装依赖可能需要联网。下面的[第一个实验](00_preview.py)不需要 API Key。

```sh
cd 003-responses-streaming
uv sync --locked
uv run --locked python 00_preview.py
```

## 继续做真实实验

每次只运行一条命令。`01_basic_stream.py` 显示文字，`02_stream_events_and_metrics.py`对照整次回答的结果和最终正文。

以下在线步骤使用虚构材料，请先在当前终端[设置密钥](../README.md#配置密钥)。真实调用会产生费用。

| 运行命令 | 对照源码 | 观察重点 |
|---|---|---|
| `uv run --locked python 01_basic_stream.py` | [打开脚本](01_basic_stream.py) | 看正文逐段出现 |
| `uv run --locked python 02_stream_events_and_metrics.py` | [打开脚本](02_stream_events_and_metrics.py) | 核对首段、总耗时、增量计数和最终正文 |
| `uv run --locked python 02_stream_events_and_metrics.py --limit 20` | [打开脚本](02_stream_events_and_metrics.py) | 保持任务相同，观察截断与终态 |
| `uv run --locked python 03_beta_stream_check.py` | [打开脚本](03_beta_stream_check.py) | 比较 Beta 入口收到的正文片段与结束事件 |

每条命令会发一次请求。[事件观察器](stream_metrics.py)记录首个非空正文增量和读完流的时间。`checked_text` 核对整次响应状态、拒答、非空正文和预览一致性。只有 `02_stream_events_and_metrics.py` 做完整核对，其他脚本用于观察事件。脚本不写文件。

用同一个 `02_stream_events_and_metrics.py` 先跑默认的 320，再试 20。比较最后一个响应事件与输出 Token 数，片段和时间会随每次生成改变。截断时能看到“预览不可用”。没有密钥也能用 `SKIP_LIVE_TESTS=1 uv run --locked pytest -q -k truncated_text` 重放一组构造的截断事件。

## 检查结果

在本篇目录运行下面的命令，只执行离线测试。

```sh
SKIP_LIVE_TESTS=1 uv run --locked pytest -q
```

[测试代码](tests/test_lesson003.py) · 本轮 10 个离线用例通过。配置密钥后，去掉 `SKIP_LIVE_TESTS=1` 会额外执行付费联调。先前的联调结果单列在测试记录中。
