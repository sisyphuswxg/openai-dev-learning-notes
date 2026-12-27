"""对照实验。用同一描述在一次新的对话中请求图片工具。"""

import argparse

from icon import OPTIONS, PROMPT, new_path, save_png, tool_image
from openai import OpenAI


def draw_in_chat(client, target):
    path = new_path(target)
    response = client.responses.create(
        model="gpt-5.4-mini",
        input=PROMPT,
        tools=[{"type": "image_generation", **OPTIONS}],
        tool_choice={"type": "image_generation"},
        store=False,
    )
    print("返回条目", [item.type for item in response.output])
    save_png(tool_image(response), path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", default="out/chat.png")
    draw_in_chat(OpenAI(), parser.parse_args().output)
