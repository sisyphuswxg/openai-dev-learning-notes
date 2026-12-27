"""只接受一个完整、可解码的 PNG。每次写入都使用新文件。"""

from base64 import b64decode
from io import BytesIO
from pathlib import Path

from PIL import Image

PROMPT = (
    "A square flat vector icon on pure white. One closed dark navy diary, "
    "front view, rounded corners, a single bright orange ribbon bookmark "
    "at the upper right with a V notch. No letters, no shadows."
)
OPTIONS = {
    "model": "gpt-image-2.5-flare",
    "size": "1024x1024",
    "quality": "low",
    "output_format": "png",
}


def validate_png(raw):
    with Image.open(BytesIO(raw), formats=["PNG"]) as img:
        img.verify()
    with Image.open(BytesIO(raw), formats=["PNG"]) as img:
        img.load()
        if img.size != (1024, 1024):
            raise ValueError("尺寸与请求不符")


def new_path(path):
    path = Path(path)
    if path.exists():
        raise FileExistsError(f"{path} 已存在，请改用新目录")
    path.parent.mkdir(exist_ok=True, parents=True)
    return path


def save_png(encoded, path):
    raw = b64decode(encoded, validate=True)
    validate_png(raw)
    with path.open("xb") as f:
        f.write(raw)
    print("写入", path, "1024x1024")


def final_image(events, prefix):
    """
    （模拟）从图片生成或编辑过程中收到的一系列事件里，筛选出唯一的最终图片，并返回它的 Base64 数据。
    """
    result = None
    for event in events:
        print(event.type)
        if event.type == f"{prefix}.partial_image":
            continue
        if event.type != f"{prefix}.completed" or result is not None:
            raise RuntimeError(f"异常图片事件 {event.type}")
        result = event.b64_json
    if not result:
        raise RuntimeError("没有收到最终图片")
    return result


def tool_image(response):
    if response.status != "completed":
        raise RuntimeError(f"对话未完成 {response.status}")
    calls = [item for item in response.output if item.type == "image_generation_call"]
    if len(calls) != 1 or calls[0].status != "completed" or not calls[0].result:
        raise RuntimeError("预期收到一次完整的图片调用")
    return calls[0].result
