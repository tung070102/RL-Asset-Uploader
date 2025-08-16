import shutil
from pathlib import Path
from typing import List, Tuple, Dict, Set
from datetime import datetime
import heapq

from app.models.config_model import AppConfig

class Uploader:
    def __init__(self, cfg: AppConfig):
        self.cfg = cfg

    def _build_asset_root(self, target: str, asset_type: str, asset: str, body_type: str = "", body_name: str = "") -> Path:
        base_root = Path(self.cfg.depot_root if target == "depot" else self.cfg.server_root)
        pattern = self.cfg.paths[asset_type][target]
        formatted = pattern.format(asset=asset, body_type=body_type, body_name=body_name)
        return base_root / formatted

    def _ensure_dir_skeleton(self, asset_type: str, asset_root: Path) -> None:
        for rel in self.cfg.dir_skeletons[asset_type]:
            (asset_root / rel).mkdir(parents=True, exist_ok=True)

    def _filter_latest(self, files: List[Path]) -> Tuple[Path, List[Path]]:
        """Return newest file + list of older files."""
        if not files:
            return None, []
        files_sorted = sorted(files, key=lambda f: f.stat().st_mtime, reverse=True)
        return files_sorted[0], files_sorted[1:]

    def _group_by_basename(self, files: List[Path]) -> Dict[str, List[Path]]:
        """Group files by their base filename without version numbers."""
        groups: Dict[str, List[Path]] = {}
        for f in files:
            # Remove _LOD suffix for grouping
            base_name = f.stem.split('_LOD')[0]
            groups.setdefault(base_name, []).append(f)
        return groups

    def _select_files_by_rules(self, files: List[Path], asset_name: str) -> Dict[str, List[Path]]:
        """Return dict mapping destination key -> list of files."""
        rules = {
            "Model_UE3": lambda f: f.suffix.lower() == ".max" and asset_name.lower() in f.stem.lower() and f.stem.endswith("_UE3"),
            "Model_UE5": lambda f: f.suffix.lower() == ".max" and asset_name.lower() in f.stem.lower() and f.stem.endswith("_UE5"),
            "Game_SK": lambda f: f.suffix.lower() == ".fbx" and asset_name.lower() in f.stem.lower() and f.stem.startswith("SK_"),
            "Prime_SK": lambda f: f.suffix.lower() == ".fbx" and asset_name.lower() in f.stem.lower() and f.stem.endswith("_SK"),
            "Game_tga": lambda f: f.suffix.lower() == ".tga" and asset_name.lower() in f.stem.lower() and f.stem.startswith("T_"),
            "Prime_tga": lambda f: f.suffix.lower() == ".tga" and asset_name.lower() in f.stem.lower() and (f.stem.startswith("Rim_") or f.stem.startswith("Tread_")),
        }

        result: Dict[str, List[Path]] = {}
        for key, match_fn in rules.items():
            matched = [f for f in files if match_fn(f)]
            if matched:
                result[key] = matched
        return result

    def _get_backup_path(self, file_path: Path, asset_root: Path) -> Path:
        """Determine backup path based on file type and original location"""
        suffix = file_path.suffix.lower()
        if suffix == '.max':
            return asset_root / "Model" / "_bk"
        elif suffix == '.fbx':
            return asset_root / "Model" / "Game" / "_bk"
        elif suffix == '.psd':
            return asset_root / "Texture" / "_bk"
        elif suffix == '.tga':
            return asset_root / "Texture" / "Game" / "_bk"
        return None

    def _maintain_backup_limit(self, backup_dir: Path, limit: int = 5) -> None:
        """Keep only the newest 'limit' files in the backup directory"""
        if not backup_dir.exists():
            return

        files = list(backup_dir.glob('*.*'))
        if len(files) <= limit:
            return

        # Sort by modification time, newest first
        files.sort(key=lambda x: x.stat().st_mtime, reverse=True)
        
        # Remove older files
        for file in files[limit:]:
            try:
                file.unlink()
            except Exception:
                pass

    def get_backup_candidates(self, files: List[Path], asset: str) -> Dict[str, List[Path]]:
        """Get files that could be backed up, grouped by type"""
        candidates: Dict[str, List[Path]] = {
            '.max': [],
            '.fbx': [],
            '.psd': [],
            '.tga': []
        }
        
        for file in files:
            if file.suffix.lower() in candidates and asset.lower() in file.stem.lower():
                candidates[file.suffix.lower()].append(file)
        
        return candidates

    def copy_files(self, files: List[Path], target: str, asset_type: str, asset: str, body_type: str = "", body_name: str = "") -> Tuple[int, List[str]]:
        asset_root = self._build_asset_root(target, asset_type, asset, body_type, body_name)
        self._ensure_dir_skeleton(asset_type, asset_root)

        selected_files = self._select_files_by_rules(files, asset)

        dest_map = {
            "Model_UE3": asset_root / "Model",
            "Model_UE5": asset_root / "Model",
            "Game_SK": asset_root / "Model" / "Game",
            "Prime_SK": asset_root / "Model" / "Game" / "Prime",
            "Texture_psd": asset_root / "Texture",
            "Game_tga": asset_root / "Texture" / "Game",
            "Prime_tga": asset_root / "Texture" / "Game" / "Prime",
        }

        copied = 0
        errors: List[str] = []

        for key, files_list in selected_files.items():
            dst_dir = dest_map[key]
            dst_dir.mkdir(parents=True, exist_ok=True)

            for file in files_list:
                try:
                    shutil.copy2(file, dst_dir / file.name)
                    copied += 1
                except Exception as e:
                    errors.append(f"{file} -> {e}")

        return copied, errors

    def copy_files_with_backup(self, 
                             files: List[Path], 
                             backup_files: Set[Path],
                             target: str, 
                             asset_type: str, 
                             asset: str, 
                             body_type: str = "", 
                             body_name: str = "") -> Tuple[int, List[str]]:
        """Copy files to destination and selected files to backup"""
        asset_root = self._build_asset_root(target, asset_type, asset, body_type, body_name)
        self._ensure_dir_skeleton(asset_type, asset_root)

        # Normal file copy
        copied, errors = self.copy_files(files, target, asset_type, asset, body_type, body_name)

        # Backup copy
        for file in backup_files:
            backup_dir = self._get_backup_path(file, asset_root)
            if not backup_dir:
                continue

            backup_dir.mkdir(parents=True, exist_ok=True)
            try:
                shutil.copy2(file, backup_dir / file.name)
                self._maintain_backup_limit(backup_dir)
                copied += 1
            except Exception as e:
                errors.append(f"Backup failed: {file} -> {e}")

        return copied, errors