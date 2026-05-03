from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QComboBox,
    QTableWidget, QTableWidgetItem, QPushButton, QHeaderView,
    QMessageBox, QSplitter, QFrame, QLineEdit
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFont, QColor
from typing import Dict, Optional, Tuple
from pathlib import Path
import copy
import sys

from core import PathMappingManager
from gui.state import GlobalState


def _log(message: str):
    if sys.stdout is not None:
        try:
            print(f"[ConfigEditor] {message}", flush=True)
        except (AttributeError, IOError):
            pass
    if sys.stdout is not None:
        try:
            sys.stdout.flush()
        except (AttributeError, IOError):
            pass


class PathEditComboBox(QComboBox):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setEditable(True)
        self.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        self._original_relative_path = ""
        self._absolute_to_relative: Dict[str, str] = {}

    def setPath(self, path: str):
        self._original_relative_path = path
        self.setCurrentText(path)

    def getPath(self) -> str:
        return self.currentText()

    def populateFiles(self, files: list, current_relative_path: str, 
                       path_mapping_manager: PathMappingManager, 
                       root_directory: Optional[str] = None):
        _log(f"[PathEditComboBox] populateFiles 开始")
        _log(f"[PathEditComboBox] 当前相对路径: '{current_relative_path}'")
        _log(f"[PathEditComboBox] 找到的文件数量: {len(files)}")
        
        self._absolute_to_relative = {}
        self.blockSignals(True)
        self.clear()
        
        self.addItem(current_relative_path)
        self._absolute_to_relative[current_relative_path] = current_relative_path
        _log(f"[PathEditComboBox] 添加当前路径: '{current_relative_path}'")
        
        for file in files:
            absolute_path = str(file)
            relative_path = path_mapping_manager.reverse_mapping(absolute_path, root_directory)
            
            if relative_path != current_relative_path:
                self.addItem(relative_path)
                self._absolute_to_relative[absolute_path] = relative_path
                _log(f"[PathEditComboBox] 添加文件: 绝对路径='{absolute_path}' -> 相对路径='{relative_path}'")
        
        self.setCurrentIndex(0)
        self.blockSignals(False)
        _log(f"[PathEditComboBox] populateFiles 完成，共添加 {self.count()} 个选项")


