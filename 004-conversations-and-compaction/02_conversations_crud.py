"""只在本次新建的临时会话中读写示例条目。"""

from conversation_helpers import MODEL, temporary_conversation
from openai import BadRequestError, OpenAI


def main() -> None:
    client = OpenAI()
    conversations = client.conversations
    with temporary_conversation(client) as conv:
        before = conversations.retrieve(conv.id)
        updated = conversations.update(conv.id, metadata={"stage": "review"})
        print("会话标签", before.metadata, "→", updated.metadata)

        items = conversations.items
        added = items.create(
            conv.id,
            items=[{"type": "message", "role": "user", "content": "本次发版代号是 MAPLE-72。"}],
        )
        seed = items.retrieve(added.data[0].id, conversation_id=conv.id)
        print("预置条目类型", seed.type)
        reply = client.responses.create(
            model=MODEL,
            conversation=conv.id,
            input="本次发版代号是什么？只回复代号。",
        )
        print("回答", reply.output_text)
        inputs = list(client.responses.input_items.list(reply.id, order="asc"))
        beta = list(client.beta.responses.input_items.list(reply.id, order="asc"))
        all_items = list(items.list(conv.id, order="asc"))
        print("本次输入类型", [item.type for item in inputs], "Beta 条数", len(beta))
        print("会话全部条目", [item.type for item in all_items])

        try:
            client.responses.create(
                model=MODEL,
                conversation=conv.id,
                previous_response_id=reply.id,
                input="继续",
            )
        except BadRequestError as exc:
            # 服务端可能把参数名缩写成 pre..._id。
            if "mutually exclusive" not in str(exc).lower():
                raise
            print("同时指定两种历史来源", exc.status_code, "请求被拒绝")

        items.delete(seed.id, conversation_id=conv.id)
        remaining = list(items.list(conv.id))
        print("预置条目仍在会话中", any(item.id == seed.id for item in remaining))


if __name__ == "__main__":
    main()
