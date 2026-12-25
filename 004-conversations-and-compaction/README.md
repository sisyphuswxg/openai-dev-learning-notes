# 04 多轮对话、会话管理与上下文压缩

[运行记录](demo-output.txt) · [测试记录](pytest-output.txt) · [自测与练习参考答案](ANSWERS.md)

## 准备环境

使用 Python 3.14 和 uv。在仓库根目录执行下面两行，首次安装依赖可能需要联网。

```sh
cd 004-conversations-and-compaction
uv sync --locked
```

下面八个脚本各自从头开始。00 和 01c 完全离线。其余脚本需要在当前终端[配置密钥](../README.md#配置密钥)，会调用真实 API 并产生费用。请用虚构材料练习。也可以对照[运行记录](demo-output.txt)核对各步输出。

## 按顺序运行

| 文章 | 运行命令 | 源码 | 运行时看什么 |
|---|---|---|---|
| 一 | `uv run --locked python 00_history.py` | [00_history.py](00_history.py) | 同一个问题，一份输入只有问题，另一份把事实和回答也带上 |
| 二 | `uv run --locked python 01_basic_followup.py` | [01_basic_followup.py](01_basic_followup.py) | 第一次回复“收到”，第二次能否凭回复 ID 找回 `1b161ad68783` |
| 二 | `uv run --locked python 02_compare_history.py` | [02_compare_history.py](02_compare_history.py) | A 只问问题、B 手动传历史、C 引用回复 ID。核对三组回答和输入用量 |
| 三 | `uv run --locked python 01a_branches.py` | [01a_branches.py](01a_branches.py) | 同时问编号和负责人，比较接第二轮与从第一轮另问的结果 |
| 三 | `uv run --locked python 01b_chat.py` | [01b_chat.py](01b_chat.py) | 自己逐行输入，检查第四轮能否合并前三轮的事实。输入 `exit` 退出 |
| 三 | `uv run --locked python 01c_chat_windows.py` | [01c_chat_windows.py](01c_chat_windows.py) | 离线重开 SQLite 数据库，核对两个用户的聊天进度和同一窗口的写入冲突 |
| 四 | `uv run --locked python 03_conversations.py` | [03_conversations.py](03_conversations.py) | 对照本轮输入和会话消息，再看参数冲突及清理结果 |
| 五 | `uv run --locked python 04_compact_context.py` | [04_compact_context.py](04_compact_context.py) | 两轮短对话。先核对三件事，再比较追问输入与累计用量。长对话命令见下文 |

### 回复 ID 相关的四个脚本（01、01a、01b、01c）怎么接起来？

- **01** 只问两轮。第一份回复要让下一轮引用，第二份回复到此为止。
- **01a** 发四次请求。前三次顺着聊，最后一次回到第一轮，用相同的问题检查分支里是否有负责人的信息。[两个追问](01a_branches.py#L27-L42)都用 `store=False`，因为后面不会再引用它们。
- **01b** 的[聊天循环](01b_chat.py#L10-L37)每输入一条非空消息就发一次请求。按[交互示例](demo-output.txt#L149-L158)输入编号、负责人、时间和最后的问题，共四次。空行和 `exit` 不发请求。请求失败或回答未通过检查，保留上次成功的 ID，必要时重新输入失败的消息。重新运行从空历史开始。
- **01c** 用示例 ID 把问答写入临时数据库，再关掉重开。[读取进度](01c_chat_windows.py#L9-L16)时同时匹配用户和窗口。[写入问答](01c_chat_windows.py#L19-L30)前再核对一次起点。两台设备同从 `resp_2` 出发，手机先写入 `resp_5`，电脑拿过时的起点写入时返回 `False`。退出后删除临时数据库，脚本不会读写 01b 的聊天内容。

### 01 和 02 有什么关系？

01 固定编号，发两次生成请求。02 重新生成一个随机编号，先告知一次，再独立追问三次，共四次生成。01 演示的两步对应 02 的首次请求和 C 组追问。两次运行不共享回复 ID。运行 02 时，请用第一行的本地编号核对结果。

### 03 为什么打印 400？

脚本创建临时会话，预先写入一条消息，再让模型回答一次。正常时，本轮输入有两条消息，回答后的会话有三条。接着脚本故意在同一请求中指定 `conversation` 和 `previous_response_id`，预期收到 HTTP 400。

随后脚本单独移除预置消息。[清理函数](conversation_helpers.py#L41-L60)在退出时移除剩余两条，再删除本次临时会话。末行的 `True` 表示服务端确认删除会话。若清理失败，按异常中的临时会话 ID 核查。清理范围不包括其他响应记录和日志。

### 第五节的三个压缩实验

[04_compact_context.py](04_compact_context.py) 每次运行都重新准备发版讨论，不依赖 03 的临时会话。四条命令各自独立，都会调用真实 API。后两组每次直接追问要读入约 5 万个 Token，运行前请先看[四组实测记录](demo-output.txt#L36-L139)。

```sh
uv run --locked python 04_compact_context.py
uv run --locked python 04_compact_context.py --long
uv run --locked python 04_compact_context.py --archive
uv run --locked python 04_compact_context.py --reports
```

| 实验与记录 | 这次比较什么 | 生成请求数（含准备历史） | 输入计数次数 | 独立压缩次数 |
|---|---|---:|---:|---:|
| [一 · 默认](demo-output.txt#L41-L52) | 只有两轮发版讨论，压缩后再问一次要用多少 Token？ | 4 | 2 | 1 |
| [二 · `--long`](demo-output.txt#L54-L81) | 模型再写六轮测试用例，复用一次压缩结果能否抵消开销？ | 14 | 6 | 1 |
| [三 A · `--archive`](demo-output.txt#L83-L110) | 480 条用例放在助手消息中，压缩后的输入有多长？ | 7 | 6 | 1 |
| [三 B · `--reports`](demo-output.txt#L112-L139) | 同一批用例改放在程序查询结果中，输入长度和累计用量怎样变化？ | 7 | 6 | 1 |

[实验三的两份样本](release_archive.py#L29-L78)各有 50 轮模拟问答。B 组还模拟了 48 次查询及其结果，不连接真实测试库。两组各把样本交给模型确认一轮，得到 51 轮历史。确认、压缩、计数和追问都实际调用 API。

**读代码和输出时按这三个步骤核对。**

1. [确定起点](04_compact_context.py#L20-L56)。默认组问一题，其余组各问三题。每道题都从同一份历史独立出发，后一题看不到前一题的回答。
2. [比较回答和输入](04_compact_context.py#L66-L79)。先核对代号、日期和仍待复查的功能，再比较“原窗口”和“压缩后”的实际输入。预先计数只供核对。
3. [核算累计用量](04_compact_context.py#L82-L98)。直接追问从 0 开始，另一边先计入一次压缩的输入和输出。两边再分别加上每次追问的实际输入与输出。准备历史也消耗 Token，但发生在两种做法分开之前。两个累计值只用来比较这两种做法，不能直接当作脚本的账单。

脚本保留了 `--beta` 参数。加上它会在所选实验完成后额外请求一次 Beta 压缩，打印是否含有压缩条目。上面四组都没有使用这个参数。

01、01a、01b、02 和 04 都会保存用来续聊的回复，需要服务端能够读取这些回复。公共函数在 [conversation_helpers.py](conversation_helpers.py)。

## 运行离线测试

```sh
SKIP_LIVE_TESTS=1 uv run --locked pytest -q
```

[测试代码](tests/test_lesson004.py)覆盖八个入口、分支引用、失败后的续聊、窗口隔离与写入冲突、历史顺序、未完成与拒答、临时会话清理、两种模拟历史的用例一致性、压缩后续聊和累计用量。当前有 24 项离线测试、3 项真实 API 联调。配置密钥后去掉 `SKIP_LIVE_TESTS=1` 会额外运行付费联调。
