"""单窗口连续聊天。每条非空消息发一次请求，输入 exit 结束。"""

from openai import APIError, OpenAI

from conversation_helpers import MODEL, completed_text


def main() -> None:
    client = OpenAI()
    last_response_id = None
    while True:
        try:
            question = input("我：").strip()
        except EOFError:
            break
        if question == "exit":
            break
        if not question:
            continue

        try:
            response = client.responses.create(
                model=MODEL,
                input=question,
                previous_response_id=last_response_id,
                store=True,
            )
            answer = completed_text(response)
        except APIError as error:
            print("请求失败，保留原进度。", type(error).__name__)
            continue
        except (RuntimeError, ValueError):
            print("回答未通过检查，保留原进度。")
            continue

        last_response_id = response.id
        print("AI：", answer, sep="")


if __name__ == "__main__":
    main()
