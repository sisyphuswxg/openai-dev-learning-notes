# 002 用工单试验指令、选择模型并控制 Token 预算

[阅读教程](https://github.com/sisyphuswxg/openai-dev-learning-notes/blob/main/docs/openai-002-instructions-models-tokens-20261218.md) · [实测输出](https://github.com/sisyphuswxg/openai-dev-learning-notes/blob/main/002-instructions-models-tokens/demo-output.txt) · [测试记录](https://github.com/sisyphuswxg/openai-dev-learning-notes/blob/main/002-instructions-models-tokens/pytest-output.txt)

## 在仓库根目录开始

```sh
cd 002-instructions-models-tokens
uv sync --locked
SKIP_LIVE_TESTS=1 uv run --locked pytest -q
```

使用 Python 3.14 和 uv。以上测试无需密钥。运行以下示例前，请按 [001](https://github.com/sisyphuswxg/openai-dev-learning-notes/blob/main/docs/openai-001-first-api-call-20261217.md) 配置 `OPENAI_API_KEY`。脚本使用虚构数据，调用真实 API 会产生用量。

## 实验顺序

| 运行命令 | 对照源码 | 观察重点 |
|---|---|---|
| `uv run --locked python 01_instructions_and_params.py` | [打开脚本](https://github.com/sisyphuswxg/openai-dev-learning-notes/blob/main/002-instructions-models-tokens/01_instructions_and_params.py) | 固定工单，比较三种指令、截断和参数错误 |
| `uv run --locked python 02_models_catalog.py` | [打开脚本](https://github.com/sisyphuswxg/openai-dev-learning-notes/blob/main/002-instructions-models-tokens/02_models_catalog.py) | 只读查询模型目录，两张工单各试两款模型 |
| `uv run --locked python 03_count_tokens_before_call.py` | [打开脚本](https://github.com/sisyphuswxg/openai-dev-learning-notes/blob/main/002-instructions-models-tokens/03_count_tokens_before_call.py) | 超限拦截、放行、对照输入用量 |

[规则和预算函数](https://github.com/sisyphuswxg/openai-dev-learning-notes/blob/main/002-instructions-models-tokens/model_catalog.py)集中定义本课用到的两款模型与单价。第一个脚本会有意触发一次温度参数错误。第二个脚本会跳过目录里不可见的候选模型，不会删除模型。第三个脚本会把输入先发到计数端点。

## 验证记录

2026-12-20 执行 `uv run --locked pytest -q -rA`。[测试集](https://github.com/sisyphuswxg/openai-dev-learning-notes/blob/main/002-instructions-models-tokens/tests/test_lesson002.py) 中 7 个离线用例、2 个联调用例通过。未提供密钥或设置 `SKIP_LIVE_TESTS=1` 时，联调用例会跳过。
