"""从同一份发版讨论独立追问。默认两轮，--long 增至八轮，--archive 和 --reports 对照两种 51 轮历史。"""

import argparse
from collections import Counter

from openai import OpenAI

from conversation_helpers import MODEL, completed_text, continue_after_compaction
from release_archive import archive_messages

QUESTION = "发布代号、发布时间和待复查项目分别是什么？用一句话回答。"
KEYWORDS = ("MAPLE-72", "周五", "登录")
TOPICS = ("草稿自动保存", "插入照片", "日记全文搜索", "标签管理", "离线编辑", "导出日记")
MORE_QUESTIONS = (
    "给测试同事留一句交接提醒，写清这次的发版代号、哪天发布、发布前要复查什么。",
    "请把最初确定的发版计划填成一行，格式为“代号｜发布日期｜发布前仍须复查的功能”。",
)


def build_history(client: OpenAI, topics: tuple[str, ...]):
    """前两轮确定发布计划。长对话再逐个讨论功能，每轮都让模型实际回答。"""
    first = client.responses.create(
        model=MODEL, input="日记 App 的发布代号是 MAPLE-72。只回复收到。", store=True
    )
    completed_text(first)
    last = client.responses.create(
        model=MODEL,
        previous_response_id=first.id,
        input="最终决定周五发布，发布前还要复查登录。只回复收到。",
        store=True,
    )
    completed_text(last)

    for topic in topics:
        last = client.responses.create(
            model=MODEL,
            previous_response_id=last.id,
            input=(
                f"为日记 App 的「{topic}」设计 16 条不同的测试用例，覆盖正常、异常和边界情况。"
                "每条用约 100 字写清准备条件、操作步骤和可核对的预期结果。"
                "只写该功能的用例，不复述发版计划。"
            ),
            max_output_tokens=4096,
            store=True,
        )
        completed_text(last)
    return last


def load_archive(client: OpenAI, *, reports: bool):
    """复用第一节的手动历史。把本地样本交给模型确认，拿到两条路径共用的回复 ID。"""
    history = archive_messages(reports=reports)
    history.append({"role": "user", "content": "以上是测试用例，还没有执行。只回复收到。"})
    last = client.responses.create(model=MODEL, input=history, store=True)
    completed_text(last)
    return last


def total_tokens(usage) -> int:
    """这里只加总 Token 个数，不能用这个合计直接算费用。"""
    if usage is None:
        raise RuntimeError("缺少实际用量，无法比较两条路径")
    return usage.input_tokens + usage.output_tokens


def run_followup(client: OpenAI, label: str, request: dict) -> int:
    """预先计数、发起追问、读取实际用量、检查关键词。返回本次追问的 Token 总数。

    client 用来调用 OpenAI API，label 区分原窗口和压缩后，request 是请求参数字典。
    """
    count = client.responses.input_tokens.count(model=MODEL, **request)
    reply = client.responses.create(model=MODEL, **request, store=False)
    answer = completed_text(reply)
    usage = reply.usage
    total = total_tokens(usage)
    print(f"{label} 预先计数 {count.input_tokens}，实际输入/输出 {usage.input_tokens}/{usage.output_tokens}")
    print("续聊回答", answer)
    print("三个关键词命中", [word in answer for word in KEYWORDS])
    return total


def compare_paths(client: OpenAI, last, questions: tuple[str, ...]) -> None:
    """每个问题都从相同的历史起点出发，压缩只做一次。"""
    direct_total = 0
    packed = client.responses.compact(model=MODEL, previous_response_id=last.id)
    compact_total = total_tokens(packed.usage)
    print("返回条目", dict(Counter(item.type for item in packed.output)))
    print(f"压缩自身输入/输出 {packed.usage.input_tokens}/{packed.usage.output_tokens}")

    for number, question in enumerate(questions, start=1):
        print(f"问题 {number}　{question}")
        # 第一次使用原始上下文，第二次使用完整的压缩结果。两次都不加入上一题的回答。
        # 原窗口：传 previous_response_id
        original = {"previous_response_id": last.id, "input": question}
        direct_total += run_followup(client, "原窗口", original)

        follow_up = continue_after_compaction(packed.output, question)
        # 压缩后追问: 把 continue_after_compaction(packed.output, question) 拼好的完整列表传给 input
        compact_total += run_followup(client, "压缩后", {"input": follow_up})
        print(f"累计 Token　直接追问 {direct_total}，先压缩再追问 {compact_total}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--long", action="store_true", help="多聊六轮测试用例，独立提三个问题")
    group.add_argument("--archive", action="store_true", help="回放本地构造的 50 轮历史，独立提三个问题")
    group.add_argument("--reports", action="store_true", help="回放同一批用例，正文放在模拟查询结果中")
    parser.add_argument("--beta", action="store_true", help="另做一次 Beta 压缩对照")
    args = parser.parse_args()
    client = OpenAI()

    questions = (QUESTION,)
    if args.long or args.archive or args.reports:
        questions += MORE_QUESTIONS
    if args.archive or args.reports:
        print("回放 50 轮模拟历史，再让模型确认 1 轮，独立提问 3 次", flush=True)
        last = load_archive(client, reports=args.reports)
    else:
        topics = TOPICS if args.long else ()
        print(f"建立 {2 + len(topics)} 轮历史，独立提问 {len(questions)} 次", flush=True)
        last = build_history(client, topics)
    compare_paths(client, last, questions)

    if args.beta:
        beta = client.beta.responses.compact(model=MODEL, previous_response_id=last.id)
        print("Beta 含压缩条目", any(item.type == "compaction" for item in beta.output))


if __name__ == "__main__":
    main()
