import json
import difflib
import hashlib
from dataclasses import dataclass, field, asdict
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Dict, Any
from enum import Enum


class OperationType(Enum):
    SAVE = "save"
    BATCH_MODIFY = "batch_modify"
    DIFF_EDITOR_SAVE = "diff_editor_save"
    SAVE_AS = "save_as"


@dataclass
class FileChangeRecord:
    file_path: str
    original_content: str
    modified_content: str
    diff_content: str = ""
    change_count: int = 0

    @staticmethod
    def _normalize_content(content: str) -> str:
        content = content.replace('\r\n', '\n')
        content = content.replace('\r', '\n')
        return content

    @staticmethod
    def _get_normalized_lines(content: str) -> List[str]:
        normalized = FileChangeRecord._normalize_content(content)
        lines = normalized.splitlines()
        return lines

    def calculate_diff(self) -> str:
        original_normalized = self._normalize_content(self.original_content)
        modified_normalized = self._normalize_content(self.modified_content)
        
        if original_normalized == modified_normalized:
            return ""
        
        original_lines = self._get_normalized_lines(self.original_content)
        modified_lines = self._get_normalized_lines(self.modified_content)
        
        diff = difflib.unified_diff(
            original_lines,
            modified_lines,
            fromfile="original",
            tofile="modified",
            lineterm="",
            n=3
        )
        return "\n".join(diff)

    def calculate_change_count(self) -> int:
        original_lines = self._get_normalized_lines(self.original_content)
        modified_lines = self._get_normalized_lines(self.modified_content)
        
        original_normalized = self._normalize_content(self.original_content)
        modified_normalized = self._normalize_content(self.modified_content)
        
        if original_normalized == modified_normalized:
            return 0
        
        added_count = 0
        removed_count = 0
        
        diff = difflib.unified_diff(
            original_lines,
            modified_lines,
            fromfile="original",
            tofile="modified",
            lineterm="",
            n=0
        )
        
        for line in diff:
            if line.startswith('+') and not line.startswith('+++'):
                added_count += 1
            elif line.startswith('-') and not line.startswith('---'):
                removed_count += 1
        
        return added_count + removed_count

    def __post_init__(self):
        original_normalized = self._normalize_content(self.original_content)
        modified_normalized = self._normalize_content(self.modified_content)
        
        if original_normalized == modified_normalized:
            self.diff_content = ""
            self.change_count = 0
        else:
            if not self.diff_content:
                self.diff_content = self.calculate_diff()
            if self.change_count == 0:
                self.change_count = self.calculate_change_count()


@dataclass
class HistoryRecord:
    id: str
    timestamp: str
    operation_type: str
    description: str
    file_changes: List[FileChangeRecord] = field(default_factory=list)
    is_applied: bool = True

    @property
    def total_changes(self) -> int:
        return sum(fc.change_count for fc in self.file_changes)

    @property
    def file_count(self) -> int:
        return len(self.file_changes)

    @property
    def file_names(self) -> List[str]:
        return [Path(fc.file_path).name for fc in self.file_changes]


