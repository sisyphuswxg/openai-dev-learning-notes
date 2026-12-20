# 005 结构化输出与阶段项目 · 让 Python 读懂工单，导出复习卡

> [配套源码](https://github.com/sisyphuswxg/openai-dev-learning-notes/tree/main/005-structured-outputs-exercise) · [运行指南](https://github.com/sisyphuswxg/openai-dev-learning-notes/blob/main/005-structured-outputs-exercise/README.md) · [真实运行记录](https://github.com/sisyphuswxg/openai-dev-learning-notes/blob/main/005-structured-outputs-exercise/demo-output.txt) · [上一课](https://github.com/sisyphuswxg/openai-dev-learning-notes/blob/main/docs/openai-004-conversations-and-compaction-20261218.md)

## 一、怎样把“待核实”交给下一段程序？

第二篇已经能让模型对“登录失败”回答“待核实”。如果我要在发版页面加一列“修复状态”，直接搜“已修复”会出什么问题？

```python
text = "尚无证据说明该问题已修复。"
print("已修复" in text)  # True
```

这句话明明表达了不确定，程序却把工单放进了已修复列表。

我需要模型交回一个独立的状态字段。`fixed` 表示原文明确说已修复，`unknown` 表示现有证据不足。先约定字段能取什么值，程序就能按值分支。

这就是结构化输出（Structured Outputs）的用处。普通 JSON 模式关注能否解析为 JSON，一份合法的 `{"result": "待核实"}` 仍然可能少了程序要读的 `state`。结构化输出还能对键名、类型和允许的取值施加约束。

### 先用 Pydantic 接住一张工单

Pydantic 是一个按类型定义解析、校验数据的 Python 库。我们先用它描述一张工单。

```python
from openai import OpenAI
from schemas import Ticket, checked_ticket

client = OpenAI()
response = client.responses.parse(
    model="gpt-5.4-mini",
    instructions="从工单提取字段。明确写已修复才标 fixed，其余标 unknown。缺少负责人填 null。平台等附加信息放到 attributes。",
    input="APP-17 登录失败。平台 iOS。",
    text_format=Ticket,
)
ticket = checked_ticket(response, "APP-17")
print(ticket.ticket_id, ticket.state, ticket.assignee)
```

期望看到 `APP-17 unknown None`。这里从本课的 [schemas.py](https://github.com/sisyphuswxg/openai-dev-learning-notes/blob/main/005-structured-outputs-exercise/schemas.py) 导入了两个名字。`Ticket` 描述一张工单，`checked_ticket` 确认这次确实产生了可以使用的工单，再交给调用方。

运行 [01_parse_pydantic.py](https://github.com/sisyphuswxg/openai-dev-learning-notes/blob/main/005-structured-outputs-exercise/01_parse_pydantic.py)。脚本还准备了一条明确说明已修复、已有负责人的记录。

```sh
uv run --locked python 01_parse_pydantic.py
```

| 原始工单 | 提取的 `state` | JSON 中的 `assignee` | Python 读到的值 |
|---|---|---|---|
| APP-17 登录失败。平台 iOS。 | `unknown` | `null` | `None` |
| APP-18 离线写日记后联网重复上传，已修复。负责人小林。 | `fixed` | `"小林"` | `"小林"` |

现在可以把 `ticket.state == "fixed"` 的工单送去人工复核，把 `unknown` 的工单退回补充材料。首个例子里的“尚无证据”也应当走第二条路径。

## 二、类型标注究竟约束了谁？

打开 [Ticket 的定义](https://github.com/sisyphuswxg/openai-dev-learning-notes/blob/main/005-structured-outputs-exercise/schemas.py)，先看这段简化代码。

```python
from typing import Literal
from pydantic import BaseModel

class Attribute(BaseModel):
    key: str
    value: str

class Ticket(BaseModel):
    ticket_id: str
    state: Literal["fixed", "unknown"]
    assignee: str | None
    attributes: list[Attribute]
```

当你调用 `responses.parse(..., text_format=Ticket)`，SDK 把 Python 模型转换为 JSON Schema，也就是一份描述 JSON 形状的规则。服务端按支持的规则约束生成，SDK 再把完成的结构化正文解析为 `Ticket`。你可以从 `response.output_parsed` 取得对象，同时用 `response.output_text` 查看原始文本。

```text
Ticket 类型 → SDK 生成 Schema → 服务端按 Schema 生成
         → SDK 解析和校验 → Python 对象 → 核对业务事实
```

`Literal` 把状态限定在两个值之内。只在普通 Python 函数参数上写类型标注，并不会自动完成这些运行时检查。这里负责检查数据的是 Pydantic。

### 空值和缺字段是两种情况

`assignee: str | None` 表示字段的值可以为空。这里没有给字段设置默认值，创建对象时仍需要提供这个键。直接在本地试，无需 API Key。

```python
from pydantic import ValidationError
from schemas import Ticket

fields = dict(ticket_id="APP-17", state="unknown", attributes=[])
print(Ticket(**fields, assignee=None).assignee)
try:
    Ticket(**fields)
except ValidationError as error:
    print(error.errors()[0]["type"])
```

第一行输出 `None`，第二行输出 `missing`。这能让接收方区分“明确没有负责人”和“生产数据的一方漏了字段”。如果再写上 `= None`，Pydantic 在本地就允许你省略这个键，语义会改变。

### 附加字段每次都不一样怎么办？

APP-17 有平台信息，APP-18 可能包含版本号和处理说明。严格模式要求对象的键是预先声明的。本例用 `list[Attribute]` 保存数量不定的附加信息，每项的键都固定为 `key` 和 `value`。第一张工单的[实际结果](https://github.com/sisyphuswxg/openai-dev-learning-notes/blob/main/005-structured-outputs-exercise/demo-output.txt)包含下面两项。

```json
[
  {"key": "platform", "value": "iOS"},
  {"key": "issue", "value": "登录失败"}
]
```

如果后续业务必须读取平台，就把它升为单独字段。键值对列表允许重复键，转换成字典前要决定遇到同名键怎么办。

## 三、绕过 Python 类型，看看请求里的格式

[02_raw_json_schema.py](https://github.com/sisyphuswxg/openai-dev-learning-notes/blob/main/005-structured-outputs-exercise/02_raw_json_schema.py) 仍然处理 APP-17。为了看清字段规则，这次只保留三个核心字段。

```python
schema = {
    "type": "object",
    "properties": {
        "ticket_id": {"type": "string"},
        "state": {"type": "string", "enum": ["fixed", "unknown"]},
        "assignee": {"type": ["string", "null"]},
    },
    "required": ["ticket_id", "state", "assignee"],
    "additionalProperties": False,
}
```

`properties` 定义允许出现的键及其类型。`required` 列出必须出现的键。`additionalProperties: False` 禁止凭空增加其他键。严格模式下，所有属性都要列进 `required`，嵌套对象也要分别关闭额外属性。未知的负责人仍要传 `"assignee": null`。

下面沿用第一节的 `client` 和上面的 `schema`，换成 `responses.create`。注意配置在 `text.format` 上。

```python
import json
from schemas import require_text

response = client.responses.create(
    model="gpt-5.4-mini",
    instructions="明确写已修复才标 fixed，其余标 unknown。未提到负责人填 null。",
    input="APP-17 登录失败。平台 iOS。",
    text={"format": {
        "type": "json_schema", "name": "ticket", "strict": True, "schema": schema,
    }},
)
data = json.loads(require_text(response))
print(data["state"], data["assignee"])
```

```sh
uv run --locked python 02_raw_json_schema.py
```

第一次得到了 `{'ticket_id': 'APP-17', 'state': 'unknown', 'assignee': None}`。第二次脚本只删去 `additionalProperties`，服务端就返回 HTTP 400，明确要求提供该字段并设为 `false`。这是格式定义有问题，换一批工单也不会修好它。

日常写 Python 我更喜欢 `parse`，字段改动可以集中在一个类里。需要在不同语言之间共享约定、检查实际请求，或者让计数和生成显式使用同一份格式时，直接传 Schema 更方便。`json.loads` 只负责解析 JSON 语法，不会替你核实工单号。

## 四、能解析出来，还要防什么？

结构保证有前提。请求要使用支持的 Schema，生成要完整，模型也没有拒答。即使这些都满足，`APP-17` 被写成 `APP-71` 仍然是一个符合字符串类型的错误答案。

| 处理顺序 | 检查 | 本课的处理 |
|---|---|---|
| 发请求或解析时 | HTTP 错误、SDK 解析错误、`ValidationError` | 停止当前处理，检查请求和输入 |
| 拿到响应后 | `status` 是否为 `completed` | 未完成时保留原因，跳过入库 |
| 遍历消息内容 | 是否出现 `type == "refusal"` | 单独报告拒答 |
| 取结果 | 正文是否为空，`output_parsed` 是否是 `None` | 没有结果就停止 |
| 交给业务 | 工单号、状态和来源能否对应 | 比对原始 ID，状态仍需查原始工单 |

[require_text 与 checked_ticket](https://github.com/sisyphuswxg/openai-dev-learning-notes/blob/main/005-structured-outputs-exercise/schemas.py) 实现了前面的响应检查和 ID 对照。`parse` 也可能在返回响应对象前就遇到解析错误，因此只检查 `response.status` 还不够。配套测试在本地构造未完成、拒答和错号三类输入，你可以逐个观察失败原因。

## 五、阶段项目 · 边提问边回答，结束时带走一张复习卡

我要把自己容易混淆的问题记下来。先问“为什么不能把登录失败改成已修复登录失败”，再追问“沿用刚才的工单，状态填什么”。最后把两轮问答整理成一张可以被别的程序读取的复习卡。

先运行 [命令行助手](https://github.com/sisyphuswxg/openai-dev-learning-notes/blob/main/005-structured-outputs-exercise/03_stage1_study_assistant.py) 的固定演示。`--output` 指定一个尚不存在的文件，省略时只在终端打印。

```sh
uv run --locked python 03_stage1_study_assistant.py --output review-card.json
```

这次卡片的主题是“工单状态判断：缺少证据时如何标注 state”。下面从程序结构看它怎样生成。

### 第一步，每次都先算完整输入

助手把对话保留在进程内的列表中。第二轮送出的内容是第一问、完整回答、第二问，再加上本轮导师规则。退出程序后不会自动恢复这个列表。选择手动历史的好处是，哪些内容送去计数，哪些内容交给模型，可以直接比对。

```python
messages = [*history, {"role": "user", "content": question}]
request = {"model": MODEL, "instructions": RULE, "input": messages}
count = check_budget(client, request, limit)
answer = stream_answer(client, request, emit)
history = [*messages, {"role": "assistant", "content": answer}]
```

这段在 [study_session.py](https://github.com/sisyphuswxg/openai-dev-learning-notes/blob/main/005-structured-outputs-exercise/study_session.py) 的循环内。`check_budget` 使用 `input_tokens.count`，超限时直接抛出异常。`stream_answer` 只把收到的文本增量交给 `emit` 显示，确认完成且有可用正文后才返回。假如流在半路断掉，最后那行更新历史的代码就不会执行。

### 第二步，导出之前也要查预算

最终请求使用 `StudySummary.model_json_schema()` 生成的格式。复习卡含主题、2 到 4 条要点、一道练习、1 到 5 的难度和下一步建议。这个类型的配置禁止额外字段。

本次演示的计数记录如下。

| 请求 | 送去计数的内容 | 输入 Token |
|---|---|---:|
| 第一问 | 导师规则与问题 | 84 |
| 第二问 | 导师规则、第一轮历史、追问 | 183 |
| 复习卡 | 总结规则、两轮完整历史、总结任务、卡片格式 | 296 |

只数新问题会漏掉第一轮，生成卡片时只数“请生成复习卡”会漏掉更多内容。助手为最终请求显式传入 `text.format`，计数和生成共用相同的输入参数，返回后再用 `StudySummary.model_validate_json` 校验。你能在[完整记录](https://github.com/sisyphuswxg/openai-dev-learning-notes/blob/main/005-structured-outputs-exercise/demo-output.txt)里看到最终卡片。

默认 `--limit 1600` 限制**每次生成的完整输入**。问答输出上限另设为 256，卡片输出上限为 512。这个限制不会自动累计整场会话的费用。完成两问和总结共会发出三次计数、三次生成。

### 第三步，验证文件真的能被另一个程序读取

在刚才的目录启动 `uv run --locked python`，读回 JSON。

```python
from pathlib import Path
from schemas import StudySummary

card = StudySummary.model_validate_json(Path("review-card.json").read_text(encoding="utf-8"))
print(card.topic)
print(len(card.key_points), card.difficulty)
```

这次读到了 3 条要点，难度为 2。再看 `next_step`，模型建议继续了解 `open` 这个状态。它可以出现在自由文本建议里，工单模型的 `state` 字段依然只允许 `fixed` 或 `unknown`。**字段约束只在声明它的地方生效。**

### 第四步，换成你自己的问题

```sh
uv run --locked python 03_stage1_study_assistant.py --interactive
```

一次输入一个问题，等回答结束后继续追问。按回车或输入 `q` 结束，最多三轮。没有提问就退出不会生成卡片。复习卡默认只打印，指定输出路径后才会写文件。即使使用 `store=False`，输入也仍会发送到 API，避免提交私密数据。

## 六、坑与边界

| 现象 | 怎么定位 |
|---|---|
| `400 Invalid schema` | 核对每个对象的 `required`、`additionalProperties` 和模型支持的 Schema 子集 |
| 只有半段 JSON | 查看未完成原因，不要给残片手工补括号后入库 |
| 第二问能答，最后没有卡片 | 检查总结是否超出输入预算、遇到拒答或校验失败 |
| 重跑提示目标文件已存在 | 改用新文件名，旧卡片不会被覆盖 |
| 结构正确，事实却错了 | 用可信记录核验 ID、状态及关键事实，不能仅依赖枚举限制 |

## 七、阶段验收

**一句话记忆点**　先设计程序能接收的字段，等响应完整、结构合法、关键事实核对通过，再决定能否保存。

### 自测问题

1. 为什么 `assignee` 允许 `null`，却仍然在 `required` 里？
2. 一张工单状态合法、工单号填错，哪一步会发现？
3. 为什么最后一条“请生成复习卡”比第一问短，输入计数反而更大？

### 动手练习

1. **基础**　在本地把状态改成 `"maybe"`，记录校验错误所在的字段。
2. **进阶**　用 `--limit 1` 运行固定演示。预测会发送哪一类请求，是否会写文件。
3. **综合**　给当前复习卡加一个导出版本，用新文件保存。旧版卡片要能读回，未知版本要被拒绝。

### 参考答案

```python
from pydantic import ValidationError
from schemas import Ticket

try:
    Ticket(ticket_id="APP-17", state="maybe", assignee=None, attributes=[])
except ValidationError as error:
    print(error.errors()[0]["loc"])  # ('state',)
```

上限 1 会在第一问的远程计数后停止，不生成回答或卡片。[预算测试](https://github.com/sisyphuswxg/openai-dev-learning-notes/blob/main/005-structured-outputs-exercise/tests/test_lesson005.py)还模拟了前两轮通过、总结阶段被拦截的情况。

文件版本可以由程序添加，不必让模型猜。下面的读写函数沿用刚才的 `Path` 和 `StudySummary`。

```python
import json

def save_card(path, card):
    payload = {"version": 1, "card": card.model_dump()}
    with path.open("x", encoding="utf-8") as file:
        json.dump(payload, file, ensure_ascii=False, indent=2)

def load_card(path):
    payload = json.loads(path.read_text(encoding="utf-8"))
    if "version" not in payload:
        return StudySummary.model_validate(payload)
    if payload["version"] != 1:
        raise ValueError("未知卡片版本")
    return StudySummary.model_validate(payload["card"])
```

用 `save_card(Path("v1.json"), card)` 创建新卡，检查 `load_card(Path("v1.json")) == card`，再确认原来的 `review-card.json` 仍然能读回。

**下一篇预告**　006 会给模型传入图片。你已经用过的输入计数和输出检查，也会用来理解图片任务。
