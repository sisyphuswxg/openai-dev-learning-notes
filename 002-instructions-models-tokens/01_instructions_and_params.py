"""对照写作指令，再观察输出截断和模型对温度参数的支持情况。"""

from model_catalog import NOTE, RULE, result_text
from openai import BadRequestError, NotFoundError, OpenAI, PermissionDeniedError


def main() -> None:
    client = OpenAI()
    model = "gpt-5.4-mini"

    # 给三组留出相同的输出空间，尤其是没有指定任务的 A 组。
    for name, rule in [
        ("A 无写作要求", None),
        ("B 润色", "把开发记录改成一句给用户看的更新说明，只输出这句话。"),
        ("C 核实", RULE),
    ]:
        response = client.responses.create(
            model=model,
            instructions=rule,
            input=NOTE,
            temperature=0.2,
            max_output_tokens=1000,
        )
        tokens = response.usage.output_tokens if response.usage is not None else "未知"
        print(f"{name} · {response.status} · 实际输出 {tokens} Token")
        print(result_text(response))
        print()

    limited = client.responses.create(
        model=model,
        input="请详细列出排查登录失败的十个步骤，每步至少两句话。",
        max_output_tokens=20,
    )
    print("D 限长", result_text(limited))
    print("仅供检查的片段", repr(limited.output_text))

    # 保持 Luna 的任务不变，只增减 temperature。
    request = {
        "model": "gpt-6-luna",
        "instructions": RULE,
        "input": NOTE,
        "max_output_tokens": 256,
    }
    try:
        compare_temperature(client, request)
    except (NotFoundError, PermissionDeniedError) as exc:
        print("无法访问 Luna，跳过 E、F 对照", exc.status_code)


def compare_temperature(client: OpenAI, request: dict) -> None:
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
