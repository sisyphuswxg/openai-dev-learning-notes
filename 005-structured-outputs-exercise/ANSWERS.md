# 005 结构化输出与复习卡 · 参考答案

## 自测问题

### 1. assignee 允许 null，为什么还在 required 里？

[Ticket 的定义](schemas.py)是 `assignee: str | None`，没有提供默认值。字段必须出现，值可以是姓名，也可以是 `null`。没有指派负责人时应传 `"assignee": null`，直接省略这个键会触发校验错误。

### 2. 工单状态合法、编号却填错，谁能发现？

`APP-17` 与 `APP-71` 都是合法字符串，类型检查无法判断原工单是哪一个。[checked_ticket](schemas.py) 取出解析结果后，比较 `ticket.ticket_id` 和调用方提供的 `expected_id`，不一致就拒绝交给后续程序。

### 3. 最后一句很短，为什么生成复习卡时输入更多？

[会话代码](study_session.py)把前面的每轮问答、总结指令、最后的请求和 `text.format` 中的卡片 Schema 一起交给计数接口。只计算“请生成复习卡”这几个字，会漏掉历史和格式要求。

## 动手练习

以下 Python 片段都可以在[本课目录](README.md)单独离线运行。

### 1. 基础 · 找出非法状态字段

```python
import pytest
from pydantic import ValidationError
from schemas import Ticket

with pytest.raises(ValidationError) as caught:
    Ticket(ticket_id="APP-17", state="maybe", assignee=None, attributes=[])

assert caught.value.errors()[0]["loc"] == ("state",)
```

`state` 只接受 `"fixed"` 或 `"unknown"`。错误位置是 `("state",)`，与负责人为空无关。

### 2. 进阶 · 把上限设为 1

运行 `uv run --locked python 03_stage1_study_assistant.py --limit 1` 时，第一问会先发送一次远程输入计数请求。计数超过上限，程序退出，没有生成回答、总结或文件。即使通过 `--output` 指定了一个新路径，也不会写入。

下面用替身复现拦截过程，不发真实请求。

```python
from unittest.mock import Mock

import pytest
from study_session import run_study_session

client = Mock()
client.responses.input_tokens.count.return_value.input_tokens = 2
with pytest.raises(ValueError, match="超过上限 1"):
    run_study_session(client, ["第一问"], limit=1, emit=print)

client.responses.input_tokens.count.assert_called_once()
client.responses.stream.assert_not_called()
client.responses.create.assert_not_called()
```

[预算测试](tests/test_lesson005.py)还覆盖了另一条路径，前两轮问答成功，最后生成复习卡时超限。

### 3. 综合 · 给卡片加上文件版本

版本号由导出程序写入。旧文件直接存卡片，新文件把卡片放进 `card` 字段。遇到不认识的版本时停止解析，避免把新版字段误当作旧数据。

```python
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest
from schemas import StudySummary


def save_card(path, card):
    payload = {"version": 1, "card": card.model_dump()}
    with path.open("x", encoding="utf-8") as file:
        json.dump(payload, file, ensure_ascii=False, indent=2)


def load_card(path):
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError("卡片文件必须是 JSON 对象")
    if "version" not in payload:
        return StudySummary.model_validate(payload)
    version = payload["version"]
    if type(version) is not int or version != 1:
        raise ValueError("未知卡片版本")
    return StudySummary.model_validate(payload.get("card"))


card = StudySummary(
    topic="工单审核",
    key_points=["检查状态", "核对工单号"],
    practice_question="证据不足时选什么状态？",
    difficulty=1,
    next_step="加入一条反例",
)

with TemporaryDirectory() as folder:
    old = Path(folder) / "review-card.json"
    new = Path(folder) / "v1.json"
    unknown = Path(folder) / "future.json"
    old.write_text(card.model_dump_json(), encoding="utf-8")
    save_card(new, card)
    assert load_card(old) == load_card(new) == card
    with pytest.raises(FileExistsError):
        save_card(new, card)
    unknown.write_text('{"version": 2}', encoding="utf-8")
    with pytest.raises(ValueError, match="未知卡片版本"):
        load_card(unknown)
```

用临时目录验证，原来的复习卡不会被改动。实际接入时，把[命令行助手](03_stage1_study_assistant.py)末尾写文件的部分替换成 `save_card(args.output, card)`，保留已有的路径检查。
