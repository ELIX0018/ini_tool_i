from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QTextEdit, QSplitter, QFrame,
    QListWidget, QListWidgetItem, QMessageBox, QWidget
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont, QColor, QTextCharFormat, QSyntaxHighlighter, QTextCursor
from typing import Optional, List
from pathlib import Path

from core import HistoryRecord, FileChangeRecord


class DiffHighlighter(QSyntaxHighlighter):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._setup_formats()

    def _setup_formats(self):
        self.added_format = QTextCharFormat()
        self.added_format.setForeground(QColor("#22863a"))
        self.added_format.setBackground(QColor("#e6ffed"))

        self.removed_format = QTextCharFormat()
        self.removed_format.setForeground(QColor("#d73a49"))
        self.removed_format.setBackground(QColor("#ffeef0"))

        self.header_format = QTextCharFormat()
        self.header_format.setForeground(QColor("#6a737d"))
        self.header_format.setFontWeight(QFont.Weight.Bold)

        self.context_format = QTextCharFormat()
        self.context_format.setForeground(QColor("#6a737d"))

    def highlightBlock(self, text: str):
        if text.startswith("+"):
            self.setFormat(0, len(text), self.added_format)
        elif text.startswith("-"):
            self.setFormat(0, len(text), self.removed_format)
        elif text.startswith("@@"):
            self.setFormat(0, len(text), self.header_format)
        elif text.startswith(" ") or text == "":
            self.setFormat(0, len(text), self.context_format)


