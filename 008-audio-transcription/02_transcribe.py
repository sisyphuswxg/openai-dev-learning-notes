"""流式转写一份已经录好的文件。"""

import argparse
from pathlib import Path

from meeting import transcribe
from openai import OpenAI


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audio", type=Path, default=Path("out/meeting.wav"))
    parser.add_argument("--output", type=Path, default=Path("out/transcript.txt"))
    args = parser.parse_args()
    if args.output.exists():
        parser.error("已有转写，请更换 --output")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    text = transcribe(
        OpenAI(), args.audio, lambda part: print(part, end="", flush=True)
    )
    with args.output.open("x", encoding="utf-8") as file:
        file.write(text)
    print("\n完整转写已保存", args.output)


if __name__ == "__main__":
    main()
