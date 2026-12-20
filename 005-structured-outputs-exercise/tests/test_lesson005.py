"""分别验证结构、事实、流式响应和预算控制。"""

import os
from contextlib import nullcontext
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from openai import OpenAI
from pydantic import ValidationError
from schemas import StudySummary, Ticket, checked_ticket, require_text
from study_session import CARD_FORMAT, run_study_session, stream_answer

live = pytest.mark.skipif(
    not os.getenv("OPENAI_API_KEY") or os.getenv("SKIP_LIVE_TESTS") == "1",
    reason="未配置密钥或只运行离线测试",
)

FIELDS = {"ticket_id": "APP-17", "state": "unknown", "attributes": []}


def test_required_but_nullable():
    assert Ticket(**FIELDS, assignee=None).assignee is None
    with pytest.raises(ValidationError):
        Ticket(**FIELDS)


def test_card_schema():
    schema = CARD_FORMAT["schema"]
    assert set(schema["required"]) == set(schema["properties"])
    assert schema["additionalProperties"] is False
    assert schema["properties"]["key_points"]["minItems"] == 2


def test_invalid_enum():
    with pytest.raises(ValidationError):
        Ticket(**(FIELDS | {"state": "maybe"}), assignee=None)


def test_refusal_and_incomplete():
    message = SimpleNamespace(
        type="message", content=[SimpleNamespace(type="refusal", refusal="拒绝")]
    )
    with pytest.raises(RuntimeError, match="拒答"):
        require_text(SimpleNamespace(status="completed", output=[message]))
    with pytest.raises(RuntimeError, match="incomplete"):
        require_text(SimpleNamespace(status="incomplete", incomplete_details="max_output_tokens"))


def test_check_id_even_if_valid():
    response = SimpleNamespace(status="completed", output=[], output_text="{}", output_parsed=None)
    with pytest.raises(ValueError, match="解析"):
        checked_ticket(response, "APP-17")
    response.output_parsed = Ticket(**FIELDS, assignee=None)
    with pytest.raises(ValueError, match="不一致"):
        checked_ticket(response, "APP-18")


def test_stream_stops_before_completion():
    client = Mock()
    stream = [SimpleNamespace(type="response.output_text.delta", delta="前半句")]
    client.responses.stream.return_value = nullcontext(stream)
    with pytest.raises(RuntimeError, match="缺少完成"):
        stream_answer(client, {}, lambda text: None)


def test_stop_before_generating_or_exporting():
    client = Mock()
    client.responses.input_tokens.count.return_value.input_tokens = 101
    with pytest.raises(ValueError, match="101"):
        run_study_session(client, ["问题"], limit=100, emit=lambda text: None)
    client.responses.stream.assert_not_called()
    client.responses.create.assert_not_called()


def test_followup_and_card_count_history(monkeypatch):
    client = Mock()
    count = client.responses.input_tokens.count
    count.side_effect = [SimpleNamespace(input_tokens=n) for n in (50, 100, 101)]
    monkeypatch.setattr("study_session.stream_answer", lambda *args: "已完成")
    with pytest.raises(ValueError, match="101"):
        run_study_session(client, ["问题", "追问"], limit=100, emit=lambda text: None)
    second = count.call_args_list[1].kwargs["input"]
    assert [item["content"] for item in second] == ["问题", "已完成", "追问"]
    assert count.call_args.kwargs["text"]["format"] == CARD_FORMAT
    assert len(count.call_args.kwargs["input"]) == 5
    client.responses.create.assert_not_called()


def test_quit_does_not_generate():
    client = Mock()
    assert run_study_session(client, [], emit=print) is None
    assert not client.mock_calls


@live
def test_live_parse():
    response = OpenAI().responses.parse(
        model="gpt-5.4-mini",
        text_format=Ticket,
        input="工单 APP-17 登录失败。无负责人。状态 unknown。",
    )
    ticket = checked_ticket(response, "APP-17")
    assert ticket.state == "unknown" and ticket.assignee is None


@live
def test_live_session():
    output = []
    summary = run_study_session(OpenAI(), ["什么是 SDK？", "它如何解析响应？"], emit=output.append)
    assert isinstance(summary, StudySummary) and summary.topic
    assert len(summary.key_points) >= 2
    assert output
