# 03 流式输出 · 参考答案

## 自测问题

### 1. 用户等了多久才看到正文

用户等了 **0.8 秒**才看到正文，比等到生成完成再显示提前了 **1.2 秒**，即 `2.0 - 0.8`。

`response.created` 只表示响应已经创建。到 0.1 秒时还没有文字可以显示。要衡量用户何时开始阅读，得记录第一个非空文字片段到达的时间。要衡量整次生成何时完成，还要单独记录 `response.completed`。

### 2. 预览里为什么会有重复的文字

用户会看到“联网后联网后”。两个增量拼起来已经是“联网后”，最后一条事件又带回了同一段完整文字。

显示时只追加 `delta` 里的新增文字。把 `done` 里的全文单独保留，与已经拼好的文字比较。这样既能检查拼接结果，也不会重复显示。

### 3. 收到 done 就能保存吗

保存按钮应保持关闭。最后的 `response.incomplete` 表示整次生成没有完成，原因 `max_output_tokens` 说明输出额度已用完。

前三个 `done` 依次表示这段文字、这个内容块和这个输出条目结束。三条通知都只说明局部状态。即使已有 17 个片段，也可能只拼出半句话。可以保留预览并提示用户回答被截断。[截断实验的事件记录](demo-output.txt)

## 动手练习

在[本课目录](README.md)运行以下独立片段。后两题用构造的事件调用[实际观察器](stream_metrics.py)，无需网络。

### 1. 保留片段里的空格和换行

```python
parts = ["第 1", " 条", "\n待核实"]
assert "".join(parts) == "第 1 条\n待核实"
assert "".join(part.strip() for part in parts) == "第 1条待核实"
```

第二段的空格和第三段的换行都属于正文。可以在拼完后用 `text.strip()` 检查整段是否为空，显示和比对时仍然用原文。

### 2. 只预览前六个字符

把显示字数限制放在 `emit` 回调里。观察器仍然接收后面的片段和完成事件。

```python
from time import perf_counter
from types import SimpleNamespace as Event

from stream_metrics import observe


def preview(limit, write):
    remaining = limit

    def show(delta):
        nonlocal remaining
        part = delta[:remaining]
        if part:
            write(part)
            remaining -= len(part)

    return show


events = [
    Event(type="response.output_text.delta", delta=part)
    for part in ["联网", "后重复上传", "，已修复"]
]
events.append(
    Event(type="response.completed", response=Event(usage=Event(output_tokens=9)))
)
screen = []
report = observe(events, perf_counter(), emit=preview(6, screen.append))

assert "".join(screen) == "联网后重复上"
assert report.text == "联网后重复上传，已修复"
assert report.terminal == "response.completed"
assert report.usage.output_tokens == 9
```

这里的 9 是模拟用量。把 `preview` 放进计时脚本，把 `emit=display` 改成 `emit=preview(6, display)` 即可限制终端预览。显示更少不会减少服务端生成的 Token。

### 3. 迭代抛出异常后保留预览

```python
from time import perf_counter
from types import SimpleNamespace as Event
from unittest.mock import Mock

from stream_metrics import observe


def interrupted():
    yield Event(type="response.output_text.delta", delta="半句")
    raise ConnectionError("离线模拟")


screen = []
save = Mock()


def consume(events, get_final):
    try:
        report = observe(events, perf_counter(), emit=screen.append)
        final = get_final() if report.terminal == "response.completed" else None
        text = report.checked_text(final)
    except ConnectionError:
        screen.append("连接中断")
    except ValueError:
        screen.append("回答未确认")
    else:
        save(text)


get_final = Mock()
consume(interrupted(), get_final)
get_final.assert_not_called()

assert screen == ["半句", "连接中断"]
save.assert_not_called()
```

迭代抛错时，`observe` 没有返回报告。已经交给 `screen.append` 的片段仍然保留在外层列表中。正常耗尽但没有收到终态是另一种情况，另见[事件顺序测试](tests/test_lesson003.py)。
