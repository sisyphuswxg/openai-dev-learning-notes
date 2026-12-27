"""动手练习 3（离线）：统计流式预览次数，验证 0 张与 2 张预览终稿一致并核算预览 Token。"""

from types import SimpleNamespace as Event

from icon import final_image

TOKENS_PER_PARTIAL_IMAGE = 100


def read_with_preview_count(events) -> tuple[int, str]:
    count = 0

    def observe():
        nonlocal count
        for event in events:
            if event.type == "image_edit.partial_image":
                count += 1
            yield event

    image = final_image(observe(), "image_edit")
    return count, image


def main() -> None:
    preview = Event(type="image_edit.partial_image")
    done = Event(type="image_edit.completed", b64_json="终稿")

    zero_count, zero_image = read_with_preview_count([done])
    two_count, two_image = read_with_preview_count([preview, preview, done])
    extra_tokens = two_count * TOKENS_PER_PARTIAL_IMAGE

    print(f"零张预览 -> count={zero_count}, image={zero_image}")
    print(f"两张预览 -> count={two_count}, image={two_image}")
    print(f"两张真实预览额外计入图像输出 Token: {two_count} x {TOKENS_PER_PARTIAL_IMAGE} = {extra_tokens}")

    assert (zero_count, zero_image) == (0, "终稿")
    assert (two_count, two_image) == (2, "终稿")
    assert extra_tokens == 200


if __name__ == "__main__":
    main()
