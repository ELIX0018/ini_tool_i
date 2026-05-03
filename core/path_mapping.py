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
            if sys.stdout is not None:
                try:
                    print(f"[PathMapping] {message}", flush=True)
                except (AttributeError, IOError):
                    pass
            if sys.stdout is not None:
                try:
                    sys.stdout.flush()
                except (AttributeError, IOError):
                    pass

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

    def _try_match_and_replace(self, path: str, source: str, target: str) -> tuple:
        """
        尝试多种方式匹配 source 到 path 并替换为 target
        返回 (是否匹配成功, 替换后的路径)
        """
        normalized_path = path.replace('\\', '/')
        normalized_source = source.replace('\\', '/')
        normalized_target = target.replace('\\', '/')
        
        self._log(f"  [_try_match_and_replace] 路径: '{normalized_path}', 源: '{normalized_source}', 目标: '{normalized_target}'")
        
        if normalized_source in normalized_path:
            new_path = normalized_path.replace(normalized_source, normalized_target)
            self._log(f"  [_try_match_and_replace] 精确匹配成功: '{normalized_path}' -> '{new_path}'")
            return (True, new_path)
        
        source_with_leading_slash = normalized_source
        if not normalized_source.startswith('/'):
            source_with_leading_slash = '/' + normalized_source
        
        source_without_leading_slash = normalized_source
        if normalized_source.startswith('/'):
            source_without_leading_slash = normalized_source[1:]
        
        path_with_leading_slash = normalized_path
        if not normalized_path.startswith('/'):
            path_with_leading_slash = '/' + normalized_path
        
        path_without_leading_slash = normalized_path
        if normalized_path.startswith('/'):
            path_without_leading_slash = normalized_path[1:]
        
        self._log(f"  [_try_match_and_replace] 尝试变体匹配:")
        self._log(f"    源变体: '{source_with_leading_slash}', '{source_without_leading_slash}'")
        self._log(f"    路径变体: '{path_with_leading_slash}', '{path_without_leading_slash}'")
        
        if source_with_leading_slash in path_with_leading_slash:
            new_path = path_with_leading_slash.replace(source_with_leading_slash, normalized_target)
            self._log(f"  [_try_match_and_replace] 变体匹配成功 (带前导斜杠): '{path_with_leading_slash}' -> '{new_path}'")
            return (True, new_path)
        
        if source_without_leading_slash in path_without_leading_slash:
            new_path = path_without_leading_slash.replace(source_without_leading_slash, normalized_target)
            self._log(f"  [_try_match_and_replace] 变体匹配成功 (无前导斜杠): '{path_without_leading_slash}' -> '{new_path}'")
            return (True, new_path)
        
        if normalized_source.endswith('/'):
            source_no_trailing = normalized_source[:-1]
            target_no_trailing = normalized_target
            if normalized_target.endswith('/'):
                target_no_trailing = normalized_target[:-1]
            
            self._log(f"  [_try_match_and_replace] 尝试无尾斜杠匹配: 源='{source_no_trailing}', 目标='{target_no_trailing}'")
            
            if source_no_trailing in normalized_path:
                new_path = normalized_path.replace(source_no_trailing, target_no_trailing)
                self._log(f"  [_try_match_and_replace] 无尾斜杠匹配成功: '{normalized_path}' -> '{new_path}'")
                return (True, new_path)
            
            if source_no_trailing in path_with_leading_slash:
                new_path = path_with_leading_slash.replace(source_no_trailing, target_no_trailing)
                self._log(f"  [_try_match_and_replace] 无尾斜杠变体匹配成功: '{path_with_leading_slash}' -> '{new_path}'")
                return (True, new_path)
        
        self._log(f"  [_try_match_and_replace] 所有匹配尝试都失败")
        return (False, path)

    def apply_mapping(self, path: str) -> str:
        self._log(f"[apply_mapping] ========================================")
        self._log(f"[apply_mapping] 输入路径: '{path}'")
        self._log(f"[apply_mapping] 当前映射规则: {self._mappings}")
        
        if not self._mappings:
            self._log(f"[apply_mapping] 没有配置任何映射规则")
            return path
        
        result = path
        applied_mappings = []
        
        sorted_mappings = sorted(self._mappings.items(), key=lambda x: len(x[0]), reverse=True)
        self._log(f"[apply_mapping] 按长度排序后的映射规则: {sorted_mappings}")
        
        for source, target in sorted_mappings:
            self._log(f"[apply_mapping] 尝试匹配规则: '{source}' -> '{target}'")
            
            matched, new_result = self._try_match_and_replace(result, source, target)
            
            if matched:
                applied_mappings.append(f"'{source}' -> '{target}'")
                result = new_result
                self._log(f"[apply_mapping] 成功应用映射，当前结果: '{result}'")
        
        if not applied_mappings:
            self._log(f"[apply_mapping] 没有匹配的映射规则，路径保持不变: '{result}'")
        else:
            self._log(f"[apply_mapping] 应用了 {len(applied_mappings)} 个映射规则: {applied_mappings}")
            self._log(f"[apply_mapping] 最终结果: '{result}'")
        
        return result

    def _try_reverse_match_and_replace(self, path: str, target: str, source: str) -> tuple:
        """
        尝试多种方式匹配 target 到 path 并替换为 source（反向映射）
        返回 (是否匹配成功, 替换后的路径)
        """
        normalized_path = path.replace('\\', '/')
        normalized_target = target.replace('\\', '/')
        normalized_source = source.replace('\\', '/')
        
        self._log(f"  [_try_reverse_match_and_replace] 路径: '{normalized_path}', 目标: '{normalized_target}', 源: '{normalized_source}'")
        
        if normalized_target in normalized_path:
            new_path = normalized_path.replace(normalized_target, normalized_source)
            self._log(f"  [_try_reverse_match_and_replace] 精确匹配成功: '{normalized_path}' -> '{new_path}'")
            return (True, new_path)
        
        target_with_leading_slash = normalized_target
        if not normalized_target.startswith('/'):
            target_with_leading_slash = '/' + normalized_target
        
        target_without_leading_slash = normalized_target
        if normalized_target.startswith('/'):
            target_without_leading_slash = normalized_target[1:]
        
        path_with_leading_slash = normalized_path
        if not normalized_path.startswith('/'):
            path_with_leading_slash = '/' + normalized_path
        
        path_without_leading_slash = normalized_path
        if normalized_path.startswith('/'):
            path_without_leading_slash = normalized_path[1:]
        
        self._log(f"  [_try_reverse_match_and_replace] 尝试变体匹配:")
        self._log(f"    目标变体: '{target_with_leading_slash}', '{target_without_leading_slash}'")
        self._log(f"    路径变体: '{path_with_leading_slash}', '{path_without_leading_slash}'")
        
        if target_with_leading_slash in path_with_leading_slash:
            new_path = path_with_leading_slash.replace(target_with_leading_slash, normalized_source)
            self._log(f"  [_try_reverse_match_and_replace] 变体匹配成功 (带前导斜杠): '{path_with_leading_slash}' -> '{new_path}'")
            return (True, new_path)
        
        if target_without_leading_slash in path_without_leading_slash:
            new_path = path_without_leading_slash.replace(target_without_leading_slash, normalized_source)
            self._log(f"  [_try_reverse_match_and_replace] 变体匹配成功 (无前导斜杠): '{path_without_leading_slash}' -> '{new_path}'")
            return (True, new_path)
        
        if normalized_target.endswith('/'):
            target_no_trailing = normalized_target[:-1]
            source_no_trailing = normalized_source
            if normalized_source.endswith('/'):
                source_no_trailing = normalized_source[:-1]
            
            self._log(f"  [_try_reverse_match_and_replace] 尝试无尾斜杠匹配: 目标='{target_no_trailing}', 源='{source_no_trailing}'")
            
            if target_no_trailing in normalized_path:
                new_path = normalized_path.replace(target_no_trailing, source_no_trailing)
                self._log(f"  [_try_reverse_match_and_replace] 无尾斜杠匹配成功: '{normalized_path}' -> '{new_path}'")
                return (True, new_path)
            
            if target_no_trailing in path_with_leading_slash:
                new_path = path_with_leading_slash.replace(target_no_trailing, source_no_trailing)
                self._log(f"  [_try_reverse_match_and_replace] 无尾斜杠变体匹配成功: '{path_with_leading_slash}' -> '{new_path}'")
                return (True, new_path)
        
        self._log(f"  [_try_reverse_match_and_replace] 所有匹配尝试都失败")
        return (False, path)

    def reverse_mapping(self, path: str, root_directory: Optional[str] = None) -> str:
        self._log(f"[reverse_mapping] ========================================")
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
        
        if not self._mappings:
            self._log(f"[reverse_mapping] 没有配置任何映射规则")
            self._log(f"[reverse_mapping] 最终相对路径: '{result}'")
            return result
        
        self._log(f"[reverse_mapping] 尝试反向映射，当前映射规则: {self._mappings}")
        
        sorted_mappings = sorted(self._mappings.items(), key=lambda x: len(x[1]), reverse=True)
        self._log(f"[reverse_mapping] 按目标长度排序后的映射规则: {sorted_mappings}")
        
        for source, target in sorted_mappings:
            self._log(f"[reverse_mapping] 尝试反向匹配规则: 目标='{target}' -> 源='{source}'")
            
            matched, new_result = self._try_reverse_match_and_replace(result, target, source)
            
            if matched:
                result = new_result
                self._log(f"[reverse_mapping] 成功应用反向映射，当前结果: '{result}'")
        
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
