"""用临时 SQLite 数据库演示聊天窗口的恢复与隔离。所有回复和 ID 均为示例。"""

import sqlite3
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory


def latest_id(db, user_id, chat_id):
    row = db.execute(
        """SELECT response_id FROM turns
           WHERE user_id = ? AND chat_id = ?
           ORDER BY turn_no DESC LIMIT 1""",
        (user_id, chat_id),
    ).fetchone()
    return row[0] if row else None


def save_turn(db, user_id, chat_id, previous_id, question, answer, response_id):
    """仅写入通过检查的问答。写入前核对起点，防止较晚返回的旧请求推进进度。"""
    with db:
        db.execute("BEGIN IMMEDIATE")
        if latest_id(db, user_id, chat_id) != previous_id:
            return False
        db.execute(
            """INSERT INTO turns (user_id, chat_id, question, answer, response_id)
               VALUES (?, ?, ?, ?, ?)""",
            (user_id, chat_id, question, answer, response_id),
        )
    return True


def create_history(path):
    with closing(sqlite3.connect(path)) as db:
        db.execute(
            """CREATE TABLE turns (
                turn_no INTEGER PRIMARY KEY,
                user_id TEXT NOT NULL, chat_id TEXT NOT NULL,
                question TEXT NOT NULL, answer TEXT NOT NULL, response_id TEXT NOT NULL
            )"""
        )
        save_turn(db, "甲", "发版", None, "实验编号是 1b161ad68783。", "收到", "resp_1")
        save_turn(db, "甲", "发版", "resp_1", "负责人是小王。", "收到", "resp_2")
        save_turn(db, "甲", "读书", None, "我在读《史记》。", "收到", "resp_3")
        save_turn(db, "乙", "发版", None, "负责人是小李。", "收到", "resp_4")


def main() -> None:
    with TemporaryDirectory() as folder:
        path = Path(folder) / "chat.db"
        create_history(path)
        # 重新打开同一个文件，模拟程序重启。这里只读写虚构记录，不请求模型。
        with closing(sqlite3.connect(path)) as db:
            for user_id, chat_id in [("甲", "发版"), ("甲", "读书"), ("乙", "发版"), ("乙", "读书")]:
                print(user_id, chat_id, latest_id(db, user_id, chat_id))

            # 手机和电脑都从同一轮出发，手机先写入。电脑的回答到达时起点已变。
            start = latest_id(db, "甲", "发版")
            # print(f'start: {start}')
            phone = save_turn(db, "甲", "发版", start, "负责人是谁？", "小王", "resp_5")
            laptop = save_turn(db, "甲", "发版", start, "编号是什么？", "1b161ad68783", "resp_6")
            print("手机写入", phone, "电脑写入", laptop)
            print("甲 发版 下次接着问", latest_id(db, "甲", "发版"))


if __name__ == "__main__":
    main()
