"""边界由本地测试验证，真实请求检查输入与用量。"""

import os
import runpy
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from model_catalog import (
    NOTE,
    RULE,
    ask_if_under_budget,
    estimate_usd,
    result_text,
    usage_estimate,
)
from openai import OpenAI

live = pytest.mark.skipif(
    not os.getenv("OPENAI_API_KEY") or os.getenv("SKIP_LIVE_TESTS") == "1",
    reason="未配置密钥或只运行离线测试",
)

REQUEST = {"model": "gpt-5.4-mini", "instructions": RULE, "input": NOTE}


def test_instruction_experiment_controls(monkeypatch, capsys):
    client = Mock()
    monkeypatch.setattr("openai.OpenAI", lambda: client)
    client.responses.create.return_value = SimpleNamespace(
        status="completed",
        output_text="示例回答",
        usage=SimpleNamespace(output_tokens=9),
    )
    runpy.run_module("01_instructions_and_params", run_name="__main__")

    a, b, c, d, e, f = [call.kwargs for call in client.responses.create.call_args_list]
    common = {
        "model": "gpt-5.4-mini",
        "input": NOTE,
        "temperature": 0.2,
        "max_output_tokens": 1000,
    }
    assert a == dict(common, instructions=None)
    assert b == dict(
        common, instructions="把开发记录改成一句给用户看的更新说明，只输出这句话。"
    )
    assert c == dict(common, instructions=RULE)
    assert d["max_output_tokens"] == 20
    assert f == dict(REQUEST, model="gpt-6-luna", max_output_tokens=256)
    assert e == dict(f, temperature=0.2)
    assert capsys.readouterr().out.count("completed · 实际输出 9 Token") == 3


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
        OpenAI(api_key="unused").responses.input_tokens.count(
            **REQUEST, max_output_tokens=80
        )


def test_estimate_uses_returned_snapshot():
    details = SimpleNamespace(cached_tokens=0, cache_write_tokens=0)
    usage = SimpleNamespace(
        input_tokens=40, output_tokens=18, input_tokens_details=details
    )
    reply = SimpleNamespace(
        model="gpt-5.4-mini-2026-03-17", usage=usage, service_tier="default"
    )
    assert "$0.00011100" in usage_estimate(reply)
    reply.model = "unknown"
    assert "跳过" in usage_estimate(reply)
    reply.usage = None
    assert "未返回用量" in usage_estimate(reply)


@pytest.mark.parametrize(
    "tier,read,write", [("flex", 0, 0), ("default", 10, 0), ("default", 0, 5)]
)
def test_skip_special_prices(tier, read, write):
    details = SimpleNamespace(cached_tokens=read, cache_write_tokens=write)
    usage = SimpleNamespace(
        input_tokens=40, output_tokens=18, input_tokens_details=details
    )
    reply = SimpleNamespace(model="gpt-6-luna", usage=usage, service_tier=tier)
    assert "跳过" in usage_estimate(reply)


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
