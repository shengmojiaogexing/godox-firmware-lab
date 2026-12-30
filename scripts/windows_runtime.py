"""Run the Windows bundle with its private CPython runtime and isolated module path."""
import os
import runpy
import sys


if __name__ == "__main__":
    # Keep the portable/installed data-directory rules and the original CLI argv.
    sys._MEIPASS = os.path.dirname(sys.executable)
    sys._openflash_host = True
    sys.frozen = True
    sys.argv = sys.argv[1:]
    sys.executable = sys.argv[0]
    runpy.run_module("flasher.desktop_launcher", run_name="__main__")
