# 001 第一个 API 请求 · 参考答案

## 自测问题

### 1. JSON 里没有 `output_text`，Python 为什么能读到？

Python SDK 给响应对象提供了 `output_text` 属性。读取它时，SDK 遍历 `output` 中的消息，按顺序拼接各个 `output_text` 内容块的文字。推理条目可能排在消息前面，直接访问 `output[0].content[0].text` 就可能取错。可以对照[响应检查脚本](02_inspect_response.py)和[多内容块测试](tests/test_lesson001.py)。

### 2. 为什么重新分词可能低估用量？

可见文字只占输出的一部分。比如[这次 Luna 的记录](demo-output.txt)有 59 个输出 Token，其中 37 个用于推理。重新给正文分词看不到这 37 个。估算费用直接用 `usage.output_tokens`，其中已经包含推理用量，别再加一次。

### 3. 哪一段输入让 B 能答对编号？

在[编号实验](03_verify_stateless.py)里，A 只发了 `question`，B 发的是 `fact + question`。`fact` 里有本地生成的随机编号。即使重新创建客户端，只要 B 发出的输入里仍有这个事实，模型就能从中读到编号。

## 动手练习

在[本课目录](README.md)运行下面的 Python 片段，无需密钥。

### 1. 基础 · 补全故障记录

可写成“已修复切换网络后登录失败的问题”。验收时要同时保留“切换网络后”这个触发条件和“登录失败”这个现象。“已修复所有登录问题”扩大了修复范围，应退回修改。

### 2. 进阶 · 输出翻倍，总费用会翻倍吗？

使用[费用函数](cost_helper.py)里的示例单价，固定每次输入 40 个 Token，重复 1,000 次。

```python
from cost_helper import estimate_cost_usd

for output_tokens in (18, 36):
    per_call = estimate_cost_usd("gpt-5.4-mini", 40, output_tokens)
    print(f"${per_call * 1_000:.3f}")
```

两次分别是 `$0.111` 和 `$0.192`。输入部分始终是 `$0.030`，输出部分从 `$0.081` 增至 `$0.162`，所以总费用没有翻倍。

### 3. 综合 · 标记需要人工确认的回答

```python
def review_label(status, text):
    if status == "completed" and text and "重复上传" in text:
        return "待人工确认"
    return "需要复查"


assert review_label("completed", "修复了同步问题。") == "需要复查"
assert review_label("completed", "") == "需要复查"
assert review_label("incomplete", "已修复重复上传") == "需要复查"
assert review_label("completed", "已修复重复上传。") == "待人工确认"
```

在 [02_inspect_response.py](02_inspect_response.py) 中拿到响应后，调用 `review_label(response.status, response.output_text)`。试试“重复上传尚未修复”，它也会进入人工确认。这正是需要人回头核对工单的原因。
