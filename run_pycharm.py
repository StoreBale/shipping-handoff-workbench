"""PyCharm 可右鍵 Run 的入口；使用目前選擇的 Python 啟動 Streamlit。"""
import importlib.util
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def main():
    if importlib.util.find_spec("streamlit") is None:
        raise SystemExit(f"請在 PyCharm 選擇專案環境：{ROOT / '.venv/Scripts/python.exe'}")
    return subprocess.call(
        [sys.executable, "-m", "streamlit", "run", str(ROOT / "main.py"), "--server.address", "127.0.0.1"],
        cwd=ROOT,
    )


if __name__ == "__main__":
    raise SystemExit(main())
