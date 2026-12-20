"""可重复的事件顺序测试 + 两种流入口的联调。"""

import os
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
    with client.responses.stream(model="gpt-5.4-mini", input="用一句中文解释 API。") as stream:
        report = observe(stream, start)
        assert report.terminal == "response.completed"
        assert report.text == stream.get_final_response().output_text != ""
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
