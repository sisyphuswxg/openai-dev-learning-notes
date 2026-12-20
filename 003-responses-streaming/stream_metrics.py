"""用纯文本流的事件统计首段延迟、片段数和终态。"""

from collections import Counter
from dataclasses import dataclass, field
from time import perf_counter

TERMINALS = {"response.completed", "response.incomplete", "response.failed", "error"}


@dataclass
class StreamReport:
    counts: Counter = field(default_factory=Counter)
    sequence: list[str] = field(default_factory=list)
    chunks: list[str] = field(default_factory=list)
    first_ms: float | None = None
    total_ms: float = 0
    terminal: str = "未收到终态"
    detail: str = ""
    usage: object | None = None

    @property
    def text(self) -> str:
        return "".join(self.chunks)

    def checked_text(self, final) -> str:
        """本课只接收单次纯文本回答。保留原始空白用于逐字核对。"""
        if (
            self.terminal != "response.completed"
            or final is None
            or final.status != "completed"
        ):
            raise ValueError(f"{self.terminal} {self.detail}".strip())
        for item in final.output:
            if item.type == "message" and any(
                part.type == "refusal" for part in item.content
            ):
                raise ValueError("模型拒答")
        text = final.output_text
        if not text.strip():
            raise ValueError("没有正文")
        if self.text != text:
            raise ValueError("拼接结果与最终正文不一致")
        return text


def observe(events, start: float, *, emit=None, clock=perf_counter) -> StreamReport:
    """只累加新增正文。传入固定时钟和事件序列就可以离线测试。"""
    report = StreamReport()
    for event in events:
        kind = event.type
        report.counts[kind] += 1
        if not report.sequence or report.sequence[-1] != kind:
            report.sequence.append(kind)

        if kind == "response.output_text.delta" and event.delta:
            if report.first_ms is None:
                report.first_ms = (clock() - start) * 1000
            report.chunks.append(event.delta)
            if emit:
                emit(event.delta)
        elif kind in TERMINALS:
            report.terminal = kind
            if kind == "error":
                report.detail = event.message
            else:
                report.usage = event.response.usage
                if kind == "response.incomplete" and event.response.incomplete_details:
                    report.detail = event.response.incomplete_details.reason
                elif kind == "response.failed":
                    report.detail = str(event.response.error)
    report.total_ms = (clock() - start) * 1000
    return report
