"""001 纯文本短请求的费用估算。Standard 价，美元 / 百万 Token。
2026-12-20 核对 https://developers.openai.com/api/docs/pricing
"""

# 按返回的模型 ID 查表。快照名以模型页为准，不能靠日期后缀推断。
RATES = {
    "gpt-5.4-mini": (0.75, 4.50),
    "gpt-5.4-mini-2026-03-17": (0.75, 4.50),
    "gpt-6-luna": (0.10, 0.50),
}


def estimate_cost_usd(model: str, input_tokens: int, output_tokens: int) -> float:
    """仅估算本课无缓存、无工具的 Standard 短请求，超出范围就提示调用方。"""
    if input_tokens < 0 or output_tokens < 0:
        raise ValueError("Token 数量不能为负数")
    if input_tokens > 272_000:
        raise ValueError("超过本课短请求的计价范围")
    if model not in RATES:
        raise ValueError(f"价格表未收录模型 {model}")

    input_rate, output_rate = RATES[model]
    return (input_tokens * input_rate + output_tokens * output_rate) / 1_000_000
