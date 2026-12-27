"""只改书签的颜色。原图以二进制只读方式打开。"""

import argparse
from pathlib import Path

from icon import OPTIONS, final_image, new_path, save_png, validate_png
from openai import OpenAI

EDIT = "Change only the orange bookmark ribbon to mint green. Keep the navy diary, size, position, outlines and white background unchanged."


def edit(client, source, target):
    target = new_path(target)
    source = Path(source)
    before = source.read_bytes()
    validate_png(before)
    with (
        source.open("rb") as original,
        client.images.edit(
            **OPTIONS, image=original, prompt=EDIT, stream=True, partial_images=1
        ) as events,
    ):
        image = final_image(events, "image_edit")
    save_png(image, target)
    print("原文件未变", source.read_bytes() == before)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", default="out/diary.png")
    parser.add_argument("--output", default="out/mint.png")
    args = parser.parse_args()
    edit(OpenAI(), args.source, args.output)
