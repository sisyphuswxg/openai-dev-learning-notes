"""直接传入严格 JSON Schema，随后故意漏掉一个必填配置。"""

import json

from openai import BadRequestError, OpenAI
from schemas import check_ticket_id, require_text

TICKET_ID = "APP-17"
SCHEMA = {
    "type": "object",
    "properties": {
        "ticket_id": {"type": "string"},
        "state": {"type": "string", "enum": ["fixed", "unknown"]},
        "assignee": {"type": ["string", "null"]},
    },
    "required": ["ticket_id", "state", "assignee"],
    "additionalProperties": False,
}


def extract(client: OpenAI, schema: dict):
    return client.responses.create(
        model="gpt-5.4-mini",
        instructions="明确写已修复才标 fixed，其余标 unknown。未提到负责人填 null。",
        input=f"{TICKET_ID} 登录失败。平台 iOS。",
        text={
            "format": {
                "type": "json_schema",
                "name": "ticket",
                "strict": True,
                "schema": schema,
            }
        },
    )


def main() -> None:
    client = OpenAI()
    response = extract(client, SCHEMA)
    data = json.loads(require_text(response))
    check_ticket_id(data["ticket_id"], TICKET_ID)
    print("原生字典", data)

    broken = SCHEMA.copy()
    del broken["additionalProperties"]
    try:
        extract(client, broken)
    except BadRequestError as exc:
        if "additionalProperties" not in str(exc):
            raise
        print("错误示例", exc.status_code, exc.message)
    else:
        print("服务端接受了缺省配置，请核对当前模型的严格模式要求。")


if __name__ == "__main__":
    main()
