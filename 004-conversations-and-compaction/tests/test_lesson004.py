"""历史组装、临时会话退出清理与真实续聊。"""

import importlib
import json
import os
import runpy
import sqlite3
import sys
from contextlib import closing
from types import SimpleNamespace
from unittest.mock import Mock

import httpx2
import pytest
from openai import APIConnectionError, BadRequestError, OpenAI

from conversation_helpers import (
    MODEL,
    build_client_history,
    completed_text,
    continue_after_compaction,
    temporary_conversation,
)

live = pytest.mark.skipif(
    not os.getenv("OPENAI_API_KEY") or os.getenv("SKIP_LIVE_TESTS") == "1",
    reason="未配置密钥或只运行离线测试",
)


def test_no_history():
    assert build_client_history([], "下一步？") == [
        {"role": "user", "content": "下一步？"}
    ]


def test_incomplete_response_never_becomes_history():
    reply = SimpleNamespace(
        status="incomplete", incomplete_details="max_output_tokens", output_text="收到"
    )
    with pytest.raises(RuntimeError, match="max_output_tokens"):
        completed_text(reply)


def test_skip_empty_or_refused_turn():
    reply = SimpleNamespace(status="completed", output=[], output_text=" ")
    with pytest.raises(ValueError, match="没有正文"):
        completed_text(reply)
    reply.output = [
        SimpleNamespace(type="message", content=[SimpleNamespace(type="refusal")])
    ]
    with pytest.raises(RuntimeError, match="拒答"):
        completed_text(reply)


def test_history_order():
    history = build_client_history([("问题", "回答")], "追问")
    assert [item["role"] for item in history] == ["user", "assistant", "user"]
    assert history[-1]["content"] == "追问"


def test_keep_all_compacted_items_without_mutation():
    saved = [
        {"type": "message", "content": "甲"},
        {"type": "compaction", "encrypted_content": "opaque"},
    ]
    output = [Mock() for _ in saved]
    for item, data in zip(output, saved):
        item.model_dump.return_value = data
    result = continue_after_compaction(output, "追问")
    assert len(output) == 2
    assert result[:-1] == saved
    assert result[-1] == {"role": "user", "content": "追问"}


def test_cleanup_after_exception():
    client = Mock()
    conversations = client.conversations
    conversations.create.return_value.id = "temporary"
    conversations.delete.return_value.deleted = True
    conversations.items.list.return_value = [SimpleNamespace(id="one")]
    with pytest.raises(RuntimeError, match="中断"), temporary_conversation(client):
        raise RuntimeError("中断")
    conversations.items.delete.assert_called_once_with(
        "one", conversation_id="temporary"
    )
    conversations.delete.assert_called_once_with("temporary")
    actions = [
        call[0] for call in conversations.mock_calls if call[0].endswith("delete")
    ]
    assert actions == ["items.delete", "delete"]


def test_failed_item_removal_preserves_conversation_for_recovery():
    client = Mock()
    conversations = client.conversations
    conversations.create.return_value.id = "temp_4"
    conversations.items.list.return_value = [SimpleNamespace(id="seed")]
    conversations.items.delete.side_effect = RuntimeError("清理失败")
    with (
        pytest.raises(RuntimeError, match="清理失败") as caught,
        temporary_conversation(client),
    ):
        pass
    conversations.delete.assert_not_called()
    assert "temp_4" in caught.value.__notes__[0]


@live
def test_live_chain():
    client = OpenAI()
    first = client.responses.create(
        model=MODEL, input="本次代号 ACORN-41。只回复收到。"
    )
    reply = client.responses.create(
        model=MODEL, previous_response_id=first.id, input="只回答代号。"
    )
    assert "ACORN-41" in completed_text(reply)


@live
def test_live_items():
    client = OpenAI()
    with temporary_conversation(client) as conv:
        items = client.conversations.items
        added = items.create(
            conv.id, items=[{"type": "message", "role": "user", "content": "测试条目"}]
        )
        item_id = added.data[0].id
        assert items.retrieve(item_id, conversation_id=conv.id).id == item_id
        assert any(item.id == item_id for item in items.list(conv.id))


