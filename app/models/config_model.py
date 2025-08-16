from dataclasses import dataclass
from typing import Dict, List, Any

@dataclass
class AppConfig:
    extensions: List[str]
    depot_root: str
    server_root: str
    paths: Dict[str, Dict[str, str]]
    dir_skeletons: Dict[str, List[str]]
    rules: Dict[str, Any]
