"""第一轮告知固定编号，第二轮用第一轮的回复 ID 追问。共两次生成。"""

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
    print(completed_text(first))

    reply = client.responses.create(
        model=MODEL,
        input="本次发布的实验编号是什么？只回复编号。如果不知道，只回复“不知道”。",
        previous_response_id=first.id,
        store=False,
    )
    print(completed_text(reply))


if __name__ == "__main__":
    main()
