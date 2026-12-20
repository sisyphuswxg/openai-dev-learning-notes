"""首个流式请求。屏幕上显示的是预览，整次响应完成后才确认。"""

from openai import OpenAI


def main() -> None:
    client = OpenAI()
    with client.responses.create(
        model="gpt-5.4-mini",
        input="用两句话解释为什么不能把“登录失败”直接写成“已修复登录失败”。",
        stream=True,
    ) as stream:
        for event in stream:
            if event.type == "response.output_text.delta":
                print(event.delta, end="", flush=True)
            elif event.type == "response.completed":
                print("\n生成完成")
                return
            elif event.type in {"response.failed", "response.incomplete", "error"}:
                print(f"\n{event.type}，请勿采用这段预览")
                return
    print("\n未收到终态，预览可能不完整")


if __name__ == "__main__":
    main()
