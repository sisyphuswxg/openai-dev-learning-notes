"""工单与复习卡。字段结构和原始事实分别校验。"""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class Attribute(BaseModel):
    key: str
    value: str


class Ticket(BaseModel):
    ticket_id: str
    state: Literal["fixed", "unknown"]
    assignee: str | None = Field(description="未指派或未提及时返回 null")
    attributes: list[Attribute]


class StudySummary(BaseModel):
    model_config = ConfigDict(extra="forbid")

    topic: str
    key_points: list[str] = Field(min_length=2, max_length=4)
    practice_question: str
    difficulty: Literal[1, 2, 3, 4, 5]
    next_step: str


def require_text(response) -> str:
    if response.status != "completed":
        raise RuntimeError(
            f"生成未完成 {response.status}，{response.incomplete_details or response.error}"
        )
    for item in response.output:
        if item.type == "message":
            for part in item.content:
                if part.type == "refusal":
                    raise RuntimeError(f"模型拒答 {part.refusal}")
    if not response.output_text.strip():
        raise ValueError("没有正文")
    return response.output_text


def checked_ticket(response, expected_id: str) -> Ticket:
    require_text(response)
    ticket = response.output_parsed
    if ticket is None:
        raise ValueError("没有解析结果")
    if ticket.ticket_id != expected_id:
        raise ValueError("工单号与原始记录不一致")
    return ticket