class HistoryManager:
    _instance: Optional["HistoryManager"] = None
    _initialized: bool = False

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
            
        self._max_records: int = 20
        self._records: List[HistoryRecord] = []
        self._storage_file: Optional[Path] = None
        
        app_data_dir = Path.home() / ".ini_tool"
        app_data_dir.mkdir(exist_ok=True)
        self._storage_file = app_data_dir / "history.json"
        
        self._load_from_storage()
        self._initialized = True

    @property
    def max_records(self) -> int:
        return self._max_records

    @max_records.setter
    def max_records(self, value: int):
        if value < 1:
            value = 1
        elif value > 100:
            value = 100
        self._max_records = value
        self._trim_records()

    @property
    def records(self) -> List[HistoryRecord]:
        return self._records.copy()

    def _generate_id(self) -> str:
        timestamp = datetime.now().strftime("%Y%m%d%H%M%S%f")
        return hashlib.md5(timestamp.encode()).hexdigest()[:12]

    def _format_timestamp(self, dt: datetime) -> str:
        return dt.strftime("%Y-%m-%d %H:%M:%S")

    def _parse_timestamp(self, timestamp_str: str) -> datetime:
        return datetime.strptime(timestamp_str, "%Y-%m-%d %H:%M:%S")

    def create_record(
        self,
        operation_type: OperationType,
        description: str,
        file_changes: List[FileChangeRecord]
    ) -> Optional[HistoryRecord]:
        if not file_changes:
            return None
            
        has_changes = False
        valid_file_changes = []
        
        for fc in file_changes:
            if fc.change_count > 0 and fc.diff_content:
                has_changes = True
                valid_file_changes.append(fc)
        
        if not has_changes or not valid_file_changes:
            return None

        record = HistoryRecord(
            id=self._generate_id(),
            timestamp=self._format_timestamp(datetime.now()),
            operation_type=operation_type.value,
            description=description,
            file_changes=valid_file_changes,
            is_applied=True
        )

        self._records.insert(0, record)
        self._trim_records()
        self._save_to_storage()
        
        return record

    def _trim_records(self):
        if len(self._records) > self._max_records:
            self._records = self._records[:self._max_records]

    def get_record(self, record_id: str) -> Optional[HistoryRecord]:
        for record in self._records:
            if record.id == record_id:
                return record
        return None

    def delete_record(self, record_id: str) -> bool:
        for i, record in enumerate(self._records):
            if record.id == record_id:
                self._records.pop(i)
                self._save_to_storage()
                return True
        return False

    def clear_all_records(self):
        self._records.clear()
        self._save_to_storage()

    def apply_rollback(self, record_id: str) -> tuple[bool, str]:
        record = self.get_record(record_id)
        if not record:
            return False, "记录不存在"
        
        if not record.is_applied:
            return False, "该记录已被回退"

        success_files = []
        failed_files = []

        for file_change in record.file_changes:
            file_path = Path(file_change.file_path)
            
            try:
                if not file_path.exists():
                    failed_files.append(f"{file_path} (文件不存在)")
                    continue
                
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.write(file_change.original_content)
                
                success_files.append(str(file_path))
                
            except Exception as e:
                failed_files.append(f"{file_path} ({str(e)})")

        record.is_applied = False
        self._save_to_storage()

        if not failed_files:
            return True, f"成功回退 {len(success_files)} 个文件"
        elif success_files:
            return True, f"部分成功：回退 {len(success_files)} 个文件，失败 {len(failed_files)} 个文件"
        else:
            return False, f"回退失败：{', '.join(failed_files)}"

    def _record_to_dict(self, record: HistoryRecord) -> Dict[str, Any]:
        result = {
            "id": record.id,
            "timestamp": record.timestamp,
            "operation_type": record.operation_type,
            "description": record.description,
            "is_applied": record.is_applied,
            "file_changes": []
        }
        
        for fc in record.file_changes:
            result["file_changes"].append({
                "file_path": fc.file_path,
                "original_content": fc.original_content,
                "modified_content": fc.modified_content,
                "diff_content": fc.diff_content,
                "change_count": fc.change_count
            })
        
        return result

    def _dict_to_record(self, data: Dict[str, Any]) -> HistoryRecord:
        file_changes = []
        for fc_data in data.get("file_changes", []):
            file_changes.append(FileChangeRecord(
                file_path=fc_data["file_path"],
                original_content=fc_data["original_content"],
                modified_content=fc_data["modified_content"],
                diff_content=fc_data.get("diff_content", ""),
                change_count=fc_data.get("change_count", 0)
            ))
        
        return HistoryRecord(
            id=data["id"],
            timestamp=data["timestamp"],
            operation_type=data["operation_type"],
            description=data.get("description", ""),
            file_changes=file_changes,
            is_applied=data.get("is_applied", True)
        )

    def _save_to_storage(self):
        if not self._storage_file:
            return
            
        try:
            data = {
                "max_records": self._max_records,
                "records": [self._record_to_dict(r) for r in self._records]
            }
            
            with open(self._storage_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
                
        except Exception:
            pass

    def _load_from_storage(self):
        if not self._storage_file or not self._storage_file.exists():
            return
            
        try:
            with open(self._storage_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            self._max_records = data.get("max_records", 20)
            
            self._records = []
            for record_data in data.get("records", []):
                try:
                    record = self._dict_to_record(record_data)
                    self._records.append(record)
                except Exception:
                    pass
                    
        except Exception:
            pass
