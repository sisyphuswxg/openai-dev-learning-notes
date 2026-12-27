"""一次流式生图，逐张保存预览图，最后单独保存终稿。"""

import argparse
from pathlib import Path

from icon import OPTIONS, final_image, save_png
from openai import OpenAI

PROMPT = (
    "A beautifully crafted pop-up travel diary, viewed from slightly above. "
    "A miniature coastal town rises from the open cream pages of a navy diary "
    "with an orange ribbon bookmark. A little red train crosses a stone arch "
    "bridge over turquoise water. A striped lighthouse stands on the right, "
    "with terracotta rooftops, tiny sailboats, pine trees and paper waves. "
    "Layered cut paper, visible folds and fine paper textures, warm side light, "
    "soft shadows, plain pale blue background. Square composition, the whole "
    "book in frame, no lettering or watermark."
)
PREVIEW_OPTIONS = {**OPTIONS, "quality": "high"}


def save_previews(events, directory):
    for event in events:
        if event.type == "image_generation.partial_image":
            print(event.type)
            index = event.partial_image_index
            save_png(event.b64_json, directory / f"preview-{index}.png")
        else:
            # 把其余事件交给 final_image，沿用原来的终稿检查。
            yield event


def generate(client, output_dir):
    directory = Path(output_dir)
    directory.mkdir(parents=True, exist_ok=False)
    with client.images.generate(
        **PREVIEW_OPTIONS, prompt=PROMPT, stream=True, partial_images=3
    ) as events:
        image = final_image(save_previews(events, directory), "image_generation")
    save_png(image, directory / "final.png")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", default="out/previews", help="存放本次图片的新目录")
    args = parser.parse_args()
    generate(OpenAI(max_retries=0), args.output_dir)
