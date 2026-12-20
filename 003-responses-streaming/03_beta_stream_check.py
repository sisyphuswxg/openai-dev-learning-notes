"""可选对照，只核对本次 Beta 流收到的文本和终态。"""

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
    print(
        report.terminal, report.text if report.terminal == "response.completed" else report.detail
    )


if __name__ == "__main__":
    main()
