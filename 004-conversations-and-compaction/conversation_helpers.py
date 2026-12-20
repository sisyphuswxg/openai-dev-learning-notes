"""只处理本课的纯文本历史。压缩端点返回的条目要整体保留。"""

from contextlib import contextmanager

MODEL = "gpt-5.4-mini"


def build_client_history(turns, question: str) -> list[dict]:
    history = []
    for user, assistant in turns:
        history.append({"role": "user", "content": user})
        history.append({"role": "assistant", "content": assistant})
    history.append({"role": "user", "content": question})
    return history


def continue_after_compaction(output, question: str) -> list:
    """原样保留 output 的顺序与内容，使用新列表，避免修改旧窗口。"""
    # SDK 3.73 可能把保留的输入也建模成输出消息，转成字典时保留原始类型。
    items = [item.model_dump(exclude_none=True, warnings=False) for item in output]
    return [*items, {"role": "user", "content": question}]


@contextmanager
def temporary_conversation(client):
    """仅管理这里刚创建的会话。先清理条目，再删除会话容器。"""
    conv = client.conversations.create(metadata={"lesson": "004"})
    try:
        yield conv
    finally:
        items = client.conversations.items
        # 先收齐所有页的 ID，再修改列表，避免分页游标失效。
        ids = [item.id for item in items.list(conv.id)]
        for item_id in ids:
            items.delete(item_id, conversation_id=conv.id)
        deleted = client.conversations.delete(conv.id)
        print(f"本次临时会话已移除 {len(ids)} 个条目，删除会话 {deleted.deleted}")
