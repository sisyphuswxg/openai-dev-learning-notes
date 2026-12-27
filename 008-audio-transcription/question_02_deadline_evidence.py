"""动手练习 2（离线）：为 Notes 增加可空 deadline 字段，并核对期限确实出自转写原文。"""

from meeting import Notes


class TimedNotes(Notes):
    deadline: str | None


def check_deadline(transcript: str, deadline: str | None) -> bool:
    item = TimedNotes(
        ticket_number="17",
        code_text=None,
        task="复测登录",
        owner=None,
        deadline=deadline,
    )
    if item.deadline is None:
        return True
    return bool(item.deadline.strip()) and item.deadline in transcript


def main() -> None:
    cases = [
        ("周五前复测登录", "周五前", True),
        ("复测登录", None, True),
        ("复测登录", "周五前", False),
        ("复测登录", "", False),
        ("复测 登录", " ", False),
    ]
    for transcript, deadline, expected in cases:
        ok = check_deadline(transcript, deadline)
        print(f"原文={transcript!r} 期限={deadline!r} -> 核对通过={ok}")
        assert ok is expected
    print("核对通过：原文未出现对应期限时会被拦截。")


if __name__ == "__main__":
    main()
