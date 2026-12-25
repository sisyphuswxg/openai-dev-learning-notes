"""动手练习 2：推演 store=False、对话分支与聊天循环失败后的进度保留。

默认离线运行本地模拟；加 --live 会调用真实 OpenAI API 验证第一部分。
"""

import argparse
from types import SimpleNamespace

from openai import APIError, OpenAI

from conversation_helpers import MODEL, completed_text

CODE = "1b161ad68783"
TESTER = "小林"
QUESTION = "实验编号和测试人分别是什么？只写“编号｜测试人”，没提到的那一项填“不知道”。"


class SimulatedResponsesAPI:
    """用最小内存字典模拟服务端 store=True/False 与 previous_response_id 行为。"""

    def __init__(self) -> None:
        self._stored: dict[str, list[str]] = {}
        self._counter = 0

    def create(
        self,
        *,
        input: str,
        previous_response_id: str | None = None,
        store: bool = True,
    ):
        if previous_response_id is None:
            history: list[str] = []
        elif previous_response_id in self._stored:
            history = list(self._stored[previous_response_id])
        else:
            raise KeyError(
                f"找不到回复 {previous_response_id}（它没有在服务端保存，store=False）"
            )

        history.append(input)
        joined = "\n".join(history)
        if "只回复收到" in input:
            answer = "收到"
        else:
            code = CODE if CODE in joined else "不知道"
            tester = TESTER if TESTER in joined else "不知道"
            answer = f"{code}｜{tester}"

        self._counter += 1
        response_id = f"resp_{self._counter}"
        if store:
            self._stored[response_id] = [*history, answer]

        return SimpleNamespace(
            id=response_id,
            status="completed",
            output=[],
            output_text=answer,
        )


def run_offline_part_a() -> None:
    print("=== 第一部分（离线模拟）：store=False 与对话分支 ===")
    api = SimulatedResponsesAPI()

    first = api.create(
        input=f"本次发布的实验编号是 {CODE}。只回复收到。",
        store=True,
    )
    print(f"first  ({first.id}, store=True)  -> {completed_text(first)}")

    second = api.create(
        input=f"本次实验的测试人是{TESTER}。只回复收到。",
        previous_response_id=first.id,
        store=False,  # 故意误设为 False
    )
    print(f"second ({second.id}, store=False) -> {completed_text(second)}")

    # 1. third 引用未保存的 second.id -> 应当失败
    third_failed = False
    try:
        api.create(input=QUESTION, previous_response_id=second.id, store=False)
    except KeyError as error:
        third_failed = True
        print(f"third  (引用 {second.id}) -> 失败：{error}")
    assert third_failed, "second 未保存时，third 不应该成功找回历史"

    # 2. branch 引用已保存的 first.id -> 正常返回，但看不到小林
    branch = api.create(input=QUESTION, previous_response_id=first.id, store=False)
    branch_text = completed_text(branch)
    print(f"branch (引用 {first.id}) -> {branch_text}")
    assert branch_text == f"{CODE}｜不知道"

    # 3. 修复：把 second 的 store 改为 True，再让 third 引用它
    second_fixed = api.create(
        input=f"本次实验的测试人是{TESTER}。只回复收到。",
        previous_response_id=first.id,
        store=True,
    )
    third_fixed = api.create(
        input=QUESTION,
        previous_response_id=second_fixed.id,
        store=False,
    )
    fixed_text = completed_text(third_fixed)
    print(f"修复后 third (引用 {second_fixed.id}, store=True) -> {fixed_text}")
    assert fixed_text == f"{CODE}｜{TESTER}"
    print("第一部分断言全部通过。\n")


