"""桌面模拟。只在临时目录编译和执行本地测试，所有蓝牙 API 均为 mock。"""

import os
import shutil
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

if __name__ == "__main__":
    folder = Path(__file__).resolve().parent / "prototype"
    with TemporaryDirectory() as temp:
        binary = Path(temp) / ("verify.exe" if os.name == "nt" else "verify")
        compiler = next(([name] for name in ("cc", "gcc", "clang") if shutil.which(name)), None)
        if compiler is None:
            if not shutil.which("zig"):
                raise SystemExit("需要 cc、gcc、clang 或 zig cc 才能运行 C 模拟测试")
            compiler = ["zig", "cc"]
        subprocess.run(
            [
                *compiler,
                "-std=c11",
                "-Wall",
                "-Wextra",
                "-Werror",
                "-Imock",
                "verify_bridge.c",
                "bg22_bridge.c",
                "bg22_gc150.c",
                "bg22_ota.c",
                "x3_inkee.c",
                "-o",
                str(binary),
            ],
            check=True,
            cwd=folder,
        )
        subprocess.run([str(binary)], check=True)
