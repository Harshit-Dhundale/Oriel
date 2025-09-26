import os
import json
from pathlib import Path
from typing import Any

def ensure_dir(p: str | Path) -> Path:
    Path(p).mkdir(parents=True, exist_ok=True)
    return Path(p)

def save_json(p: str | Path, obj: Any) -> None:
    with open(p, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)
