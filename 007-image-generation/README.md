# 07 图片生成、编辑与流式预览

[运行记录](demo-output.txt) · [测试记录](pytest-output.txt) · [自测与练习参考答案](ANSWERS.md)

## 只收到一张图，怎样判断能不能保存？

预览图是绘制过程中的暂时结果。三组模拟分别收到预览和终稿、仅终稿、仅预览。前两组选择终稿，第三组不保存。使用文字代替图片内容，不写入文件。

从仓库根目录开始。使用 Python 3.14 和 uv，首次安装依赖可能需要联网。下面的[第一个实验](00_image_events.py)不需要 API Key。

```sh
cd 007-image-generation
uv sync --locked
uv run --locked python 00_image_events.py
```

## 继续做真实实验

要比较编辑和重画，先保留原图。用第一条命令生成，第二条命令改色。第三条命令单独用对话工具重画。

以下在线步骤使用虚构材料，请先在当前终端[设置密钥](../README.md#配置密钥)。真实调用会产生费用。

```sh
uv run --locked python 01_generate.py
uv run --locked python 02_edit.py
uv run --locked python 03_tool.py
```

[生成](01_generate.py)写 `out/diary.png`。[编辑](02_edit.py)读取它并写 `out/mint.png`。[对话工具](03_tool.py)独立生成 `out/chat.png`。各发一次真实请求。联调测试会另外执行整套三次调用，临时文件由 pytest 管理。

`01_generate.py` 和 `02_edit.py` 各请求一张预览，打印事件名后只保存终稿。按[官方计费说明](https://developers.openai.com/api/docs/guides/image-generation#partial-images-cost)，每生成一张预览会额外计入 100 个图像输出 Token。只需要终稿时，可把这两个脚本里的 `partial_images` 改为 `0`，仍可用 `completed` 事件取得终稿。

三个脚本都支持 `--output`，重跑请换新路径。编辑时用 `--source` 指向对应原图。请先检查原件和终稿的颜色、构图与尺寸。程序只验证[文件与事件](icon.py)，不保证未指定区域像素一致。

## 保存三张预览图并对照终稿

[01b_previews.py](01b_previews.py) 用一本立体旅行日记演示流式生图。沿用 `01_generate.py` 的模型和尺寸，改用 `quality="high"` 和 `partial_images=3`。脚本会单独发起一次付费请求，原来的三步联调不包含这次调用。

```sh
uv run --locked python 01b_previews.py
```

[本次运行](demo-output.txt#L33-L45)在 `out/previews/` 下依次写入 `preview-0.png`、`preview-1.png`、`preview-2.png` 和 `final.png`。预览图按事件的 `partial_image_index` 编号，收到一张就保存一张。三张预览合计额外计入 300 个图像输出 Token。实际预览可能更少，只有收到有效的终稿事件并通过校验才会写入 `final.png`。

默认目录 `out/previews/` 已存在时，脚本会在请求前停止。重跑时加 `--output-dir out/previews-2` 指定新目录。生成的旅行日记与改色实验的 `out/diary.png` 分开存放。

## 动手练习脚本（全部离线）

```sh
uv run --locked python question_01_duplicate_final.py
uv run --locked python question_02_cover_checklist.py
uv run --locked python question_03_preview_count.py
```

对应源码：[练习 1](question_01_duplicate_final.py) · [练习 2](question_02_cover_checklist.py) · [练习 3](question_03_preview_count.py)。

## 检查结果

在本篇目录运行下面的命令，只执行离线测试。

```sh
SKIP_LIVE_TESTS=1 uv run --locked pytest -q
```

[测试代码](tests/test_lesson007.py) · 本轮 33 个离线用例通过。配置密钥后，去掉 `SKIP_LIVE_TESTS=1` 会额外执行付费联调。先前的联调结果单列在测试记录中。
