import os
import shutil
import tempfile
from datetime import datetime
from pathlib import Path

import PyInstaller.__main__


BASE_DIR = Path(__file__).resolve().parent
BUILD_ROOT = Path(tempfile.gettempdir()) / "asset-rmm-agent-build"
DIST_TARGET = BASE_DIR / "dist_fresh"
EXE_NAME = "AssetScanner_v2"
ENTRYPOINT = BASE_DIR / "agent.py"
ENV_TEMPLATE = BASE_DIR / "agent.env.example"


def build(*, console: bool = False) -> Path:
    workpath = BUILD_ROOT / "build"
    distpath = BUILD_ROOT / "dist"
    specpath = BASE_DIR

    for path in (workpath, distpath, DIST_TARGET):
        path.mkdir(parents=True, exist_ok=True)

    mode_flag = "--console" if console else "--noconsole"
    PyInstaller.__main__.run(
        [
            str(ENTRYPOINT),
            "--onefile",
            mode_flag,
            f"--name={EXE_NAME}{'_console' if console else ''}",
            "--clean",
            f"--workpath={workpath}",
            f"--distpath={distpath}",
            f"--specpath={specpath}",
        ]
    )

    built_exe = distpath / f"{EXE_NAME}{'_console' if console else ''}.exe"
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    final_exe = DIST_TARGET / f"{EXE_NAME}{'_console' if console else ''}_{timestamp}.exe"
    shutil.copy2(built_exe, final_exe)

    if ENV_TEMPLATE.exists():
        shutil.copy2(ENV_TEMPLATE, DIST_TARGET / "agent.env.example")

    return final_exe


if __name__ == "__main__":
    console = os.getenv("RMM_AGENT_BUILD_CONSOLE", "0").strip().lower() in {"1", "true", "yes", "on"}
    output = build(console=console)
    print(output)
