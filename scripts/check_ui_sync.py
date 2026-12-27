"""Check the vendored research-ui v2 against its manifest and, when reachable, the hub's live manifest."""
import hashlib
import json
import sys
import urllib.request
from pathlib import Path

UI = Path(__file__).resolve().parents[1] / "apt/vendor/research-ui/v2"
LIVE = "https://jihokim1108.github.io/assets/research-ui/v2/manifest.json"


def main() -> int:
    man = json.loads((UI / "manifest.json").read_text(encoding="utf-8"))
    bad = [n for n, h in man["files"].items() if hashlib.sha256((UI / n).read_bytes()).hexdigest() != h]
    if bad:
        print("research-ui: changed files", bad)
        return 1
    try:
        live = json.loads(urllib.request.urlopen(LIVE, timeout=20).read())
    except Exception as e:  # network only: the local check above still counts
        print("research-ui: local OK, hub not reachable:", type(e).__name__)
        return 0
    same = live["css_hash"] == man["css_hash"]
    print("research-ui:", "OK" if same else "허브의 디자인 파일이 더 새것이다. assets/research-ui/v2를 다시 복사한다.")
    return 0 if same else 1


if __name__ == "__main__":
    sys.exit(main())
