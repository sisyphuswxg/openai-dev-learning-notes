"""纯文本会话保存在进程内，计数与生成共用同一份请求参数。"""

from collections.abc import Callable, Iterable

from openai import OpenAI
from schemas import StudySummary, require_text

MODEL = "gpt-5.4-mini"
RULE = (
    "你是 Python 开发导师。用两句简短中文直接回答，沿用前文的例子。"
    "审核工单时只依据原文。没有明确修复证据就保留未知状态，不建议使用声称已修复的措辞。"
)
CARD_FORMAT = {
    "type": "json_schema",
    "name": "study_summary",
    "strict": True,
    "schema": StudySummary.model_json_schema(),
}


def check_budget(client, request: dict, limit: int) -> int:
    count = client.responses.input_tokens.count(**request).input_tokens
    if count > limit:
        raise ValueError(f"输入需要 {count} Token，超过上限 {limit}，未发出本次生成请求")
    return count


def stream_answer(client, request: dict, emit: Callable[[str], None]) -> str:
    completed = False
    with client.responses.stream(**request, max_output_tokens=256, store=False) as stream:
        for event in stream:
            if event.type == "response.output_text.delta":
                emit(event.delta)
            elif event.type in {"response.incomplete", "response.failed", "error"}:
                raise RuntimeError(f"预览没有完成，{event.type}")
            elif event.type == "response.completed":
                completed = True
        if not completed:
            raise RuntimeError("事件流缺少完成信号")
        return require_text(stream.get_final_response())


def run_study_session(
    client: OpenAI,
    questions: Iterable[str],
    *,
    limit: int = 1600,
    emit: Callable[[str], None],
) -> StudySummary | None:
    history = []
    for question in questions:
        if not question.strip():
            continue
        messages = [*history, {"role": "user", "content": question}]
        request = {"model": MODEL, "instructions": RULE, "input": messages}
        count = check_budget(client, request, limit)
        emit(f"\n问题  {question}\n本轮含历史 {count} 个输入 Token\n")
        answer = stream_answer(client, request, emit)
        history = [*messages, {"role": "assistant", "content": answer}]
        emit("\n")

    if not history:
        return None

    # 把输出格式的描述也交给计数接口。只有生成调用才传 max_output_tokens。
    request = {
        "model": MODEL,
        "instructions": "用中文总结这次学习，给出 2 至 4 条要点。",
        "input": [*history, {"role": "user", "content": "请生成复习卡。"}],
        "text": {"format": CARD_FORMAT},
    }
    count = check_budget(client, request, limit)
    emit(f"\n复习卡请求含历史与格式 {count} 个输入 Token\n")
    response = client.responses.create(**request, max_output_tokens=512, store=False)
    return StudySummary.model_validate_json(require_text(response))