@live
def test_live_compaction():
    client = OpenAI()
    first = client.responses.create(
        model=MODEL, input="发版代号 ACORN-41。只回复收到。"
    )
    packed = client.responses.compact(model=MODEL, previous_response_id=first.id)
    assert any(item.type == "compaction" for item in packed.output)
    question = continue_after_compaction(packed.output, "发版代号是什么？")
    response = client.responses.create(model=MODEL, input=question)
    assert "ACORN-41" in completed_text(response)


def test_only_history_reveals_code(capsys):
    runpy.run_module("00_history", run_name="__main__")
    alone, history = capsys.readouterr().out.split("带上上一轮")
    assert "1b161ad68783" not in alone and "1b161ad68783" in history
    assert alone.splitlines()[-1] == history.splitlines()[-1]


def test_basic_followup_uses_first_response_id(monkeypatch, capsys):
    client = Mock()
    monkeypatch.setattr("openai.OpenAI", lambda: client)
    code = "1b161ad68783"
    first = SimpleNamespace(
        id="resp_first", status="completed", output=[], output_text="收到"
    )
    reply = SimpleNamespace(status="completed", output=[], output_text=code)
    client.responses.create.side_effect = [first, reply]

    runpy.run_module("01_basic_followup", run_name="__main__")

    initial, followup = client.responses.create.call_args_list
    assert code in initial.kwargs["input"]
    assert initial.kwargs["store"] is True
    assert followup.kwargs["previous_response_id"] == first.id
    assert code not in followup.kwargs["input"]
    assert "instructions" not in followup.kwargs
    assert followup.kwargs["store"] is False
    assert capsys.readouterr().out.splitlines() == ["收到", code]


def test_basic_followup_stops_if_first_response_is_incomplete(monkeypatch):
    client = Mock()
    monkeypatch.setattr("openai.OpenAI", lambda: client)
    client.responses.create.return_value = SimpleNamespace(
        status="incomplete", incomplete_details="max_output_tokens", output_text="收到"
    )

    with pytest.raises(RuntimeError, match="max_output_tokens"):
        runpy.run_module("01_basic_followup", run_name="__main__")
    client.responses.create.assert_called_once()


def completed_reply(reply_id, text, inputs=0, outputs=0):
    return SimpleNamespace(
        id=reply_id,
        status="completed",
        output=[],
        output_text=text,
        usage=SimpleNamespace(input_tokens=inputs, output_tokens=outputs),
    )


def test_same_question_can_continue_or_branch(monkeypatch, capsys):
    client = Mock()
    monkeypatch.setattr("openai.OpenAI", lambda: client)
    client.responses.create.side_effect = [
        completed_reply("start", "收到"),
        completed_reply("owner", "收到"),
        completed_reply("both", "1b161ad68783｜小王"),
        completed_reply("number", "1b161ad68783｜不知道"),
    ]
    runpy.run_module("01a_branches", run_name="__main__")

    first, second, third, branch = [c.kwargs for c in client.responses.create.call_args_list]
    assert "previous_response_id" not in first
    assert "1b161ad68783" in first["input"] and "小王" not in first["input"]
    assert second["previous_response_id"] == "start" and "小王" in second["input"]
    assert first["store"] and second["store"]
    assert "1b161ad68783" not in second["input"]
    assert "1b161ad68783" not in third["input"] and "小王" not in third["input"]
    assert "编号" in third["input"] and "负责人" in third["input"]
    assert third == dict(
        model=MODEL, input=third["input"], previous_response_id="owner", store=False
    )
    assert branch == {**third, "previous_response_id": "start"}
    assert capsys.readouterr().out.splitlines() == [
        "第一轮 收到",
        "第二轮 收到",
        "接第二轮问 1b161ad68783｜小王",
        "从第一轮另问 1b161ad68783｜不知道",
    ]


