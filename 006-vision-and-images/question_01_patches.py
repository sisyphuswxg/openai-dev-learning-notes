"""动手练习 1（离线）：计算 641x385 图片覆盖多少个 32x32 切块，并与 640x384 对照。"""

from math import ceil


def count_patches(width: int, height: int) -> tuple[int, int, int]:
    cols = ceil(width / 32)
    rows = ceil(height / 32)
    return cols, rows, cols * rows


def main() -> None:
    base_cols, base_rows, base_total = count_patches(640, 384)
    cols, rows, total = count_patches(641, 385)
    print(f"640x384 -> {base_cols} x {base_rows} = {base_total} 块")
    print(f"641x385 -> {cols} x {rows} = {total} 块（宽高各多 1 像素，多出 {total - base_total} 块）")
    assert (cols, rows, total) == (21, 13, 273)
    print("核对通过：边缘不满 32 像素也要向上取整计入一块。")


if __name__ == "__main__":
    main()
