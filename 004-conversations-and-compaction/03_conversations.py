"""临时会话里先写一条事实，再提问。比较本轮输入和会话消息，最后清理。"""

from openai import BadRequestError, OpenAI

from conversation_helpers import MODEL, completed_text, temporary_conversation


def show_history(client: OpenAI, conv, reply) -> None:
    inputs = list(client.responses.input_items.list(reply.id, order="asc"))
    messages = list(client.conversations.items.list(conv.id, order="asc"))
    beta = list(client.beta.responses.input_items.list(reply.id, order="asc"))

    input_roles = [item.role for item in inputs if item.type == "message"]
    message_roles = [item.role for item in messages if item.type == "message"]
    print("本次输入角色", input_roles, "Beta 条数", len(beta))
    print("会话消息角色", message_roles)


def demonstrate_conflict(client: OpenAI, conv, reply) -> None:
    """故意指定两个互斥的参数，只处理这次预期中的错误。"""
    try:
        client.responses.create(
            model=MODEL,
            conversation=conv.id,
            previous_response_id=reply.id,
            input="继续",
        )
    except BadRequestError as exc:
        if "mutually exclusive" not in str(exc).lower():
            raise
        print("同时指定两种历史来源", exc.status_code, "请求被拒绝")
    else:
        raise RuntimeError("请求意外成功，请重新核对两个历史参数的使用规则")


def main() -> None:
    client = OpenAI()
    conversations = client.conversations
    with temporary_conversation(client) as conv:
        before = conversations.retrieve(conv.id)
        updated = conversations.update(conv.id, metadata={"stage": "review"})
        print("会话标签", before.metadata, "→", updated.metadata)

        # 先写入一条用户消息，此时还没有调用模型。
        items = conversations.items
        fact = {"type": "message", "role": "user", "content": "本次发版代号是 MAPLE-72。"}
        # 把消息存进去
        added = items.create(conv.id, items=[fact])
        # 取出刚写入的第一条消息的 ID
        seed = items.retrieve(added.data[0].id, conversation_id=conv.id)
        print("预置条目类型", seed.type)

        # 这里开始请模型回答
        reply = client.responses.create(
            model=MODEL,
            conversation=conv.id,
            input="本次发版代号是什么？只回复代号。",
        )
        print("回答", completed_text(reply))
        show_history(client, conv, reply)
        demonstrate_conflict(client, conv, reply)

        # 只移除预置消息，退出 with 时再清理剩余条目和临时会话。
        items.delete(seed.id, conversation_id=conv.id)
        remaining = list(items.list(conv.id))
        print("预置条目仍在会话中", any(item.id == seed.id for item in remaining))


if __name__ == "__main__":
    main()
