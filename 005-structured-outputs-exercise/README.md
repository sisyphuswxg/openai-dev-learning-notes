# 005 结构化输出与阶段项目 · 让 Python 读懂工单，导出复习卡

[阅读教程](https://github.com/sisyphuswxg/openai-dev-learning-notes/blob/main/docs/openai-005-structured-outputs-exercise-20261218.md) · [实测输出](https://github.com/sisyphuswxg/openai-dev-learning-notes/blob/main/005-structured-outputs-exercise/demo-output.txt) · [测试记录](https://github.com/sisyphuswxg/openai-dev-learning-notes/blob/main/005-structured-outputs-exercise/pytest-output.txt)

## 在仓库根目录开始

```sh
cd 005-structured-outputs-exercise
uv sync --locked
SKIP_LIVE_TESTS=1 uv run --locked pytest -q
```

使用 Python 3.14 和 uv。以上测试无需密钥。运行以下示例前，请按 [001](https://github.com/sisyphuswxg/openai-dev-learning-notes/blob/main/docs/openai-001-first-api-call-20261217.md) 配置 `OPENAI_API_KEY`。脚本使用虚构数据，调用真实 API 会产生用量。

## 实验顺序

| 运行命令 | 对照源码 | 观察重点 |
|---|---|---|
| `uv run --locked python 01_parse_pydantic.py` | [打开脚本](https://github.com/sisyphuswxg/openai-dev-learning-notes/blob/main/005-structured-outputs-exercise/01_parse_pydantic.py) | 提取有无负责人、修复证据的两张工单 |
| `uv run --locked python 02_raw_json_schema.py` | [打开脚本](https://github.com/sisyphuswxg/openai-dev-learning-notes/blob/main/005-structured-outputs-exercise/02_raw_json_schema.py) | 手写 Schema 与一次预期的 HTTP 400 |
| `uv run --locked python 03_stage1_study_assistant.py --output review-card.json` | [打开脚本](https://github.com/sisyphuswxg/openai-dev-learning-notes/blob/main/005-structured-outputs-exercise/03_stage1_study_assistant.py) | 两轮演示后生成 JSON，已有文件不会覆盖 |
| `uv run --locked python 03_stage1_study_assistant.py --interactive` | [打开脚本](https://github.com/sisyphuswxg/openai-dev-learning-notes/blob/main/005-structured-outputs-exercise/03_stage1_study_assistant.py) | 等本轮回答完再输入下一问，回车或 q 结束 |

[数据模型](https://github.com/sisyphuswxg/openai-dev-learning-notes/blob/main/005-structured-outputs-exercise/schemas.py)包含工单、附加字段和复习卡。[会话逻辑](https://github.com/sisyphuswxg/openai-dev-learning-notes/blob/main/005-structured-outputs-exercise/study_session.py)把完整纯文本历史、指令和最终卡片格式交给计数接口。每次生成前先计数，`--limit` 默认 1600，限制单次输入。可以用 `--limit 1` 检查超限路径。问答输出最多 256 Token，卡片最多 512。交互版最多三问，未提问就退出不发生成请求。

示例输出属于本地文件，重新运行时请更换路径。不要把私人记录上传到仓库。

## 验证记录

2026-12-20 执行 `uv run --locked pytest -q -rA`。[测试集](https://github.com/sisyphuswxg/openai-dev-learning-notes/blob/main/005-structured-outputs-exercise/tests/test_lesson005.py) 中 9 个离线用例、2 个联调用例通过。未提供密钥或设置 `SKIP_LIVE_TESTS=1` 时，联调用例会跳过。
