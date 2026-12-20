"""复用 001 的随机编号，比较独立请求、手动历史和 ID 串联。"""

from uuid import uuid4

from conversation_helpers import MODEL, build_client_history
from openai import OpenAI


def main() -> None:
    client = OpenAI()
    code = uuid4().hex[:12]
    fact = f"本次发布的实验编号是 {code}。"
    question = "本次发布的实验编号是什么？只回复编号。如果不知道，只回复“不知道”。"
    first = client.responses.create(
        model=MODEL,
        instructions="只回复“收到”。",
        input=fact,
        store=True,
    )
    print("本地编号", code, "首次回答", first.output_text)

    manual = build_client_history([(fact, first.output_text)], question)
    for name, request in [
        ("A 独立", {"input": question}),
        ("B 手动历史", {"input": manual}),
        ("C 串联 ID", {"input": question, "previous_response_id": first.id}),
    ]:
        reply = client.responses.create(model=MODEL, **request)
        print(
            name,
            repr(reply.output_text),
            "命中",
            reply.output_text.strip() == code,
            "输入 Token",
            reply.usage.input_tokens if reply.usage else "未知",
        )


if __name__ == "__main__":
    main()
