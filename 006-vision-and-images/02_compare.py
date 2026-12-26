"""比较整图、局部和遮挡图。只导出与合成弹窗一致的局部读数。"""

from pathlib import Path

from openai import OpenAI
from vision import Screen, inspect_screen


def main():
    out = Path("out")
    cases = [("full", "low"), ("full", "high"), ("crop", "high"), ("hidden", "high")]
    inputs = {name: (out / f"{name}.png").read_bytes() for name, _ in cases}
    client = OpenAI()
    expected = Screen(ticket="APP-17", message="Login failed", code="401")
    crop = None
    matches = []
    for name, detail in cases:
        count, usage, result = inspect_screen(client, inputs[name], detail)
        target = (
            expected.model_copy(update={"code": None}) if name == "hidden" else expected
        )
        print(
            name,
            detail,
            "预数",
            count,
            "实际输入/输出",
            f"{usage.input_tokens}/{usage.output_tokens}",
            result.model_dump_json(),
            "匹配",
            result == target,
        )
        matches.append(result == target)
        if name == "crop":
            crop = result
    if crop != expected:
        raise ValueError("局部读数与原图不符，请人工核对，不导出")
    (out / "screen.json").write_text(
        crop.model_dump_json(indent=2) + "\n", encoding="utf-8"
    )
    if not all(matches):
        print("其他组存在误读，请核对上表")


if __name__ == "__main__":
    main()
