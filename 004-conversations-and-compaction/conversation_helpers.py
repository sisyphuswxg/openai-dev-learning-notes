"""只处理本课的纯文本历史。压缩端点返回的条目要整体保留。"""

from contextlib import contextmanager

MODEL = "gpt-5.4-mini"


def completed_text(response) -> str:
    """只把成功的纯文本回答加入历史，或用它的 ID 续聊。"""
    if response.status != "completed":
        raise RuntimeError(
            f"不能续聊，{response.status} {response.incomplete_details or response.error}"
        )
    for item in response.output:
        if item.type == "message" and any(
            part.type == "refusal" for part in item.content
        ):
            raise RuntimeError("模型拒答，停止续聊")
    if not response.output_text.strip():
        raise ValueError("没有正文，停止续聊")
    # print(f'output_text: {response.output_text}')
    return response.output_text


def build_client_history(turns: list[tuple[str, str]], question: str) -> list[dict]:
    """本课的纯文本例子中，按顺序放入旧问答，再追加本轮问题。"""
    history = []
    for user, assistant in turns:
        history.append({"role": "user", "content": user})
        history.append({"role": "assistant", "content": assistant})
    history.append({"role": "user", "content": question})
    return history


def continue_after_compaction(output, question: str) -> list:
    """原样保留 output 的顺序与内容，使用新列表，避免修改旧窗口。"""
    # SDK 3.73 可能把保留的输入也建模成输出消息，转成字典时保留原始类型。
    """
    把上下文压缩后的结果和新问题拼成下一轮请求的 input 列表
    """
    # model_dump: 把SDK返回的Pydantic模型对象，转成字典，过滤掉None字段
    # 并避免 SDK 把保留的输入消息建模成输出消息类型时触发序列化告警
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
        try:
            ids = [item.id for item in items.list(conv.id)]
            for item_id in ids:
                items.delete(item_id, conversation_id=conv.id)
            deleted = client.conversations.delete(conv.id)
            if not deleted.deleted:
                raise RuntimeError("服务端未确认删除临时会话")
        except Exception as error:
            error.add_note(f"清理未完成，请核对本次临时会话 {conv.id} 及其剩余条目。")
            raise
        print(f"本次临时会话已移除 {len(ids)} 个条目，删除会话 {deleted.deleted}")
