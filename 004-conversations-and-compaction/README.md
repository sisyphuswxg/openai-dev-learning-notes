# 004 多轮对话与上下文压缩，模型怎么知道上一轮说了什么？

[阅读教程](https://github.com/sisyphuswxg/openai-dev-learning-notes/blob/main/docs/openai-004-conversations-and-compaction-20261218.md) · [实测输出](https://github.com/sisyphuswxg/openai-dev-learning-notes/blob/main/004-conversations-and-compaction/demo-output.txt) · [测试记录](https://github.com/sisyphuswxg/openai-dev-learning-notes/blob/main/004-conversations-and-compaction/pytest-output.txt)

## 在仓库根目录开始

```sh
cd 004-conversations-and-compaction
uv sync --locked
SKIP_LIVE_TESTS=1 uv run --locked pytest -q
```

使用 Python 3.14 和 uv。以上测试无需密钥。运行以下示例前，请按 [001](https://github.com/sisyphuswxg/openai-dev-learning-notes/blob/main/docs/openai-001-first-api-call-20261217.md) 配置 `OPENAI_API_KEY`。脚本使用虚构数据，调用真实 API 会产生用量。

## 实验顺序

| 运行命令 | 对照源码 | 观察重点 |
|---|---|---|
| `uv run --locked python 01_previous_response_id.py` | [打开脚本](https://github.com/sisyphuswxg/openai-dev-learning-notes/blob/main/004-conversations-and-compaction/01_previous_response_id.py) | 独立请求、手动历史、回复 ID |
| `uv run --locked python 02_conversations_crud.py` | [打开脚本](https://github.com/sisyphuswxg/openai-dev-learning-notes/blob/main/004-conversations-and-compaction/02_conversations_crud.py) | 新建临时会话，比较输入与会话条目，核对删除范围 |
| `uv run --locked python 03_compact_context.py` | [打开脚本](https://github.com/sisyphuswxg/openai-dev-learning-notes/blob/main/004-conversations-and-compaction/03_compact_context.py) | 同一句追问，比较原窗口和压缩后的输入量 |

第一个和第三个脚本依赖服务端可访问的回复 ID。第二个脚本只操作本次新建的会话，演示一次有意触发的 HTTP 400，再由[辅助模块](https://github.com/sisyphuswxg/openai-dev-learning-notes/blob/main/004-conversations-and-compaction/conversation_helpers.py)移除条目和会话。所有输入均为虚构记录。压缩与 Beta 对照会增加 API 用量，运行后请分别核对压缩调用与续聊的用量。

## 验证记录

2026-12-20 执行 `uv run --locked pytest -q -rA`。[测试集](https://github.com/sisyphuswxg/openai-dev-learning-notes/blob/main/004-conversations-and-compaction/tests/test_lesson004.py) 中 4 个离线用例、3 个联调用例通过。未提供密钥或设置 `SKIP_LIVE_TESTS=1` 时，联调用例会跳过。
