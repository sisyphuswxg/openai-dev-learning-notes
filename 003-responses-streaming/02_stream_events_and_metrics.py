"""同一任务，分别用默认上限和 --limit 20 观察完成与截断。"""

import argparse
from time import perf_counter

from openai import OpenAI
from stream_metrics import observe


def display(text: str) -> None:
    print(text, end="", flush=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit", type=int, default=320, help="最大输出 Token 数")
    args = parser.parse_args()
    if args.limit < 16:
        parser.error("本例输出上限至少为 16 Token")
    client = OpenAI()
    start = perf_counter()
    with client.responses.stream(
        model="gpt-5.4-mini",
        instructions="你负责发版审核。请逐条说明哪些内容可以发布，哪些还需要证据，每条给一句理由。",
        input="① 登录失败。② 已修复离线写日记后联网时重复上传。③ 导出似乎更快了。",
        max_output_tokens=args.limit,
    ) as stream:
        report = observe(stream, start, emit=display)
        final = (
            stream.get_final_response()
            if report.terminal == "response.completed"
            else None
        )

    print("\n事件顺序（相邻同类合并）", " → ".join(report.sequence))
    print("前四段", report.chunks[:4])
    print("文本增量次数", report.counts["response.output_text.delta"])
    first = "未收到" if report.first_ms is None else f"{report.first_ms:.0f} ms"
    print(f"首段正文 {first}，读完事件流 {report.total_ms:.0f} ms")
    if report.usage:
        print("输出 Token", report.usage.output_tokens)
    try:
        answer = report.checked_text(final)
    except ValueError as error:
        print("预览不可用", error)
        return
    print(f"拼接结果与最终正文一致，共 {len(answer)} 个字符，可交给人工审核")


if __name__ == "__main__":
    main()
