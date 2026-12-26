"""最小读图请求：把本地 out/crop.png 编码成 Data URL 发给模型抄录错误码。"""

import base64
from pathlib import Path

from openai import OpenAI


def read_crop(client: OpenAI, image_path: Path = Path("out/crop.png")) -> str:
    raw = image_path.read_bytes()
    url = "data:image/png;base64," + base64.b64encode(raw).decode("ascii")

    reply = client.responses.create(
        model="gpt-5.4-mini",
        input=[
            {
                "role": "user",
                "content": [
                    {"type": "input_text", "text": "只抄录错误码。看不清就回答未知。"},
                    {"type": "input_image", "image_url": url, "detail": "auto"},
                ],
            }
        ],
        store=False,
    )
    if reply.status != "completed":
        raise RuntimeError(
            f"读图请求未完成 {reply.status} {reply.incomplete_details or reply.error}"
        )
    for item in reply.output:
        if item.type == "message" and any(p.type == "refusal" for p in item.content):
            raise RuntimeError("读图请求被拒绝")
    text = reply.output_text.strip()
    if not text:
        raise ValueError("缺少正文输出")
    return text


def main() -> None:
    print(read_crop(OpenAI()))


if __name__ == "__main__":
    main()
