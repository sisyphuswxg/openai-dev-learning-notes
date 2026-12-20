"""保持任务不变，用 --model 换模型，或用 --note 换开发记录。"""

import argparse

from openai import OpenAI
from openai.types.responses import Response

from cost_helper import RATES, estimate_cost_usd

DEFAULT_NOTE = "离线写日记，联网后会重复上传，已修复。"


def print_usage(response: Response) -> None:
    usage = response.usage
    if usage is None:
        print("未返回用量，跳过估算。")
        return

    print(f"输入 {usage.input_tokens}，输出 {usage.output_tokens}，合计 {usage.total_tokens} Token")
    print(f"输出中包含 {usage.output_tokens_details.reasoning_tokens} 个推理 Token")
    details = usage.input_tokens_details
    if response.service_tier not in (None, "default") or details.cached_tokens or details.cache_write_tokens:
        print("涉及其他服务档位或缓存，跳过短文本估算。")
        return

    try:
        cost = estimate_cost_usd(response.model, usage.input_tokens, usage.output_tokens)
    except ValueError as error:
        print(f"{error}，跳过估算。")
        return
    print(f"估算费用（Standard）${cost:.8f}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", choices=RATES, default="gpt-5.4-mini")
    parser.add_argument("--note", default=DEFAULT_NOTE, help="要改写的开发记录")
    args = parser.parse_args()

    client = OpenAI()
    response = client.responses.create(
        model=args.model,
        input=f"把这条开发记录改成一句给用户看的更新说明，只输出这句话。{args.note}",
    )

    print(f"回复 ID  {response.id}")
    print(f"请求模型 {args.model} → 返回模型 {response.model}")
    print(f"状态     {response.status}")
    for index, item in enumerate(response.output):
        print(f"output[{index}].type = {item.type}")

    if response.status == "completed" and response.output_text.strip():
        print(f"更新说明 {response.output_text}")
    else:
        print("没有可直接使用的完整正文，请检查返回详情。")
        print(response.incomplete_details or response.error or response.output)
    print_usage(response)


if __name__ == "__main__":
    main()
