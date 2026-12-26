"""离线检查：验证 Base64 往返解码、坏图本地拦截、request_for 结构与 32x32 切块数。"""

import base64
from math import ceil
from pathlib import Path

from vision import data_url, request_for


def main() -> None:
    raw = Path("out/crop.png").read_bytes()

    # 1. Base64 Data URL 往返解码：证明只是编码，不是加密或脱敏
    url = "data:image/png;base64," + base64.b64encode(raw).decode("ascii")
    header, payload = url.split(",", 1)
    print("Data URL 前缀:", header)
    print("往返还原完全一致:", base64.b64decode(payload, validate=True) == raw)

    # 2. 本地校验：发请求前拦截截断坏图
    try:
        data_url(raw[:50])
    except (OSError, SyntaxError, ValueError) as error:
        print("截断 PNG 本地拦截:", type(error).__name__)

    # 3. 检查 request_for 组装出的请求结构（不发网络请求）
    request = request_for(raw, "high")
    message = request["input"][0]
    picture = message["content"][1]
    print("消息角色与块数:", message["role"], len(message["content"]))
    print("图片块类型与 detail:", picture["type"], picture["detail"])
    print("指令:", request["instructions"])
    print("输出格式名:", request["text"]["format"]["name"])

    # 4. 不考虑缩放时，32x32 切块原始块数
    for width, height in [(1920, 1440), (640, 384)]:
        patches = ceil(width / 32) * ceil(height / 32)
        print(f"原始切块 {width}x{height}: {patches} 块")


if __name__ == "__main__":
    main()