def test_chat_skips_blanks_and_advances_after_each_answer(monkeypatch, capsys):
    client = Mock()
    monkeypatch.setattr("openai.OpenAI", lambda: client)
    questions = [
        "本次发布的实验编号是 1b161ad68783。只回复收到。",
        "本次实验的负责人是小王。只回复收到。",
        "本次实验改到周五。只回复收到。",
        "实验编号、负责人和实验时间分别是什么？只写“编号｜负责人｜时间”。",
    ]
    messages = iter(["  ", f" {questions[0]} ", "   ", *questions[1:], "exit"])
    monkeypatch.setattr("builtins.input", lambda prompt: next(messages))
    answers = ["收到", "收到", "收到", "1b161ad68783｜小王｜周五"]
    client.responses.create.side_effect = [
        completed_reply(f"turn-{i}", text) for i, text in enumerate(answers, start=1)
    ]
    runpy.run_module("01b_chat", run_name="__main__")
    requests = [c.kwargs for c in client.responses.create.call_args_list]
    assert [r["input"] for r in requests] == questions
    assert [r["previous_response_id"] for r in requests] == [
        None, "turn-1", "turn-2", "turn-3"
    ]
    assert all(r["store"] for r in requests)
    assert capsys.readouterr().out.splitlines() == [f"AI：{text}" for text in answers]


def test_chat_keeps_last_good_id_after_failed_turns(monkeypatch, capsys):
    client = Mock()
    monkeypatch.setattr("openai.OpenAI", lambda: client)
    inputs = Mock(side_effect=["开始", "断网", "截断", "空", "续聊", EOFError()])
    monkeypatch.setattr("builtins.input", inputs)
    client.responses.create.side_effect = [
        completed_reply("good", "收到"),
        APIConnectionError(request=httpx2.Request("POST", "https://example.invalid")),
        SimpleNamespace(status="incomplete", incomplete_details="max_output_tokens"),
        completed_reply("empty", " "),
        completed_reply("end", "已恢复"),
    ]
    runpy.run_module("01b_chat", run_name="__main__")
    assert [c.kwargs["previous_response_id"] for c in client.responses.create.call_args_list] == [
        None, "good", "good", "good", "good"
    ]
    lines = capsys.readouterr().out.splitlines()
    assert lines[1] == "请求失败，保留原进度。 APIConnectionError"
    assert lines[2:4] == ["回答未通过检查，保留原进度。"] * 2
    assert lines[-1] == "AI：已恢复"


def test_chat_windows_reopen_and_reject_stale_writes(tmp_path):
    windows = importlib.import_module("01c_chat_windows")
    path = tmp_path / "chat.db"
    windows.create_history(path)
    with closing(sqlite3.connect(path)) as phone, closing(sqlite3.connect(path)) as laptop:
        start = windows.latest_id(laptop, "甲", "发版")
        assert start == "resp_2"
        assert windows.save_turn(phone, "甲", "发版", start, "问题", "回答", "new")
        assert not windows.save_turn(laptop, "甲", "发版", start, "过时", "回答", "stale")
        assert windows.latest_id(laptop, "甲", "发版") == "new"
        assert windows.latest_id(laptop, "甲", "读书") == "resp_3"
        assert windows.latest_id(laptop, "乙", "发版") == "resp_4"
        assert windows.latest_id(laptop, "乙", "读书") is None
        assert laptop.execute("SELECT count(*) FROM turns").fetchone() == (5,)


def test_window_demo_is_local(capsys):
    runpy.run_module("01c_chat_windows", run_name="__main__")
    assert capsys.readouterr().out.splitlines() == [
        "甲 发版 resp_2", "甲 读书 resp_3", "乙 发版 resp_4", "乙 读书 None",
        "手机写入 True 电脑写入 False", "甲 发版 下次接着问 resp_5",
    ]


