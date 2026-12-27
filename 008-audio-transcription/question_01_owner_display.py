"""动手练习 1（离线）：分离负责人的界面展示文案与底层空值存储。"""


def owner_label(owner: str | None) -> str:
    return "待指派" if owner is None else owner


def main() -> None:
    row = {"owner": None}
    shown = owner_label(row["owner"])
    print("展示文案:", shown)
    print("原始存储:", repr(row["owner"]))

    assert shown == "待指派"
    assert row["owner"] is None
    assert owner_label("小林") == "小林"
    print("核对通过：界面展示“待指派”，数据层仍保持 None。")


if __name__ == "__main__":
    main()