class ConfigEditorWidget(QWidget):
    data_changed = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._data: Dict[str, Dict[str, str]] = {}
        self._original_data: Dict[str, Dict[str, str]] = {}
        self._modified_sections: set = set()
        self._path_mapping_manager = PathMappingManager()
        self._setup_ui()
        _log("ConfigEditorWidget 初始化完成")

    def _setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setSpacing(10)
        main_layout.setContentsMargins(20, 20, 20, 20)

        selection_frame = QFrame()
        selection_frame.setFrameStyle(QFrame.Shape.StyledPanel)
        selection_layout = QVBoxLayout(selection_frame)
        selection_layout.setSpacing(10)
        selection_layout.setContentsMargins(15, 15, 15, 15)

        section_label = QLabel("选择Option:")
        section_label.setFont(QFont("Microsoft YaHei", 10, QFont.Weight.Bold))
        selection_layout.addWidget(section_label)

        self.section_combo = QComboBox()
        self.section_combo.setMinimumHeight(35)
        self.section_combo.currentTextChanged.connect(self._on_section_changed)
        selection_layout.addWidget(self.section_combo)

        main_layout.addWidget(selection_frame)

        editor_frame = QFrame()
        editor_frame.setFrameStyle(QFrame.Shape.StyledPanel)
        editor_layout = QVBoxLayout(editor_frame)
        editor_layout.setSpacing(10)
        editor_layout.setContentsMargins(15, 15, 15, 15)

        kv_label = QLabel("键值对:")
        kv_label.setFont(QFont("Microsoft YaHei", 10, QFont.Weight.Bold))
        editor_layout.addWidget(kv_label)

        self.table_widget = QTableWidget()
        self.table_widget.setColumnCount(2)
        self.table_widget.setHorizontalHeaderLabels(["Key", "Value"])
        self.table_widget.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.table_widget.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.table_widget.verticalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        self.table_widget.setMinimumHeight(300)
        editor_layout.addWidget(self.table_widget)

        main_layout.addWidget(editor_frame)

        button_layout = QHBoxLayout()
        button_layout.addStretch()

        self.reset_btn = QPushButton("重置当前Section")
        self.reset_btn.setMinimumHeight(35)
        self.reset_btn.setMinimumWidth(120)
        self.reset_btn.clicked.connect(self._reset_current_section)
        button_layout.addWidget(self.reset_btn)

        main_layout.addLayout(button_layout)
        main_layout.addStretch()

    def set_data(self, data: Dict[str, Dict[str, str]]):
        _log(f"[set_data] 设置新数据，包含 {len(data)} 个 section")
        self._original_data = copy.deepcopy(data)
        self._data = copy.deepcopy(data)
        self._modified_sections.clear()
        self._populate_sections()
        self.table_widget.clearContents()
        self.table_widget.setRowCount(0)

    def get_modified_data(self) -> Dict[str, Dict[str, str]]:
        return self._data.copy()

    def _populate_sections(self):
        self.section_combo.blockSignals(True)
        self.section_combo.clear()
        
        if self._data:
            sections = sorted(self._data.keys())
            _log(f"[_populate_sections] 发现 {len(sections)} 个 section: {sections}")
            self.section_combo.addItems(sections)
        
        self.section_combo.blockSignals(False)

    def _is_path_value(self, value: str) -> bool:
        result = self._path_mapping_manager.is_path(value)
        return result

    def _get_available_files(self, path: str) -> Tuple[list, str]:
        _log(f"[_get_available_files] ========================================")
        _log(f"[_get_available_files] 输入路径: '{path}'")
        
        root_dir = GlobalState.root_directory
        _log(f"[_get_available_files] 根目录: '{root_dir}'")
        
        mappings = self._path_mapping_manager.get_mappings()
        _log(f"[_get_available_files] 当前映射规则: {mappings}")
        
        files = self._path_mapping_manager.list_files_in_directory(path, root_dir)
        
        return files, root_dir

    def _convert_to_relative_path(self, absolute_path: str) -> str:
        _log(f"[_convert_to_relative_path] 输入: '{absolute_path}'")
        root_dir = GlobalState.root_directory
        result = self._path_mapping_manager.reverse_mapping(absolute_path, root_dir)
        _log(f"[_convert_to_relative_path] 输出: '{result}'")
        return result

    def _on_section_changed(self, section_name: str):
        _log(f"[_on_section_changed] ========================================")
        _log(f"[_on_section_changed] 切换到 section: '{section_name}'")
        
        if not section_name or section_name not in self._data:
            _log(f"[_on_section_changed] section 不存在或为空，清空表格")
            self.table_widget.clearContents()
            self.table_widget.setRowCount(0)
            return

        self.table_widget.blockSignals(True)
        self.table_widget.clearContents()
        
        key_values = self._data.get(section_name, {})
        self.table_widget.setRowCount(len(key_values))
        _log(f"[_on_section_changed] section '{section_name}' 包含 {len(key_values)} 个键值对")

        for row, (key, value) in enumerate(sorted(key_values.items())):
            key_item = QTableWidgetItem(key)
            key_item.setFlags(key_item.flags() & ~Qt.ItemFlag.ItemIsEditable)
            key_item.setData(Qt.ItemDataRole.UserRole, (section_name, key))
            key_item.setForeground(QColor("#808080"))
            self.table_widget.setItem(row, 0, key_item)

            is_path = self._is_path_value(value)
            _log(f"[_on_section_changed] 检查 key='{key}', value='{value}', is_path={is_path}")

            if is_path:
                _log(f"[_on_section_changed] 检测到路径值，创建路径选择下拉框")
                path_combo = PathEditComboBox()
                path_combo.setPath(value)
                path_combo.setProperty("section", section_name)
                path_combo.setProperty("key", key)
                
                available_files, root_dir = self._get_available_files(value)
                path_combo.populateFiles(available_files, value, self._path_mapping_manager, root_dir)
                
                path_combo.currentTextChanged.connect(
                    lambda text, s=section_name, k=key: self._on_path_combo_changed(s, k, text)
                )
                path_combo.lineEdit().editingFinished.connect(
                    lambda s=section_name, k=key, combo=path_combo: self._on_path_edit_finished(s, k, combo)
                )
                
                self.table_widget.setCellWidget(row, 1, path_combo)
            else:
                _log(f"[_on_section_changed] 非路径值，创建普通文本框")
                line_edit = QLineEdit(value)
                line_edit.setProperty("section", section_name)
                line_edit.setProperty("key", key)
                line_edit.textChanged.connect(
                    lambda text, s=section_name, k=key: self._on_line_edit_changed(s, k, text)
                )
                self.table_widget.setCellWidget(row, 1, line_edit)

        self.table_widget.blockSignals(False)
        _log(f"[_on_section_changed] 完成 section '{section_name}' 的渲染")

    def _on_path_combo_changed(self, section: str, key: str, new_value: str):
        _log(f"[_on_path_combo_changed] ========================================")
        _log(f"[_on_path_combo_changed] section='{section}', key='{key}', 新值='{new_value}'")
        
        if section in self._data and key in self._data[section]:
            old_value = self._data[section][key]
            _log(f"[_on_path_combo_changed] 旧值='{old_value}'")
            
            if old_value != new_value:
                _log(f"[_on_path_combo_changed] 值已更改，更新数据")
                self._data[section][key] = new_value
                self._modified_sections.add(section)
                self.data_changed.emit()
                _log(f"[_on_path_combo_changed] 数据已更新，标记为已修改")
            else:
                _log(f"[_on_path_combo_changed] 值未更改，跳过")

    def _on_path_edit_finished(self, section: str, key: str, combo: PathEditComboBox):
        _log(f"[_on_path_edit_finished] ========================================")
        
        new_value = combo.getPath()
        _log(f"[_on_path_edit_finished] section='{section}', key='{key}', 新值='{new_value}'")
        
        if section in self._data and key in self._data[section]:
            old_value = self._data[section][key]
            _log(f"[_on_path_edit_finished] 旧值='{old_value}'")
            
            if old_value != new_value:
                _log(f"[_on_path_edit_finished] 值已更改，更新数据")
                self._data[section][key] = new_value
                self._modified_sections.add(section)
                self.data_changed.emit()
                _log(f"[_on_path_edit_finished] 数据已更新")
            else:
                _log(f"[_on_path_edit_finished] 值未更改，跳过")

    def _on_line_edit_changed(self, section: str, key: str, new_value: str):
        if section in self._data and key in self._data[section]:
            old_value = self._data[section][key]
            if old_value != new_value:
                self._data[section][key] = new_value
                self._modified_sections.add(section)
                self.data_changed.emit()

    def _reset_current_section(self):
        current_section = self.section_combo.currentText()
        _log(f"[_reset_current_section] 重置 section: '{current_section}'")
        
        if not current_section:
            return

        reply = QMessageBox.question(
            self,
            "确认重置",
            f"确定要重置 \"{current_section}\" 的所有修改吗？",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )

        if reply == QMessageBox.StandardButton.Yes:
            if current_section in self._original_data:
                self._data[current_section] = copy.deepcopy(self._original_data[current_section])
            
            if current_section in self._modified_sections:
                self._modified_sections.remove(current_section)
            
            self._on_section_changed(current_section)
            QMessageBox.information(self, "重置成功", f"\"{current_section}\" 已重置为原始值")

    def get_modified_sections(self) -> set:
        return self._modified_sections.copy()

    def clear_modified_flags(self):
        self._modified_sections.clear()
