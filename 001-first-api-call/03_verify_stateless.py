"""用同一个客户端发三次请求，比较提问时有无上下文的结果。"""

from uuid import uuid4

from openai import OpenAI


def main() -> None:
    client = OpenAI()
    model = "gpt-5.4-mini"
    code = uuid4().hex[:12]
    fact = f"本次发布的实验编号是 {code}。"
    question = "本次发布的实验编号是什么？只回复编号。如果不知道，只回复“不知道”。"

    print(f"本地生成的编号 {code}")
    first = client.responses.create(model=model, input=fact + "只回复“收到”。")
    print(f"首次告知  {first.output_text}")

    # 两次提问只改变一个条件，即本次 input 是否包含编号。
    without_context = client.responses.create(model=model, input=question)
    with_context = client.responses.create(model=model, input=fact + question)

    for label, response in [("A 只提问", without_context), ("B 补上原文", with_context)]:
        answer = response.output_text.strip()
        print(f"{label}  {answer!r}，与编号完全相同 {answer == code}")


if __name__ == "__main__":
    main()
