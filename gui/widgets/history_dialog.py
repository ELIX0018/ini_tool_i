from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QTableWidget, QTableWidgetItem,
    QHeaderView, QMessageBox, QFrame, QSpinBox,
    QWidget, QCheckBox
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFont, QColor
from typing import Optional, List
from pathlib import Path

from core import HistoryManager, HistoryRecord, OperationType


class HistoryDialog(QDialog):
    history_updated = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._history_manager = HistoryManager()
        self._setup_ui()
        self._refresh_history()

    def _setup_ui(self):
        self.setWindowTitle("修改历史")
        self.setMinimumSize(900, 600)
        self.resize(1100, 700)

        main_layout = QVBoxLayout(self)
        main_layout.setSpacing(10)
        main_layout.setContentsMargins(20, 20, 20, 20)

        toolbar_frame = QFrame()
        toolbar_layout = QHBoxLayout(toolbar_frame)
        toolbar_layout.setContentsMargins(0, 0, 0, 0)

        title_label = QLabel("修改历史记录")
        title_label.setFont(QFont("Microsoft YaHei", 12, QFont.Weight.Bold))
        toolbar_layout.addWidget(title_label)

        toolbar_layout.addStretch()

        settings_frame = QFrame()
        settings_layout = QHBoxLayout(settings_frame)
        settings_layout.setContentsMargins(0, 0, 0, 0)
        settings_layout.setSpacing(10)

        max_records_label = QLabel("保留记录数:")
        max_records_label.setStyleSheet("color: #666666;")
        settings_layout.addWidget(max_records_label)

        self._max_records_spin = QSpinBox()
        self._max_records_spin.setRange(1, 100)
        self._max_records_spin.setValue(self._history_manager.max_records)
        self._max_records_spin.setMinimumWidth(60)
        self._max_records_spin.setToolTip("设置保留的历史记录数量 (1-100)")
        self._max_records_spin.valueChanged.connect(self._on_max_records_changed)
        settings_layout.addWidget(self._max_records_spin)

        self._refresh_btn = QPushButton("刷新")
        self._refresh_btn.setMinimumSize(70, 28)
        self._refresh_btn.setStyleSheet("""
            QPushButton {
                background-color: #2196F3;
                color: white;
                border-radius: 4px;
                padding: 5px 10px;
            }
            QPushButton:hover {
                background-color: #1976D2;
            }
        """)
        self._refresh_btn.clicked.connect(self._refresh_history)
        settings_layout.addWidget(self._refresh_btn)

        self._clear_all_btn = QPushButton("清空所有")
        self._clear_all_btn.setMinimumSize(70, 28)
        self._clear_all_btn.setStyleSheet("""
            QPushButton {
                background-color: #f44336;
                color: white;
                border-radius: 4px;
                padding: 5px 10px;
            }
            QPushButton:hover {
                background-color: #d32f2f;
            }
        """)
        self._clear_all_btn.clicked.connect(self._on_clear_all_clicked)
        settings_layout.addWidget(self._clear_all_btn)

        toolbar_layout.addWidget(settings_frame)

        main_layout.addWidget(toolbar_frame)

        table_frame = QFrame()
        table_frame.setFrameStyle(QFrame.Shape.StyledPanel)
        table_layout = QVBoxLayout(table_frame)
        table_layout.setContentsMargins(10, 10, 10, 10)

        self._history_table = QTableWidget()
        self._history_table.setColumnCount(6)
        self._history_table.setHorizontalHeaderLabels([
            "时间", "文件名", "操作类型", "修改行数", "状态", "操作"
        ])
        
        header = self._history_table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(5, QHeaderView.ResizeMode.ResizeToContents)

        self._history_table.setStyleSheet("""
            QTableWidget {
                background-color: #ffffff;
                border: 1px solid #cccccc;
                border-radius: 4px;
                gridline-color: #e0e0e0;
            }
            QTableWidget::item {
                padding: 8px;
            }
            QHeaderView::section {
                background-color: #f5f5f5;
                padding: 8px;
                border: none;
                border-bottom: 2px solid #cccccc;
                font-weight: bold;
            }
            QTableWidget::item:selected {
                background-color: #e3f2fd;
                color: #333333;
            }
        """)
        
        self._history_table.setAlternatingRowColors(True)
        self._history_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self._history_table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self._history_table.verticalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        self._history_table.verticalHeader().setVisible(False)

        table_layout.addWidget(self._history_table)

        main_layout.addWidget(table_frame, 1)

        self._empty_label = QLabel("暂无修改记录")
        self._empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._empty_label.setStyleSheet("color: #999999; font-size: 14px;")
        self._empty_label.hide()
        table_layout.addWidget(self._empty_label)

        button_layout = QHBoxLayout()
        button_layout.addStretch()

        self._close_btn = QPushButton("关闭")
        self._close_btn.setMinimumSize(100, 35)
        self._close_btn.setStyleSheet("""
            QPushButton {
                background-color: #f5f5f5;
                color: #333333;
                border-radius: 4px;
                padding: 8px 16px;
                border: 1px solid #cccccc;
            }
            QPushButton:hover {
                background-color: #e0e0e0;
            }
        """)
        self._close_btn.clicked.connect(self.reject)
        button_layout.addWidget(self._close_btn)

        main_layout.addLayout(button_layout)

    def _refresh_history(self):
        records = self._history_manager.records
        
        self._history_table.setRowCount(len(records))
        self._history_table.clearContents()

        if not records:
            self._history_table.hide()
            self._empty_label.show()
            return

        self._history_table.show()
        self._empty_label.hide()

        op_type_map = {
            "save": "保存",
            "batch_modify": "批量修改",
            "diff_editor_save": "对比保存",
            "save_as": "另存为"
        }

        for row, record in enumerate(records):
            time_item = QTableWidgetItem(record.timestamp)
            time_item.setData(Qt.ItemDataRole.UserRole, record.id)
            time_item.setFlags(time_item.flags() & ~Qt.ItemFlag.ItemIsEditable)
            self._history_table.setItem(row, 0, time_item)

            file_names = ", ".join(record.file_names[:3])
            if len(record.file_names) > 3:
                file_names += f" 等{len(record.file_names)}个文件"
            file_item = QTableWidgetItem(file_names)
            file_item.setFlags(file_item.flags() & ~Qt.ItemFlag.ItemIsEditable)
            file_item.setToolTip("\n".join([fc.file_path for fc in record.file_changes]))
            self._history_table.setItem(row, 1, file_item)

            op_type = op_type_map.get(record.operation_type, record.operation_type)
            op_item = QTableWidgetItem(op_type)
            op_item.setFlags(op_item.flags() & ~Qt.ItemFlag.ItemIsEditable)
            self._history_table.setItem(row, 2, op_item)

            change_item = QTableWidgetItem(f"{record.total_changes} 行")
            change_item.setFlags(change_item.flags() & ~Qt.ItemFlag.ItemIsEditable)
            change_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self._history_table.setItem(row, 3, change_item)

            status_text = "已应用" if record.is_applied else "已回退"
            status_item = QTableWidgetItem(status_text)
            status_item.setFlags(status_item.flags() & ~Qt.ItemFlag.ItemIsEditable)
            status_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            if record.is_applied:
                status_item.setForeground(QColor("#22863a"))
            else:
                status_item.setForeground(QColor("#d73a49"))
            self._history_table.setItem(row, 4, status_item)

            action_widget = QWidget()
            action_layout = QHBoxLayout(action_widget)
            action_layout.setContentsMargins(5, 2, 5, 2)
            action_layout.setSpacing(5)

            detail_btn = QPushButton("详情")
            detail_btn.setMinimumSize(50, 25)
            detail_btn.setStyleSheet("""
                QPushButton {
                    background-color: #2196F3;
                    color: white;
                    border-radius: 3px;
                    padding: 3px 8px;
                    font-size: 11px;
                }
                QPushButton:hover {
                    background-color: #1976D2;
                }
            """)
            detail_btn.clicked.connect(lambda checked, r=record: self._on_detail_clicked(r))
            action_layout.addWidget(detail_btn)

            rollback_btn = QPushButton("回退")
            rollback_btn.setMinimumSize(50, 25)
            rollback_btn.setEnabled(record.is_applied)
            rollback_btn.setStyleSheet("""
                QPushButton {
                    background-color: #FF9800;
                    color: white;
                    border-radius: 3px;
                    padding: 3px 8px;
                    font-size: 11px;
                }
                QPushButton:hover:enabled {
                    background-color: #F57C00;
                }
                QPushButton:disabled {
                    background-color: #cccccc;
                    color: #666666;
                }
            """)
            rollback_btn.clicked.connect(lambda checked, r=record: self._on_rollback_clicked(r))
            action_layout.addWidget(rollback_btn)

            delete_btn = QPushButton("删除")
            delete_btn.setMinimumSize(50, 25)
            delete_btn.setStyleSheet("""
                QPushButton {
                    background-color: #f44336;
                    color: white;
                    border-radius: 3px;
                    padding: 3px 8px;
                    font-size: 11px;
                }
                QPushButton:hover {
                    background-color: #d32f2f;
                }
            """)
            delete_btn.clicked.connect(lambda checked, r=record: self._on_delete_clicked(r))
            action_layout.addWidget(delete_btn)

            action_layout.addStretch()

            self._history_table.setCellWidget(row, 5, action_widget)

    def _on_max_records_changed(self, value: int):
        self._history_manager.max_records = value
        self._refresh_history()

    def _on_clear_all_clicked(self):
        records = self._history_manager.records
        if not records:
            QMessageBox.information(self, "提示", "没有历史记录可清空")
            return

        reply = QMessageBox.question(
            self,
            "确认清空",
            f"确定要清空所有 {len(records)} 条历史记录吗？\n\n"
            "此操作不可恢复。",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )

        if reply == QMessageBox.StandardButton.Yes:
            self._history_manager.clear_all_records()
            self._refresh_history()
            QMessageBox.information(self, "已清空", "所有历史记录已清空")
            self.history_updated.emit()

    def _on_detail_clicked(self, record: HistoryRecord):
        from gui.widgets.history_detail_dialog import HistoryDetailDialog
        dialog = HistoryDetailDialog(record, self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self._refresh_history()
            self.history_updated.emit()

    def _on_rollback_clicked(self, record: HistoryRecord):
        file_names = ", ".join(record.file_names[:3])
        if len(record.file_names) > 3:
            file_names += f" 等 {len(record.file_names)} 个文件"

        reply = QMessageBox.question(
            self,
            "确认回退",
            f"确定要回退此修改吗？\n\n"
            f"时间: {record.timestamp}\n"
            f"涉及文件: {file_names}\n"
            f"修改行数: {record.total_changes} 行\n\n"
            "此操作将覆盖当前文件内容恢复到此修改之前的状态。",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )

        if reply != QMessageBox.StandardButton.Yes:
            return

        success, message = self._history_manager.apply_rollback(record.id)

        if success:
            QMessageBox.information(self, "回退成功", message)
            self._refresh_history()
            self.history_updated.emit()
        else:
            QMessageBox.warning(self, "回退失败", message)

    def _on_delete_clicked(self, record: HistoryRecord):
        file_names = ", ".join(record.file_names[:2])
        if len(record.file_names) > 2:
            file_names += " ..."

        reply = QMessageBox.question(
            self,
            "确认删除",
            f"确定要删除此历史记录吗？\n\n"
            f"时间: {record.timestamp}\n"
            f"文件: {file_names}\n\n"
            "此操作仅删除历史记录，不会影响当前文件内容。",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )

        if reply == QMessageBox.StandardButton.Yes:
            self._history_manager.delete_record(record.id)
            self._refresh_history()
            self.history_updated.emit()
