"""动手练习 3（离线）：给复习卡加上导出版本号，兼容旧版文件并拒绝未知版本。"""

import json
from pathlib import Path
from tempfile import TemporaryDirectory

from schemas import StudySummary

CURRENT_VERSION = 1


def save_card(path: Path, card: StudySummary) -> None:
    """按新版格式（带 version）写入新文件；若文件已存在则拒绝覆盖。"""
    payload = {"version": CURRENT_VERSION, "card": card.model_dump()}
    with path.open("x", encoding="utf-8") as file:
        json.dump(payload, file, ensure_ascii=False, indent=2)
        file.write("\n")


def load_card(path: Path) -> StudySummary:
    """兼容读取旧版（无 version）与新版（version == 1），拒绝未知版本。"""
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError("卡片文件必须是 JSON 对象")
    if "version" not in payload:
        return StudySummary.model_validate(payload)
    version = payload["version"]
    if type(version) is not int or version != CURRENT_VERSION:
        raise ValueError(f"未知卡片版本：{version!r}")
    return StudySummary.model_validate(payload.get("card"))


def main() -> None:
    sample = StudySummary(
        topic="工单审核",
        key_points=["检查状态字段是否合法", "用原始记录核对工单号"],
        practice_question="证据不足时 state 应选什么？",
        difficulty=1,
        next_step="加入一条工单号抄错的反例做测试",
    )

    with TemporaryDirectory() as folder:
        root = Path(folder)
        old_path = root / "review-card.json"
        new_path = root / "review-card-v1.json"
        unknown_path = root / "review-card-v2.json"
        bool_version_path = root / "review-card-bool.json"

        # 1. 准备旧版卡片（直接存 StudySummary 字段，没有 version）
        old_path.write_text(sample.model_dump_json(indent=2), encoding="utf-8")
        loaded_old = load_card(old_path)
        assert loaded_old == sample
        print("1. 旧版无版本卡片读回成功：", loaded_old.topic)

        # 2. 按新版格式（version=1）保存到新文件并读回
        save_card(new_path, sample)
        print("\n2. 新版带版本卡片内容：")
        print(new_path.read_text(encoding="utf-8").strip())
        loaded_new = load_card(new_path)
        assert loaded_new == sample
        print("   新版卡片读回成功，与原对象一致。")

        # 3. 拒绝覆盖已存在文件
        overwrite_blocked = False
        try:
            save_card(new_path, sample)
        except FileExistsError:
            overwrite_blocked = True
        assert overwrite_blocked
        print("\n3. 重复写入已存在的新文件被拒绝（FileExistsError）。")

        # 4. 拒绝未知版本号（version=2）以及布尔陷阱（version=true，Python 中 True == 1）
        for label, bad_path, raw in (
            ("version=2", unknown_path, '{"version": 2, "card": {}}'),
            ("version=true", bool_version_path, '{"version": true, "card": {}}'),
        ):
            bad_path.write_text(raw, encoding="utf-8")
            rejected = False
            try:
                load_card(bad_path)
            except ValueError as error:
                rejected = True
                print(f"4. 拒绝异常版本 ({label}) -> {error}")
            assert rejected

    # 如果当前目录已有运行演示生成的 review-card.json，顺便只读验证兼容读回
    local_card = Path(__file__).resolve().parent / "review-card.json"
    if local_card.is_file():
        restored = load_card(local_card)
        print(f"\n附：已用 load_card 兼容读回本目录现有 {local_card.name} -> {restored.topic}")

    print("\n所有断言通过。")


if __name__ == "__main__":
    main()
