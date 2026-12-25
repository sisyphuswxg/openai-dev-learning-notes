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
    """
    发起生成请求前的预算门卫：
      在真正让模型生成回答或复习卡之前，先向官方接口查清这份请求要吃多少输入 Token；
      超限就直接抛异常拦停，不发本次生成请求，没超限才放行并把准确计数返回出来

    注意：这里限制的是 输入，不是输出。
    """
    count = client.responses.input_tokens.count(**request).input_tokens
    if count > limit:
        raise ValueError(
            f"输入需要 {count} Token，超过上限 {limit}，未发出本次生成请求"
        )
    return count


def stream_answer(client, request: dict, emit: Callable[[str], None]) -> str:
    """
    负责完成单轮流式问答并做完整性门禁：
      一边把模型生成的文字实时展示出去
      一边把关质量——只有确认响应正常结束、没有拒答、且流式片段和最终正文完全一致时，才返回回答；只要出现任何异常，就抛出错误，阻止残缺回答进入后续历史和复习卡。
    """
    completed = False
    chunks = []
    with client.responses.stream(
        **request, max_output_tokens=256, store=False
    ) as stream:
        for event in stream:
            if event.type == "response.output_text.delta":
                chunks.append(event.delta)
                emit(event.delta)
            elif event.type == "error":
                raise RuntimeError(f"流式请求出错，{event.message}")
            elif event.type in {"response.incomplete", "response.failed"}:
                detail = event.response.incomplete_details or event.response.error
                raise RuntimeError(f"预览没有完成，{event.type} {detail}")
            elif event.type == "response.completed":
                completed = True
        if not completed:
            raise RuntimeError("事件流缺少完成信号")
        answer = require_text(stream.get_final_response())
        if "".join(chunks) != answer:
            raise RuntimeError("预览与最终正文不一致，停止记录")
        return answer


def run_study_session(
    client: OpenAI,
    questions: Iterable[str],
    *,
    limit: int = 1600,
    emit: Callable[[str], None],
) -> StudySummary | None:
    """
    核心业务编排函数：它把前五篇学过的能力（状态检查、Token 预算、流式输出、手动维护多轮历史、结构化输出与本地校验）串成一次完整的“多轮问答
    → 总结生成复习卡”流程，而且不依赖终端读写或磁盘操作。

    参数：
      client: OpenAI客户端
      questions: 任意可迭代的问题来源。固定演示传列表 QUESTIONS，交互模式传边输入边产出的生成器 interactive_questions()
      limit: 单次请求的完整输入 Token 上限
      emit: 输出回调函数，用来实时输出每轮的问题、Token 计数和流式回答片段
    返回值:
      正常完成且通过全部校验时，返回强类型的StudySummary对象；
      如果没有有效提问，直接返回 None
    """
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
