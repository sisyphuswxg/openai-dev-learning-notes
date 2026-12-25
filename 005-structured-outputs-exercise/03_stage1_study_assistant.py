"""阶段项目。默认演示两轮，--interactive 开启逐轮提问。"""

import argparse
from pathlib import Path

from openai import OpenAI, OpenAIError
from study_session import run_study_session

QUESTIONS = [
    "解释为什么不能把“登录失败”改写成“已修复登录失败”。",
    "沿用刚才的工单，缺少证据时 state 应选 fixed 还是 unknown？",
]


def interactive_questions():
    for _ in range(3):
        question = input("你的问题（回车或 q 结束）> ").strip()
        if not question or question.lower() == "q":
            return
        yield question


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--interactive", action="store_true", help="逐轮提问，最多三轮")
    parser.add_argument(
        "--limit", type=int, default=1600, help="每次生成的完整输入 Token 上限"
    )
    parser.add_argument("--output", type=Path, help="将复习卡保存为新的 JSON 文件")
    args = parser.parse_args()
    if args.limit < 1:
        parser.error("输入上限必须大于零")
    if args.output and args.output.exists():
        parser.error("目标文件已存在，请换一个文件名")
    if args.output and not args.output.parent.is_dir():
        parser.error("输出目录不存在，请先创建目录")
    questions = interactive_questions() if args.interactive else QUESTIONS
    try:
        card = run_study_session(
            OpenAI(),
            questions,
            limit=args.limit,
            emit=lambda text: print(text, end="", flush=True),
        )
    except (OpenAIError, RuntimeError, ValueError) as error:
        parser.exit(1, f"\n{error}\n")
    if card is None:
        print("没有提问，跳过总结。")
        return
    data = card.model_dump_json(indent=2)
    print(data)
    if args.output:
        try:
            with args.output.open("x", encoding="utf-8") as file:
                file.write(data + "\n")
        except OSError as error:
            parser.exit(1, f"写入复习卡失败，{error}\n")
        print("已写入", args.output)


if __name__ == "__main__":
    main()
