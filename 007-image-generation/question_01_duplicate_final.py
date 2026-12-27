"""动手练习 1（离线）：向 final_image 传入两次同名 completed 事件，观察拦截反应。"""

from types import SimpleNamespace as Event

from icon import final_image


def main() -> None:
    done = Event(type="image_edit.completed", b64_json="示例终稿")
    caught: RuntimeError | None = None
    try:
        final_image([done, done], "image_edit")
    except RuntimeError as error:
        caught = error

    assert caught is not None, "预期重复的 completed 事件会触发 RuntimeError"
    assert "异常图片事件" in str(caught)
    print("捕获到预期异常:", caught)


if __name__ == "__main__":
    main()
