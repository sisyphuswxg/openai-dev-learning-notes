# 08 语音转写与结构化信息提取

[运行记录](demo-output.txt) · [测试记录](pytest-output.txt) · [自测与练习参考答案](ANSWERS.md)

## 转写没写工单号，能直接相信整理结果吗？

两次都假设提取结果是 17。第一次的转写里只有“工单时期”，应回听。第二次有“第十七号工单”，能核对编号。只读文字，无需音频或 macOS。

从仓库根目录开始。使用 Python 3.14 和 uv，首次安装依赖可能需要联网。下面的[第一个实验](00_check_transcript.py)不需要 API Key。

```sh
cd 008-audio-transcription
uv sync --locked
uv run --locked python 00_check_transcript.py
```

## 离线对照转写片段和完整稿

在本篇目录运行 [02b_stream_events.py](02b_stream_events.py)。脚本模拟两个转写事件，直接调用 [meeting.py](meeting.py) 里的 `read_stream()`，无需录音或 API Key。

```sh
uv run --locked python 02b_stream_events.py
```

第一行 `['周五']` 是预览片段列表，第二行 `周五前复测。` 是完整稿。完整稿已经包含“周五”，保存时只用第二行。这个演示只打印结果，不写入文件。

## 用保存的转写和提取结果离线核对

运行 [03b_check_deadline.py](03b_check_deadline.py)，默认读取本篇的[会议样本](samples/meeting.json)。脚本用 `Notes.model_validate()` 检查字段，用 `verify_sample()` 核对工单号，再对照期限。无需先运行 `03_extract.py`。

```sh
uv run --locked python 03b_check_deadline.py
```

四行依次显示任务、转写稿里有没有“周五前”、任务里有没有“周五前”、负责人。样本依次输出 `复测登录`、`True`、`False`、`None`。如果已有自己的提取结果，可以用同一个脚本只读核对。

```sh
uv run --locked python 03b_check_deadline.py --input out/meeting.json
```

## 离线核对完整工单号

[03c_check_ticket_number.py](03c_check_ticket_number.py) 固定提取值为 17，逐条检查“工单时期”“第十七号工单”和“第一千零十七号工单”。只有第二条通过。第一条没有编号，第三条的完整编号是 1017。

```sh
uv run --locked python 03c_check_ticket_number.py
```

## 继续做真实实验

完整实验先准备录音，再转成文字，最后从转写稿提取复测任务。核对“周五前”有没有遗漏。

以下在线步骤使用虚构材料，请先在当前终端[设置密钥](../README.md#配置密钥)。真实调用会产生费用。

```sh
uv run --locked python 01_make_audio.py
uv run --locked python 02_transcribe.py
uv run --locked python 03_extract.py
```

[01_make_audio.py](01_make_audio.py) 用 macOS Tingting 语音生成 `out/meeting.wav`，无需麦克风。[02_transcribe.py](02_transcribe.py) 上传录音并保存 `out/transcript.txt`。[03_extract.py](03_extract.py) 单独发送文字，保存 `out/meeting.json`。两次真实调用。已有目标时会停止。转写脚本支持 `--audio` 和 `--output`，提取脚本支持 `--input` 和 `--output`。联调测试只发送一条虚构文字。

**可选的非流式转写。** 有了 `out/meeting.wav` 后，可以单独运行 [01b_transcribe_once.py](01b_transcribe_once.py)。它上传一次录音，等转写结束后打印全文，不生成或覆盖 `out/transcript.txt`。如果同时运行它和上面的流式转写，会额外产生一次转写费用。

```sh
uv run --locked python 01b_transcribe_once.py
```

如果系统缺少 Tingting 语音，或受限环境生成的 WAV 没有音频帧，合成脚本会停止，不会把空录音当成成功结果。也可以按以下文字录一份 PCM WAV。手边没有录音时，先对照[示例输出](demo-output.txt)里的两次转写，看看为什么只有第二次能核对工单号。再把台词保存为 UTF-8 文本 `out/transcript.txt`，用它验证提取。这种方式只实际运行提取步骤。

> 日记应用。今天复查第十七号工单。登录失败的错误码是四零三。请在周五前复测登录。负责人还没确定。

[提取与核对逻辑](meeting.py)只为 APP-17 这份教学录音设计。保留原文检查数字、期限和负责人。不得把未获授权的真实录音或个人资料放入仓库。

## 动手练习脚本（全部离线）

```sh
uv run --locked python question_01_owner_display.py
uv run --locked python question_02_deadline_evidence.py
uv run --locked python question_03_week_deadline.py
```

对应源码：[练习 1](question_01_owner_display.py) · [练习 2](question_02_deadline_evidence.py) · [练习 3](question_03_week_deadline.py)。

## 检查结果

在本篇目录运行下面的命令，只执行离线测试。

```sh
SKIP_LIVE_TESTS=1 uv run --locked pytest -q
```

[测试代码](tests/test_lesson008.py) · 本轮 33 个离线用例通过。配置密钥后，去掉 `SKIP_LIVE_TESTS=1` 会额外执行付费联调。先前的联调结果单列在测试记录中。
