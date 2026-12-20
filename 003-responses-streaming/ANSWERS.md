# 003 流式输出 · 参考答案

## 自测问题

### 1. 为什么要分开记三个时间点？

`response.created` 表示响应已创建。第一个非空 `response.output_text.delta` 到来时，用户才有文字可读。`response.completed` 才表示整次生成完成。[计时脚本](02_stream_events_and_metrics.py)还记录了读完整条流的耗时，方便判断预览让用户少等了多久。

### 2. 打印增量后再打印 done 会发生什么？

同一正文会显示两遍。比如两个增量分别是“联”和“网后”，随后 `response.output_text.done` 带着“联网后”。全部追加会得到“联网后联网后”。只追加增量，把完整文本留作核对。

### 3. 哪些信号容易让程序误判成功？

[输出上限为 20 的实验](demo-output.txt)里，已经收到了 17 次文字增量，还出现了 `response.output_text.done`、`response.content_part.done` 和 `response.output_item.done`。这些只说明局部内容结束。整次响应最终是 `response.incomplete`，原因为 `max_output_tokens`，预览不能作为完整回答保存。

## 动手练习

在[本课目录](README.md)运行以下独立片段。后两题用构造的事件调用[实际观察器](stream_metrics.py)，无需网络。

### 1. 基础 · 拼接正文

```python
parts = ["联", "网后"]
assert "".join(parts) == "联网后"
```

### 2. 进阶 · 只预览前六个字符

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
events.append(Event(type="response.completed", response=Event(usage=Event(output_tokens=9))))
screen = []
report = observe(events, perf_counter(), emit=preview(6, screen.append))

assert "".join(screen) == "联网后重复上"
assert report.text == "联网后重复上传，已修复"
assert report.terminal == "response.completed"
assert report.usage.output_tokens == 9
```

这里的 9 是模拟用量。把 `preview` 放进计时脚本，把 `emit=display` 改成 `emit=preview(6, display)` 即可限制终端预览。显示更少不会减少服务端生成的 Token。

### 3. 综合 · 有预览却没有完成信号

```python
from time import perf_counter
from types import SimpleNamespace as Event

from stream_metrics import observe

screen = []
events = [
    Event(type="response.output_text.delta", delta="半句"),
    Event(type="response.output_text.done", text="半句"),
]
report = observe(events, perf_counter(), emit=screen.append)
can_save = report.terminal == "response.completed" and bool(report.text.strip())

assert screen == ["半句"]
assert report.terminal == "未收到终态"
assert not can_save
```

这里用提前结束的事件列表模拟缺失终态。真实网络也可能直接抛出异常，异常分支同样要保持未保存状态。另见[事件顺序测试](tests/test_lesson003.py)。
