import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.health import check_services
from app.config import load_local_config

load_local_config()
result = check_services(report=True)
print(json.dumps(result, ensure_ascii=False, indent=2))
sys.exit(0 if all(check["ok"] for check in result["checks"].values()) else 1)
