"""Copy the pinned LumaFlash Python dependency closure. No firmware or downloaded content."""
from pathlib import Path
import ast
import subprocess
import sys
import shutil
from collections import deque

PIN = "ad254319b44688eca3c3a50b175c4d3f76c254b6"
ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / "parallel" / "lumaflash"
sys.path.insert(0, str(ROOT / "parallel"))
from targets import TARGETS


def main(checkout):
    def git(*args):
        return subprocess.check_output(["git","-C",str(checkout),*args])
    if git("rev-parse","HEAD:keypatch") != git("rev-parse", PIN + ":keypatch"):
        raise SystemExit("LumaFlash keypatch tree does not match the reviewed revision")
    if git("status", "--porcelain", "--", "keypatch"):
        raise SystemExit("Use a clean LumaFlash keypatch tree")
    sources = checkout / "keypatch"
    tracked = {f.removeprefix("keypatch/") for f in git("ls-files","-z","keypatch").decode().split("\0") if f}
    todo = deque(["families/__init__.py", "feature_config.py", "common.py", "antireplay.py",
                  "container.py", "devices/v100_thiery_delta.py", *["devices/"+d+".py" for d in TARGETS]])
    seen = set()
    while todo:
        name = todo.popleft()
        if name not in tracked or name in seen:
            continue
        if name.startswith("devices/") and Path(name).stem not in (*TARGETS, "v100_thiery_delta"):
            continue
        seen.add(name)
        src = sources / name
        tree = ast.parse(src.read_bytes(), filename=name)
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                todo.extend(a.name.replace(".", "/") + ".py" for a in node.names)
            elif isinstance(node, ast.ImportFrom):
                prefix = (Path(name).parent.as_posix()+"/" if node.level else "") + (node.module or "").replace(".", "/")
                prefix = prefix.strip("/").removeprefix("./")
                if prefix:
                    todo.append(prefix+".py")
                todo.extend((prefix+"/"+a.name+".py").lstrip("/") for a in node.names)
    for name in sorted(seen | {"families/OFL-NotoSansSC.txt", "families/studio_receiver.inc", "families/studio_window.inc"}):
        path = DEST / "keypatch" / name
        path.parent.mkdir(exist_ok=True, parents=True)
        path.write_bytes((sources / name).read_bytes().replace(b"\r\n", b"\n"))
    (DEST / "keypatch/devices/__init__.py").write_text('"""Isolated profiles. Only targets.py may select an engine."""\n', encoding="utf-8")
    for name in ("NOTICE", "LICENSE", "devices/it32/preset_page/layers/it32-preset-page/ui/Unifont-LICENSE.txt"):
        (DEST / Path(name).name).write_bytes(git("show", PIN+":"+name))
    print(len(seen), "modules", len(TARGETS), "targets")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
