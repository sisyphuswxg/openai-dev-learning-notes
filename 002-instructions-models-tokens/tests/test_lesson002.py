"""边界由本地测试验证，真实请求检查输入与用量。"""

import os
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from model_catalog import NOTE, RULE, ask_if_under_budget, estimate_usd, result_text
from openai import OpenAI

live = pytest.mark.skipif(
    not os.getenv("OPENAI_API_KEY") or os.getenv("SKIP_LIVE_TESTS") == "1",
    reason="未配置密钥或只运行离线测试",
)

REQUEST = {"model": "gpt-5.4-mini", "instructions": RULE, "input": NOTE}


def test_equal_limit_preserves_request_and_limits_output():
    client = Mock()
    client.responses.input_tokens.count.return_value.input_tokens = 30
    count, _ = ask_if_under_budget(client, REQUEST, max_input=30, max_output=80)
    assert count == 30
    client.responses.input_tokens.count.assert_called_once_with(**REQUEST)
    client.responses.create.assert_called_once_with(**REQUEST, max_output_tokens=80)


def test_rejected_request_never_generates():
    client = Mock()
    client.responses.input_tokens.count.return_value.input_tokens = 31
    with pytest.raises(ValueError, match="31 > 30"):
        ask_if_under_budget(client, REQUEST, max_input=30, max_output=80)
    client.responses.create.assert_not_called()


@pytest.mark.parametrize("reason", ["max_output_tokens", "content_filter"])
def test_no_partial_answer(reason):
    response = SimpleNamespace(
        status="incomplete",
        output_text="已修复",
        incomplete_details=SimpleNamespace(reason=reason),
    )
    assert result_text(response) == f"未完成，原因 {reason}"


def test_empty_text():
    assert "没有" in result_text(SimpleNamespace(status="completed", output_text=" "))


def test_two_rates_and_boundary():
    assert estimate_usd("gpt-5.4-mini", 40, 18) == pytest.approx(0.000111)
    assert estimate_usd("gpt-6-luna", 40, 59) == pytest.approx(0.0000335)
    with pytest.raises(ValueError):
        estimate_usd("gpt-6-luna", 272_001, 0)


def test_count_rejects_output_budget():
    with pytest.raises(TypeError, match="max_output_tokens"):
        OpenAI(api_key="unused").responses.input_tokens.count(**REQUEST, max_output_tokens=80)


@live
def test_live_budget_matches_usage():
    client = OpenAI()
    count, response = ask_if_under_budget(client, REQUEST, max_input=256, max_output=80)
    assert response.status == "completed"
    assert count == response.usage.input_tokens > 0
    assert "待核实" in result_text(response)


@live
def test_live_read_only_catalog():
    client = OpenAI()
    model = client.models.retrieve(REQUEST["model"])
    assert model.id in {item.id for item in client.models.list()}
