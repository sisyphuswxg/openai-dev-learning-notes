"""可重复的事件顺序测试 + 两种流入口的联调。"""

import os
import runpy
from time import perf_counter
from types import SimpleNamespace

import pytest
from openai import OpenAI
from stream_metrics import observe

live = pytest.mark.skipif(
    not os.getenv("OPENAI_API_KEY") or os.getenv("SKIP_LIVE_TESTS") == "1",
    reason="未配置密钥或只运行离线测试",
)


def event(kind, **data):
    return SimpleNamespace(type=kind, **data)


def test_first_nonempty_delta_and_no_duplicate_done():
    events = [
        event("response.created"),
        event("response.output_text.delta", delta=""),
        event("response.output_text.delta", delta="联网"),
        event("response.output_text.delta", delta="后"),
        event("response.output_text.done", text="联网后"),
        event("response.completed", response=SimpleNamespace(usage=12)),
    ]
    output = []
    report = observe(events, 1, emit=output.append, clock=iter([1.2, 1.7]).__next__)
    assert output == ["联网", "后"]
    assert report.text == "联网后"
    assert report.first_ms == pytest.approx(200)
    assert report.total_ms == pytest.approx(700)
    assert report.counts["response.output_text.delta"] == 3
    assert report.usage == 12 and report.terminal == "response.completed"


def test_partial_text_is_preview_only():
    events = [
        event("response.output_text.delta", delta="半句"),
        event("response.output_text.done", text="半句"),
    ]
    report = observe(events, perf_counter())
    assert report.text == "半句"
    assert report.terminal == "未收到终态"
    with pytest.raises(ValueError, match="未收到终态"):
        report.checked_text(None)


@pytest.mark.parametrize("text,reason", [(" ", "没有正文"), ("另一段文字", "不一致")])
def test_completed_but_unusable(text, reason):
    final = SimpleNamespace(status="completed", output=[], output_text=text, usage=None)
    events = [
        event("response.output_text.delta", delta="草稿"),
        event("response.completed", response=final),
    ]
    report = observe(events, perf_counter())
    with pytest.raises(ValueError, match=reason):
        report.checked_text(final)


def test_refusal_with_completed_status():
    refusal = SimpleNamespace(type="refusal")
    message = SimpleNamespace(type="message", content=[refusal])
    final = SimpleNamespace(
        status="completed", output=[message], output_text="", usage=None
    )
    report = observe([event("response.completed", response=final)], perf_counter())
    with pytest.raises(ValueError, match="拒答"):
        report.checked_text(final)


def test_truncated_text_retains_usage_only():
    response = SimpleNamespace(
        usage=20, incomplete_details=SimpleNamespace(reason="max_output_tokens")
    )
    events = [
        event("response.output_text.delta", delta="第 1"),
        event("response.output_text.done", text="第 1"),
        event("response.incomplete", response=response),
    ]
    report = observe(events, perf_counter())
    assert report.text == "第 1" and report.usage == 20
    with pytest.raises(ValueError, match="max_output_tokens"):
        report.checked_text(None)


@pytest.mark.parametrize("kind", ["response.incomplete", "response.failed", "error"])
def test_failure_without_text(kind):
    response = SimpleNamespace(
        usage=None, incomplete_details=SimpleNamespace(reason="上限"), error="失败"
    )
    report = observe([event(kind, response=response, message="错误")], perf_counter())
    assert report.first_ms is None
    assert report.terminal == kind and report.detail


@live
def test_live_final_matches_preview():
    client = OpenAI()
    start = perf_counter()
    with client.responses.stream(
        model="gpt-5.4-mini", input="用一句中文解释 API。"
    ) as stream:
        report = observe(stream, start)
        assert report.terminal == "response.completed"
        assert report.checked_text(stream.get_final_response()) == report.text != ""
    assert 0 <= report.first_ms <= report.total_ms
    assert report.usage.total_tokens > 0


@live
def test_live_beta_stream():
    client = OpenAI()
    start = perf_counter()
    with client.beta.responses.create(
        model="gpt-5.4-mini", input="只回复 OK", stream=True
    ) as stream:
        report = observe(stream, start)
    assert report.terminal == "response.completed" and report.text.strip()


def test_same_preview_different_outcomes(capsys):
    runpy.run_module("00_preview", run_name="__main__")
    output = capsys.readouterr().out
    assert output.count("屏幕显示 登录失败") == 2
    assert output.count("这一段结束") == 2
    assert output.count("整次生成完成") == output.count("生成没完成") == 1
