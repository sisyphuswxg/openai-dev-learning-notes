"""只读查询可见模型，在相同工单上比较两款候选模型。"""

from time import perf_counter

from model_catalog import NOTE, PRICES, RULE, estimate_usd, result_text
from openai import OpenAI

CASES = [NOTE, "已修复离线写日记后恢复联网时重复上传的问题。"]


def main() -> None:
    client = OpenAI()
    models = list(client.models.list())
    visible = {model.id for model in models}
    expiring = sorted((m.shutdown_date, m.id) for m in models if m.shutdown_date)
    print(f"当前项目可见 {len(visible)} 个模型，已公布下线日期 {len(expiring)} 个")
    for date, model_id in expiring[:3]:
        print(date, model_id)

    for model in PRICES:
        if model not in visible:
            print(model, "目录中不可见，跳过")
            continue
        info = client.models.retrieve(model)
        print(f"\n{info.id} 下线日期 {info.shutdown_date or '未公布'}")
        for note in CASES:
            start = perf_counter()
            response = client.responses.create(
                model=model,
                instructions=RULE,
                input=note,
                max_output_tokens=256,
            )
            seconds = perf_counter() - start
            print(note, "→", result_text(response))
            usage = response.usage
            if usage:
                cost = estimate_usd(model, usage.input_tokens, usage.output_tokens)
                print(
                    f"  输入/输出 {usage.input_tokens}/{usage.output_tokens}，"
                    f"耗时 {seconds:.2f}s，按标准单价估算 ${cost:.8f}"
                )


if __name__ == "__main__":
    main()
