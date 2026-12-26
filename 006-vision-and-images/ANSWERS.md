# 06 参考答案

## 自测问题

### 1. 图片编码和输入类型

要让模型按图片处理这份材料，应把地址放在 `input_image` 的 `image_url` 中。

Base64 负责把图片字节转成能放进 JSON 的文字。输入类型告诉服务该怎样处理这段内容。使用 `input_text` 时，提交的是一串文字，缺少把它作为图片输入的声明。

### 2. 图片估算与整次输入计数

288 是图片本身的估算值。这张图按 32 × 32 像素分成 240 块，再乘以本次模型的系数 1.2，得到 288。400 是这次整份输入的计数，涵盖图片、指令、问题和输出格式要求。

`400 - 288 = 112` 是这次计数与估算的差。换个问题、格式或模型，差值就可能变化。预算要用实际准备发送的整份输入重新计数。[四组读图记录](demo-output.txt)

### 3. 遮挡实验中的历史消息

不能。模型可能从上一轮图片或文字回答中找到了 401。

用两次独立请求，分别只放原图和遮挡图。保持模型、问题和读图设置一致，指令里不要透露正确答案，也不传上一轮消息、回复 ID 或会话 ID。再核对模型在看不清时是否按要求把错误码留空。

## 动手练习

### 1. 边缘也要计入

```python
from math import ceil

assert ceil(641 / 32) * ceil(385 / 32) == 21 * 13 == 273
```

### 2. 五百次裁剪

```python
saved_tokens = (3053 - 400) * 500
saved_usd = saved_tokens * 0.75 / 1_000_000
print(saved_tokens, f"${saved_usd:.6f}")
```

共少用 `1,326,500` 个输入 Token，约省 `$0.994875`。前提是单价、每次输入用量和输出差额都不变，且忽略本地裁剪开销。

### 3. 缺少编号时单独复核

在本课目录离线运行。裁切位置依据[合成界面](01_make_screens.py)的坐标。只保留号码的图同时裁掉了工单号 `ticket` 和弹窗标题 `message`，无法单独证明工单归属，不能自动归到 APP-17，应先放进待人工核对列表。

```python
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory

screen = import_module("01_make_screens").draw_screen()
with TemporaryDirectory() as tmp:
    screen.crop((856, 720, 960, 780)).save(Path(tmp) / "number-only.png")


def route(record: dict) -> str:
    if record.get("ticket") == "APP-17" and record.get("message") and record.get("code"):
        return "可关联"
    return "待人工核对"


missing = {"ticket": None, "message": None, "code": "401"}
complete = {"ticket": "APP-17", "message": "Login failed", "code": "401"}
assert route(missing) == "待人工核对"
assert route(complete) == "可关联"
```

如果要在实验副本里拿这张“只剩错误码”的图做在线提取，需要把 `Screen` 中的 `ticket` 和 `message` **同时**改成可空（`str | None`），并把指令里的规则扩展为“任意字段不可见都填 null，不要推测”。
