"""分别验证结构、事实、流式响应和预算控制。"""

import os
import runpy
import sys
from contextlib import nullcontext
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, Mock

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
ROOT = Path(__file__).resolve().parents[1]
CARD = StudySummary(
    topic="工单",
    key_points=["读原文", "看证据"],
    practice_question="修好了吗？",
    difficulty=2,
    next_step="复查",
)


def test_required_but_nullable():
    assert Ticket(**FIELDS, assignee=None).assignee is None
    with pytest.raises(ValidationError):
        Ticket(**FIELDS)


def test_reject_unknown_key_in_attribute():
    fields = FIELDS | {
        "attributes": [{"key": "platform", "value": "iOS", "extra": "x"}]
    }
    with pytest.raises(ValidationError, match="extra"):
        Ticket(**fields, assignee=None)


def test_raw_schema_checks_source_id(monkeypatch):
    client = Mock()
    client.responses.create.return_value = SimpleNamespace(
        status="completed",
        output=[],
        output_text='{"ticket_id":"APP-71","state":"unknown","assignee":null}',
    )
    monkeypatch.setattr("openai.OpenAI", lambda: client)
    with pytest.raises(ValueError, match="工单号"):
        runpy.run_path(str(ROOT / "02_raw_json_schema.py"), run_name="__main__")
    client.responses.create.assert_called_once()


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
        require_text(
            SimpleNamespace(status="incomplete", incomplete_details="max_output_tokens")
        )


def test_check_id_even_if_valid():
    response = SimpleNamespace(
        status="completed", output=[], output_text="{}", output_parsed=None
    )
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


def fake_stream(text, final_text=None):
    stream = MagicMock()
    stream.__iter__.return_value = [
        SimpleNamespace(type="response.output_text.delta", delta=text),
        SimpleNamespace(type="response.completed"),
    ]
    stream.get_final_response.return_value = SimpleNamespace(
        status="completed",
        output=[],
        output_text=text if final_text is None else final_text,
    )
    return nullcontext(stream)


def run_cli(monkeypatch, client, path):
    script = str(ROOT / "03_stage1_study_assistant.py")
    monkeypatch.setattr("openai.OpenAI", lambda: client)
    monkeypatch.setattr(sys, "argv", [script, "--output", str(path)])
    runpy.run_path(script, run_name="__main__")


def test_cli_round_trip_and_protect_existing_file(tmp_path, monkeypatch):
    path = tmp_path / "result.json"
    client = Mock()
    responses = client.responses
    responses.input_tokens.count.return_value.input_tokens = 80
    responses.stream.side_effect = [fake_stream("证据不足"), fake_stream("unknown")]
    responses.create.return_value = SimpleNamespace(
        status="completed",
        output=[],
        output_text=CARD.model_dump_json(),
    )
    run_cli(monkeypatch, client, path)
    assert StudySummary.model_validate_json(path.read_text(encoding="utf-8")) == CARD
    counts = responses.input_tokens.count.call_args_list
    assert len(counts) == 3
    for index, call in enumerate(responses.stream.call_args_list):
        assert call.kwargs == counts[index].kwargs | {
            "max_output_tokens": 256,
            "store": False,
        }
    assert responses.create.call_args.kwargs == counts[2].kwargs | {
        "max_output_tokens": 512,
        "store": False,
    }
    assert [m["content"] for m in counts[2].kwargs["input"][1::2]] == [
        "证据不足",
        "unknown",
    ]
    client.reset_mock()
    with pytest.raises(SystemExit) as exit_info:
        run_cli(monkeypatch, client, path)
    assert exit_info.value.code == 2 and not client.mock_calls
    assert StudySummary.model_validate_json(path.read_text(encoding="utf-8")) == CARD


@pytest.mark.parametrize(
    "failure", ["超限", "拒答", "截断", "预览不一致", "空白要点", "无效 JSON"]
)
def test_cli_no_file_on_failure(failure, tmp_path, monkeypatch):
    path = tmp_path / "result.json"
    client = Mock()
    responses = client.responses
    last_count = 1601 if failure == "超限" else 110
    responses.input_tokens.count.side_effect = [
        SimpleNamespace(input_tokens=n) for n in (50, 80, last_count)
    ]
    second = fake_stream("回答", "不同" if failure == "预览不一致" else None)
    responses.stream.side_effect = [fake_stream("第一轮"), second]
    card = SimpleNamespace(
        status="completed", output=[], output_text=CARD.model_dump_json()
    )
    if failure == "拒答":
        part = SimpleNamespace(type="refusal", refusal="拒绝")
        card.output = [SimpleNamespace(type="message", content=[part])]
    elif failure == "截断":
        card.status, card.incomplete_details = "incomplete", "max_output_tokens"
    elif failure == "空白要点":
        card.output_text = card.output_text.replace("看证据", "  ")
    elif failure == "无效 JSON":
        card.output_text = "{"
    responses.create.return_value = card
    with pytest.raises(SystemExit) as exit_info:
        run_cli(monkeypatch, client, path)
    assert exit_info.value.code == 1 and not path.exists()
    if failure in {"超限", "预览不一致"}:
        responses.create.assert_not_called()
    else:
        responses.create.assert_called_once()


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
    summary = run_study_session(
        OpenAI(), ["什么是 SDK？", "它如何解析响应？"], emit=output.append
    )
    assert isinstance(summary, StudySummary) and summary.topic
    assert len(summary.key_points) >= 2
    assert output


def test_status_demo(capsys):
    runpy.run_module("00_read_status", run_name="__main__")
    output = capsys.readouterr().out
    assert "True" in output
    assert "APP-17 退回补充证据" in output
    assert "APP-18 送交人工复核" in output
