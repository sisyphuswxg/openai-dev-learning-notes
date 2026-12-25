# 05 结构化输出、Pydantic 与 JSON Schema

[运行记录](demo-output.txt) · [测试记录](pytest-output.txt) · [自测与练习参考答案](ANSWERS.md)

## 搜到“已修复”，能直接把工单标成已修复吗？

观察关键字检查为什么会误判，再看程序如何读取预先写好的 JSON 数据。APP-17 应退回补证，APP-18 应送交复核。

从仓库根目录开始。使用 Python 3.14 和 uv，首次安装依赖可能需要联网。下面的[第一个实验](00_read_status.py)不需要 API Key。

```sh
cd 005-structured-outputs-exercise
uv sync --locked
uv run --locked python 00_read_status.py
```

## 继续做真实实验

先用 Pydantic 提取两张工单的字段，再手写 JSON Schema，观察格式不合要求时的报错。最后用学习助手做两轮问答并导出复习卡。

以下在线步骤使用虚构材料，请先在当前终端[设置密钥](../README.md#配置密钥)。真实调用会产生费用。

| 运行命令 | 对照源码 | 观察重点 |
|---|---|---|
| `uv run --locked python 01_parse_pydantic.py` | [打开脚本](01_parse_pydantic.py) | 提取有无负责人、修复证据的两张工单 |
| `uv run --locked python 02_raw_json_schema.py` | [打开脚本](02_raw_json_schema.py) | 手写 Schema 与一次预期的 HTTP 400 |
| `uv run --locked python 03_stage1_study_assistant.py --output review-card.json` | [打开脚本](03_stage1_study_assistant.py) | 两轮演示后生成 JSON，已有文件不会覆盖 |
| `uv run --locked python 03_stage1_study_assistant.py --interactive` | [打开脚本](03_stage1_study_assistant.py) | 等本轮回答完再输入下一问，回车或 q 结束 |

[数据模型](schemas.py)定义工单、附加字段和复习卡。两个提取脚本各调用两次，两个入口都会核对工单号。手写格式脚本的后一次请求故意提交错误格式。

[问答与总结](study_session.py)每次都先计数，再生成。固定演示发三次计数和三次生成。`--limit` 默认 1600，只限制单次输入，问答和复习卡的输出上限分别为 256、512。流未完成或正文与预览不一致会中止。总结超限、拒答、JSON 残缺或要点为空时不会新建卡片。未提问就结束也不会生成。

`--output` 需要指向已有目录中的新文件，省略时只打印。默认演示生成的 `review-card.json` 已在仓库中忽略。读回文件可在本课目录执行以下命令，无需密钥。

```sh
uv run --locked python -c "from pathlib import Path; from schemas import StudySummary; print(StudySummary.model_validate_json(Path('review-card.json').read_text(encoding='utf-8')).topic)"
```

用 `SKIP_LIVE_TESTS=1 uv run --locked pytest -q -k cli` 可以在临时目录验证导出、重读、拒绝覆盖和失败时不生成文件。

## 检查结果

在本篇目录运行下面的命令，只执行离线测试。

```sh
SKIP_LIVE_TESTS=1 uv run --locked pytest -q
```

[测试代码](tests/test_lesson005.py) · 本轮 19 个离线用例通过。配置密钥后，去掉 `SKIP_LIVE_TESTS=1` 会额外执行付费联调。先前的联调结果单列在测试记录中。
