"""只改 instructions 看回答，再分别触发输出截断和参数错误。"""

from model_catalog import NOTE, RULE, result_text
from openai import BadRequestError, OpenAI


def main() -> None:
    client = OpenAI()
    model = "gpt-5.4-mini"

    for name, rule in [
        ("A 默认", None),
        ("B 润色", "把开发记录改成一句给用户看的更新说明，只输出这句话。"),
        ("C 核实", RULE),
    ]:
        response = client.responses.create(
            model=model,
            instructions=rule,
            input=NOTE,
            temperature=0.2,
            max_output_tokens=120,
        )
        print(name, result_text(response))

    limited = client.responses.create(
        model=model,
        input="请详细列出排查登录失败的十个步骤，每步至少两句话。",
        max_output_tokens=20,
    )
    print("D 限长", result_text(limited))
    print("仅供检查的片段", repr(limited.output_text))

    # 保持 Luna 的任务不变，只增减 temperature。
    request = {"model": "gpt-6-luna", "instructions": RULE, "input": NOTE, "max_output_tokens": 256}
    try:
        sampled = client.responses.create(**request, temperature=0.2)
    except BadRequestError as exc:
        if "temperature" not in str(exc):
            raise
        print("E 带 temperature", exc.status_code, exc.message)
    else:
        print("E 当前配置接受 temperature", result_text(sampled))
    print("F 省略 temperature", result_text(client.responses.create(**request)))


if __name__ == "__main__":
    main()
