"""先演示输入超限，再批准同一份请求。"""

from model_catalog import RULE, ask_if_under_budget, estimate_usd, result_text
from openai import OpenAI


def main() -> None:
    client = OpenAI()
    request = {
        "model": "gpt-5.4-mini",
        "instructions": RULE,
        "input": "已修复离线写日记后恢复联网时重复上传的问题。",
    }
    try:
        ask_if_under_budget(client, request, max_input=1, max_output=80)
    except ValueError as error:
        print(error)

    count, response = ask_if_under_budget(client, request, max_input=256, max_output=80)
    print("生成前输入计数", count)
    print(f"按输出用满 80 个估算 ${estimate_usd(request['model'], count, 80):.8f}")
    print("实际输入", response.usage.input_tokens if response.usage else "未知")
    print(result_text(response))

    # 仅用于本课对照，正常调用无需再算一次。
    beta = client.beta.responses.input_tokens.count(**request)
    print("Beta 对照计数", beta.input_tokens)


if __name__ == "__main__":
    main()
