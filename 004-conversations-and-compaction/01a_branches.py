"""把同一个问题分别接到第二轮和第一轮，比较两份回答。共四次生成。"""

from openai import OpenAI

from conversation_helpers import MODEL, completed_text


def main() -> None:
    client = OpenAI()
    first = client.responses.create(
        model=MODEL,
        instructions="只回复“收到”。",
        input="本次发布的实验编号是 1b161ad68783。",
        store=True,
    )
    print("第一轮", completed_text(first))

    second = client.responses.create(
        model=MODEL,
        instructions="只回复“收到”。",
        input="本次实验的负责人是小王。",
        previous_response_id=first.id,
        store=True,
    )
    print("第二轮", completed_text(second))

    question = "实验编号和负责人分别是什么？只写“编号｜负责人”，没提到的那一项填“不知道”。"
    third = client.responses.create(
        model=MODEL,
        input=question,
        previous_response_id=second.id,
        store=False,
    )
    print("接第二轮问", completed_text(third))

    branch = client.responses.create(
        model=MODEL,
        input=question,
        previous_response_id=first.id,
        store=False,
    )
    print("从第一轮另问", completed_text(branch))


if __name__ == "__main__":
    main()