def run_offline_part_b() -> None:
    print("=== 第二部分（离线模拟）：01b_chat 循环第 2 轮失败后的进度保留 ===")
    api = SimulatedResponsesAPI()
    last_response_id: str | None = None
    sent_previous_ids: list[str | None] = []

    turns = [
        ("第 1 轮（正常）", f"本次发布的实验编号是 {CODE}。只回复收到。", False),
        ("第 2 轮（模拟失败）", f"本次实验的测试人是{TESTER}。只回复收到。", True),
        ("第 3 轮（重新发送）", f"本次实验的测试人是{TESTER}。只回复收到。", False),
    ]

    for label, prompt, fail_this_turn in turns:
        sent_previous_ids.append(last_response_id)
        print(f"{label}：发出时 previous_response_id={last_response_id}")
        if fail_this_turn:
            # 模拟断网或回答未通过 completed_text 检查：不更新 last_response_id
            print("  -> 请求失败或回答未通过检查，保留原进度。")
            continue

        response = api.create(
            input=prompt,
            previous_response_id=last_response_id,
            store=True,
        )
        answer = completed_text(response)
        last_response_id = response.id
        print(f"  -> 成功，回答={answer}，更新 last_response_id={last_response_id}")

    # 第 2 轮失败后，第 3 轮依然必须指向第 1 轮的 ID
    assert sent_previous_ids == [None, "resp_1", "resp_1"]
    print(f"核对通过：第 2 轮失败后，第 3 轮的 previous_response_id 仍指向第 1 轮（{sent_previous_ids[2]}）。")


def run_live_part_a() -> None:
    print("=== 真实 API 验证（--live）：store=False 与对话分支 ===")
    client = OpenAI()

    first = client.responses.create(
        model=MODEL,
        instructions="只回复“收到”。",
        input=f"本次发布的实验编号是 {CODE}。",
        store=True,
    )
    print("first  ->", completed_text(first))

    second = client.responses.create(
        model=MODEL,
        instructions="只回复“收到”。",
        input=f"本次实验的测试人是{TESTER}。",
        previous_response_id=first.id,
        store=False,
    )
    print("second (store=False) ->", completed_text(second))

    third_failed = False
    try:
        client.responses.create(
            model=MODEL,
            input=QUESTION,
            previous_response_id=second.id,
            store=False,
        )
    except APIError as error:
        third_failed = True
        print(f"third  (引用未保存的 second.id) -> 被服务端拒绝 ({type(error).__name__})")
    assert third_failed, "期望引用 store=False 的回复会失败"

    branch = client.responses.create(
        model=MODEL,
        input=QUESTION,
        previous_response_id=first.id,
        store=False,
    )
    branch_text = completed_text(branch)
    print("branch (从 first 分支) ->", branch_text)
    assert CODE in branch_text and TESTER not in branch_text

    second_fixed = client.responses.create(
        model=MODEL,
        instructions="只回复“收到”。",
        input=f"本次实验的测试人是{TESTER}。",
        previous_response_id=first.id,
        store=True,
    )
    third_fixed = client.responses.create(
        model=MODEL,
        input=QUESTION,
        previous_response_id=second_fixed.id,
        store=False,
    )
    fixed_text = completed_text(third_fixed)
    print("修复后 third (second 改为 store=True) ->", fixed_text)
    assert CODE in fixed_text and TESTER in fixed_text
    print("真实 API 验证全部通过。")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true", help="调用真实 OpenAI API 验证第一部分")
    args = parser.parse_args()

    if args.live:
        run_live_part_a()
    else:
        run_offline_part_a()
        run_offline_part_b()


if __name__ == "__main__":
    main()


"""
first（告知实验编号 1b161ad68783，store=True，已保存）
├── second（补充“测试人是小林”，误设 store=False，未保存）
│   └── third（传 previous_response_id=second.id）
│       └── 报错失败：服务端找不到 second.id
├── branch（传 previous_response_id=first.id，从第一轮另开分支）
│   └── 正常返回：1b161ad68783｜不知道（只看得到第一轮，看不到“小林”）
└── 修复：把 second 改为 store=True（已保存）
    └── third（传 previous_response_id=second.id）
        └── 正常返回：1b161ad68783｜小林（沿 second → first 找回两轮）
"""
