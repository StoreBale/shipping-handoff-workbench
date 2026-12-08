"""讀取作業設定與後端機密；環境變數優先，不輸出金鑰。"""
import json
import os
import tomllib
from app.common import ROOT

def load_settings():
    return json.loads((ROOT / "settings.json").read_text(encoding="utf-8"))


def load_local_config():
    """網頁與 CLI 共用後端設定；明確設定的環境變數優先。"""
    path = ROOT / ".streamlit/secrets.toml"
    if path.exists():
        for key, value in tomllib.loads(path.read_text(encoding="utf-8")).items():
            if isinstance(value, (str, int, float, bool)):
                os.environ.setdefault(key, str(value))


def config(name, default=""):
    return os.environ.get(name, default)
