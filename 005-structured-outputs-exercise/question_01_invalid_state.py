"""动手练习 1（离线）：把状态改成 "maybe"，记录校验错误所在的字段。"""

from pydantic import ValidationError
from schemas import Ticket


def main() -> None:
    payload = {
        "ticket_id": "APP-17",
        "state": "maybe",
        "assignee": None,
        "attributes": [],
    }
    print("待校验数据：", payload)

    caught: ValidationError | None = None
    try:
        Ticket(**payload)
    except ValidationError as error:
        caught = error

    assert caught is not None, "预期非法 state 会触发 ValidationError"

    first_error = caught.errors()[0]
    print("\n捕获到 Pydantic ValidationError：")
    print(f"  错误字段 loc  : {first_error['loc']}")
    print(f"  错误类型 type : {first_error['type']}")
    print(f"  非法输入 input: {first_error['input']!r}")
    print(f"  错误说明 msg  : {first_error['msg']}")

    assert first_error["loc"] == ("state",), f"错误字段不符：{first_error['loc']}"
    assert first_error["type"] == "literal_error"
    print("\n核对通过：错误精准落在 ('state',) 字段，与 assignee=None 无关。")


if __name__ == "__main__":
    main()
