"""离线比较两份输入。第一份只有新问题，第二份带上上一轮。"""

from conversation_helpers import build_client_history


def main() -> None:
    fact = "本次发布的实验编号是 1b161ad68783。"
    answer = "收到"
    question = "本次发布的实验编号是什么？"
    question_only = build_client_history([], question)
    with_history = build_client_history([(fact, answer)], question)

    print("只发新问题")
    for message in question_only:
        print(message["role"], message["content"])

    print("带上上一轮")
    for message in with_history:
        print(message["role"], message["content"])


if __name__ == "__main__":
    main()
