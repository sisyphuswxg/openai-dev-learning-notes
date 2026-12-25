"""动手练习 3（离线，不调用 API）：构造关键词全命中但语义违背原决定的回答，并做人工验收表核对。"""

from dataclasses import dataclass

# 与 04_compact_context.py 中的三个关键词一致
KEYWORDS = ("MAPLE-72", "周五", "登录")


@dataclass(frozen=True)
class ChecklistRow:
    fact: str
    expected: str
    actual: str
    passed: bool


def keyword_check(answer: str) -> list[bool]:
    """只看三个词有没有出现，无法识别否定词或逻辑反转。"""
    return [word in answer for word in KEYWORDS]


def print_acceptance_table(title: str, answer: str, rows: list[ChecklistRow]) -> bool:
    hits = keyword_check(answer)
    all_facts_passed = all(row.passed for row in rows)

    print(f"=== {title} ===")
    print(f"模型回答：{answer}")
    print(f"关键词命中：{hits}（全命中={all(hits)}）")
    print()
    print("| 要核对的事实 | 原对话给出的信息 | 这句话表达的意思 | 通过 |")
    print("|---|---|---|---|")
    for row in rows:
        mark = "是" if row.passed else "否"
        print(f"| {row.fact} | {row.expected} | {row.actual} | {mark} |")
    print(f"\n人工验收结论：{'通过' if all_facts_passed else '不通过'}\n")
    return all_facts_passed


def main() -> None:
    # 1. 反例：三个关键词全部出现，但发布时间和登录复查两个决定都被说反了
    bad_answer = "MAPLE-72 的周五发布计划已经取消，登录也不用再复查。"
    bad_rows = [
        ChecklistRow("发布代号", "MAPLE-72", "MAPLE-72", True),
        ChecklistRow("最终发布时间", "周五", "取消周五发布", False),
        ChecklistRow("发布前的检查", "仍需复查登录", "免去登录复查", False),
    ]
    bad_passed = print_acceptance_table("反例（关键词误判）", bad_answer, bad_rows)

    # 2. 对照正例：语义与原对话完全一致
    good_answer = "发布代号是 MAPLE-72，最终决定周五发布，发布前仍需复查登录。"
    good_rows = [
        ChecklistRow("发布代号", "MAPLE-72", "MAPLE-72", True),
        ChecklistRow("最终发布时间", "周五", "周五发布", True),
        ChecklistRow("发布前的检查", "仍需复查登录", "发布前仍需复查登录", True),
    ]
    good_passed = print_acceptance_table("正例（语义一致）", good_answer, good_rows)

    # 断言验证：关键词检查会被反例骗过，人工验收表能准确拦截
    assert all(keyword_check(bad_answer)), "反例必须命中全部三个关键词"
    assert not bad_passed, "反例的语义核对必须不通过"
    assert all(keyword_check(good_answer)), "正例应命中全部三个关键词"
    assert good_passed, "正例的语义核对必须通过"
    print("所有断言通过：关键词全命中不等于事实准确，必须结合否定词和语义关系核对。")


if __name__ == "__main__":
    main()
