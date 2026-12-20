# 004 多轮对话与上下文压缩，模型怎么知道上一轮说了什么？

> [配套源码](https://github.com/sisyphuswxg/openai-dev-learning-notes/tree/main/004-conversations-and-compaction) · [运行指南](https://github.com/sisyphuswxg/openai-dev-learning-notes/blob/main/004-conversations-and-compaction/README.md) · [真实运行记录](https://github.com/sisyphuswxg/openai-dev-learning-notes/blob/main/004-conversations-and-compaction/demo-output.txt) · [上一课](https://github.com/sisyphuswxg/openai-dev-learning-notes/blob/main/docs/openai-003-responses-streaming-20261218.md)

## 一、让第二次提问只多一个参数

“本次发布的实验编号是什么？”在 001 里，你得把编号重新放回问题中才能可靠地答对。现在试试保留第一次回复的 ID，第二次只传问题和这个 ID。

```python
from uuid import uuid4
from openai import OpenAI

client = OpenAI()
model = "gpt-5.4-mini"
code = uuid4().hex[:12]
first = client.responses.create(
    model=model, instructions="只回复“收到”。",
    input=f"本次发布的实验编号是 {code}。", store=True,
)
reply = client.responses.create(
    model=model, previous_response_id=first.id,
    input="本次发布的实验编号是什么？只回复编号。如果不知道，只回复“不知道”。",
)
print(code, reply.output_text)
```

两列应该出现同一个随机编号。这里有个关键细节，`first.output_text` 里只有“收到”，没有编号。第二次请求能答出来，靠的是服务端根据 ID 找回了上一轮的输入和输出。

如果第一轮来自 [003 的流式请求](https://github.com/sisyphuswxg/openai-dev-learning-notes/blob/main/docs/openai-003-responses-streaming-20261218.md)，先等 `response.completed`，拿到完整响应，再保留它的 `id`。屏幕上累积的半句话不能充当回复 ID。

### 保持问题不变，把上下文分成三组

[01_previous_response_id.py](https://github.com/sisyphuswxg/openai-dev-learning-notes/blob/main/004-conversations-and-compaction/01_previous_response_id.py) 先发出一次告知，然后从同一个起点各问一遍。C 引用第一次告知的回复，和 B 的回答无关。

```sh
uv run --locked python 01_previous_response_id.py
```

```text
本地编号 4301c3645e12 首次回答 收到
A 独立 '不知道' 命中 False 输入 Token 24
B 手动历史 '4301c3645e12' 命中 True 输入 Token 51
C 串联 ID '4301c3645e12' 命中 True 输入 Token 51
```

把 B 的输入展开，就看得见多出来的内容了。下面的 `fact` 和 `question` 分别是第一次的告知和这次的提问。

```python
messages = [
    {"role": "user", "content": fact},
    {"role": "assistant", "content": first.output_text},
    {"role": "user", "content": question},
]
```

`user` 表示用户说的话，`assistant` 表示上一次模型的回答。手动拼接让你能明确选择把哪几条发出去。[build_client_history](https://github.com/sisyphuswxg/openai-dev-learning-notes/blob/main/004-conversations-and-compaction/conversation_helpers.py) 就是在做这件事。它只处理普通的文本问答，工具调用等更复杂的历史还需要保留对应条目。

C 只在本地传一个 ID，服务端仍然要处理之前的内容。**省掉的是手动传历史的步骤，历史依然计入输入用量。** 本次两条路径恰好都是 51 个输入 Token，别把这个数字当成固定开销。[对话状态与计费](https://developers.openai.com/api/docs/guides/conversation-state)

### 第一轮说“只回复收到”，为什么第二轮能回答编号？

第一次请求顶层的 `instructions` 仅作用于那次生成。串联 ID 不会自动把它作为下一轮的顶层指令。要让每轮都遵守发版审核规则，每次调用都传入这些规则。放进历史里的消息则属于上下文本身，两种位置不能混用。

还要考虑时间。这里显式传了 `store=True`，演示依赖此前回复仍可访问。若项目要求不保存响应，或需要自行控制保留哪些内容，可以选择 B，按项目的数据策略管理本地历史。

## 二、上一条回复和一整个会话，有什么区别？

设想一个发版页面有两个按钮。“换一种写法”希望从相同的旧稿另起一条分支。“接着上次讨论”则希望关闭页面后还能打开同一个工作会话。

| 方案 | 程序需要保存什么 | 更适合哪种需求 |
|---|---|---|
| 手动历史 | 允许再次发送的消息和顺序 | 自己控制材料、做删减或在本地复现 |
| `previous_response_id` | 选作起点的回复 ID | 追问上一条，或从同一起点试两版 |
| `conversation` | 持续使用的会话 ID | 多次打开同一会话，让服务端管理条目 |

`response.id` 指向一次回复。`conversation.id` 指向一个可以继续添加条目的容器。条目还有各自的 ID，读写某一条消息时会用到它。

### 给一次发版建一个临时会话

[02_conversations_crud.py](https://github.com/sisyphuswxg/openai-dev-learning-notes/blob/main/004-conversations-and-compaction/02_conversations_crud.py) 做了一个小实验。它先创建会话并修改标签，接着向会话写入“本次发版代号是 MAPLE-72”，最后才第一次调用模型。程序没有把代号重复放进问题里。

```sh
uv run --locked python 02_conversations_crud.py
```

这里是核心片段。`temporary_conversation` 是本课写的上下文管理器，每次进入都会新建会话，退出时负责清理。

```python
from conversation_helpers import MODEL, temporary_conversation

with temporary_conversation(client) as conv:
    client.conversations.items.create(
        conv.id,
        items=[{"type": "message", "role": "user", "content": "本次发版代号是 MAPLE-72。"}],
    )
    reply = client.responses.create(
        model=MODEL, conversation=conv.id, input="本次发版代号是什么？只回复代号。",
    )
    print(reply.output_text)
```

本次回答是 `MAPLE-72`。关键事实写在 `items` 里。会话上的 `metadata` 用来标记和管理会话，不要靠它给模型提供业务资料。

### 为什么一个列表有两条，另一个有三条？

把下面两行放在上面的 `with` 块内，紧跟在 `print` 后面，保持相同缩进。这样就能在脚本清理之前，分别查看这次回复的输入和整个会话。

```python
inputs = list(client.responses.input_items.list(reply.id, order="asc"))
all_items = list(client.conversations.items.list(conv.id, order="asc"))
```

```text
本次输入类型 ['message', 'message'] Beta 条数 2
会话全部条目 ['message', 'message', 'message']
```

拿一张纸写出这次对话发生的三个动作，差异就清楚了。

| 发生顺序 | 条目 | 本次输入列表 | 生成后的会话列表 |
|---|---|---|---|
| 1 | 预先写入的发版代号 | 有 | 有 |
| 2 | “本次发版代号是什么？” | 有 | 有 |
| 3 | 模型回答“MAPLE-72” | 无 | 有 |

`client.beta.responses.input_items.list` 在本次对照中也返回了两条。这里按时间升序遍历 SDK 分页对象，`list(...)` 会读完各页。长历史只想看最近几条时，别把全部内容都拉到内存里。

### 一条消息删掉了，模型还能知道代号吗？

脚本用 `items.retrieve` 核对预置条目，再调用 `items.delete` 删除它，随后列表中确实找不到这个 ID。可是第 3 条回答里也写了代号。只删除原始输入，仍然可能在剩余历史中留下同一事实。

另一个容易混淆的地方是，[删除会话](https://developers.openai.com/api/reference/resources/conversations/methods/delete)不会连带删除其中的条目。[清理代码](https://github.com/sisyphuswxg/openai-dev-learning-notes/blob/main/004-conversations-and-compaction/conversation_helpers.py)先取齐这次临时会话里的条目 ID，逐条移除，再删除容器。`finally` 让中途出错时也会进入清理流程。这些操作不等同于清除平台的所有响应记录或日志，详见[数据控制](https://developers.openai.com/api/docs/guides/your-data)。

## 三、把历史压缩以后，下一次就能少花钱吗？

上下文窗口是一次请求能容纳的材料和生成内容的范围。聊得越久，旧内容留给新问题和答案的空间就越小。上下文压缩会生成一组能继续使用的条目，其中可能有保留的原消息和服务端生成的 `compaction` 条目。

先拿一个很短的会话做实验。第一轮说发布代号，第二轮确定周五发布并复查登录，第三轮一次问回这三个事实。

```sh
uv run --locked python 03_compact_context.py
```

[03_compact_context.py](https://github.com/sisyphuswxg/openai-dev-learning-notes/blob/main/004-conversations-and-compaction/03_compact_context.py) 先用 `input_tokens.count` 对“原对话加追问”计数，再压缩原对话，最后把同一个追问接到新窗口后。下面的 `last` 是第二次回复。

```python
from conversation_helpers import continue_after_compaction

packed = client.responses.compact(model=model, previous_response_id=last.id)
follow_up = continue_after_compaction(packed.output, question)
reply = client.responses.create(model=model, input=follow_up)
```

`continue_after_compaction` 将 SDK 条目转成字典，保留全部条目及其顺序，最后追加一个用户问题。不要只挑出 `compaction`，也不要把旧窗口再拼回去。这里使用真实回复链进行压缩，保留下来的输入消息和模型输出有各自的内容类型。

```text
返回条目 {'message': 4, 'compaction': 1}
原窗口含问题 81 续聊实际输入 213
压缩调用自身消耗 207 Token
续聊回答 发布代号是 MAPLE-72，发布时间是周五，待复查项目是登录。
三个关键词命中 [True, True, True]
Beta 含压缩条目 True
```

三个事实都找回来了。看第二行，下一轮输入却多了 132 个 Token。这么短的历史里，四条消息都还在，又多了一个压缩条目。压缩调用自身的 207 是这次调用的总用量，要和下一轮输入分开记。最后一行来自另一次 Beta 对照，正常业务不用重复压缩。

我的判断是，这个例子继续用原来的回复 ID 就够了。对于长会话，再用实际的输入量、压缩本身的成本和关键事实的恢复情况共同判断。独立压缩也需要原窗口仍能放进模型的上下文，别等超限后才尝试。要按阈值自动处理，可以再读 [服务端自动压缩与独立压缩](https://developers.openai.com/api/docs/guides/compaction)。

## 四、坑与边界

下面这段调用有意指定了两份历史来源，它出现在临时会话实验中。

```python
client.responses.create(
    model=model, conversation=conv.id, previous_response_id=reply.id, input="继续",
)
```

本次返回 HTTP 400，提示两个参数互斥。选择跟随会话，或者选择从某条回复接着问。错误消息里参数名可能缩写为 `pre..._id`，测试不要比对整句英文。

| 现象 | 优先排查 |
|---|---|
| 追问突然忘记前文 | 传入的是上一次成功回复的 ID 吗？该回复是否仍可用？ |
| 规则只生效一次 | 检查本轮有没有再次传入顶层 `instructions` |
| 删除一条信息后仍能答出 | 核对其他条目，尤其是引用过它的模型回答 |
| 压缩后成本上升 | 分别看原窗口、新窗口、压缩调用自身，别只数消息条数 |

## 五、自己设计一次记忆实验

**一句话记忆点**　先决定这轮要让模型看到哪些事实，再选择由本地消息、回复 ID 或会话 ID 提供它们。

### 自测问题

1. C 组没有在本地重发原文，为什么输入用量仍然比 A 多？
2. 为什么 `input_items` 列表里没有本轮的模型回答？
3. 三个关键词都能找回，能否证明压缩后全部细节都在？

### 动手练习

1. **基础**　把两轮手动历史和一个新问题拼在一起，先在纸上预测角色顺序。
2. **进阶**　让两个追问都指向 `first.id`。第一个追问补充“测试人是小林”，第二个问测试人姓名，预测能否看到新事实。
3. **综合**　修改临时会话实验，在创建预置消息后主动抛出异常。先用本地测试验证清理顺序，再考虑真实运行。

### 参考答案

```python
from conversation_helpers import build_client_history

messages = build_client_history([("代号为 A", "收到"), ("周五发布", "收到")], "哪天发布？")
print([m["role"] for m in messages])
```

输出是 `['user', 'assistant', 'user', 'assistant', 'user']`。两条追问共享同一个起点，所以第二条不会自动获得第一条追问补充的测试人。想让它拿到这个事实，应当引用第一条追问的回复 ID。

[异常退出测试](https://github.com/sisyphuswxg/openai-dev-learning-notes/blob/main/004-conversations-and-compaction/tests/test_lesson004.py)用本地替身模拟一次中断，核对条目和会话的删除调用。检查先后顺序时还能从 `client.mock_calls` 中提取两个删除动作，确认条目在前。请只在脚本新建的临时会话里做这个实验。

**下一篇预告**　[005 结构化输出与阶段项目](https://github.com/sisyphuswxg/openai-dev-learning-notes/blob/main/docs/openai-005-structured-outputs-exercise-20261218.md) 会用手动历史构建多轮学习助手，让提问和最终卡片的预算都包括前文。
