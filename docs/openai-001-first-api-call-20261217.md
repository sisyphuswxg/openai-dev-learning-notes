# 001 用第一个 OpenAI API 请求，把开发记录写成更新说明

> [配套源码](https://github.com/sisyphuswxg/openai-dev-learning-notes/tree/main/001-first-api-call) · [运行指南](https://github.com/sisyphuswxg/openai-dev-learning-notes/blob/main/001-first-api-call/README.md) · [真实运行记录](https://github.com/sisyphuswxg/openai-dev-learning-notes/blob/main/001-first-api-call/demo-output.txt)

## 前置知识清单

- 会给 Python 函数传参数、读对象属性、写 `if` 和 `for`。
- 能在终端切换目录，已安装 [uv](https://docs.astral.sh/uv/getting-started/installation/)。项目使用 Python 3.14，依赖版本由 `uv.lock` 固定。
- 跟着运行需要可用的 OpenAI API Key。暂时没有密钥，可以先读运行记录，文中的费用练习和离线测试照样能做。

## 一、先让 Python 写一句更新说明

日记 App 要发版了，开发记录里有这么一行。

> 离线写日记，联网后会重复上传，已修复。

我想把它放进用户看到的更新说明。用 Python 加上“本次更新”四个字很容易，麻烦的是把这条速记改成一句自然的话，还得保留两个事实。**什么时候出问题？修好的是哪个问题？**

让模型起草一句话，先用原始记录检查内容，再看看 Python 到底收到了什么、这次调用花了多少钱。

### 准备环境与密钥

从仓库根目录执行一次。后面的命令都在这个子目录运行。

```sh
cd 001-first-api-call
uv sync --locked
```

在 [API Keys 页面](https://platform.openai.com/api-keys) 创建项目密钥。它用来验证调用方的身份和权限，请求产生的用量记在相应的项目下。即使已经订阅 ChatGPT，也要单独确认 [API 计费设置](https://help.openai.com/en/articles/9039756-managing-billing-for-chatgpt-and-the-api-platform)。

如果当前终端已经设置了 `OPENAI_API_KEY`，直接跳到代码。否则，在 macOS 默认的 zsh 中逐行执行下面的命令。运行第一行后粘贴密钥并按回车，输入时屏幕不会显示字符。

```zsh
read -rs "OPENAI_API_KEY?粘贴 API Key 后按回车（输入隐藏） "
printf "\n"
export OPENAI_API_KEY
[[ -n "$OPENAI_API_KEY" ]] && echo "已配置"
```

看到“已配置”只说明变量有值。它会传给这个终端启动的 Python 进程，换一个窗口可能就读不到了。密钥请留在自己的开发环境或服务端，别写进源码、截图或发给用户的 App。[密钥安全建议](https://help.openai.com/en/articles/5112595-best-practices-for-api-key-safety)

### 第一次调用

打开 [01_hello.py](https://github.com/sisyphuswxg/openai-dev-learning-notes/blob/main/001-first-api-call/01_hello.py)。`openai` 是官方给 Python 开发者提供的工具包，通常叫 SDK。

```python
from openai import OpenAI

client = OpenAI()  # 从环境变量 OPENAI_API_KEY 读取密钥

response = client.responses.create(
    model="gpt-5.4-mini",
    input="把这条开发记录改成一句给用户看的更新说明，只输出这句话。离线写日记，联网后会重复上传，已修复。",
)
print(response.output_text)
```

下面这条命令会发送一次真实请求，按 API 用量计费。本篇只用虚构的开发记录，你也可以用它们完成全部练习。

```sh
uv run --locked python 01_hello.py
```

这是我这次运行的结果。

```text
已修复离线写日记在联网后重复上传的问题。
```

“离线写日记在联网后”读着有点绕。我会改成“离线写好的日记，恢复联网后不会再重复上传了。”两句都保留了触发条件和修复结果。要是模型写成“已支持离线写日记”，哪怕语句再流畅，也把修复旧问题写成了新增功能。

你运行时的措辞可能不同。先用这两个事实判断回答是否合格。

## 二、从 `create()` 到 `output_text`，数据走了哪几步？

`OpenAI()` 创建了一个客户端，负责读取配置、准备请求和解析响应。运行到 `client.responses.create(...)` 时，程序才会把任务发给远端模型。双方通过 HTTPS 通信，用 JSON 这种文本格式表示字段和值。

```text
Python 传入 model 和 input
    ↓ SDK 把参数编码为 JSON，在请求头里带上密钥
HTTPS 请求  POST https://api.openai.com/v1/responses
    ↓ 服务端检查权限、处理输入、生成回答并统计用量
JSON 响应  包含 id、status、model、output、usage 等字段
    ↓ SDK 解析
Python 的 Response 对象
    ↓ 读取 output_text
可打印的字符串
```

去掉与本课无关的请求头，刚才的 HTTP 请求可以简化成这样。这里的占位符只用于说明密钥的位置。

```http
POST /v1/responses HTTP/1.1
Host: api.openai.com
Authorization: Bearer <OPENAI_API_KEY>
Content-Type: application/json

{
  "model": "gpt-5.4-mini",
  "input": "把这条开发记录改成一句给用户看的更新说明，只输出这句话。离线写日记，联网后会重复上传，已修复。"
}
```

`model` 选择处理任务的模型，`input` 是交给模型的内容。这里传一个字符串就可以。把密钥写进 `input` 会把它当成任务材料发送，鉴权要用的是请求头里的密钥。

网上也常见 `client.chat.completions.create(messages=...)`。那是另一个仍受支持的接口。新项目按 [官方迁移指南](https://developers.openai.com/api/docs/guides/migrate-to-responses) 从 Responses API 开始，先掌握这一组对应关系就够了。

| 接口 | 传入用户问题 | 读取普通文本回答 |
|---|---|---|
| `client.responses.create` | `input="你好"` | `response.output_text` |
| `client.chat.completions.create` | `messages=[{"role": "user", "content": "你好"}]` | `response.choices[0].message.content` |

## 三、把一次回复拆开看

接下来运行 [02_inspect_response.py](https://github.com/sisyphuswxg/openai-dev-learning-notes/blob/main/001-first-api-call/02_inspect_response.py)。它用同样的输入**重新请求一次**。这一点很重要，下面的用量只属于这次请求。

```sh
uv run --locked python 02_inspect_response.py
```

```text
回复 ID  resp_01c86d…
请求模型 gpt-5.4-mini → 返回模型 gpt-5.4-mini-2026-03-17
状态     completed
output[0].type = message
更新说明 已修复离线写日记后联网重复上传的问题。
输入 40，输出 18，合计 58 Token
输出中包含 0 个推理 Token
估算费用（Standard）$0.00011100
```

### 先看状态，再取正文

`response.id` 标识这条回复，示例中缩写了它。`response.status` 告诉你这次生成走到了哪一步。`completed` 表示生成完成，回答是否符合事实仍需你检查。

试着把第一段代码最后的 `print` 换成下面几行。

```python
for index, item in enumerate(response.output):
    print(index, item.type)

if response.status == "completed" and response.output_text.strip():
    print(response.output_text)
else:
    print(response.status, response.incomplete_details, response.error)
```

这次遍历只看到 `0 message`。展开这条消息，保留和取正文有关的字段，结构如下。

```json
{
  "output": [
    {
      "type": "message",
      "content": [
        {"type": "output_text", "text": "已修复离线写日记后联网重复上传的问题。"}
      ]
    }
  ]
}
```

`output` 是列表，因为一次回复可以产生多种条目。消息里又有一个 `content` 列表，因为一条消息可以包含多块内容。Python SDK 的 `output_text` 属性会遍历消息，把其中 `type` 为 `output_text` 的文本块按顺序拼起来。没有这类内容时，它返回空字符串。

如果你只看上面的样本，很容易写出 `response.output[0].content[0].text`。先猜猜，换一个模型，这行代码还能用吗？

### 同一个问题，换一个模型

保持输入不变，只换 `--model`。无需修改源码。

```sh
uv run --locked python 02_inspect_response.py --model gpt-6-luna
```

```text
回复 ID  resp_02d490…
请求模型 gpt-6-luna → 返回模型 gpt-6-luna
状态     completed
output[0].type = reasoning
output[1].type = message
更新说明 修复了离线写日记后联网时内容重复上传的问题。
输入 40，输出 59，合计 99 Token
输出中包含 37 个推理 Token
估算费用（Standard）$0.00003350
```

这次第一个条目 `reasoning` 跟模型的推理有关，文字消息排在第二位。推理条目的 `content` 可以是 `None`，这时再取 `content[0]` 就会抛出 `TypeError`。把下标改成 1 也只能解决这一次的问题。只想拿文字时，用 `response.output_text` 就行。

再看两次返回的模型名。

- 请求 [`gpt-5.4-mini`](https://developers.openai.com/api/docs/models/gpt-5.4-mini) 这个别名时，这次返回了带日期的版本 `gpt-5.4-mini-2026-03-17`。模型的具体版本称为**快照**。别名将来可能指向其他快照。
- [`gpt-6-luna`](https://developers.openai.com/api/docs/models/gpt-6-luna) 的模型页列出的快照就叫 `gpt-6-luna`。只看名字末尾有没有日期，判断不了所有模型的版本关系。

学习时用别名很方便。需要复现某次评测时，记录请求和返回的模型 ID，在有明确版本可选时指定相同快照。即使模型版本固定，生成的句子也可能变化。

## 四、两句差不多长的回答，为什么一份算 18 个 Token，另一份算 59 个？

模型会把文本切成一串称为 **Token** 的单位。一个 Token 可能对应一个词、词的一部分、几个汉字或标点。不同模型使用的切分规则也可能不同。

### 四个汉字会占一样多的 Token 吗？

[02_inspect_response.py](https://github.com/sisyphuswxg/openai-dev-learning-notes/blob/main/001-first-api-call/02_inspect_response.py) 的 `--note` 只替换开发记录。保持模型和前面那句改写要求不变，分别跑三次。

```sh
uv run --locked python 02_inspect_response.py --note 登录失败
uv run --locked python 02_inspect_response.py --note 修复闪退
uv run --locked python 02_inspect_response.py --note 修复卡顿
```

| 开发记录 | 汉字数 | 本次完整输入的 Token 数 | 模型给出的更新说明 |
|---|---:|---:|---|
| 登录失败 | 4 | 26 | 修复了登录失败的问题。 |
| 修复闪退 | 4 | 28 | 已修复应用闪退问题，提升使用稳定性。 |
| 修复卡顿 | 4 | 28 | 已修复卡顿问题，使用体验更流畅。 |

同样四个字，第一行比后两行少了 2 个 Token。这里的 26 和 28 都包含前面那句改写要求，还有服务端表示消息结构用的格式标记。不能据此说“登录失败”这四个字本身占了 26 个 Token。

再看第一行。原始记录只有“登录失败”，模型就写出了“修复了”。如果这是一条待处理的故障，直接发出去就会给用户一个错误的承诺。实际写发版工具时，我会先从已完成的工单里选材料，再让模型润色。**有没有修复，要由工单状态确认。**

### 哪些输出看不见？

用 `usage = response.usage` 取出本次请求的用量。回到刚才的离线日记例子，把两份用量并排放在一起。

| 用量字段 | Mini | Luna |
|---|---:|---:|
| `usage.input_tokens` | 40 | 40 |
| `usage.output_tokens` | 18 | 59 |
| 其中的 `usage.output_tokens_details.reasoning_tokens` | 0 | 37 |
| `usage.total_tokens` | 58 | 99 |

Luna 的 59 个输出 Token 里，已有 37 个用于内部推理。它们不会出现在更新说明中。计算费用时直接用 59，如果再加 37 就重复计算了。剩下的 22 个也未必全是可见文本，模型还可能生成[用于组织响应的格式标记](https://developers.openai.com/api/docs/guides/token-counting)。

### 亲手算一次费用

下表采用 2026-12-20 核对的 [Standard 短上下文价格](https://developers.openai.com/api/docs/pricing)，单位为美元 / 百万 Token。本例是没有缓存读写、没有工具调用的纯文本请求。

| 模型 | 输入单价 | 输出单价 |
|---|---:|---:|
| `gpt-5.4-mini` | 0.75 | 4.50 |
| `gpt-6-luna` | 0.10 | 0.50 |

在 Python 里直接算 Mini 这次的费用，不需要再发请求。

```python
input_tokens, output_tokens = 40, 18
input_cost = input_tokens * 0.75 / 1_000_000
output_cost = output_tokens * 4.50 / 1_000_000
print(f"${input_cost + output_cost:.8f}")  # $0.00011100
```

40 个输入 Token 花了 `$0.000030`，18 个输出 Token 花了 `$0.000081`。**输出只占用量的约 31%，却占费用的约 73%。** 想知道钱花在哪儿，`total_tokens` 一个数字不够。

换成 Luna，代入 `(40 × 0.10 + 59 × 0.50) ÷ 1,000,000`，得到 `$0.00003350`。这次它用了更多 Token，单价低到足以抵消这部分差异。只测一条记录还无法判断哪款模型更适合所有更新说明。

[成本函数](https://github.com/sisyphuswxg/openai-dev-learning-notes/blob/main/001-first-api-call/cost_helper.py)把同一条公式封装成了 `estimate_cost_usd`。脚本用返回的模型 ID 查价。遇到未知模型、超过 272,000 个输入 Token、缓存读写或其他服务档位就跳过估算。这个工具只适合本课的请求，价格变化时要更新价表，实际费用以平台账单为准。

## 五、复用同一个 `client`，会记住上一句吗？

如果第一次说“我喜欢 Python”，第二次问“我喜欢什么语言”，模型有机会猜中。要验证它有没有拿到上一次的信息，可以换一个几乎猜不到的值。

[03_verify_stateless.py](https://github.com/sisyphuswxg/openai-dev-learning-notes/blob/main/001-first-api-call/03_verify_stateless.py) 在本地随机生成一个 12 位编号，先把编号告诉模型，再问两遍相同的问题。下面是实验的核心，`client` 和 `model` 在脚本里只初始化一次。

```python
from uuid import uuid4

code = uuid4().hex[:12]
fact = f"本次发布的实验编号是 {code}。"
question = "本次发布的实验编号是什么？只回复编号。如果不知道，只回复“不知道”。"

first = client.responses.create(model=model, input=fact + "只回复“收到”。")
without_context = client.responses.create(model=model, input=question)
with_context = client.responses.create(model=model, input=fact + question)
```

先预测两次回答，再运行。脚本会发出三次请求。

```sh
uv run --locked python 03_verify_stateless.py
```

```text
本地生成的编号 9665b87cb3c0
首次告知  收到
A 只提问  '不知道'，与编号完全相同 False
B 补上原文  '9665b87cb3c0'，与编号完全相同 True
```

A 的 `input` 里只有问题。虽然 Python 变量 `first` 还在，SDK 没有把它放进下一次请求。B 把事实和问题一起发了过去，模型可以直接从这次输入中读出编号。

这就是本例里**无状态**的含义。独立调用默认不会把上一轮当成这轮的上下文。模型是否拿到了历史内容，和平台会保留哪些数据是两个问题，分别见[对话状态](https://developers.openai.com/api/docs/guides/conversation-state)和[数据控制](https://developers.openai.com/api/docs/guides/your-data)。

## 六、坑与边界

### 还没连上服务器就报错了

把 Chat Completions 的参数名带到 Responses 里，会发生什么？下面是故意写错的调用，`client` 沿用前面的客户端。

```python
client.responses.create(
    model="gpt-5.4-mini",
    messages=[{"role": "user", "content": "你好"}],
)
```

本课 SDK 在本地抛出 `TypeError: Responses.create() got an unexpected keyword argument 'messages'`。Python 在调用方法时就拒绝了这个参数，请求还没发出去。改用 `input="你好"` 即可，换密钥解决不了这个问题。

### 先定位失败发生在哪一步

| 现象 | 你可以先做什么 |
|---|---|
| 创建客户端时提示 `Missing credentials` | 在运行脚本的终端确认环境变量非空。用 IDE 运行时也要检查它的运行配置。 |
| `AuthenticationError`，HTTP 401 | 核对密钥是否复制完整、是否已撤销。泄露的密钥应立即撤销并更换。 |
| `NotFoundError`，HTTP 404 | 对照模型页核对完整 ID，确认当前项目可以使用它。 |
| HTTP 429 | 查看具体错误。`insufficient_quota` 要检查 API 余额和用量上限，短时请求过密则应降低频率。 |
| `APIConnectionError` 或超时 | 检查当前终端到 API 服务的网络连接，确认代理配置。 |
| 拿到了回复，但 `status` 是 `incomplete` | 查看 `incomplete_details.reason`。只有原因是 `max_output_tokens` 时，才考虑增加输出预算。 |
| `completed` 但 `output_text` 为空 | 检查 `output` 的条目类型及消息内容，例如是否包含拒绝信息。 |

### 自动化测试该比较什么？

第一段更新说明可以有多种正确写法。测试时先检查状态、正文、用量等结构，再检查任务要求的事实。对随机编号实验，要求原样返回某个编号，比较完整字符串正好合适。即使比较失败，也要看实际回复，区分缺少信息和多写了标点。

[配套测试](https://github.com/sisyphuswxg/openai-dev-learning-notes/blob/main/001-first-api-call/tests/test_lesson001.py)还构造了一份回复，其中第一个条目是推理条目，第二个条目是一条包含两块文字的消息。你可以在本地反复检查 SDK 拼接文本的行为，无需等模型恰好生成这种结构。

## 七、合上文章试一遍

**一句话记忆点**　用 `model` 和 `input` 发出任务，先看 `status`，从 `output_text` 取正文，再用 `usage` 里的输入和输出分别算钱。

### 自测问题

1. 响应的 JSON 里没有顶层字段 `output_text`，为什么 Python 还能读到 `response.output_text`？
2. 同样是写一句话，为什么不能把正文重新分词后就当成全部输出用量？
3. 编号实验中，A 和 B 复用了同一个客户端。请指出让 B 能答对的那一段输入。

### 动手练习

1. **基础**　假设工单已确认“切换网络后登录失败”的问题已修好。请补全“登录失败”这条开发记录，给改写结果定一条验收标准。
2. **进阶**　只用本篇 Mini 的 40 个输入、18 个输出，在本地算出相同用量重复 1,000 次的估算费用。然后只把每次输出改成 36 个，观察费用是否翻倍。
3. **综合**　给第二个脚本加一道检查。只有生成完成、正文非空且包含“重复上传”时，才标为“待人工确认”。给它一个提到了“同步”却漏掉具体问题的回答，验证它能提示复查。

<details>
<summary>展开参考答案</summary>

**基础**　可以写“已修复切换网络后登录失败的问题”。验收时检查“切换网络后”这个条件是否保留，同时检查是否凭空承诺了“所有登录问题都已解决”。

**进阶**　在配套目录里运行以下 Python 代码，无需密钥。

```python
from cost_helper import estimate_cost_usd

for output_tokens in (18, 36):
    per_call = estimate_cost_usd("gpt-5.4-mini", 40, output_tokens)
    print(f"${per_call * 1_000:.3f}")
```

两次分别是 `$0.111` 和 `$0.192`。输入部分始终是 `$0.030`，只有输出部分翻倍。

**综合**　先用本地字符串验证，再把两个参数换成 `response.status` 和 `response.output_text`。

```python
def review_label(status, text):
    if status == "completed" and "重复上传" in text:
        return "待人工确认"
    return "需要复查"

print(review_label("completed", "修复了同步问题。"))  # 需要复查
print(review_label("completed", "已修复重复上传。"))  # 待人工确认
```

包含指定词就已经满足非空条件。这个检查可能漏掉“上传了两次”，也可能误收“重复上传尚未修复”。把它用作提醒，最终仍需对照原始记录。

</details>

**下一篇预告**　002《控制回答与选模型》会讲如何用 `instructions` 把固定规则与用户输入分开，并在生成前计算输入 Token。

## 附录

### 运行环境与版本

2026-12-20 在 macOS 上复核。Python 3.14.10，uv 0.14.0，OpenAI Python SDK 3.72.0，pytest 9.2.0。项目依赖见 [uv.lock](https://github.com/sisyphuswxg/openai-dev-learning-notes/blob/main/001-first-api-call/uv.lock)。

### 代码验证状态

| 类别 | 验证内容 | 结果 |
|---|---|---|
| `external` | `01_hello.py`、`02_inspect_response.py` 的默认请求、换模型、三条等长记录 | 6 次真实请求，见[演示记录](https://github.com/sisyphuswxg/openai-dev-learning-notes/blob/main/001-first-api-call/demo-output.txt) |
| `external` | `03_verify_stateless.py` | 3 次真实请求，本次 A 未命中，B 命中随机编号 |
| `fragment` | 遍历输出、检查状态、编号实验核心 | 用配套请求或 SDK 对象验证，HTTP 与 JSON 只展示关键字段 |
| `runnable` | 手算费用、批量估算、检查更新说明 | 本地运行并核对结果 |
| `panic` | 混用 `messages` 参数 | 在请求发出前按预期触发 `TypeError` |
| `pytest` | 10 个离线用例，2 个真实 API 用例 | [12 个通过](https://github.com/sisyphuswxg/openai-dev-learning-notes/blob/main/001-first-api-call/pytest-output.txt) |

### 参考资料

- [官方 Quickstart](https://developers.openai.com/api/docs/quickstart) 与 [API 鉴权](https://developers.openai.com/api/reference/overview)
- [文本生成与响应结构](https://developers.openai.com/api/docs/guides/text) 与 [创建响应的字段定义](https://developers.openai.com/api/reference/resources/responses/methods/create)
- [Token 统计](https://developers.openai.com/api/docs/guides/token-counting)、[模型价格](https://developers.openai.com/api/docs/pricing) 与 [错误码](https://developers.openai.com/api/docs/guides/error-codes)
