"""核对 Beta 入口返回的流式文本和最终状态。"""

from time import perf_counter

from openai import OpenAI
from stream_metrics import observe


def main() -> None:
    client = OpenAI()
    start = perf_counter()
    with client.beta.responses.create(
        model="gpt-5.4-mini",
        input="用一句中文解释什么是流式输出。",
        stream=True,
    ) as stream:
        report = observe(stream, start)
    print("Beta 事件", " → ".join(report.sequence))
    if report.terminal == "response.completed" and report.text.strip():
        print(report.terminal, report.text)
    else:
        print("无可用正文", report.terminal, report.detail)


if __name__ == "__main__":
    main()
