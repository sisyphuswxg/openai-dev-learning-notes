# 002 指令、选模型和预算 · 参考答案

## 自测问题

### 1. B 组的文案为什么不合格？

原工单只有“登录失败”。[B 组的文案](demo-output.txt)补上了“已修复”，还建议用户重试。工单没有给出修复证据。验收时先检查事实，再看文案是否通顺。按 C 组的规则，这张工单应返回“待核实”。

### 2. 为什么温度降低可能让错误更稳定？

假设给定上下文后，模型本来就更倾向于接着写“已修复”。降低温度会让高概率候选更占优势，却没有提供新的工单证据。要解决这个误报，先明确证据不足时的处理规则，再用反例验证。

### 3. 输入量刚好等于上限时会生成吗？

在[预算函数](model_catalog.py)里，阻止生成的条件是 `count > max_input`。计数 61、上限 61 时允许生成，改成上限 60 就会拦截。两次都要先计数，输出还受 `max_output_tokens` 单独限制。

## 动手练习

下面两段代码可以在[本课目录](README.md)独立运行，无需密钥。

### 1. 基础 · 已定位，修复中

“登录失败，已定位，修复中”应返回“待核实”。定位原因和着手修复都不足以证明已经修好。还可以加一条“已修复，随后回滚”，检查规则能否处理状态变化。

### 2. 进阶 · 两道题各跑 1,000 遍

[实测记录](demo-output.txt)中，两题分别输入 47、61 个 Token。Mini 分别输出 7、20 个，Luna 分别输出 32、78 个。先算一对题，再乘以 1,000。

```python
from model_catalog import estimate_usd

for model, outputs in [("gpt-5.4-mini", (7, 20)), ("gpt-6-luna", (32, 78))]:
    pair = estimate_usd(model, 47, outputs[0]) + estimate_usd(model, 61, outputs[1])
    print(model, f"${pair * 1_000:.4f}")
```

按相同用量重复，Mini 估算为 `$0.2025`，Luna 为 `$0.0658`。实际生成长度可能变化。

### 3. 综合 · 证明超限后没有生成

用替身固定计数为 61。先验证上限 60 时拒绝，再验证上限 61 时只放行一次。

```python
from unittest.mock import Mock

import pytest
from model_catalog import NOTE, RULE, ask_if_under_budget

client = Mock()
client.responses.input_tokens.count.return_value.input_tokens = 61
request = {"model": "gpt-5.4-mini", "instructions": RULE, "input": NOTE}

with pytest.raises(ValueError, match="61 > 60"):
    ask_if_under_budget(client, request, max_input=60, max_output=80)

client.responses.input_tokens.count.assert_called_once_with(**request)
client.responses.create.assert_not_called()

ask_if_under_budget(client, request, max_input=61, max_output=80)
client.responses.create.assert_called_once_with(**request, max_output_tokens=80)
```

只捕获异常，无法排除“先生成再报错”。`assert_not_called()` 才能检查生成调用确实没有发生。另见[边界测试](tests/test_lesson002.py)。