class HistoryDetailDialog(QDialog):
    def __init__(self, record: HistoryRecord, parent=None):
        super().__init__(parent)
        self._record = record
        self._setup_ui()
        self._load_data()

    def _setup_ui(self):
        self.setWindowTitle("修改详情")
        self.setMinimumSize(900, 600)
        self.resize(1000, 700)

        main_layout = QVBoxLayout(self)
        main_layout.setSpacing(10)
        main_layout.setContentsMargins(20, 20, 20, 20)

        info_frame = QFrame()
        info_frame.setFrameStyle(QFrame.Shape.StyledPanel)
        info_layout = QVBoxLayout(info_frame)
        info_layout.setSpacing(8)
        info_layout.setContentsMargins(15, 15, 15, 15)

        header_layout = QHBoxLayout()
        
        time_label = QLabel(f"时间: {self._record.timestamp}")
        time_label.setFont(QFont("Microsoft YaHei", 10, QFont.Weight.Bold))
        header_layout.addWidget(time_label)
        
        header_layout.addStretch()
        
        op_type_map = {
            "save": "保存文件",
            "batch_modify": "批量修改",
            "diff_editor_save": "对比编辑保存",
            "save_as": "另存为"
        }
        op_type = op_type_map.get(self._record.operation_type, self._record.operation_type)
        op_label = QLabel(f"操作类型: {op_type}")
        op_label.setStyleSheet("color: #666666;")
        header_layout.addWidget(op_label)

        info_layout.addLayout(header_layout)

        desc_layout = QHBoxLayout()
        desc_label = QLabel(f"描述: {self._record.description}")
        desc_label.setStyleSheet("color: #333333;")
        desc_layout.addWidget(desc_label)
        info_layout.addLayout(desc_layout)

        stats_layout = QHBoxLayout()
        file_count_label = QLabel(f"涉及文件: {self._record.file_count} 个")
        file_count_label.setStyleSheet("color: #666666;")
        stats_layout.addWidget(file_count_label)
        
        change_count_label = QLabel(f"修改行数: {self._record.total_changes} 行")
        change_count_label.setStyleSheet("color: #666666;")
        stats_layout.addWidget(change_count_label)

        status_text = "已应用" if self._record.is_applied else "已回退"
        status_color = "#22863a" if self._record.is_applied else "#d73a49"
        status_label = QLabel(f"状态: {status_text}")
        status_label.setStyleSheet(f"color: {status_color}; font-weight: bold;")
        stats_layout.addWidget(status_label)
        
        stats_layout.addStretch()
        info_layout.addLayout(stats_layout)

        main_layout.addWidget(info_frame)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setStyleSheet("""
            QSplitter::handle {
                background-color: #cccccc;
                width: 3px;
            }
        """)

        file_list_frame = QFrame()
        file_list_frame.setFrameStyle(QFrame.Shape.StyledPanel)
        file_list_layout = QVBoxLayout(file_list_frame)
        file_list_layout.setSpacing(5)
        file_list_layout.setContentsMargins(10, 10, 10, 10)

        file_list_label = QLabel("文件列表:")
        file_list_label.setFont(QFont("Microsoft YaHei", 9, QFont.Weight.Bold))
        file_list_layout.addWidget(file_list_label)

        self._file_list = QListWidget()
        self._file_list.setMinimumWidth(200)
        self._file_list.setStyleSheet("""
            QListWidget {
                background-color: #ffffff;
                border: 1px solid #cccccc;
                border-radius: 4px;
            }
            QListWidget::item {
                padding: 8px;
                border-bottom: 1px solid #f0f0f0;
            }
            QListWidget::item:selected {
                background-color: #e3f2fd;
                color: #333333;
            }
        """)
        self._file_list.currentRowChanged.connect(self._on_file_selected)
        file_list_layout.addWidget(self._file_list)

        splitter.addWidget(file_list_frame)

        diff_frame = QFrame()
        diff_frame.setFrameStyle(QFrame.Shape.StyledPanel)
        diff_layout = QVBoxLayout(diff_frame)
        diff_layout.setSpacing(5)
        diff_layout.setContentsMargins(10, 10, 10, 10)

        diff_label = QLabel("差异内容 (git diff格式):")
        diff_label.setFont(QFont("Microsoft YaHei", 9, QFont.Weight.Bold))
        diff_layout.addWidget(diff_label)

        self._diff_text = QTextEdit()
        self._diff_text.setReadOnly(True)
        self._diff_text.setFont(QFont("Consolas", 10))
        self._diff_text.setStyleSheet("""
            QTextEdit {
                background-color: #fafbfc;
                border: 1px solid #cccccc;
                border-radius: 4px;
            }
        """)
        self._highlighter = DiffHighlighter(self._diff_text.document())
        diff_layout.addWidget(self._diff_text)

        splitter.addWidget(diff_frame)
        splitter.setSizes([250, 650])

        main_layout.addWidget(splitter, 1)

        button_layout = QHBoxLayout()
        button_layout.addStretch()

        self._rollback_btn = QPushButton("回退到此版本")
        self._rollback_btn.setMinimumSize(120, 35)
        self._rollback_btn.setEnabled(self._record.is_applied)
        self._rollback_btn.setStyleSheet("""
            QPushButton {
                background-color: #FF9800;
                color: white;
                border-radius: 4px;
                padding: 8px 16px;
            }
            QPushButton:hover {
                background-color: #F57C00;
            }
            QPushButton:disabled {
                background-color: #cccccc;
                color: #666666;
            }
        """)
        self._rollback_btn.clicked.connect(self._on_rollback_clicked)
        button_layout.addWidget(self._rollback_btn)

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

    def _load_data(self):
        self._file_list.clear()
        for file_change in self._record.file_changes:
            file_name = Path(file_change.file_path).name
            item = QListWidgetItem(file_name)
            item.setData(Qt.ItemDataRole.UserRole, file_change)
            item.setToolTip(file_change.file_path)
            self._file_list.addItem(item)
        
        if self._file_list.count() > 0:
            self._file_list.setCurrentRow(0)

    def _on_file_selected(self, row: int):
        if row < 0:
            self._diff_text.clear()
            return

        item = self._file_list.item(row)
        if not item:
            return

        file_change = item.data(Qt.ItemDataRole.UserRole)
        if file_change and file_change.diff_content:
            self._diff_text.setPlainText(file_change.diff_content)
            
            cursor = self._diff_text.textCursor()
            cursor.movePosition(QTextCursor.MoveOperation.Start)
            self._diff_text.setTextCursor(cursor)
        else:
            self._diff_text.setPlainText("无差异内容")

    def _on_rollback_clicked(self):
        file_names = ", ".join(self._record.file_names[:3])
        if len(self._record.file_names) > 3:
            file_names += f" 等 {len(self._record.file_names)} 个文件"

        reply = QMessageBox.question(
            self,
            "确认回退",
            f"确定要回退到此版本吗？\n\n"
            f"涉及文件: {file_names}\n"
            f"修改行数: {self._record.total_changes} 行\n\n"
            "此操作将覆盖当前文件内容恢复到此修改之前的状态。",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )

        if reply != QMessageBox.StandardButton.Yes:
            return

        from core import HistoryManager
        manager = HistoryManager()
        success, message = manager.apply_rollback(self._record.id)

        if success:
            QMessageBox.information(self, "回退成功", message)
            self._record.is_applied = False
            self._rollback_btn.setEnabled(False)
            self.accept()
        else:
            QMessageBox.warning(self, "回退失败", message)
