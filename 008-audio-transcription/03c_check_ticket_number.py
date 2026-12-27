"""固定提取值为 17，离线对照误听、完整编号和更长的编号。"""

from meeting import Notes, verify_sample


def main():
    notes = Notes(ticket_number="17", code_text="403", task=None, owner=None)
    for phrase in ["工单时期", "第十七号工单", "第一千零十七号工单"]:
        try:
            verify_sample(phrase + "，错误码是403。", notes)
        except ValueError as error:
            print(phrase, error)
        else:
            print(phrase, "工单号核对通过")


if __name__ == "__main__":
    main()
