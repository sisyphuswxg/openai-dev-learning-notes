"""历史组装、临时会话退出清理与真实续聊。"""

import os
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from conversation_helpers import (
    MODEL,
    build_client_history,
    continue_after_compaction,
    temporary_conversation,
)
from openai import OpenAI

live = pytest.mark.skipif(
    not os.getenv("OPENAI_API_KEY") or os.getenv("SKIP_LIVE_TESTS") == "1",
    reason="未配置密钥或只运行离线测试",
)


def test_no_history():
    assert build_client_history([], "下一步？") == [{"role": "user", "content": "下一步？"}]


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
    conversations.items.delete.assert_called_once_with("one", conversation_id="temporary")
    conversations.delete.assert_called_once_with("temporary")
    actions = [call[0] for call in conversations.mock_calls if call[0].endswith("delete")]
    assert actions == ["items.delete", "delete"]


@live
def test_live_chain():
    client = OpenAI()
    first = client.responses.create(model=MODEL, input="本次代号 ACORN-41。只回复收到。")
    reply = client.responses.create(
        model=MODEL, previous_response_id=first.id, input="只回答代号。"
    )
    assert "ACORN-41" in reply.output_text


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
    first = client.responses.create(model=MODEL, input="发版代号 ACORN-41。只回复收到。")
    packed = client.responses.compact(model=MODEL, previous_response_id=first.id)
    assert any(item.type == "compaction" for item in packed.output)
    question = continue_after_compaction(packed.output, "发版代号是什么？")
    response = client.responses.create(model=MODEL, input=question)
    assert "ACORN-41" in response.output_text
