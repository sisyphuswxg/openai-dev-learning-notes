"""离线对照转写稿和行动项，检查是否保留了“周五前”。"""

import argparse
import json
from pathlib import Path

from meeting import Notes, verify_sample

SAMPLE = Path(__file__).resolve().parent / "samples/meeting.json"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=SAMPLE, help="要核对的会议 JSON")
    args = parser.parse_args(argv)

    data = json.loads(args.input.read_text(encoding="utf-8"))
    transcript = data["transcript"]
    notes = Notes.model_validate(data["notes"])
    verify_sample(transcript, notes)

    print(notes.task)
    print("周五前" in transcript)
    print("周五前" in (notes.task or ""))
    print(notes.owner)


if __name__ == "__main__":
    main()
