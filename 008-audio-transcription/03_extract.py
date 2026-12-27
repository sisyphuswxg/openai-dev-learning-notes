"""从已保存的原文提取行动项，另外保存可核对的证据。"""

import argparse
import json
from pathlib import Path

from meeting import extract, verify_sample
from openai import OpenAI


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=Path("out/transcript.txt"))
    parser.add_argument("--output", type=Path, default=Path("out/meeting.json"))
    args = parser.parse_args()
    if args.output.exists():
        parser.error("已有结果，请更换 --output")
    text = args.input.read_text(encoding="utf-8")
    notes = extract(OpenAI(), text)
    verify_sample(text, notes)
    data = {"transcript": text, "notes": notes.model_dump()}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8") as file:
        json.dump(data, file, indent=2, ensure_ascii=False)
        file.write("\n")
    print(notes.model_dump_json())
    print("已保存", args.output)


if __name__ == "__main__":
    main()
