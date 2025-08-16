import json
from pathlib import Path
from typing import Any, Dict
from app.models.config_model import AppConfig

def load_config(path: str) -> AppConfig:
    data: Dict[str, Any] = json.loads(Path(path).read_text(encoding="utf-8"))
    return AppConfig(
        extensions=[ext.lower() for ext in data["extensions"]],
        depot_root=data["depot_root"],
        server_root=data["server_root"],
        paths=data["paths"],
        dir_skeletons=data["dir_skeletons"],
        rules=data["rules"],
    )
