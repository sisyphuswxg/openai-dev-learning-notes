"""动手练习 3（离线）：裁出只剩错误码的图，并用离线规则拦截缺少工单号/标题的读数。"""

from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory


def route(record: dict) -> str:
    if record.get("ticket") == "APP-17" and record.get("message") and record.get("code"):
        return "可关联"
    return "待人工核对"


def main() -> None:
    screen = import_module("01_make_screens").draw_screen()
    with TemporaryDirectory() as tmp:
        cropped_path = Path(tmp) / "number-only.png"
        cropped = screen.crop((856, 720, 960, 780))
        cropped.save(cropped_path)
        print("只剩错误码的裁剪图尺寸:", cropped.size)

    missing = {"ticket": None, "message": None, "code": "401"}
    complete = {"ticket": "APP-17", "message": "Login failed", "code": "401"}
    print("缺字段读数 ->", route(missing))
    print("完整弹窗读数 ->", route(complete))

    assert route(missing) == "待人工核对"
    assert route(complete) == "可关联"
    print("核对通过：仅有 401 不能自动归到 APP-17。")


if __name__ == "__main__":
    main()
