"""离线模拟流式转写，对照预览片段和完整稿。"""

from types import SimpleNamespace as Event

from meeting import read_stream


def main():
    events = [
        Event(type="transcript.text.delta", delta="周五"),
        Event(type="transcript.text.done", text="周五前复测。"),
    ]
    preview = []
    final = read_stream(events, preview.append)
    print(preview)
    print(final)


if __name__ == "__main__":
    main()
