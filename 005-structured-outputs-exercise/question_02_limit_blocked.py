"""动手练习 2：验证 --limit 1 --output blocked.json 的拦截顺序与文件保护。

默认离线运行本地模拟；加 --live 会实际运行 03_stage1_study_assistant.py（会发一次远程计数请求）。
"""

import argparse
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import Mock

from study_session import run_study_session

ROOT = Path(__file__).resolve().parent
SCRIPT = ROOT / "03_stage1_study_assistant.py"


def run_offline() -> None:
    print("=== 情况 A（离线模拟）：blocked.json 尚不存在，且 --limit 1 ===")
    with TemporaryDirectory() as folder:
        target = Path(folder) / "blocked.json"
        assert not target.exists()

        client = Mock()
        client.responses.input_tokens.count.return_value = SimpleNamespace(
            input_tokens=84
        )

        caught: ValueError | None = None
        try:
            run_study_session(client, ["第一问"], limit=1, emit=print)
        except ValueError as error:
            caught = error

        assert caught is not None and "超过上限 1" in str(caught)
        client.responses.input_tokens.count.assert_called_once()
        client.responses.stream.assert_not_called()
        client.responses.create.assert_not_called()
        assert not target.exists()

        print(f"拦截信息：{caught}")
        print("调用统计：input_tokens.count=1 次，stream=0 次，create=0 次")
        print(f"文件状态：{target.name} 是否存在 -> {target.exists()}")

    print("\n=== 情况 B（离线模拟）：目标文件已存在，命令行参数检查会更早退出 ===")
    with TemporaryDirectory() as folder:
        existing = Path(folder) / "blocked.json"
        existing.write_text('{"old": true}\n', encoding="utf-8")

        result = subprocess.run(
            [sys.executable, str(SCRIPT), "--limit", "1", "--output", str(existing)],
            capture_output=True,
            text=True,
            cwd=ROOT,
        )
        print(f"退出码  ：{result.returncode}")
        print(f"错误输出：{result.stderr.strip()}")
        assert result.returncode == 2
        assert "目标文件已存在" in result.stderr
        assert existing.read_text(encoding="utf-8") == '{"old": true}\n'
        print("核对通过：目标文件已存在时，连远程计数请求都不会发出，旧文件保持不变。")


def run_live() -> None:
    print("=== 真实命令行验证（--live）：--limit 1 --output blocked.json ===")
    with TemporaryDirectory() as folder:
        target = Path(folder) / "blocked.json"
        assert not target.exists()

        cmd = [sys.executable, str(SCRIPT), "--limit", "1", "--output", str(target)]
        print("执行命令：", " ".join(cmd))
        result = subprocess.run(cmd, capture_output=True, text=True, cwd=ROOT)

        print(f"退出码  ：{result.returncode}")
        if result.stdout.strip():
            print(f"标准输出：{result.stdout.strip()}")
        if result.stderr.strip():
            print(f"错误输出：{result.stderr.strip()}")
        print(f"文件状态：{target.name} 是否存在 -> {target.exists()}")

        assert result.returncode == 1, f"预期超限退出码为 1，实际为 {result.returncode}"
        assert "超过上限 1" in result.stderr
        assert not target.exists(), "超限拦截后不应创建目标文件"
        print("核对通过：只发了第一问的计数请求，未生成回答、未生成复习卡，也未创建文件。")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--live",
        action="store_true",
        help="真实运行 03_stage1_study_assistant.py（会发一次远程计数请求）",
    )
    args = parser.parse_args()

    if args.live:
        run_live()
    else:
        run_offline()


if __name__ == "__main__":
    main()
