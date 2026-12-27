# 08 参考答案

## 自测问题

### 1. 两种流里的完成事件

在 Responses 中，`response.output_text.done` 只表示一块文字结束。要确认整次生成完成，还要看 `response.completed`，再检查正文是否可用。

已录文件的转写流使用另一套事件。`transcript.text.delta` 带来新增片段，`transcript.text.done` 返回完整转写。两套事件都可能以 `done` 结尾，判断时要看完整的事件名和它对应的内容。

### 2. 工单号在哪一步出错

转写先把“十七”听成了“时期”，工单号 17 这条线索丢了。提取时又把错误码 403 填进工单号字段。转写稿里有证据支持错误码 403，却没有可靠的工单编号，这时应提示回听。

只看 JSON 能发现两个字段都写了 403，却无法知道录音说了什么、转写稿漏了什么。把录音与转写稿对照，再把转写稿与字段对照，才能分清两次错误。[两轮实验记录](demo-output.txt)

### 3. 原文对得上，任务就完整了吗

还不能直接派发。提取结果保留了“复测登录”，却漏了期限“周五前”。逐字匹配只能证明这几个字确实出现过，还要检查任务所需的时间条件有没有保留下来。

“负责人还没确定”说明目前无法填写姓名，留空合理。应保留完整的任务要求“周五前复测登录”，等负责人确认后再派发。

## 动手练习

### 1. 分离显示与存储

[完整脚本](question_01_owner_display.py)用同一条记录核对显示文案和保存的值。

```python
def owner_label(owner):
    return "待指派" if owner is None else owner


row = {"owner": None}
assert owner_label(row["owner"]) == "待指派"
assert row["owner"] is None
```

### 2. 期限也要保留出处

```python
from meeting import Notes


class TimedNotes(Notes):
    deadline: str | None


def check(text, deadline):
    item = TimedNotes(
        ticket_number="17",
        code_text=None,
        task="复测登录",
        owner=None,
        deadline=deadline,
    )
    if item.deadline is None:
        return True
    return bool(item.deadline.strip()) and item.deadline in text


assert check("周五前复测登录", "周五前")
assert check("复测登录", None)
assert not check("复测登录", "周五前")
assert not check("复测登录", "")
assert not check("复测 登录", " ")
```

[完整脚本](question_02_deadline_evidence.py)只用 `None` 表示未填写。Python 中 `"" in "复测登录"` 为真，转写里也可能有空格。先用 `strip()` 排除空白，再用未经修改的期限核对原话。

如果接入真实提取，记得在副本里更新 `text_format` 和提取规则。这个检查无法识别“原文有期限但模型漏填”。

### 3. 周次不能省略

[完整脚本](question_03_week_deadline.py)对照“本周五前”和“下周五前”，再试一次只摘出“周五前”的情况。

```python
import re


def matches(text, deadline):
    match = re.search(r"(?:本周|下周)五前", text)
    return (match.group() if match else None) == deadline


assert matches("本周五前复测", "本周五前")
assert matches("下周五前复测", "下周五前")
assert not matches("下周五前复测", "周五前")
```

这条规则只覆盖题目中的两种表达。没有日期和时区信息时，保留原话更容易复核。