def test_three_questions_start_from_the_same_fact(monkeypatch, capsys):
    client = Mock()
    monkeypatch.setattr("openai.OpenAI", lambda: client)
    code = "cafe1234beef"
    monkeypatch.setattr("uuid.uuid4", lambda: SimpleNamespace(hex=code + "0123"))
    client.responses.create.side_effect = [
        completed_reply("first", "收到"),
        completed_reply("a", "不知道", 24),
        completed_reply("b", code, 50),
        completed_reply("c", code, 50),
    ]
    runpy.run_module("02_compare_history", run_name="__main__")

    first, a, b, c = [call.kwargs for call in client.responses.create.call_args_list]
    assert first["store"] is True and code in first["input"]
    question = a["input"]
    assert code not in question
    assert a == dict(model=MODEL, input=question, store=False)
    assert b == dict(
        model=MODEL,
        input=build_client_history([(first["input"], "收到")], question),
        store=False,
    )
    assert c == dict(
        model=MODEL, input=question, previous_response_id="first", store=False
    )
    assert capsys.readouterr().out.splitlines() == [
        f"本地编号 {code} 首次回答 收到",
        "A 独立 '不知道' 命中 False 输入 Token 24",
        f"B 手动历史 '{code}' 命中 True 输入 Token 50",
        f"C 串联 ID '{code}' 命中 True 输入 Token 50",
    ]


def test_conversation_inputs_conflict_and_cleanup(monkeypatch, capsys):
    client = Mock()
    monkeypatch.setattr("openai.OpenAI", lambda: client)
    conversations = client.conversations
    conversations.create.return_value.id = "conv"
    conversations.retrieve.return_value.metadata = {"lesson": "004"}
    conversations.update.return_value.metadata = {"lesson": "004", "stage": "review"}
    conversations.delete.return_value.deleted = True
    items = conversations.items
    seed = SimpleNamespace(id="seed", type="message", role="user")
    question = SimpleNamespace(id="question", type="message", role="user")
    answer = SimpleNamespace(id="answer", type="message", role="assistant")
    items.create.return_value.data = [seed]
    items.retrieve.return_value = seed
    # 先读完整会话，再检查单条删除，最后清理剩余条目。
    items.list.side_effect = [
        [seed, question, answer], [question, answer], [question, answer]
    ]
    client.responses.input_items.list.return_value = [seed, question]
    client.beta.responses.input_items.list.return_value = [seed, question]
    request = httpx2.Request("POST", "https://example.invalid/v1/responses")
    http_response = httpx2.Response(400, request=request)
    conflict = BadRequestError("mutually exclusive", response=http_response, body=None)
    client.responses.create.side_effect = [
        completed_reply("reply", "MAPLE-72"), conflict
    ]

    runpy.run_module("03_conversations", run_name="__main__")

    normal, invalid = [call.kwargs for call in client.responses.create.call_args_list]
    assert normal["conversation"] == "conv" and "previous_response_id" not in normal
    assert "MAPLE-72" not in normal["input"]
    assert invalid["previous_response_id"] == "reply"
    assert invalid["conversation"] == "conv"
    client.responses.input_items.list.assert_called_once_with("reply", order="asc")
    deleted_ids = [call.args[0] for call in items.delete.call_args_list]
    assert deleted_ids == ["seed", "question", "answer"]
    conversations.delete.assert_called_once_with("conv")
    lines = capsys.readouterr().out.splitlines()
    assert lines[3:] == [
        "本次输入角色 ['user', 'user'] Beta 条数 2",
        "会话消息角色 ['user', 'user', 'assistant']",
        "同时指定两种历史来源 400 请求被拒绝",
        "预置条目仍在会话中 False",
        "本次临时会话已移除 2 个条目，删除会话 True",
    ]


