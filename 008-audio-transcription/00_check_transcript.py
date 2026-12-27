"""用两次真实转写的文字片段检验工单号。这个脚本不会上传录音。"""

from meeting import Notes, verify_sample


def main():
    # 假设两次都提取到了 17。只换转写稿，观察哪一份支持这个判断。
    notes = Notes(ticket_number="17", code_text="403", task=None, owner=None)
    for text in [
        "日记应用，工单时期，登录失败的错误码是403",
        "日记应用，今天复查第十七号工单，登录失败的错误码是403",
    ]:
        print("转写片段", text)
        try:
            verify_sample(text, notes)
        except ValueError as error:
            print(error)
        else:
            print("转写中找到了工单号 17 的依据")


if __name__ == "__main__":
    main()
