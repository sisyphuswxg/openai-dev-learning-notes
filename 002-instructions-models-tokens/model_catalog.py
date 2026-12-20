"""本课只比较两款模型的 Standard 短文本价格，单位为美元 / 百万 Token。"""

from openai import OpenAI
from openai.types.responses import Response

# 2026-12-20 核对 https://developers.openai.com/api/docs/pricing
CANDIDATES = ("gpt-5.4-mini", "gpt-6-luna")
PRICES = {
    "gpt-5.4-mini": (0.75, 4.50),
    "gpt-5.4-mini-2026-03-17": (0.75, 4.50),
    "gpt-6-luna": (0.10, 0.50),
}
RULE = "只根据工单事实作答。没有明确写已修复，原样回复“待核实”。已修复则用一句话说明修了什么。"
NOTE = "登录失败"
FIXED_NOTE = "已修复离线写日记后恢复联网时重复上传的问题。"


def estimate_usd(model: str, inputs: int, outputs: int) -> float:
    """仅适用于本课无缓存、无工具的 Standard 短请求。"""
    if not 0 <= inputs <= 272_000 or outputs < 0:
        raise ValueError("用量超出本例的计价范围")
    if model not in PRICES:
        raise ValueError(f"价格表未收录模型 {model}")
    input_rate, output_rate = PRICES[model]
    return (inputs * input_rate + outputs * output_rate) / 1_000_000


def usage_estimate(response: Response) -> str:
    """事后用实际返回的模型和用量查价，不把未知费用当成零。"""
    usage = response.usage
    if usage is None:
        return "未返回用量，跳过估算"
    details = usage.input_tokens_details
    if (
        response.service_tier not in (None, "default")
        or details.cached_tokens
        or details.cache_write_tokens
    ):
        return "涉及其他服务档位或缓存，跳过估算"
    try:
        cost = estimate_usd(response.model, usage.input_tokens, usage.output_tokens)
    except ValueError as error:
        return f"{error}，跳过估算"
    return f"按标准单价估算 ${cost:.8f}"


def ask_if_under_budget(
    client: OpenAI, request: dict, *, max_input: int, max_output: int
) -> tuple[int, Response]:
    """以相同的输入参数计数和生成。先检查输入，再独立限制输出。"""
    if max_input < 0 or max_output < 16:
        raise ValueError("本例要求输入上限非负，输出上限至少 16")
    count = client.responses.input_tokens.count(**request).input_tokens
    if count > max_input:
        raise ValueError(f"拦截生成，输入 {count} > {max_input} Token")

    response = client.responses.create(**request, max_output_tokens=max_output)
    return count, response


def result_text(response: Response) -> str:
    if response.status == "incomplete":
        return f"未完成，原因 {response.incomplete_details.reason if response.incomplete_details else '未知'}"
    if response.status != "completed" or not response.output_text.strip():
        return f"没有可用正文，状态 {response.status}"
    return response.output_text.strip()
