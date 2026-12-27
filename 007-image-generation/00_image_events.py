"""用文字标签代替图片数据，离线观察生成脚本怎样选出终稿。"""

from types import SimpleNamespace

from icon import final_image


def main():
    # 两个标签仅用于辨认结果，不能解码成真实图片。
    preview = SimpleNamespace(type="image_generation.partial_image", b64_json="预览图")
    final = SimpleNamespace(type="image_generation.completed", b64_json="最终图片")
    for events in [[preview, final], [final], [preview]]:
        print("开始一次模拟")
        try:
            selected = final_image(events, "image_generation")
        except RuntimeError as error:
            print("不保存", error)
        else:
            print("选中", selected)


if __name__ == "__main__":
    main()
