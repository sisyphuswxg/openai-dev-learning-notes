"""在 macOS 本机合成教学录音。只写文件，不使用麦克风。"""

import shutil
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from meeting import validate_wav

SCRIPT = "日记应用。今天复查第十七号工单。登录失败的错误码是四零三。请在周五前复测登录。负责人还没确定。"


def main():
    target = Path("out/meeting.wav")
    if target.exists():
        raise FileExistsError(f"{target} 已存在，直接运行下一步")
    if not shutil.which("say"):
        raise SystemExit("本机无 say，请照样例台词准备 WAV 文件，见 README。")
    target.parent.mkdir(exist_ok=True)
    # say 在受限环境中可能正常退出，却只写入 WAV 文件头。
    with TemporaryDirectory() as folder:
        draft = Path(folder) / target.name
        subprocess.run(
            [
                "say",
                "-v",
                "Tingting",
                "-r",
                "155",
                "-o",
                str(draft),
                "--file-format=WAVE",
                "--data-format=LEI16@16000",
                SCRIPT,
            ],
            check=True,
        )
        validate_wav(draft)
        with target.open("xb") as output:
            output.write(draft.read_bytes())
    print("已合成", target)


if __name__ == "__main__":
    main()
