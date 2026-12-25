# 04 多轮对话、会话管理与上下文压缩 · 参考答案

## 自测问题

### 1. 用回复 ID 追问时的输入用量

看 [02_compare_history.py](02_compare_history.py#L32-L43) 中 A 和 C 的两次请求。C 通过 `previous_response_id` 找回了上一轮的输入和回答。客户端发出新问题时只需附上回复 ID，模型仍然要读包含编号的历史。A 的输入里只有新问题。

[这次记录](demo-output.txt)中两次输入用量相差 `50 - 24 = 26` 个 Token。这个差值反映了引入历史后整份输入的用量变化，不能用来推算回复 ID 这串字符有多长。

### 2. 本轮输入与会话记录

本轮输入有两条，依次是预先存入的发版代号和用户要求复述代号的追问。它们都是用户消息，角色顺序是 `user`、`user`。

会话里还多了模型回答的“MAPLE-72”，角色是 `assistant`。这条消息是本轮的输出。查看 `reply.output` 可以找到输出条目，只取回答文字可以读 `reply.output_text`。对照 [03_conversations.py 中的两次查询](03_conversations.py#L8-L16)，可以看出一次用的是回复 ID，另一次用的是会话 ID。

### 3. 压缩后的事实核对

[04_compact_context.py 中的 run_followup](04_compact_context.py#L66-L79) 只检查三个词有没有出现在这次回答里。即使模型把某件事说反了，关键词检查也可能通过。

核对时要看 MAPLE-72 是否仍是发布代号，周五是否指发布日，登录是否仍需在发布前复查。尤其要查否定词和先后顺序。即使这三项事实都核对无误，也只能说明这次问到的内容回答正确。

## 动手练习

### 1. 两轮历史加上一个新问题

在 [00_history.py](00_history.py) 所在目录，用 Python 运行下面几行。这个检查不需要密钥。

```python
from conversation_helpers import build_client_history

turns = [("代号为 A", "收到"), ("周五发布", "收到")]
messages = build_client_history(turns, "哪天发布？")
roles = [item["role"] for item in messages]
assert roles == ["user", "assistant", "user", "assistant", "user"]
```

前两轮各有一问一答。最后一条是尚未回答的新问题，所以只有一个 `user`。

### 2. store 设错、对话分支与失败后的进度保留

```text
first（告知实验编号，store=True）
├── second（补充“测试人是小林”，误设 store=False）
│   └── third（引用 second.id → 找不到被保存的回复，请求会报错失败）
└── branch（引用 first.id → 正常返回，但只看得到第一轮的编号，看不到“小林”）
```

- **`third` 会失败**：因为 `second` 设了 `store=False`，服务端没有保存这份回复供后续引用，`third` 传 `previous_response_id=second.id` 时无法找回上一轮。
- **`branch` 能正常返回，但看不到“小林”**：它引用的是 `store=True` 的 `first.id`，历史里只有第一轮的实验编号和“收到”，没有第二轮补充的测试人信息。
- **修复方法**：把 `second` 的 `store` 改为 `True`，等 `second` 确认完成后，`third` 再传 `previous_response_id=second.id`，服务端就会沿着 `second → first` 把两轮信息一起带进来。
- **循环里第 2 轮失败时**：参照 [01b_chat.py](01b_chat.py#L21-L37)，只有请求成功且回答通过 `completed_text` 检查后才更新 `last_response_id`。第 2 轮失败不会更新进度，所以第 3 轮的 `previous_response_id` 仍应指向第 1 轮（`first.id`），并且需要重新发送第 2 轮那句补充信息。

### 3. 关键词都出现了，决定却变了

例如“MAPLE-72 的周五发布计划已经取消，登录也不用再复查。”三个关键词都会命中，后两个决定却都错了。

| 要核对的事实 | 原对话给出的信息 | 这句话表达的意思 | 通过 |
|---|---|---|---|
| 发布代号 | MAPLE-72 | MAPLE-72 | 是 |
| 最终发布时间 | 周五 | 取消周五发布 | 否 |
| 发布前的检查 | 仍需复查登录 | 免去登录复查 | 否 |

再把表格拿去核对原窗口和压缩后的回答。若两边都错了，还需回看原始对话与提问，不能直接认定是压缩丢了信息。
