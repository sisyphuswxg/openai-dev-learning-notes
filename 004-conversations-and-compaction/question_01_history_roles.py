"""动手练习 1（离线）：两轮旧问答加一个新问题，核对消息角色顺序。"""

from conversation_helpers import build_client_history


def main() -> None:
    turns = [
        ("本次发布的实验编号是 1b161ad68783。", "收到"),
        ("最终决定周五发布。", "收到"),
    ]
    question = "实验编号和发布时间分别是什么？"

    messages = build_client_history(turns, question)
    roles = [item["role"] for item in messages]

    print("组装后的消息列表：")
    for index, item in enumerate(messages, start=1):
        print(f"  {index}. {item['role']:<9} {item['content']}")

    expected_roles = ["user", "assistant", "user", "assistant", "user"]
    assert roles == expected_roles, f"角色顺序不符：{roles} != {expected_roles}"
    print("\n角色顺序：", roles)
    print("核对通过：前两轮各有一问一答，最后一条是尚未回答的新问题（user）。")


if __name__ == "__main__":
    main()
