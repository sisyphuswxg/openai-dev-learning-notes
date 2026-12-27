"""流式生成日记图标。"""

import argparse

from icon import OPTIONS, PROMPT, final_image, new_path, save_png
from openai import OpenAI


def generate(client, target):
    path = new_path(target)
    with client.images.generate(
        **OPTIONS, prompt=PROMPT, stream=True, partial_images=1
    ) as events:
        image = final_image(events, "image_generation")
    save_png(image, path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", default="out/diary.png")
    generate(OpenAI(), parser.parse_args().output)
