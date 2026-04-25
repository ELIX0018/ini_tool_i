from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTableWidget, QTableWidgetItem, QHeaderView, QLineEdit,
    QMessageBox, QFileDialog, QWidget
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont
from typing import Dict, Optional
import copy

from core import PathMappingManager


class PathMappingDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._path_mapping_manager = PathMappingManager()
        self._original_mappings: Dict[str, str] = {}
        self._setup_ui()
        self._load_mappings()

    def _setup_ui(self):
        self.setWindowTitle("路径映射配置")
        self.setMinimumSize(600, 400)
        self.resize(650, 450)

        main_layout = QVBoxLayout(self)
        main_layout.setSpacing(15)
        main_layout.setContentsMargins(20, 20, 20, 20)

        info_label = QLabel("配置路径映射规则（源路径 -> 目标路径），用于自动替换配置中的路径：")
        info_label.setFont(QFont("Microsoft YaHei", 10))
        info_label.setWordWrap(True)
        main_layout.addWidget(info_label)

        self.table_widget = QTableWidget()
        self.table_widget.setColumnCount(3)
        self.table_widget.setHorizontalHeaderLabels(["源路径", "目标路径", "操作"])
        self.table_widget.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.table_widget.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.table_widget.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Fixed)
        self.table_widget.horizontalHeader().resizeSection(2, 80)
        self.table_widget.verticalHeader().setDefaultSectionSize(35)
        self.table_widget.setMinimumHeight(250)
        main_layout.addWidget(self.table_widget)

        add_layout = QHBoxLayout()
        add_layout.setSpacing(10)

        self.source_edit = QLineEdit()
        self.source_edit.setPlaceholderText("源路径（如：${DATA}）")
        self.source_edit.setMinimumHeight(32)
        add_layout.addWidget(self.source_edit)

        arrow_label = QLabel("→")
        arrow_label.setFont(QFont("Microsoft YaHei", 12))
        add_layout.addWidget(arrow_label)

        self.target_edit = QLineEdit()
        self.target_edit.setPlaceholderText("目标路径")
        self.target_edit.setMinimumHeight(32)
        add_layout.addWidget(self.target_edit)

        self.browse_btn = QPushButton("浏览...")
        self.browse_btn.setMinimumHeight(32)
        self.browse_btn.clicked.connect(self._browse_target_path)
        add_layout.addWidget(self.browse_btn)

        self.add_btn = QPushButton("添加")
        self.add_btn.setMinimumHeight(32)
        self.add_btn.setMinimumWidth(80)
        self.add_btn.clicked.connect(self._add_mapping)
        add_layout.addWidget(self.add_btn)

        main_layout.addLayout(add_layout)

        button_layout = QHBoxLayout()
        button_layout.addStretch()

        self.reset_btn = QPushButton("重置")
        self.reset_btn.setMinimumHeight(35)
        self.reset_btn.setMinimumWidth(80)
        self.reset_btn.clicked.connect(self._reset_mappings)
        button_layout.addWidget(self.reset_btn)

        self.save_btn = QPushButton("保存")
        self.save_btn.setMinimumHeight(35)
        self.save_btn.setMinimumWidth(80)
        self.save_btn.setDefault(True)
        self.save_btn.clicked.connect(self._save_mappings)
        button_layout.addWidget(self.save_btn)

        self.cancel_btn = QPushButton("取消")
        self.cancel_btn.setMinimumHeight(35)
        self.cancel_btn.setMinimumWidth(80)
        self.cancel_btn.clicked.connect(self.reject)
        button_layout.addWidget(self.cancel_btn)

        main_layout.addLayout(button_layout)

    def _load_mappings(self):
        self._original_mappings = self._path_mapping_manager.get_mappings()
        self._refresh_table(self._original_mappings)

    def _refresh_table(self, mappings: Dict[str, str]):
        self.table_widget.blockSignals(True)
        self.table_widget.clearContents()
        self.table_widget.setRowCount(len(mappings))

        for row, (source, target) in enumerate(sorted(mappings.items())):
            source_item = QTableWidgetItem(source)
            source_item.setData(Qt.ItemDataRole.UserRole, source)
            self.table_widget.setItem(row, 0, source_item)

            target_item = QTableWidgetItem(target)
            self.table_widget.setItem(row, 1, target_item)

            delete_btn = QPushButton("删除")
            delete_btn.setProperty("source", source)
            delete_btn.clicked.connect(lambda checked, s=source: self._delete_mapping(s))
            self.table_widget.setCellWidget(row, 2, delete_btn)

        self.table_widget.blockSignals(False)

    def _get_current_mappings(self) -> Dict[str, str]:
        mappings = {}
        for row in range(self.table_widget.rowCount()):
            source_item = self.table_widget.item(row, 0)
            target_item = self.table_widget.item(row, 1)
            if source_item and target_item:
                source = source_item.text()
                target = target_item.text()
                if source and target:
                    mappings[source] = target
        return mappings

    def _browse_target_path(self):
        dir_path = QFileDialog.getExistingDirectory(
            self,
            "选择目标路径",
            "",
            QFileDialog.Option.ShowDirsOnly
        )
        if dir_path:
            self.target_edit.setText(dir_path)

    def _add_mapping(self):
        source = self.source_edit.text().strip()
        target = self.target_edit.text().strip()

        if not source or not target:
            QMessageBox.warning(
                self,
                "输入错误",
                "源路径和目标路径都不能为空",
                QMessageBox.StandardButton.Ok
            )
            return

        current_mappings = self._get_current_mappings()
        current_mappings[source] = target
        self._refresh_table(current_mappings)

        self.source_edit.clear()
        self.target_edit.clear()

    def _delete_mapping(self, source: str):
        current_mappings = self._get_current_mappings()
        if source in current_mappings:
            del current_mappings[source]
            self._refresh_table(current_mappings)

    def _reset_mappings(self):
        reply = QMessageBox.question(
            self,
            "确认重置",
            "确定要重置为原始配置吗？所有未保存的修改将丢失。",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )

        if reply == QMessageBox.StandardButton.Yes:
            self._refresh_table(self._original_mappings)

    def _save_mappings(self):
        current_mappings = self._get_current_mappings()
        self._path_mapping_manager.set_mappings(current_mappings)
        QMessageBox.information(
            self,
            "保存成功",
            "路径映射配置已保存",
            QMessageBox.StandardButton.Ok
        )
        self.accept()
