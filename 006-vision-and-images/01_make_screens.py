"""只在本地画虚构的工单界面，不需要密钥或系统字体。"""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

PANEL = (640, 528, 1280, 912)


def draw_screen(*, hide_code=False):
    image = Image.new("RGB", (1920, 1440), "#edf1f5")
    draw = ImageDraw.Draw(image)

    def label(x, y, text, size=26, color="#142942"):
        draw.text((x, y), text, font=ImageFont.load_default(size), fill=color)

    draw.rectangle((0, 0, 1920, 96), fill="#142942")
    label(56, 27, "Daybook    /    Incident review", 34, "white")
    label(62, 156, "Diagnostics", 42)
    label(62, 237, "Sign-in      /      Latest attempt", 28, "#536985")
    draw.rounded_rectangle(PANEL, radius=28, fill="white")
    label(695, 575, "APP-17", 28, "#396497")
    label(695, 643, "Login failed", 48)
    label(695, 732, "Error code:", 30)
    if hide_code:
        draw.rectangle((868, 729, 954, 768), fill="#142942")
    else:
        label(873, 729, "401", 34, "#b83935")
    label(695, 814, "Try again later.", 24, "#536985")
    return image


def main():
    out = Path("out")
    out.mkdir(exist_ok=True)
    full = draw_screen()
    for name, image in [
        ("full", full),
        ("crop", full.crop(PANEL)),
        ("hidden", draw_screen(hide_code=True).crop(PANEL)),
    ]:
        image.save(out / f"{name}.png")
        print(name, image.size)
    print("请对照 out/crop.png 和 out/hidden.png。哪一项在第二张图里看不见？")


if __name__ == "__main__":
    main()
