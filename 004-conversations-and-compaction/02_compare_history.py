"""一次告知，三次独立追问。比较回答和实际输入 Token 数。"""

from uuid import uuid4

from openai import OpenAI

from conversation_helpers import MODEL, build_client_history, completed_text


def show_result(label, reply, code: str) -> None:
    text = completed_text(reply)
    matched = text.strip() == code
    tokens = reply.usage.input_tokens if reply.usage else "未知"
    print(label, repr(text), "命中", matched, "输入 Token", tokens)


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
    answer = completed_text(first)
    print("本地编号", code, "首次回答", answer)

    independent = client.responses.create(model=MODEL, input=question, store=False)
    show_result("A 独立", independent, code)

    messages = build_client_history([(fact, answer)], question)
    manual = client.responses.create(model=MODEL, input=messages, store=False)
    show_result("B 手动历史", manual, code)

    # 从首次回复继续，不能接在 B 的答案后面。
    chained = client.responses.create(
        model=MODEL, input=question, previous_response_id=first.id, store=False
    )
    show_result("C 串联 ID", chained, code)


if __name__ == "__main__":
    main()