def test_compaction_uses_same_start_and_preserves_all_items(monkeypatch, capsys):
    client = Mock()
    monkeypatch.setattr("openai.OpenAI", lambda: client)
    monkeypatch.setattr(sys, "argv", ["04_compact_context.py"])
    responses = client.responses
    responses.create.side_effect = [
        completed_reply("first", "收到"),
        completed_reply("last", "收到"),
        completed_reply("direct", "MAPLE-72 周五发布，复查登录。", 81, 25),
        completed_reply("after", "MAPLE-72 周五发布。", 209, 31),
    ]
    responses.input_tokens.count.side_effect = [
        SimpleNamespace(input_tokens=81), SimpleNamespace(input_tokens=209)
    ]
    retained = {"type": "message", "content": "保留的消息"}
    encrypted = {"type": "compaction", "encrypted_content": "opaque"}
    packed = responses.compact.return_value
    packed.output = [Mock(type="message"), Mock(type="compaction")]
    packed.output[0].model_dump.return_value = retained
    packed.output[1].model_dump.return_value = encrypted
    packed.usage = SimpleNamespace(input_tokens=77, output_tokens=126)

    runpy.run_module("04_compact_context", run_name="__main__")

    _, last, direct, after = [call.kwargs for call in responses.create.call_args_list]
    assert last["previous_response_id"] == "first"
    assert direct["previous_response_id"] == "last"
    responses.compact.assert_called_once_with(model=MODEL, previous_response_id="last")
    assert "previous_response_id" not in after
    assert after["input"] == [
        retained, encrypted, {"role": "user", "content": direct["input"]}
    ]
    counts = [call.kwargs for call in responses.input_tokens.count.call_args_list]
    assert [dict(request, store=False) for request in counts] == [direct, after]
    client.beta.responses.compact.assert_not_called()
    output = capsys.readouterr().out
    assert "压缩自身输入/输出 77/126" in output
    assert "三个关键词命中 [True, True, False]" in output
    assert "累计 Token　直接追问 106，先压缩再追问 443" in output


def test_long_dialogue_reuses_one_compaction_for_independent_questions(monkeypatch, capsys):
    client = Mock()
    monkeypatch.setattr("openai.OpenAI", lambda: client)
    monkeypatch.setattr(sys, "argv", ["04_compact_context.py", "--long"])
    responses = client.responses
    history = [completed_reply(f"history-{i}", "历史回答", 80, 10) for i in range(8)]
    followups = []
    for i in range(3):
        followups.append(completed_reply(f"direct-{i}", "MAPLE-72 周五复查登录", 100, 10))
        followups.append(completed_reply(f"after-{i}", "MAPLE-72 周五复查登录", 25, 10))
    responses.create.side_effect = history + followups
    # 预先计数故意与实际用量不同，累计数只能使用 usage，且不能包括建立历史的开销。
    responses.input_tokens.count.return_value.input_tokens = 999
    packed = responses.compact.return_value
    packed.usage = SimpleNamespace(input_tokens=100, output_tokens=40)
    packed.output = [Mock(type="compaction")]
    encrypted = {"type": "compaction", "encrypted_content": "opaque"}
    packed.output[0].model_dump.return_value = encrypted

    runpy.run_module("04_compact_context", run_name="__main__")

    calls = [call.kwargs for call in responses.create.call_args_list]
    assert len(calls) == 8 + 6
    assert all(request["store"] for request in calls[:8])
    assert [request["previous_response_id"] for request in calls[1:8]] == [
        reply.id for reply in history[:-1]
    ]
    assert len({request["input"] for request in calls[2:8]}) == 6
    responses.compact.assert_called_once_with(model=MODEL, previous_response_id="history-7")
    client.beta.responses.compact.assert_not_called()
    assert len({request["input"] for request in calls[8::2]}) == 3
    for direct, after in zip(calls[8::2], calls[9::2], strict=True):
        assert direct["previous_response_id"] == "history-7"
        assert "previous_response_id" not in after
        assert after["input"] == [encrypted, {"role": "user", "content": direct["input"]}]
    counts = [call.kwargs for call in responses.input_tokens.count.call_args_list]
    assert [dict(request, store=False) for request in counts] == calls[8:]
    lines = capsys.readouterr().out.splitlines()
    assert [line for line in lines if line.startswith("累计")] == [
        "累计 Token　直接追问 110，先压缩再追问 175",
        "累计 Token　直接追问 220，先压缩再追问 210",
        "累计 Token　直接追问 330，先压缩再追问 245",
    ]


