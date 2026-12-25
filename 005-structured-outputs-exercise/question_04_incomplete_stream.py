"""动手练习 4（离线）：复现流式缺少完成信号时半句混入复习卡的错误，再对照修复后的行为。"""

from contextlib import nullcontext
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import MagicMock, Mock, patch

import study_session
from schemas import StudySummary

VALID_CARD = StudySummary(
    topic="工单状态判断",
    key_points=["现象不能直接推定为已修复", "缺少证据时 state 应选 unknown"],
    practice_question="工单只写“页面报错”时 state 应选什么？",
    difficulty=2,
    next_step="补充一条中断回答的离线测试",
)


def buggy_stream_answer(client, request: dict, emit) -> str:
    """错误版本：缺少 response.completed 时直接把已收到的残片拼起来返回。"""
    completed = False
    chunks = []
    with client.responses.stream(
        **request, max_output_tokens=256, store=False
    ) as stream:
        for event in stream:
            if event.type == "response.output_text.delta":
                chunks.append(event.delta)
                emit(event.delta)
            elif event.type == "response.completed":
                completed = True
        if not completed:
            return "".join(chunks)  # 故意植入的错误：没有抛异常
        return "".join(chunks)


def make_interrupted_client() -> Mock:
    """构造一段只吐出半句就断流的替身客户端。"""
    client = Mock()
    client.responses.input_tokens.count.return_value = SimpleNamespace(input_tokens=30)
    events = [SimpleNamespace(type="response.output_text.delta", delta="只有半句")]
    client.responses.stream.return_value = nullcontext(events)
    client.responses.create.return_value = SimpleNamespace(
        status="completed",
        output=[],
        output_text=VALID_CARD.model_dump_json(),
    )
    return client


def fake_complete_stream(text: str):
    """构造带 response.completed 且正文一致的完整流。"""
    stream = MagicMock()
    stream.__iter__.return_value = [
        SimpleNamespace(type="response.output_text.delta", delta=text),
        SimpleNamespace(type="response.completed"),
    ]
    stream.get_final_response.return_value = SimpleNamespace(
        status="completed",
        output=[],
        output_text=text,
    )
    return nullcontext(stream)


def step1_reproduce_bug() -> None:
    print("=== 第一部分：复现错误版本（缺少完成信号却 return ''.join(chunks)）===")
    client = make_interrupted_client()
    screen: list[str] = []

    with patch.object(study_session, "stream_answer", buggy_stream_answer):
        card = study_session.run_study_session(
            client, ["工单修好了吗？"], emit=screen.append
        )

    assert card is not None
    sent_to_summary = client.responses.create.call_args.kwargs["input"]
    assistant_texts = [
        item["content"] for item in sent_to_summary if item["role"] == "assistant"
    ]
    print("  传给复习卡总结的 assistant 历史：", assistant_texts)
    print(f"  总结请求 create 调用次数：{client.responses.create.call_count}")
    assert assistant_texts == ["只有半句"]
    print("  复现成功：半句“只有半句”混进了历史，并触发了复习卡生成。\n")


def step2_verify_fixed_rejection() -> None:
    print("=== 第二部分：使用修复后的 study_session.stream_answer 拦截中断流 ===")
    client = make_interrupted_client()
    screen: list[str] = []

    caught: RuntimeError | None = None
    try:
        study_session.run_study_session(
            client, ["工单修好了吗？"], emit=screen.append
        )
    except RuntimeError as error:
        caught = error

    assert caught is not None and "缺少完成信号" in str(caught)
    assert "只有半句" in screen
    client.responses.input_tokens.count.assert_called_once()
    client.responses.create.assert_not_called()

    print(f"  屏幕已预览片段：{screen!r}")
    print(f"  捕获拦截异常  ：{caught}")
    print(f"  总结请求 create 调用次数：{client.responses.create.call_count}")
    print("  验证通过：半句没有进入历史，也未调用复习卡生成。\n")


def step3_verify_complete_two_turns() -> None:
    print("=== 第三部分：验证两轮完整问答可导出为合法 JSON 并读回 ===")
    client = Mock()
    client.responses.input_tokens.count.return_value = SimpleNamespace(input_tokens=80)
    client.responses.stream.side_effect = [
        fake_complete_stream("原文只描述现象，不能改写成已修复。"),
        fake_complete_stream("缺少修复证据时，state 应选 unknown。"),
    ]
    client.responses.create.return_value = SimpleNamespace(
        status="completed",
        output=[],
        output_text=VALID_CARD.model_dump_json(),
    )

    card = study_session.run_study_session(
        client,
        ["为什么不能把“登录失败”改成“已修复”？", "缺少证据时 state 选什么？"],
        emit=lambda _: None,
    )
    assert card == VALID_CARD

    with TemporaryDirectory() as folder:
        out_path = Path(folder) / "review-card.json"
        out_path.write_text(card.model_dump_json(indent=2), encoding="utf-8")
        restored = StudySummary.model_validate_json(
            out_path.read_text(encoding="utf-8")
        )
        assert restored == VALID_CARD
        print(f"  已导出到临时文件并重新校验读回：{restored.topic}")
        print(f"  要点数={len(restored.key_points)}，难度={restored.difficulty}")

    print("\n所有断言通过。")


def main() -> None:
    step1_reproduce_bug()
    step2_verify_fixed_rejection()
    step3_verify_complete_two_turns()


if __name__ == "__main__":
    main()
