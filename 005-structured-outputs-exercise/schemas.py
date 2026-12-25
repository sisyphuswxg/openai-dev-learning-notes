"""工单与复习卡。字段结构和原始事实分别校验。"""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class Attribute(BaseModel):
    model_config = ConfigDict(extra="forbid")

    key: str
    value: str


class Ticket(BaseModel):
    model_config = ConfigDict(extra="forbid")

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

    @model_validator(mode="after")
    def check_text(self):
        fields = [self.topic, *self.key_points, self.practice_question, self.next_step]
        if any(not field.strip() for field in fields):
            raise ValueError("复习卡中不能有空白文本")
        return self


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


def check_ticket_id(actual_id: str, expected_id: str) -> None:
    if actual_id != expected_id:
        raise ValueError("工单号与原始记录不一致")


def checked_ticket(response, expected_id: str) -> Ticket:
    require_text(response)
    ticket = response.output_parsed
    if ticket is None:
        raise ValueError("没有解析结果")
    check_ticket_id(ticket.ticket_id, expected_id)
    return ticket
