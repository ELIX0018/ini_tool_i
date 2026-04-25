from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QComboBox,
    QTableWidget, QTableWidgetItem, QPushButton, QHeaderView,
    QMessageBox, QSplitter, QFrame, QLineEdit
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFont, QColor
from typing import Dict, Optional
from pathlib import Path
import copy

from core import PathMappingManager
from gui.state import GlobalState


class PathEditComboBox(QComboBox):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setEditable(True)
        self.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        self._original_text = ""
        self._file_items = []

    def setPath(self, path: str):
        self._original_text = path
        self.setCurrentText(path)

    def getPath(self) -> str:
        return self.currentText()

    def populateFiles(self, files: list, current_path: str):
        self._file_items = files
        self.blockSignals(True)
        self.clear()
        self.addItem(current_path)
        for file in files:
            self.addItem(str(file))
        self.setCurrentIndex(0)
        self.blockSignals(False)


class ConfigEditorWidget(QWidget):
    data_changed = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._data: Dict[str, Dict[str, str]] = {}
        self._original_data: Dict[str, Dict[str, str]] = {}
        self._modified_sections: set = set()
        self._path_mapping_manager = PathMappingManager()
        self._setup_ui()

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
            self.section_combo.addItems(sections)
        
        self.section_combo.blockSignals(False)

    def _is_path_value(self, value: str) -> bool:
        return self._path_mapping_manager.is_path(value)

    def _get_available_files(self, path: str) -> list:
        root_dir = GlobalState.root_directory
        files = self._path_mapping_manager.list_files_in_directory(path, root_dir)
        return files

    def _convert_to_relative_path(self, absolute_path: str) -> str:
        root_dir = GlobalState.root_directory
        return self._path_mapping_manager.reverse_mapping(absolute_path, root_dir)

    def _on_section_changed(self, section_name: str):
        if not section_name or section_name not in self._data:
            self.table_widget.clearContents()
            self.table_widget.setRowCount(0)
            return

        self.table_widget.blockSignals(True)
        self.table_widget.clearContents()
        
        key_values = self._data.get(section_name, {})
        self.table_widget.setRowCount(len(key_values))

        for row, (key, value) in enumerate(sorted(key_values.items())):
            key_item = QTableWidgetItem(key)
            key_item.setFlags(key_item.flags() & ~Qt.ItemFlag.ItemIsEditable)
            key_item.setData(Qt.ItemDataRole.UserRole, (section_name, key))
            key_item.setForeground(QColor("#808080"))
            self.table_widget.setItem(row, 0, key_item)

            if self._is_path_value(value):
                path_combo = PathEditComboBox()
                path_combo.setPath(value)
                path_combo.setProperty("section", section_name)
                path_combo.setProperty("key", key)
                
                available_files = self._get_available_files(value)
                path_combo.populateFiles(available_files, value)
                
                path_combo.currentTextChanged.connect(
                    lambda text, s=section_name, k=key: self._on_path_combo_changed(s, k, text)
                )
                path_combo.lineEdit().editingFinished.connect(
                    lambda s=section_name, k=key, combo=path_combo: self._on_path_edit_finished(s, k, combo)
                )
                
                self.table_widget.setCellWidget(row, 1, path_combo)
            else:
                line_edit = QLineEdit(value)
                line_edit.setProperty("section", section_name)
                line_edit.setProperty("key", key)
                line_edit.textChanged.connect(
                    lambda text, s=section_name, k=key: self._on_line_edit_changed(s, k, text)
                )
                self.table_widget.setCellWidget(row, 1, line_edit)

        self.table_widget.blockSignals(False)

    def _on_path_combo_changed(self, section: str, key: str, new_value: str):
        if section in self._data and key in self._data[section]:
            old_value = self._data[section][key]
            if old_value != new_value:
                relative_path = self._convert_to_relative_path(new_value)
                self._data[section][key] = relative_path
                self._modified_sections.add(section)
                self.data_changed.emit()

    def _on_path_edit_finished(self, section: str, key: str, combo: PathEditComboBox):
        new_value = combo.getPath()
        if section in self._data and key in self._data[section]:
            old_value = self._data[section][key]
            if old_value != new_value:
                relative_path = self._convert_to_relative_path(new_value)
                self._data[section][key] = relative_path
                combo.blockSignals(True)
                combo.setCurrentText(relative_path)
                combo.blockSignals(False)
                self._modified_sections.add(section)
                self.data_changed.emit()

    def _on_line_edit_changed(self, section: str, key: str, new_value: str):
        if section in self._data and key in self._data[section]:
            old_value = self._data[section][key]
            if old_value != new_value:
                self._data[section][key] = new_value
                self._modified_sections.add(section)
                self.data_changed.emit()

    def _reset_current_section(self):
        current_section = self.section_combo.currentText()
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
