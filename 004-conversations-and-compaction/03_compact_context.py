"""用真实回复链比较短对话压缩前后的输入，检查关键事实。"""

from collections import Counter

from conversation_helpers import MODEL, continue_after_compaction
from openai import OpenAI


def main() -> None:
    client = OpenAI()
    first = client.responses.create(
        model=MODEL, input="日记 App 的发布代号是 MAPLE-72。只回复收到。"
    )
    last = client.responses.create(
        model=MODEL,
        previous_response_id=first.id,
        input="最终决定周五发布，发布前还要复查登录。只回复收到。",
    )
    question = "发布代号、发布时间和待复查项目分别是什么？用一句话回答。"
    before = client.responses.input_tokens.count(
        model=MODEL,
        previous_response_id=last.id,
        input=question,
    )
    packed = client.responses.compact(model=MODEL, previous_response_id=last.id)
    print("返回条目", dict(Counter(item.type for item in packed.output)))
    follow_up = continue_after_compaction(packed.output, question)
    reply = client.responses.create(model=MODEL, input=follow_up)
    print("原窗口含问题", before.input_tokens, "续聊实际输入", reply.usage.input_tokens)
    print("压缩调用自身消耗", packed.usage.total_tokens, "Token")
    print("续聊回答", reply.output_text)
    print("三个关键词命中", [word in reply.output_text for word in ("MAPLE-72", "周五", "登录")])

    beta = client.beta.responses.compact(model=MODEL, previous_response_id=last.id)
    print("Beta 含压缩条目", any(item.type == "compaction" for item in beta.output))


if __name__ == "__main__":
    main()
