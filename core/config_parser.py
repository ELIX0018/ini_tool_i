import re
import json
import configparser
from pathlib import Path
from typing import Dict, Any, Optional


class ConfigParser:
    @staticmethod
    def detect_file_type(file_path: str) -> str:
        ext = Path(file_path).suffix.lower()
        if ext == '.ini':
            return 'ini'
        elif ext == '.json':
            return 'json'
        else:
            raise ValueError(f"不支持的文件类型: {ext}")

    @staticmethod
    def parse_ini_special_format(content: str) -> Dict[str, Dict[str, str]]:
        result = {}
        current_section = None
        
        lines = content.split('\n')
        for line in lines:
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            
            section_match = re.match(r'\[([^\]]+)\](.*)', line)
            if section_match:
                current_section = section_match.group(1).strip()
                if current_section not in result:
                    result[current_section] = {}
                
                rest = section_match.group(2).strip()
                if rest:
                    key_value_pairs = ConfigParser._parse_key_value_pairs(rest)
                    result[current_section].update(key_value_pairs)
            elif current_section:
                key_value_pairs = ConfigParser._parse_key_value_pairs(line)
                result[current_section].update(key_value_pairs)
        
        return result

    @staticmethod
    def _parse_key_value_pairs(text: str) -> Dict[str, str]:
        result = {}
        pairs = re.split(r';\s*', text.strip())
        
        for pair in pairs:
            pair = pair.strip()
            if not pair:
                continue
            
            key_value_match = re.match(r'([^=]+)\s*=\s*["\']?([^"\';]+)["\']?', pair)
            if key_value_match:
                key = key_value_match.group(1).strip()
                value = key_value_match.group(2).strip()
                result[key] = value
        
        return result

    @staticmethod
    def parse_standard_ini(file_path: str) -> Dict[str, Dict[str, str]]:
        config = configparser.ConfigParser()
        config.optionxform = str
        config.read(file_path, encoding='utf-8')
        
        result = {}
        for section in config.sections():
            result[section] = dict(config.items(section))
        return result

    @staticmethod
    def parse_json(file_path: str) -> Dict[str, Dict[str, str]]:
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        result = {}
        for section, items in data.items():
            if isinstance(items, dict):
                result[section] = {str(k): str(v) for k, v in items.items()}
            else:
                result[section] = {"value": str(items)}
        return result

    @classmethod
    def parse_file(cls, file_path: str) -> Dict[str, Dict[str, str]]:
        file_type = cls.detect_file_type(file_path)
        
        if file_type == 'json':
            return cls.parse_json(file_path)
        
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        has_special_format = re.search(r'\[[^\]]+\]\s*[^=]+\s*=', content)
        
        if has_special_format:
            return cls.parse_ini_special_format(content)
        else:
            return cls.parse_standard_ini(file_path)

    @staticmethod
    def save_ini_special_format(file_path: str, data: Dict[str, Dict[str, str]]) -> None:
        lines = []
        for section, items in data.items():
            if items:
                key_values = []
                for key, value in items.items():
                    if '"' in value:
                        key_values.append(f'{key}=\'{value}\'')
                    else:
                        key_values.append(f'{key}="{value}"')
                line = f'[{section}]{";".join(key_values)};'
            else:
                line = f'[{section}]'
            lines.append(line)
        
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write('\n'.join(lines) + '\n')

    @staticmethod
    def save_standard_ini(file_path: str, data: Dict[str, Dict[str, str]]) -> None:
        config = configparser.ConfigParser()
        config.optionxform = str
        
        for section, items in data.items():
            config[section] = items
        
        with open(file_path, 'w', encoding='utf-8') as f:
            config.write(f)

    @staticmethod
    def save_json(file_path: str, data: Dict[str, Dict[str, str]]) -> None:
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    @classmethod
    def save_file(cls, file_path: str, data: Dict[str, Dict[str, str]], is_special_format: bool = False) -> None:
        file_type = cls.detect_file_type(file_path)
        
        if file_type == 'json':
            cls.save_json(file_path, data)
        else:
            if is_special_format:
                cls.save_ini_special_format(file_path, data)
            else:
                cls.save_standard_ini(file_path, data)


class ConfigManager:
    def __init__(self):
        self._current_file: Optional[str] = None
        self._data: Dict[str, Dict[str, str]] = {}
        self._is_special_format: bool = False

    @property
    def current_file(self) -> Optional[str]:
        return self._current_file

    @property
    def sections(self) -> list:
        return list(self._data.keys())

    def get_section(self, section: str) -> Dict[str, str]:
        return self._data.get(section, {})

    def get_all_data(self) -> Dict[str, Dict[str, str]]:
        return self._data.copy()

    def load_file(self, file_path: str) -> None:
        self._current_file = file_path
        self._data = ConfigParser.parse_file(file_path)
        
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        self._is_special_format = bool(re.search(r'\[[^\]]+\]\s*[^=]+\s*=', content))

    def update_value(self, section: str, key: str, value: str) -> None:
        if section not in self._data:
            self._data[section] = {}
        self._data[section][key] = value

    def save_changes(self) -> None:
        if not self._current_file:
            raise ValueError("没有加载任何文件")
        
        ConfigParser.save_file(
            self._current_file,
            self._data,
            self._is_special_format
        )

    def close(self) -> None:
        self._current_file = None
        self._data = {}
        self._is_special_format = False
