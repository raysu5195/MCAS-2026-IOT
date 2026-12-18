"""在 Windows 上連接已啟動的樹莓派，開啟本機監測網頁。"""
import os
import subprocess
import sys
from pathlib import Path


def main():
    ip = sys.argv[1] if len(sys.argv) > 1 else os.getenv("FOCUS_PI_IP")
    if not ip:
        ip = input("請輸入樹莓派 IP（在樹莓派執行 hostname -I 查詢） ").strip()
    if not ip:
        raise SystemExit("未輸入 IP。只預覽網頁請執行 python focus.py")
    python = Path.home() / "FocusIoT311" / "Scripts" / "python.exe"
    if sys.prefix != sys.base_prefix or not python.exists():
        python = sys.executable
    return subprocess.call([str(python), "-u", str(Path(__file__).with_name("focus.py")), ip])


if __name__ == "__main__":
    sys.exit(main())
