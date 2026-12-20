# 004 多轮对话与上下文压缩 · 参考答案

## 自测问题

### 1. C 组只传了回复 ID，为什么输入用量比 A 多？

A 的模型输入只有这次问题。C 通过 `previous_response_id` 找回上一轮的输入和回答，模型还要处理这些历史内容。[对照记录](demo-output.txt)里 A 用了 24 个输入 Token，C 用了 51 个。客户端少传了原文，模型仍然读到了它。

### 2. 为什么 input_items 中没有本轮回答？

`responses.input_items.list(reply.id)` 查询用于生成这次回复的输入。本轮生成的条目属于 `reply.output`。如果回复与会话关联，生成完成后还能在会话条目列表中看到它。[会话实验](02_conversations_crud.py)里，一条预置消息加一条问题组成两条输入，加上回答后会话里有三条记录。

### 3. 找回三个关键词，能证明全部细节都在吗？

只能说明这三项检查通过了。试着再问“哪个版本明确排除了这个问题？”和“谁更正了最初的判断？”，检查否定、先后顺序和人物关系。还应分别记录压缩本身的开销和下一轮输入量，避免把答对和省钱混为一谈。

## 动手练习

下面的 Python 片段在[本课目录](README.md)独立运行，无需密钥。

### 1. 基础 · 两轮历史加上一个新问题

```python
from conversation_helpers import build_client_history

turns = [("代号为 A", "收到"), ("周五发布", "收到")]
messages = build_client_history(turns, "哪天发布？")
roles = [item["role"] for item in messages]
assert roles == ["user", "assistant", "user", "assistant", "user"]
```

前两轮各有一问一答。最后一条是尚未回答的新问题，所以只有一个 `user`。

### 2. 进阶 · 两次追问都指向 first.id

```text
first（只含发布编号）
├── second（补充“测试人是小林”）
└── third（询问“测试人是谁？”）
```

在[回复 ID 实验](01_previous_response_id.py)中，若两个追问都引用 `first.id`，它们共享相同起点。第三次请求没有收到“小林”这个新事实，即使猜对也不能证明它看到了前一个分支。把第三次的 `previous_response_id` 改为 `second.id`，再用随机测试人代号做对照。

### 3. 综合 · 异常后先删除条目，再删除会话

用本地替身模拟刚写入一条消息就出错。直接检查[临时会话管理器](conversation_helpers.py)的实际调用顺序。

```python
from types import SimpleNamespace
from unittest.mock import Mock, call

import pytest
from conversation_helpers import temporary_conversation

client = Mock()
conversations = client.conversations
conversations.create.return_value.id = "temporary"
conversations.items.list.return_value = [SimpleNamespace(id="seed")]
conversations.delete.return_value.deleted = True

with pytest.raises(RuntimeError, match="模拟中断"):
    with temporary_conversation(client) as conv:
        conversations.items.create(
            conv.id, items=[{"type": "message", "role": "user", "content": "测试"}]
        )
        raise RuntimeError("模拟中断")

assert conversations.mock_calls[-2:] == [
    call.items.delete("seed", conversation_id="temporary"),
    call.delete("temporary"),
]
```

即使异常向外传播，`finally` 也会执行。只检查两个方法都调用过，无法发现删除顺序颠倒的问题。另见[异常退出测试](tests/test_lesson004.py)。
