"""从两张工单提取状态和可空字段。"""

from openai import OpenAI
from schemas import Ticket, checked_ticket

RULE = "从工单提取字段。明确写已修复才标 fixed，其余标 unknown。缺少负责人填 null。平台等附加信息放到 attributes。"


def main() -> None:
    client = OpenAI()
    for ticket_id, note in [
        ("APP-17", "登录失败。平台 iOS。"),
        ("APP-18", "离线写日记后联网重复上传，已修复。负责人小林。"),
    ]:
        response = client.responses.parse(
            model="gpt-5.4-mini",
            instructions=RULE,
            input=f"{ticket_id} {note}",
            text_format=Ticket,
        )
        ticket = checked_ticket(response, ticket_id)
        print(type(ticket).__name__, ticket.model_dump_json(indent=2))


if __name__ == "__main__":
    main()


"""
APP-17  unknown  None  platform=iOS
APP-18  fixed  小林
"""
