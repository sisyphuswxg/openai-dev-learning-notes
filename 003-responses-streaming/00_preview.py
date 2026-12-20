"""离线演示。同样的正文片段，可以跟着不同的结束通知。"""


def preview(events):
    text = ""
    for kind, value in events:
        if kind == "response.output_text.delta":
            text += value
            print("屏幕显示", text)
        elif kind == "response.output_text.done":
            print("这一段结束，继续等整次结果")
        elif kind == "response.completed":
            print("整次生成完成，可以核对全文")
            return
        elif kind == "response.incomplete":
            print("生成没完成，只留预览")
            return
    print("没收到结束通知，只留预览")


if __name__ == "__main__":
    # 用两个字符串模拟每条通知的类型和内容，这里没有网络请求。
    parts = [
        ("response.output_text.delta", "登录"),
        ("response.output_text.delta", "失败"),
        ("response.output_text.done", "登录失败"),
    ]
    print("第一次")
    preview(parts + [("response.completed", "")])
    print("第二次")
    preview(parts + [("response.incomplete", "")])
