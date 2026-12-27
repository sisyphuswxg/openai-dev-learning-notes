"""动手练习 2（离线）：整理“只把封面换成酒红色”的新编辑提示词与验收清单。"""

from pathlib import Path

SOURCE = Path("out/diary.png")
NEW_EDIT_PROMPT = (
    "Change only the dark navy diary cover to burgundy red. "
    "Keep the bright orange bookmark ribbon with its V notch, "
    "the pure white background, and the diary position, size, and rounded corners unchanged."
)
MUST_STAY_UNCHANGED = [
    "右上角书签保持橙色与 V 形缺口，位置和尺寸不变",
    "背景保持纯白，无额外阴影或文字",
    "日记本边界、尺寸比例和圆角弧度不移动",
]


def main() -> None:
    assert SOURCE.name == "diary.png", "必须基于原版 diary.png 编辑，而不是已改色的 mint.png"
    assert len(MUST_STAY_UNCHANGED) == 3

    print("编辑原图:", SOURCE)
    print("新改色提示词:", NEW_EDIT_PROMPT)
    print("三项不可变验收清单:")
    for idx, item in enumerate(MUST_STAY_UNCHANGED, 1):
        print(f"  {idx}. {item}")


if __name__ == "__main__":
    main()
