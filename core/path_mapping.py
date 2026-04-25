import json
import sys
from pathlib import Path
from typing import Dict, Optional


class PathMappingManager:
    _instance: Optional['PathMappingManager'] = None
    _mappings: Dict[str, str] = {}
    _config_file: Path = None
    _debug_enabled: bool = True

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._config_file = Path.home() / ".ini_tool_path_mappings.json"
            cls._instance._load_mappings()
        return cls._instance

    @classmethod
    def _log(cls, message: str):
        if cls._debug_enabled:
            print(f"[PathMapping] {message}", flush=True)
            sys.stdout.flush()

    def _load_mappings(self):
        self._log(f"正在从配置文件加载映射规则: {self._config_file}")
        if self._config_file.exists():
            try:
                with open(self._config_file, 'r', encoding='utf-8') as f:
                    self._mappings = json.load(f)
                self._log(f"成功加载 {len(self._mappings)} 条映射规则")
                for source, target in self._mappings.items():
                    self._log(f"  - '{source}' -> '{target}'")
            except (json.JSONDecodeError, IOError) as e:
                self._log(f"加载映射规则失败: {e}")
                self._mappings = {}
        else:
            self._log("配置文件不存在，使用空映射规则")
            self._mappings = {}

    def _save_mappings(self):
        self._log(f"正在保存映射规则到: {self._config_file}")
        try:
            with open(self._config_file, 'w', encoding='utf-8') as f:
                json.dump(self._mappings, f, ensure_ascii=False, indent=2)
            self._log(f"成功保存 {len(self._mappings)} 条映射规则")
        except IOError as e:
            self._log(f"保存映射规则失败: {e}")

    def get_mappings(self) -> Dict[str, str]:
        return self._mappings.copy()

    def set_mappings(self, mappings: Dict[str, str]):
        self._log(f"设置新的映射规则，共 {len(mappings)} 条")
        self._mappings = mappings.copy()
        self._save_mappings()

    def add_mapping(self, source: str, target: str):
        self._log(f"添加映射规则: '{source}' -> '{target}'")
        self._mappings[source] = target
        self._save_mappings()

    def remove_mapping(self, source: str):
        if source in self._mappings:
            self._log(f"移除映射规则: '{source}'")
            del self._mappings[source]
            self._save_mappings()

    def apply_mapping(self, path: str) -> str:
        self._log(f"[apply_mapping] 输入路径: '{path}'")
        self._log(f"[apply_mapping] 当前映射规则: {self._mappings}")
        
        result = path
        applied = []
        
        for source, target in sorted(self._mappings.items(), key=lambda x: len(x[0]), reverse=True):
            if source in result:
                old_result = result
                result = result.replace(source, target)
                applied.append(f"'{source}' -> '{target}'")
                self._log(f"[apply_mapping] 应用映射: '{old_result}' -> '{result}'")
        
        if not applied:
            self._log(f"[apply_mapping] 没有匹配的映射规则，路径保持不变")
        else:
            self._log(f"[apply_mapping] 最终结果: '{result}'")
        
        return result

    def reverse_mapping(self, path: str, root_directory: Optional[str] = None) -> str:
        self._log(f"[reverse_mapping] 输入绝对路径: '{path}'")
        self._log(f"[reverse_mapping] 根目录: '{root_directory}'")
        
        result = path
        
        if root_directory:
            normalized_root = root_directory.replace('\\', '/')
            normalized_path = result.replace('\\', '/')
            
            if normalized_path.startswith(normalized_root):
                old_result = result
                result = result[len(root_directory):]
                if result.startswith('/') or result.startswith('\\'):
                    result = result[1:]
                self._log(f"[reverse_mapping] 移除根目录前缀: '{old_result}' -> '{result}'")
        
        self._log(f"[reverse_mapping] 尝试反向映射，当前映射规则: {self._mappings}")
        
        for target, source in sorted(self._mappings.items(), key=lambda x: len(x[1]), reverse=True):
            if target in result:
                old_result = result
                result = result.replace(target, source)
                self._log(f"[reverse_mapping] 应用反向映射: '{old_result}' -> '{result}' (使用规则: '{target}' -> '{source}')")
        
        self._log(f"[reverse_mapping] 最终相对路径: '{result}'")
        return result

    @staticmethod
    def is_path(value: str) -> bool:
        if not value:
            return False
        result = '/' in value or '\\' in value
        return result

    def resolve_absolute_path(self, relative_path: str, root_directory: Optional[str] = None) -> Optional[Path]:
        self._log(f"[resolve_absolute_path] ========================================")
        self._log(f"[resolve_absolute_path] 输入相对路径: '{relative_path}'")
        self._log(f"[resolve_absolute_path] 根目录: '{root_directory}'")
        
        if not relative_path:
            self._log(f"[resolve_absolute_path] 路径为空，返回 None")
            return None

        self._log(f"[resolve_absolute_path] 步骤1: 应用路径映射")
        mapped_path = self.apply_mapping(relative_path)
        self._log(f"[resolve_absolute_path] 映射后路径: '{mapped_path}'")
        
        path_obj = Path(mapped_path)
        self._log(f"[resolve_absolute_path] 步骤2: 检查是否为绝对路径")
        self._log(f"[resolve_absolute_path] is_absolute: {path_obj.is_absolute()}")
        
        if path_obj.is_absolute():
            self._log(f"[resolve_absolute_path] 是绝对路径，检查是否存在")
            if path_obj.exists():
                self._log(f"[resolve_absolute_path] 路径存在: {path_obj}")
                return path_obj
            else:
                self._log(f"[resolve_absolute_path] 路径不存在: {path_obj}")
                
                directory = path_obj.parent
                while directory and not directory.exists():
                    directory = directory.parent
                
                if directory and directory.exists():
                    self._log(f"[resolve_absolute_path] 找到存在的父目录: {directory}")
                    return directory
                
                return None
        
        self._log(f"[resolve_absolute_path] 步骤3: 尝试结合根目录解析")
        if root_directory:
            self._log(f"[resolve_absolute_path] 使用根目录: '{root_directory}'")
            root_path = Path(root_directory)
            absolute_path = root_path / mapped_path
            self._log(f"[resolve_absolute_path] 组合后的绝对路径: '{absolute_path}'")
            
            if absolute_path.exists():
                self._log(f"[resolve_absolute_path] 路径存在: {absolute_path}")
                return absolute_path
            else:
                self._log(f"[resolve_absolute_path] 路径不存在: {absolute_path}")
                
                directory = absolute_path.parent
                while directory and not directory.exists():
                    directory = directory.parent
                
                if directory and directory.exists():
                    self._log(f"[resolve_absolute_path] 找到存在的父目录: {directory}")
                    return directory
        
        self._log(f"[resolve_absolute_path] 无法解析路径，返回 None")
        return None

    def list_files_in_directory(self, relative_path: str, root_directory: Optional[str] = None) -> list:
        self._log(f"[list_files_in_directory] ========================================")
        self._log(f"[list_files_in_directory] 输入相对路径: '{relative_path}'")
        self._log(f"[list_files_in_directory] 根目录: '{root_directory}'")
        
        absolute_path = self.resolve_absolute_path(relative_path, root_directory)
        
        if absolute_path is None:
            self._log(f"[list_files_in_directory] 无法解析路径，返回空列表")
            return []
        
        self._log(f"[list_files_in_directory] 解析后的绝对路径: '{absolute_path}'")
        
        if absolute_path.is_file():
            directory = absolute_path.parent
            self._log(f"[list_files_in_directory] 路径是文件，使用父目录: '{directory}'")
        elif absolute_path.is_dir():
            directory = absolute_path
            self._log(f"[list_files_in_directory] 路径是目录: '{directory}'")
        else:
            self._log(f"[list_files_in_directory] 路径既不是文件也不是目录，返回空列表")
            return []
        
        if not directory.exists():
            self._log(f"[list_files_in_directory] 目录不存在: '{directory}'")
            return []
        
        self._log(f"[list_files_in_directory] 正在列出目录中的文件: '{directory}'")
        
        files = []
        for item in directory.iterdir():
            if item.is_file():
                files.append(item)
                self._log(f"[list_files_in_directory]   找到文件: '{item}'")
        
        self._log(f"[list_files_in_directory] 共找到 {len(files)} 个文件")
        return files

    def to_relative_path_for_display(self, absolute_path: Path, root_directory: Optional[str] = None) -> str:
        self._log(f"[to_relative_path_for_display] 输入: '{absolute_path}'")
        
        str_path = str(absolute_path)
        result = self.reverse_mapping(str_path, root_directory)
        
        self._log(f"[to_relative_path_for_display] 输出: '{result}'")
        return result
