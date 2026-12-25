# 05 结构化输出与复习卡 · 参考答案

## 自测问题

### 1. 负责人能否留空

写了 `"assignee": null` 的那份能通过。`required` 要求结果中出现这个键，允许 `null` 表示键对应的值可以为空。省略整个键会触发缺少字段的错误。

在 [Ticket 的定义](schemas.py)里，`assignee: str | None` 允许空值，同时没有给出默认值，所以必须提供这个字段。

### 2. 格式正确却抄错了工单号

`"APP-71"` 是字符串，`"unknown"` 也是允许的状态。格式检查只能确认这两个值符合各自的填写要求。

程序应把原始工单号 `APP-17` 和模型返回的 `APP-71` 逐字比较。两者不同，要停止保存并提示核对编号。[check_ticket_id](schemas.py) 就负责这项检查，[手写 Schema 的脚本](02_raw_json_schema.py)也会调用它。

### 3. 复习卡的输入用量

计数覆盖送给模型的整份输入。第一问只有导师规则和问题，生成复习卡时还要让模型知道总结什么、按什么要求总结、怎样填写卡片。

只数最后一句会漏掉两轮完整问答、总结指令，以及 `text.format` 中规定卡片字段和取值的 JSON Schema。[学习助手](study_session.py)把这些内容和最后一句一起送去计数，所以这次得到 296 个输入 Token。

## 动手练习

以下 Python 片段都可以在[本课目录](README.md)单独离线运行。

### 1. 找出非法状态字段

```python
import pytest
from pydantic import ValidationError
from schemas import Ticket

with pytest.raises(ValidationError) as caught:
    Ticket(ticket_id="APP-17", state="maybe", assignee=None, attributes=[])

assert caught.value.errors()[0]["loc"] == ("state",)
```

`state` 只接受 `"fixed"` 或 `"unknown"`。错误位置是 `("state",)`，与负责人为空无关。

### 2. 把上限设为 1

确认 `blocked.json` 尚不存在后，运行 `uv run --locked python 03_stage1_study_assistant.py --limit 1 --output blocked.json`。第一问会先发送一次远程输入计数请求。计数超过上限，程序退出，没有生成回答、总结或文件。如果文件原本就存在，命令行会更早退出，这时连计数也不会发送。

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

### 3. 给卡片加上文件版本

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

### 4. 复现半句进入总结的问题

把错误改动留在临时副本中做实验。这个用例用完一段增量就结束，不会有完成事件。用替身检查是否进入了下一步，整个过程不访问 API。

```python
from contextlib import nullcontext
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from study_session import run_study_session

client = Mock()
client.responses.input_tokens.count.return_value.input_tokens = 30
events = [SimpleNamespace(type="response.output_text.delta", delta="只有半句")]
client.responses.stream.return_value = nullcontext(events)
screen = []
with pytest.raises(RuntimeError, match="缺少完成信号"):
    run_study_session(client, ["工单修好了吗？"], emit=screen.append)

assert "只有半句" in screen
client.responses.input_tokens.count.assert_called_once()
client.responses.create.assert_not_called()
```

如果 `stream_answer` 在缺少完成信号时把预览返回，调用方就会当成普通回答加入历史，接着计数并尝试生成卡片。此时检查会失败。修复时要让这条分支抛出异常。等流确实完成后再核对正文，调用方拿到返回值才更新历史。

再验证正常路径。在本课目录执行下面的命令。[文件测试](tests/test_lesson005.py) 用两轮完整回答生成卡片，将它写入临时目录，再用 `StudySummary` 读回，并确认第二次运行无法覆盖旧文件。

```sh
SKIP_LIVE_TESTS=1 uv run --locked pytest -q -k "stream_stops or cli_round_trip"
```
