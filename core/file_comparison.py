import hashlib
import os
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass, field


@dataclass
class FileComparisonResult:
    file_name: str
    left_path: Optional[str] = None
    right_path: Optional[str] = None
    left_md5: Optional[str] = None
    right_md5: Optional[str] = None
    is_different: bool = False
    is_only_in_left: bool = False
    is_only_in_right: bool = False


@dataclass
class LineComparisonResult:
    line_number: int
    left_content: str = ""
    right_content: str = ""
    is_different: bool = False
    left_differences: List[Tuple[int, int]] = field(default_factory=list)
    right_differences: List[Tuple[int, int]] = field(default_factory=list)


class FileComparison:
    @staticmethod
    def calculate_md5(file_path: str, chunk_size: int = 8192) -> str:
        md5_hash = hashlib.md5()
        with open(file_path, 'rb') as f:
            for chunk in iter(lambda: f.read(chunk_size), b''):
                md5_hash.update(chunk)
        return md5_hash.hexdigest()

    @staticmethod
    def compare_files_by_md5(file1_path: str, file2_path: str) -> bool:
        md5_1 = FileComparison.calculate_md5(file1_path)
        md5_2 = FileComparison.calculate_md5(file2_path)
        return md5_1 == md5_2

    @staticmethod
    def get_files_in_directory(dir_path: str) -> Dict[str, str]:
        dir_path_obj = Path(dir_path)
        files_dict: Dict[str, str] = {}
        
        if not dir_path_obj.exists() or not dir_path_obj.is_dir():
            return files_dict
        
        for item in dir_path_obj.iterdir():
            if item.is_file():
                files_dict[item.name] = str(item)
        
        return files_dict

    @staticmethod
    def compare_directories(
        dir1_path: str, 
        dir2_path: str
    ) -> List[FileComparisonResult]:
        dir1_files = FileComparison.get_files_in_directory(dir1_path)
        dir2_files = FileComparison.get_files_in_directory(dir2_path)
        
        results: List[FileComparisonResult] = []
        
        all_file_names = set(dir1_files.keys()).union(set(dir2_files.keys()))
        
        for file_name in sorted(all_file_names):
            result = FileComparisonResult(file_name=file_name)
            
            in_left = file_name in dir1_files
            in_right = file_name in dir2_files
            
            result.is_only_in_left = in_left and not in_right
            result.is_only_in_right = in_right and not in_left
            
            if in_left:
                result.left_path = dir1_files[file_name]
                result.left_md5 = FileComparison.calculate_md5(result.left_path)
            
            if in_right:
                result.right_path = dir2_files[file_name]
                result.right_md5 = FileComparison.calculate_md5(result.right_path)
            
            if in_left and in_right:
                result.is_different = result.left_md5 != result.right_md5
            elif in_left or in_right:
                result.is_different = True
            
            results.append(result)
        
        return results

    @staticmethod
    def read_file_lines(file_path: str) -> List[str]:
        with open(file_path, 'r', encoding='utf-8', errors='replace') as f:
            return f.read().splitlines()

    @staticmethod
    def compare_file_contents(
        file1_path: str,
        file2_path: str
    ) -> Tuple[List[LineComparisonResult], List[str], List[str]]:
        lines1 = FileComparison.read_file_lines(file1_path)
        lines2 = FileComparison.read_file_lines(file2_path)
        
        max_lines = max(len(lines1), len(lines2))
        results: List[LineComparisonResult] = []
        
        for line_num in range(max_lines):
            result = LineComparisonResult(line_number=line_num + 1)
            
            line1 = lines1[line_num] if line_num < len(lines1) else ""
            line2 = lines2[line_num] if line_num < len(lines2) else ""
            
            result.left_content = line1
            result.right_content = line2
            result.is_different = line1 != line2
            
            if line1 != line2:
                result.left_differences = FileComparison._find_differences(line1, line2)
                result.right_differences = FileComparison._find_differences(line2, line1)
            
            results.append(result)
        
        return results, lines1, lines2

    @staticmethod
    def _find_differences(text1: str, text2: str) -> List[Tuple[int, int]]:
        if not text1:
            return []
        
        if not text2:
            return [(0, len(text1))]
        
        differences: List[Tuple[int, int]] = []
        min_len = min(len(text1), len(text2))
        
        in_diff = False
        diff_start = 0
        
        for i in range(min_len):
            if text1[i] != text2[i]:
                if not in_diff:
                    in_diff = True
                    diff_start = i
            else:
                if in_diff:
                    differences.append((diff_start, i - diff_start))
                    in_diff = False
        
        if in_diff:
            differences.append((diff_start, min_len - diff_start))
        
        if len(text1) > len(text2):
            if in_diff:
                last_diff = differences[-1]
                differences[-1] = (last_diff[0], len(text1) - last_diff[0])
            else:
                differences.append((min_len, len(text1) - min_len))
        
        return differences

    @staticmethod
    def compare_two_texts(
        text1: str,
        text2: str
    ) -> List[LineComparisonResult]:
        lines1 = text1.splitlines()
        lines2 = text2.splitlines()
        
        max_lines = max(len(lines1), len(lines2))
        results: List[LineComparisonResult] = []
        
        for line_num in range(max_lines):
            result = LineComparisonResult(line_number=line_num + 1)
            
            line1 = lines1[line_num] if line_num < len(lines1) else ""
            line2 = lines2[line_num] if line_num < len(lines2) else ""
            
            result.left_content = line1
            result.right_content = line2
            result.is_different = line1 != line2
            
            if line1 != line2:
                result.left_differences = FileComparison._find_differences(line1, line2)
                result.right_differences = FileComparison._find_differences(line2, line1)
            
            results.append(result)
        
        return results
