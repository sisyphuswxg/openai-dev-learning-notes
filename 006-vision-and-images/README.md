# 06 视觉理解、detail 参数与图片计费

[运行记录](demo-output.txt) · [测试记录](pytest-output.txt) · [自测与练习参考答案](ANSWERS.md)

## 第一步：在本地准备 3 张测试截图

[01_make_screens.py](01_make_screens.py) 是本课的本地素材准备脚本，不调用 OpenAI、不需要 API Key，也不会截取你的屏幕。它用 Pillow 在 `out/` 下画出 3 张虚构 PNG，作为后续读图与对照实验的输入：

- `out/full.png`（`1920 × 1440`）：模拟同事发来的整屏截图，用来对比 `low` 和 `high` 的 Token 用量；
- `out/crop.png`（`640 × 384`）：只裁出中间的登录失败弹窗（含 `APP-17`、`Login failed`、`401`），对比裁剪后的省 Token 效果；
- `out/hidden.png`（`640 × 384`）：和 `crop.png` 相同但遮住了 `401`，验证模型看不清时是否填 `null` 而不瞎猜。

从仓库根目录开始。使用 Python 3.14 和 uv，首次安装依赖可能需要联网。运行后会创建或重建这三张图：

```sh
cd 006-vision-and-images
uv sync --locked
uv run --locked python 01_make_screens.py
```

## 按顺序运行其余脚本

下面三个脚本都依赖上一步生成的 `out/` 图片。`01b` 完全离线；`01a` 和 `02` 会调用真实 API 并产生费用，请先在当前终端[设置密钥](../README.md#配置密钥)。

| 文章 | 运行命令 | 源码 | 作用与观察重点 |
|---|---|---|---|
| 一 | `uv run --locked python 01a_read_crop.py` | [01a_read_crop.py](01a_read_crop.py) | 最小付费读图请求：把 `out/crop.png` 编成 Data URL 抄录错误码 |
| 二–四 | `uv run --locked python 01b_inspect_local.py` | [01b_inspect_local.py](01b_inspect_local.py) | 离线检查：Base64 往返解码、截断 PNG 拦截、`request_for` 结构与 32×32 切块数 |
| 三 | `uv run --locked python 02_compare.py` | [02_compare.py](02_compare.py) | 付费四组对照（4 次计数 + 4 次提取），核对通过后导出 `out/screen.json` |

模型、Schema 和 PNG 校验见 [vision.py](vision.py)。本例只读取合成图片；通过核对的弹窗结果写到 `out/screen.json`，重复成功运行会更新该文件。换成自己的图时请另建目录，勿把先前的输出当作失败重跑的新结果。联调用例会再识别两张局部图。

## 动手练习脚本（全部离线）

```sh
uv run --locked python question_01_patches.py
uv run --locked python question_02_crop_savings.py
uv run --locked python question_03_number_only.py
```

对应源码：[练习 1](question_01_patches.py) · [练习 2](question_02_crop_savings.py) · [练习 3](question_03_number_only.py)。

## 检查结果

在本篇目录运行下面的命令，只执行离线测试。

```sh
SKIP_LIVE_TESTS=1 uv run --locked pytest -q
```

[测试代码](tests/test_lesson006.py) · 本轮 19 个离线用例通过。配置密钥后，去掉 `SKIP_LIVE_TESTS=1` 会额外执行付费联调。先前的联调结果单列在测试记录中。
