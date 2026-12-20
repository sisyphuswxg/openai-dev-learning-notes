# 004 多轮对话与上下文压缩，模型怎么知道上一轮说了什么？

[实测输出](demo-output.txt) · [测试记录](pytest-output.txt)

## 在仓库根目录开始

```sh
cd 004-conversations-and-compaction
uv sync --locked
SKIP_LIVE_TESTS=1 uv run --locked pytest -q
```

使用 Python 3.14 和 uv。以上测试无需密钥。运行以下示例前，请先在当前终端[设置 `OPENAI_API_KEY`](../README.md#配置密钥)。脚本使用虚构数据，调用真实 API 会产生用量。

## 实验顺序

| 运行命令 | 对照源码 | 观察重点 |
|---|---|---|
| `uv run --locked python 01_previous_response_id.py` | [打开脚本](01_previous_response_id.py) | 独立请求、手动历史、回复 ID |
| `uv run --locked python 02_conversations_crud.py` | [打开脚本](02_conversations_crud.py) | 新建临时会话，比较输入与会话条目，核对删除范围 |
| `uv run --locked python 03_compact_context.py` | [打开脚本](03_compact_context.py) | 同一句追问，比较原窗口和压缩后的输入量 |

第一个和第三个脚本依赖服务端可访问的回复 ID。第二个脚本只操作本次新建的会话，演示一次有意触发的 HTTP 400，再由[辅助模块](conversation_helpers.py)移除条目和会话。所有输入均为虚构记录。压缩与 Beta 对照会增加 API 用量，运行后请分别核对压缩调用与续聊的用量。

## 验证记录

2026-12-20 执行 `uv run --locked pytest -q -rA`。[测试集](tests/test_lesson004.py) 中 4 个离线用例、3 个联调用例通过。未提供密钥或设置 `SKIP_LIVE_TESTS=1` 时，联调用例会跳过。

[自测与练习参考答案](ANSWERS.md)
