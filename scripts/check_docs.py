"""檢查專案Markdown的本地連結；不掃網路、不讀取機密。"""
import json
import re
import sys
from pathlib import Path
from urllib.parse import unquote

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.common import ROOT, now


def main():
    files = [ROOT / "README.md", *sorted((ROOT / "docs").rglob("*.md")), *sorted((ROOT / "samples").glob("*.md"))]
    checked, broken = 0, []
    for path in files:
        for target in re.findall(r"!?\[[^\]]*\]\(([^)]+)\)", path.read_text(encoding="utf-8")):
            if target.startswith(("https://", "http://", "mailto:", "#")):
                continue
            destination = unquote(target.split("#", 1)[0].strip("<>"))
            if destination:
                checked += 1
                if not (path.parent / destination).exists():
                    broken.append({"file": str(path.relative_to(ROOT)), "target": target})
    report = {"checked_at": now().isoformat(), "markdown_files": len(files), "local_links": checked, "broken_links": broken}
    (ROOT / "eval/results-docs.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=True))
    return bool(broken)


if __name__ == "__main__":
    raise SystemExit(main())
