"""动手练习 3（离线）：校验期限里的周次（本周/下周）不能被省略。"""

import re


def matches_week_deadline(transcript: str, deadline: str | None) -> bool:
    match = re.search(r"(?:本周|下周)五前", transcript)
    return (match.group() if match else None) == deadline


def main() -> None:
    cases = [
        ("本周五前复测", "本周五前", True),
        ("下周五前复测", "下周五前", True),
        ("下周五前复测", "周五前", False),
    ]
    for transcript, deadline, expected in cases:
        ok = matches_week_deadline(transcript, deadline)
        print(f"原文={transcript!r} 提取期限={deadline!r} -> 匹配={ok}")
        assert ok is expected
    print("核对通过：省略“本周/下周”会被判为不匹配。")


if __name__ == "__main__":
    main()
