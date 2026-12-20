"""用本地数据检查计算和 SDK 行为，用真实请求检查返回结构。"""

import os

import pytest
from openai import OpenAI
from openai.types.responses import (
    Response,
    ResponseOutputMessage,
    ResponseOutputText,
    ResponseReasoningItem,
)

from cost_helper import estimate_cost_usd


@pytest.mark.parametrize(
    "model, inputs, outputs, expected",
    [
        ("gpt-5.4-mini", 0, 0, 0),
        ("gpt-5.4-mini-2026-03-17", 40, 18, 0.000111),
        ("gpt-6-luna", 40, 59, 0.0000335),
        ("gpt-6-luna", 272_000, 0, 0.0272),
    ],
)
def test_short_text_cost(model, inputs, outputs, expected):
    assert estimate_cost_usd(model, inputs, outputs) == pytest.approx(expected)


@pytest.mark.parametrize(
    "model, inputs, outputs, error",
    [
        ("gpt-5.4-mini", -1, 0, "负数"),
        ("gpt-5.4-mini", 0, -1, "负数"),
        ("gpt-6-luna", 272_001, 0, "短请求"),
        ("gpt-6-luna-2099-01-01", 5, 1, "未收录"),
    ],
)
def test_unsupported_cost(model, inputs, outputs, error):
    with pytest.raises(ValueError, match=error):
        estimate_cost_usd(model, inputs, outputs)


def test_output_text_skips_reasoning_and_combines_text_blocks():
    # 只构造 SDK 对象，检查便捷属性如何读取不同形状的 output。
    reasoning = ResponseReasoningItem(id="rs_example", type="reasoning", summary=[])
    message = ResponseOutputMessage(
        id="msg_example",
        type="message",
        role="assistant",
        status="completed",
        content=[
            ResponseOutputText(type="output_text", text="修复", annotations=[]),
            ResponseOutputText(type="output_text", text="重复上传。", annotations=[]),
        ],
    )
    assert Response.model_construct(output=[reasoning]).output_text == ""
    response = Response.model_construct(output=[reasoning, message])
    assert response.output_text == "修复重复上传。"


def test_messages_is_rejected_before_sending():
    client = OpenAI(api_key="unused")
    with pytest.raises(TypeError, match="messages"):
        client.responses.create(
            model="gpt-5.4-mini",
            messages=[{"role": "user", "content": "你好"}],
        )


@pytest.mark.skipif(
    not os.getenv("OPENAI_API_KEY") or os.getenv("SKIP_LIVE_TESTS") == "1",
    reason="未配置 OPENAI_API_KEY 或设置了 SKIP_LIVE_TESTS=1",
)
@pytest.mark.parametrize("model", ["gpt-5.4-mini", "gpt-5.4-mini-2026-03-17"])
def test_live_text_and_usage(model):
    response = OpenAI().responses.create(model=model, input="请只回复数字 42。")

    assert response.id.startswith("resp_")
    assert response.status == "completed"
    assert response.model
    assert "42" in response.output_text
    assert any(item.type == "message" for item in response.output)
    usage = response.usage
    assert usage is not None
    assert usage.input_tokens > 0 and usage.output_tokens > 0
    assert usage.total_tokens == usage.input_tokens + usage.output_tokens
    assert 0 <= usage.output_tokens_details.reasoning_tokens <= usage.output_tokens
