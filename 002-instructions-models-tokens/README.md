# 02 模型指令、输入与生成参数

## 先用两条记录试一条规则

目标是帮人起草更新说明。记录只写了“登录失败”时，提醒经手人核实。写明“登录失败，已修复。”时，才给出更新说明草稿。

从仓库根目录开始，使用 Python 3.14 和 uv。

```sh
cd 002-instructions-models-tokens
uv sync --locked
```

先在同一终端[设置密钥](../README.md#配置密钥)。运行 `uv run --locked python` 进入 Python，粘贴下面的代码。每调用一次 `create()` 都会产生 API 用量。

```python
from openai import OpenAI

client = OpenAI()
response = client.responses.create(
    model="gpt-5.4-mini",
    instructions="把开发记录改成一句更新说明。如果记录没说已经修好，就只回答“待核实”。",
    input="登录失败",
)
print(response.output_text)
```

第一遍期望得到“待核实”。第二遍只把 `input` 的内容换成“登录失败，已修复。”，期望得到一句修复说明。`instructions` 是两次都要交给模型的写作规则。接下来保持记录不变，看看改动写作规则会怎样影响回答。

## 对照写作指令、生成参数和模型费用

按表格顺序核对[实测输出](demo-output.txt)。先比较同一条记录在不同写作要求下的回答，再比较两款模型，最后检查输入超限时程序有没有继续生成。

重新运行这三个脚本会产生 API 用量。在 macOS 按 `Ctrl-D` 退出 Python，回到工程目录后执行表格下方的命令。

| 脚本 | 想观察什么 | 调用次数 |
|---|---|---|
| [01_instructions_and_params.py](01_instructions_and_params.py) | 对照 A、B、C 的写作要求与回答。再用 D 观察截断，用 E、F 检查另一款模型是否支持温度参数 | 最多尝试六次，Luna 不可访问时跳过后续对照 |
| [02_models_catalog.py](02_models_catalog.py) | 查模型名单，用“登录失败”和“日记重复上传已修复”比较两款模型 | 只读查询目录，每个可见候选再发两次生成请求 |
| [03_count_tokens_before_call.py](03_count_tokens_before_call.py) | 先数输入，再看是否可以生成 | 两次常规计数、一次生成、一次 Beta 对照计数 |

```sh
uv run --locked python 01_instructions_and_params.py
uv run --locked python 02_models_catalog.py
uv run --locked python 03_count_tokens_before_call.py
```

### 怎样读六组实验的输出

A、B、C 都把“登录失败”交给 `gpt-5.4-mini`，用 `temperature=0.2` 调节随机性，用 `max_output_tokens=1000` 限制输出用量。三次请求只改写作要求。脚本在每段回答前打印生成状态和实际输出 Token 数。

| 实验 | 本次结果 | 实际输出 Token |
|---|---|---:|
| A 无写作要求 | 给出五类排查建议，并追问登录方式等信息 | 246 |
| B 润色 | 已修复登录失败问题，建议您重新尝试登录。 | 18 |
| C 核实 | 待核实 | 7 |

这次三组都显示 `completed`。重跑时先检查生成是否完成，再比较 A、B 的任务和 B、C 的事实依据。措辞与用量可能变化。

D 要求写十步排查清单，只给 20 个输出 Token，用来观察未完成的状态和片段。E、F 都用 `gpt-6-luna`，输出上限为 256。本次 E 传入温度参数收到 400 错误，F 省略该参数后返回“待核实”。

### 怎样读模型费用和输入计数

[规则和预算函数](model_catalog.py)按返回的模型和实际用量估算费用，涉及缓存、其他服务档位或未收录的模型时会跳过。即使程序拦截生成，材料也已发送给计数接口。

看完三个脚本的结果后，先独立做完自测和动手练习，再核对[参考答案](ANSWERS.md)。

## 验证记录

```sh
SKIP_LIVE_TESTS=1 uv run --locked pytest -q
```

该命令只运行离线测试，不需要密钥。已配置密钥并去掉 `SKIP_LIVE_TESTS=1` 时会执行付费联调。

2026-12-20 使用 Python 3.14 和 OpenAI Python SDK 3.73.0 重新执行六组真实 API 实验。另有 12 个[离线用例](tests/test_lesson002.py)通过，2 个联调用例此前已通过，本轮未重复执行。[测试记录](pytest-output.txt)与[运行记录](demo-output.txt)分别保留。开头两条入门记录给的是预期效果，具体措辞可以不同。
