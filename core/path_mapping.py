import json
from pathlib import Path
from typing import Dict, Optional


class PathMappingManager:
    _instance: Optional['PathMappingManager'] = None
    _mappings: Dict[str, str] = {}
    _config_file: Path = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._config_file = Path.home() / ".ini_tool_path_mappings.json"
            cls._instance._load_mappings()
        return cls._instance

    def _load_mappings(self):
        if self._config_file.exists():
            try:
                with open(self._config_file, 'r', encoding='utf-8') as f:
                    self._mappings = json.load(f)
            except (json.JSONDecodeError, IOError):
                self._mappings = {}
        else:
            self._mappings = {}

    def _save_mappings(self):
        try:
            with open(self._config_file, 'w', encoding='utf-8') as f:
                json.dump(self._mappings, f, ensure_ascii=False, indent=2)
        except IOError:
            pass

    def get_mappings(self) -> Dict[str, str]:
        return self._mappings.copy()

    def set_mappings(self, mappings: Dict[str, str]):
        self._mappings = mappings.copy()
        self._save_mappings()

    def add_mapping(self, source: str, target: str):
        self._mappings[source] = target
        self._save_mappings()

    def remove_mapping(self, source: str):
        if source in self._mappings:
            del self._mappings[source]
            self._save_mappings()

    def apply_mapping(self, path: str) -> str:
        result = path
        for source, target in sorted(self._mappings.items(), key=lambda x: len(x[0]), reverse=True):
            if source in result:
                result = result.replace(source, target)
        return result

    def reverse_mapping(self, path: str, root_directory: Optional[str] = None) -> str:
        result = path
        for target, source in sorted(self._mappings.items(), key=lambda x: len(x[1]), reverse=True):
            if target in result:
                result = result.replace(target, source)
        
        if root_directory and result.startswith(root_directory):
            result = result[len(root_directory):]
            if result.startswith('/') or result.startswith('\\'):
                result = result[1:]
        
        return result

    @staticmethod
    def is_path(value: str) -> bool:
        if not value:
            return False
        return '/' in value or '\\' in value

    def resolve_absolute_path(self, relative_path: str, root_directory: Optional[str] = None) -> Optional[Path]:
        if not relative_path:
            return None

        mapped_path = self.apply_mapping(relative_path)
        
        path_obj = Path(mapped_path)
        
        if path_obj.is_absolute():
            if path_obj.exists():
                return path_obj
            return None
        
        if root_directory:
            absolute_path = Path(root_directory) / mapped_path
            if absolute_path.exists():
                return absolute_path
        
        return None

    def list_files_in_directory(self, relative_path: str, root_directory: Optional[str] = None) -> list:
        absolute_path = self.resolve_absolute_path(relative_path, root_directory)
        
        if absolute_path is None:
            return []
        
        if absolute_path.is_file():
            directory = absolute_path.parent
        elif absolute_path.is_dir():
            directory = absolute_path
        else:
            return []
        
        if not directory.exists():
            return []
        
        files = []
        for item in directory.iterdir():
            if item.is_file():
                files.append(item)
        
        return files
