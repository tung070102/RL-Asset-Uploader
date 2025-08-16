from pathlib import Path
from typing import List

def scan_files(root: str, asset_name: str, extensions: List[str]) -> List[Path]:
    root_path = Path(root)
    if not root_path.exists():
        return []
    asset_lower = asset_name.lower()
    matched: List[Path] = []
    for p in root_path.rglob("*"):
        if p.is_file():
            if p.suffix.lower() in extensions and asset_lower in p.name.lower():
                matched.append(p)
    return matched
