# 003 流式输出里，哪一刻才算回答完成？

> [配套源码](https://github.com/sisyphuswxg/openai-dev-learning-notes/tree/main/003-responses-streaming) · [运行指南](https://github.com/sisyphuswxg/openai-dev-learning-notes/blob/main/003-responses-streaming/README.md) · [真实运行记录](https://github.com/sisyphuswxg/openai-dev-learning-notes/blob/main/003-responses-streaming/demo-output.txt) · [上一课](https://github.com/sisyphuswxg/openai-dev-learning-notes/blob/main/docs/openai-002-instructions-models-tokens-20261218.md)

## 一、终端已经有字了，可以点“保存”了吗？

把上一课的工单从一张增加到三张，让模型逐条审核。负责发版的同事想先看第一条，程序却在等最后一句。一次普通的同步调用，Python 要等到拿到完整的响应对象，才执行下一行 `print`。

我想把“显示草稿”和“确认结果”分开。只要有正文片段送到，就先显示。要把审核结果写进文件，再等整次请求结束。

先运行 [01_basic_stream.py](https://github.com/sisyphuswxg/openai-dev-learning-notes/blob/main/003-responses-streaming/01_basic_stream.py)。下面是最小的预览循环，脚本还会报告结束状态。

```python
from openai import OpenAI

client = OpenAI()
with client.responses.create(
    model="gpt-5.4-mini",
    input="用两句话解释为什么不能把“登录失败”直接写成“已修复登录失败”。",
    stream=True,
) as stream:
    for event in stream:
        if event.type == "response.output_text.delta":
            print(event.delta, end="", flush=True)
print()
```

```sh
uv run --locked python 01_basic_stream.py
```

我这次看到的开头是“因为‘登录失败’描述的是一个现象或问题……”。[终端记录](https://github.com/sisyphuswxg/openai-dev-learning-notes/blob/main/003-responses-streaming/demo-output.txt)里看不到字出现的先后，下一节会把收到的前四段单独打印出来。

`stream=True` 改变了调用者读取返回值的方式。现在拿到的是可迭代的事件流，每次循环收到一个事件。`end=""` 避免每段后面多一个换行，`flush=True` 要求 Python 立即刷新输出缓冲区。即使这样，代理或编辑器仍可能把几段合在一起显示。

## 二、同一次 HTTP 请求，为什么能收到这么多消息？

这种传输方式叫 SSE（Server-Sent Events）。客户端发出一次 HTTP 请求，服务端可以分多次写回事件。事件流是文本协议，事件之间用空行分隔。SDK 解析这些数据，把它们变成循环里的 Python 对象。

假设服务端依次送来“以下”“按”“开头的引号”和“可”。这次实验在 Python 里看到了如下四段。

```text
前四段 ['以下', '按', '“', '可']
```

`delta` 表示这次新增的内容。第一段就有两个汉字。它可以是标点、一小段文字，甚至只有一个换行。收到一段就追加一段，别在每次循环里重新输出已累计的全文。

### 逐条跟踪一次审核

[02_stream_events_and_metrics.py](https://github.com/sisyphuswxg/openai-dev-learning-notes/blob/main/003-responses-streaming/02_stream_events_and_metrics.py) 让模型检查三条开发记录。运行前先判断哪一条有足够证据写进更新说明。

> ① 登录失败。② 已修复离线写日记后联网时重复上传。③ 导出似乎更快了。

```sh
uv run --locked python 02_stream_events_and_metrics.py
```

这次模型认为只有第②条可以发布。把相邻的同类事件合并，我得到下面的顺序。这是一份样本，额外的消息、推理和工具都可能让序列变长。

```text
response.created
response.in_progress
  response.output_item.added
    response.content_part.added
      response.output_text.delta    × 222
      response.output_text.done
    response.content_part.done
  response.output_item.done
response.completed
```

从缩进看就容易理解，`response.output_text.done` 结束的范围只到一段文字。还可能有别的内容块、别的输出条目。`response.completed` 才说明整次响应正常完成。

如果把 `delta` 累积出的文字显示了一遍，又把 `done` 上的全文追加一遍，界面会出现重复段落。正确的分工是用增量做预览，用最终正文做核对。

## 三、量一量读者提前看到了多少

我用 `time.perf_counter()` 读同一个单调时钟的三次读数。第一次在发出请求前，第二次在收到第一个非空文本增量时，第三次在读完事件流后。

| 观察点 | 怎样计算 | 这次结果 |
|---|---|---:|
| 首段正文到达 | 第二次减第一次 | 1,595 ms |
| 流消费完毕 | 第三次减第一次 | 2,542 ms |
| 可以边读边等的时间 | 第三次减第二次 | 947 ms |

最早的 `response.created` 没有可阅读的答案。把它当成首字时间，读数会偏小。本例测量的是客户端收到首段正文的延迟，常用来近似用户感受到的首字等待时间。这个数字还没算界面渲染。

这次等了约 1.6 秒才看到开头，比结束早约 0.95 秒。它没有证明模型生成更快，也没有保证打开流式就能在一秒内出字。要比较总耗时，应当在相同任务下重复测量流式与普通请求。

### 如何拿到完整回复

[stream_metrics.py](https://github.com/sisyphuswxg/openai-dev-learning-notes/blob/main/003-responses-streaming/stream_metrics.py) 只在第一次收到非空文本时记录首段时间。观察器还会累积片段、逐类计数，并保存终态事件上的 `usage`。下面是配套脚本中最关键的一步，`display` 负责将每段即时打印。

```python
from time import perf_counter
from stream_metrics import observe

def display(text):
    print(text, end="", flush=True)

start = perf_counter()
with client.responses.stream(
    model="gpt-5.4-mini",
    instructions="你负责发版审核。请逐条说明哪些内容可以发布，哪些还需要证据，每条给一句理由。",
    input="① 登录失败。② 已修复离线写日记后联网时重复上传。③ 导出似乎更快了。",
    max_output_tokens=320,
) as stream:
    report = observe(stream, start, emit=display)
    if report.terminal == "response.completed":
        final = stream.get_final_response()
        print(report.text == final.output_text)
```

`client.responses.stream(...)` 是 SDK 的辅助入口。它会跟踪收到的事件，正常结束后能交给你组装好的响应。`get_final_response()` 不会再发一遍问题。

这次拼接结果相同，增量事件共 222 次，最终输出用量却有 226 个 Token。**事件数适合观察传输过程，计费应读取最终用量。**

如果流中没有正文，`report.first_ms` 保持 `None`。记录成 0 会把“根本没看到字”算成“瞬间出字”。

## 四、只改一个参数，把答案截到半路

保持审核任务不变，把输出预算降到 20。

```sh
uv run --locked python 02_stream_events_and_metrics.py --limit 20
```

这次屏幕上只出现了标题和一个孤零零的序号。

```text
下面按“可以发布 / 还需要证据”逐条审核：

1
```

| 信号 | 默认上限 320 | 上限 20 |
|---|---|---|
| 收到 `response.output_text.done` | 是 | 是 |
| 正文增量次数 | 222 | 17 |
| 整次响应的终态 | `response.completed` | `response.incomplete` |
| 输出 Token | 226 | 20 |
| 是否交给后续审核 | 可以检查全文 | 保留为预览，提示未完成 |

截断的流也有 `done`，这就是开头那个保存按钮不能过早亮起来的原因。这个例子还能拿到 `incomplete_details.reason`，值为 `max_output_tokens`。

本课用的 SDK 3.73.0 在没有收到 `response.completed` 时，调用 `get_final_response()` 可能抛出 `RuntimeError`。截断路径直接从事件里的 `response` 读取原因和用量。对应行为可在本地安装包的 `openai/lib/streaming/responses/_responses.py` 中查看。

## 五、坑与边界

### 开头就报 AttributeError

```python
for event in stream:
    print(event.delta)
```

上面是故意写错的片段。创建事件没有正文增量，访问它的 `delta` 就会失败。即便别的事件也叫增量，它携带的可能是工具参数。要显示回答，先判断完整的事件类型。

| 现象 | 怎么处理 |
|---|---|
| 结束才出现全部内容 | 确认用了流式入口、及时刷新终端，再检查代理与界面缓冲 |
| 收到 `response.failed` | 检查 `event.response.error`，别把预览交给下一步 |
| 收到 `error` 或迭代时抛异常 | 保留已有预览并标记失败。SDK 可能直接抛异常，不能只靠事件分支兜底 |
| 循环结束却没有终态 | 当成未确认，别把断线误判成成功 |
| 正常完成却没有正文 | 检查拒答或其他输出条目，沿用 001 的判断 |

对需要先审核才能展示的内容，我会等全文到齐再显示。用户已经读过的半句，后面即使撤回也无法消除影响。

[03_beta_stream_check.py](https://github.com/sisyphuswxg/openai-dev-learning-notes/blob/main/003-responses-streaming/03_beta_stream_check.py) 还用 `client.beta.responses.create(..., stream=True)` 做了一次独立对照。本次同样收到了文本增量与完成事件。它能说明这几个事件在样本中可用，不能证明两个入口未来的全部事件都相同。

## 六、把流写进自己的程序

**一句话记忆点**　增量驱动预览，终态决定能否使用，最终用量负责计费。

### 自测问题

1. 为什么创建事件、首段正文和整次完成要分别记录？
2. 如果已经打印增量，再打印 `output_text.done` 中的全文会怎么样？
3. 本次截断实验出现了哪些容易让程序误判成功的信号？

### 动手练习

1. **基础**　不用网络，传入“联”“网后”两个片段，拼成“联网后”。
2. **进阶**　把预览限制在前 6 个字符，但仍要完整读完流、拿到用量。
3. **综合**　模拟收到文本后断线。验证界面有预览，程序没有设置“可以保存”。

### 参考答案

```python
print("".join(["联", "网后"]))  # 联网后

def preview(limit):
    remaining = limit
    def show(delta):
        nonlocal remaining
        part = delta[:remaining]
        remaining -= len(part)
        print(part, end="", flush=True)
    return show

show = preview(6)
for delta in ["联网", "后重复上传", "，已修复"]:
    show(delta)
```

屏幕显示“联网后重复上”。在配套脚本中把 `emit=display` 改成 `emit=preview(6)`。观察器继续消费全部事件，限制的只是显示字数，这不会减少服务端生成量。

[离线测试](https://github.com/sisyphuswxg/openai-dev-learning-notes/blob/main/003-responses-streaming/tests/test_lesson003.py)的 `test_partial_text_is_preview_only` 用一个只到 `output_text.done` 的列表模拟提前结束，断言 `report.text` 有内容而 `report.terminal` 是“未收到终态”。还可以加入没有任何正文就失败的情况。

**下一篇预告**　[004 多轮与压缩](https://github.com/sisyphuswxg/openai-dev-learning-notes/blob/main/docs/openai-004-conversations-and-compaction-20261218.md) 将用一次已完成回复的 ID 继续提问，和手动补历史做对照。
