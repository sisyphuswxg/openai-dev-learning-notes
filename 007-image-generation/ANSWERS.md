# 07 参考答案

## 自测问题

### 1. 预览和最终图片

不能。`partial_images=1` 表示希望收到一张预览，实际可能在预览到达前就拿到终稿。

这个单图任务要确认只收到一份终稿，图片数据非空，能正确解码为 PNG，且尺寸为 1024 × 1024。保存时还要避免覆盖已有文件。对应检查见 [final_image 和 save_png](icon.py)。

### 2. 两种生图方式的返回值

直接生成时，从返回对象的 `data[0].b64_json` 读取第一张图的编码数据。

对话生图时，先确认整次回复已完成，再遍历 `output`。找到 `type` 为 `image_generation_call` 的条目，确认本次只有一次完整的绘图调用且结果非空，再取它的 `result`。文字消息也可能排在第一位，所以要按条目类型查找。[对话生图脚本](03_tool.py)

### 3. 原图保留与改色验收

它能证明原文件的内容没有变化。即使新图把整个封面都改成绿色，原文件也可能通过这项检查。

还要把新图与原图并排比较，确认书签变成薄荷绿，位置和形状保持不变，封面与背景没有被改动。若要求书签以外的区域逐像素一致，就要对那些区域做像素比较。

## 动手练习

### 1. 重复完成

```python
from types import SimpleNamespace as E
import pytest
from icon import final_image

event = E(type="image_edit.completed", b64_json="例")
with pytest.raises(RuntimeError, match="异常图片事件"):
    final_image([event, event], "image_edit")
```

### 2. 只换封面

只把深蓝封面换成酒红色。书签保留橙色和 V 形缺口，背景保持纯白，日记本的边界与圆角不移动。使用 [02_edit.py](02_edit.py) 时要读原版 `diary.png`。

### 3. 记录预览数

下面用生成器 `observe()` 包一层事件流再交给 `final_image`，不用修改原 `icon.py` 就能统计预览次数：

```python
from types import SimpleNamespace as E
from icon import final_image


def read(events):
    count = 0

    def observe():
        nonlocal count
        for event in events:
            if event.type == "image_edit.partial_image":
                count += 1
            yield event

    image = final_image(observe(), "image_edit")
    return count, image


preview = E(type="image_edit.partial_image")
done = E(type="image_edit.completed", b64_json="终稿")
assert read([done]) == (0, "终稿")
assert read([preview, preview, done]) == (2, "终稿")
```

两次都选中同一份终稿。按[预览计费说明](https://developers.openai.com/api/docs/guides/image-generation#partial-images-cost)，实际生成两张预览会额外计入 `2 × 100 = 200` 个图像输出 Token。这个数字只计算预览。上面的本地模拟没有发送请求，不产生用量。
