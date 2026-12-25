"""离线比较查找关键词和读取状态。这里只读示例数据，不让模型判断。"""

import json


def main():
    sentence = "尚无证据说明该问题已修复。"
    print(sentence)
    print("能找到“已修复”吗？", "已修复" in sentence)

    # 这里提前写好两条返回值，观察程序如何使用它们。
    for raw in [
        '{"ticket_id":"APP-17","state":"unknown"}',
        '{"ticket_id":"APP-18","state":"fixed"}',
    ]:
        ticket = json.loads(raw)
        if ticket["state"] == "fixed":
            print(ticket["ticket_id"], "送交人工复核")
        else:
            print(ticket["ticket_id"], "退回补充证据")


if __name__ == "__main__":
    main()
