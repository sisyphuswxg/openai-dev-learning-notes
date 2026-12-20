"""先演示输入超限，再批准同一份请求。"""

from model_catalog import (
    FIXED_NOTE,
    RULE,
    ask_if_under_budget,
    estimate_usd,
    result_text,
    usage_estimate,
)
from openai import OpenAI


def main() -> None:
    client = OpenAI()
    request = {
        "model": "gpt-5.4-mini",
        "instructions": RULE,
        "input": FIXED_NOTE,
    }
    try:
        ask_if_under_budget(client, request, max_input=1, max_output=80)
    except ValueError as error:
        print(error)

    limit = 80
    count, response = ask_if_under_budget(
        client, request, max_input=256, max_output=limit
    )
    print("生成前输入计数", count)
    print(
        f"按输出用满 {limit} 个估算 ${estimate_usd(request['model'], count, limit):.8f}"
    )
    if response.usage:
        print(
            "实际输入",
            response.usage.input_tokens,
            "实际输出",
            response.usage.output_tokens,
        )
    print(usage_estimate(response))
    print(result_text(response))

    # 仅用于本课对照，正常调用无需再算一次。
    beta = client.beta.responses.input_tokens.count(**request)
    print("Beta 对照计数", beta.input_tokens)


if __name__ == "__main__":
    main()