def test_long_dialogue_stops_if_a_test_plan_is_cut_off(monkeypatch):
    client = Mock()
    monkeypatch.setattr("openai.OpenAI", lambda: client)
    monkeypatch.setattr(sys, "argv", ["04_compact_context.py", "--long"])
    client.responses.create.side_effect = [
        completed_reply("first", "收到"),
        completed_reply("last", "收到"),
        SimpleNamespace(status="incomplete", incomplete_details="max_output_tokens"),
    ]
    with pytest.raises(RuntimeError, match="max_output_tokens"):
        runpy.run_module("04_compact_context", run_name="__main__")
    client.responses.compact.assert_not_called()


def test_missing_usage_is_not_counted_as_zero(monkeypatch):
    client = Mock()
    monkeypatch.setattr("openai.OpenAI", lambda: client)
    monkeypatch.setattr(sys, "argv", ["04_compact_context.py"])
    client.responses.create.side_effect = [
        completed_reply("first", "收到"), completed_reply("last", "收到")
    ]
    client.responses.compact.return_value.usage = None
    with pytest.raises(RuntimeError, match="缺少实际用量"):
        runpy.run_module("04_compact_context", run_name="__main__")
    client.responses.input_tokens.count.assert_not_called()


def test_archive_modes_contain_the_same_480_cases():
    from release_archive import archive_messages

    messages = archive_messages(reports=False)
    reports = archive_messages(reports=True)
    assert len(messages) == 100
    assert len(reports) == 100 + 2 * 48
    assert messages[:4] == reports[:4]
    assert "MAPLE-72" in messages[0]["content"]
    assert "周五" in messages[2]["content"] and "登录" in messages[2]["content"]
    case_ids = set()
    for i in range(48):
        question, answer = messages[4 + i * 2 : 6 + i * 2]
        query, call, result, receipt = reports[4 + i * 4 : 8 + i * 4]
        assert question == query
        assert call["type"] == "function_call" and result["type"] == "function_call_output"
        assert call["call_id"] == result["call_id"]
        assert json.loads(call["arguments"]) == {"batch": i + 1}
        assert result["output"] == answer["content"][0]["text"]
        assert receipt["role"] == "assistant"
        cases = result["output"].splitlines()
        assert len(cases) == 10
        case_ids.update(case.split()[0] for case in cases)
    assert len(case_ids) == 480


@pytest.mark.parametrize("flag,tool_calls", [("--archive", 0), ("--reports", 48)])
def test_replay_sends_history_once_and_reuses_the_confirmation(monkeypatch, flag, tool_calls):
    client = Mock()
    monkeypatch.setattr("openai.OpenAI", lambda: client)
    monkeypatch.setattr(sys, "argv", ["04_compact_context.py", flag])
    responses = client.responses
    responses.create.side_effect = [completed_reply("confirmed", "收到")] + [
        completed_reply(str(i), "MAPLE-72 周五发布，仍需复查登录。", 60, 15)
        for i in range(6)
    ]
    packed = responses.compact.return_value
    packed.usage = SimpleNamespace(input_tokens=120, output_tokens=25)
    packed.output = [Mock(type="compaction")]
    packed.output[0].model_dump.return_value = {"type": "compaction", "encrypted_content": "fake"}
    responses.input_tokens.count.return_value.input_tokens = 60

    runpy.run_module("04_compact_context", run_name="__main__")

    start, *followups = [call.kwargs for call in responses.create.call_args_list]
    assert start["store"] and start["input"][-1]["role"] == "user"
    history = start["input"][:-1]
    assert sum(item.get("type") == "function_call" for item in history) == tool_calls
    answers = [item for item in history if item.get("role") == "assistant"]
    assert len(answers) == 50
    assert all(item["content"][0]["type"] == "output_text" for item in answers)
    responses.compact.assert_called_once_with(model=MODEL, previous_response_id="confirmed")
    assert len(followups) == 6
    assert all(request["previous_response_id"] == "confirmed" for request in followups[::2])
    assert all(request["store"] is False for request in followups)
