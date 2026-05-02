from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QSplitter, 
    QFrame, QPushButton, QMessageBox, QTextEdit
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import (
    QFont, QColor, QTextCharFormat, 
    QTextCursor
)
from typing import List, Optional, Tuple
from pathlib import Path

from core import FileComparison, LineComparisonResult, HistoryManager, FileChangeRecord, OperationType


class DiffTextEdit(QTextEdit):
    content_changed = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._original_content: str = ""
        self._is_modified: bool = False
        
        self.setLineWrapMode(QTextEdit.LineWrapMode.NoWrap)
        self.setFont(QFont("Consolas", 10))
        self.setStyleSheet("""
            QTextEdit {
                background-color: #ffffff;
                color: #333333;
                selection-background-color: #b3d7ff;
                selection-color: #000000;
            }
        """)
        
        self.textChanged.connect(self._on_text_changed)

    def set_original_content(self, content: str):
        self._original_content = content
        self.setPlainText(content)
        self._is_modified = False

    def get_content(self) -> str:
        return self.toPlainText()

    def is_modified(self) -> bool:
        return self._is_modified

    def _on_text_changed(self):
        self._is_modified = self.toPlainText() != self._original_content
        self.content_changed.emit()


class DiffEditorWidget(QWidget):
    content_changed = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._left_file_path: Optional[str] = None
        self._right_file_path: Optional[str] = None
        self._left_content: str = ""
        self._right_content: str = ""
        self._comparison_results: List[LineComparisonResult] = []
        self._left_modified: bool = False
        self._right_modified: bool = False
        self._is_updating_highlight: bool = False
        self._is_syncing_scroll: bool = False
        
        self._setup_ui()
        self._connect_signals()

    def _setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setSpacing(10)
        main_layout.setContentsMargins(10, 10, 10, 10)

        header_frame = QFrame()
        header_layout = QHBoxLayout(header_frame)
        header_layout.setContentsMargins(0, 0, 0, 0)

        left_header = QLabel("左侧文件")
        left_header.setFont(QFont("Microsoft YaHei", 10, QFont.Weight.Bold))
        left_header.setStyleSheet("color: #333333; padding: 5px;")
        header_layout.addWidget(left_header)

        header_layout.addStretch()

        self._save_left_btn = QPushButton("保存左侧")
        self._save_left_btn.setMinimumHeight(30)
        self._save_left_btn.setEnabled(False)
        self._save_left_btn.setStyleSheet("""
            QPushButton {
                background-color: #2196F3;
                color: white;
                border-radius: 4px;
                padding: 5px 15px;
            }
            QPushButton:disabled {
                background-color: #cccccc;
                color: #666666;
            }
            QPushButton:hover:enabled {
                background-color: #1976D2;
            }
        """)
        header_layout.addWidget(self._save_left_btn)

        self._sync_btn = QPushButton("同步到右侧")
        self._sync_btn.setMinimumHeight(30)
        self._sync_btn.setStyleSheet("""
            QPushButton {
                background-color: #FF9800;
                color: white;
                border-radius: 4px;
                padding: 5px 15px;
            }
            QPushButton:hover {
                background-color: #F57C00;
            }
        """)
        header_layout.addWidget(self._sync_btn)

        self._save_right_btn = QPushButton("保存右侧")
        self._save_right_btn.setMinimumHeight(30)
        self._save_right_btn.setEnabled(False)
        self._save_right_btn.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50;
                color: white;
                border-radius: 4px;
                padding: 5px 15px;
            }
            QPushButton:disabled {
                background-color: #cccccc;
                color: #666666;
            }
            QPushButton:hover:enabled {
                background-color: #45a049;
            }
        """)
        header_layout.addWidget(self._save_right_btn)

        main_layout.addWidget(header_frame)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setStyleSheet("""
            QSplitter::handle {
                background-color: #cccccc;
                width: 3px;
            }
        """)

        left_frame = QFrame()
        left_frame.setFrameStyle(QFrame.Shape.StyledPanel)
        left_layout = QVBoxLayout(left_frame)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.setSpacing(0)

        left_file_label = QLabel("未选择文件")
        left_file_label.setFont(QFont("Microsoft YaHei", 9))
        left_file_label.setStyleSheet("color: #666666; padding: 5px; background-color: #f5f5f5;")
        left_layout.addWidget(left_file_label)

        self._left_text_edit = DiffTextEdit()
        left_layout.addWidget(self._left_text_edit)

        splitter.addWidget(left_frame)

        right_frame = QFrame()
        right_frame.setFrameStyle(QFrame.Shape.StyledPanel)
        right_layout = QVBoxLayout(right_frame)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(0)

        right_file_label = QLabel("未选择文件")
        right_file_label.setFont(QFont("Microsoft YaHei", 9))
        right_file_label.setStyleSheet("color: #666666; padding: 5px; background-color: #f5f5f5;")
        right_layout.addWidget(right_file_label)

        self._right_text_edit = DiffTextEdit()
        right_layout.addWidget(self._right_text_edit)

        splitter.addWidget(right_frame)

        splitter.setSizes([500, 500])

        main_layout.addWidget(splitter)

        self._left_file_label = left_file_label
        self._right_file_label = right_file_label

    def _connect_signals(self):
        self._left_text_edit.content_changed.connect(self._on_content_changed)
        self._right_text_edit.content_changed.connect(self._on_content_changed)
        self._save_left_btn.clicked.connect(self._save_left_file)
        self._save_right_btn.clicked.connect(self._save_right_file)
        self._sync_btn.clicked.connect(self._sync_left_to_right)

        self._left_text_edit.verticalScrollBar().valueChanged.connect(
            lambda value: self._sync_scroll(value, 'left')
        )
        self._right_text_edit.verticalScrollBar().valueChanged.connect(
            lambda value: self._sync_scroll(value, 'right')
        )
        
        self._left_text_edit.horizontalScrollBar().valueChanged.connect(
            lambda value: self._sync_horizontal_scroll(value, 'left')
        )
        self._right_text_edit.horizontalScrollBar().valueChanged.connect(
            lambda value: self._sync_horizontal_scroll(value, 'right')
        )

    def _sync_scroll(self, value: int, source: str):
        if self._is_syncing_scroll:
            return
        
        self._is_syncing_scroll = True
        try:
            if source == 'left':
                self._right_text_edit.verticalScrollBar().setValue(value)
            else:
                self._left_text_edit.verticalScrollBar().setValue(value)
        finally:
            self._is_syncing_scroll = False

    def _sync_horizontal_scroll(self, value: int, source: str):
        if self._is_syncing_scroll:
            return
        
        self._is_syncing_scroll = True
        try:
            if source == 'left':
                self._right_text_edit.horizontalScrollBar().setValue(value)
            else:
                self._left_text_edit.horizontalScrollBar().setValue(value)
        finally:
            self._is_syncing_scroll = False

    def set_files(self, left_path: str, right_path: str):
        self._left_file_path = left_path
        self._right_file_path = right_path

        left_name = Path(left_path).name
        right_name = Path(right_path).name

        self._left_file_label.setText(f"左侧文件: {left_path}")
        self._right_file_label.setText(f"右侧文件: {right_path}")

        try:
            with open(left_path, 'r', encoding='utf-8', errors='replace') as f:
                self._left_content = f.read()
            with open(right_path, 'r', encoding='utf-8', errors='replace') as f:
                self._right_content = f.read()

            self._left_text_edit.set_original_content(self._left_content)
            self._right_text_edit.set_original_content(self._right_content)

            self._compare_and_highlight()

        except Exception as e:
            QMessageBox.critical(
                self,
                "读取文件失败",
                f"无法读取文件:\n{str(e)}",
                QMessageBox.StandardButton.Ok
            )

    def _on_content_changed(self):
        if self._is_updating_highlight:
            return

        self._left_modified = self._left_text_edit.is_modified()
        self._right_modified = self._right_text_edit.is_modified()

        self._save_left_btn.setEnabled(self._left_modified)
        self._save_right_btn.setEnabled(self._right_modified)

        self._compare_and_highlight()
        self.content_changed.emit()

    def _compare_and_highlight(self):
        left_text = self._left_text_edit.get_content()
        right_text = self._right_text_edit.get_content()

        self._comparison_results = FileComparison.compare_two_texts(left_text, right_text)

        self._apply_highlighting()

    def _apply_highlighting(self):
        self._is_updating_highlight = True
        
        try:
            left_document = self._left_text_edit.document()
            right_document = self._right_text_edit.document()

            left_cursor = QTextCursor(left_document)
            right_cursor = QTextCursor(right_document)

            left_cursor.select(QTextCursor.SelectionType.Document)
            left_cursor.setCharFormat(QTextCharFormat())
            right_cursor.select(QTextCursor.SelectionType.Document)
            right_cursor.setCharFormat(QTextCharFormat())

            diff_format = QTextCharFormat()
            diff_format.setForeground(QColor("#FF0000"))
            diff_format.setFontWeight(QFont.Weight.Bold)

            for result in self._comparison_results:
                line_num = result.line_number - 1

                if result.is_different:
                    left_block = left_document.findBlockByLineNumber(line_num)
                    if left_block.isValid():
                        left_cursor.setPosition(left_block.position())
                        left_cursor.select(QTextCursor.SelectionType.BlockUnderCursor)
                        
                        block_format = left_cursor.blockFormat()
                        current_left = self._left_text_edit.toPlainText().splitlines()[line_num] if line_num < len(self._left_text_edit.toPlainText().splitlines()) else ""
                        current_right = self._right_text_edit.toPlainText().splitlines()[line_num] if line_num < len(self._right_text_edit.toPlainText().splitlines()) else ""
                        
                        if current_left == current_right:
                            block_format.setBackground(QColor("#E8F5E9"))
                        else:
                            block_format.setBackground(QColor("#FFEBEE"))
                        left_cursor.mergeBlockFormat(block_format)

                        for start, length in result.left_differences:
                            if start < len(result.left_content):
                                actual_length = min(length, len(result.left_content) - start)
                                char_cursor = QTextCursor(left_block)
                                char_cursor.setPosition(left_block.position() + start)
                                char_cursor.setPosition(left_block.position() + start + actual_length, QTextCursor.MoveMode.KeepAnchor)
                                char_cursor.mergeCharFormat(diff_format)

                    right_block = right_document.findBlockByLineNumber(line_num)
                    if right_block.isValid():
                        right_cursor.setPosition(right_block.position())
                        right_cursor.select(QTextCursor.SelectionType.BlockUnderCursor)
                        
                        block_format = right_cursor.blockFormat()
                        current_left = self._left_text_edit.toPlainText().splitlines()[line_num] if line_num < len(self._left_text_edit.toPlainText().splitlines()) else ""
                        current_right = self._right_text_edit.toPlainText().splitlines()[line_num] if line_num < len(self._right_text_edit.toPlainText().splitlines()) else ""
                        
                        if current_left == current_right:
                            block_format.setBackground(QColor("#E8F5E9"))
                        else:
                            block_format.setBackground(QColor("#FFEBEE"))
                        right_cursor.mergeBlockFormat(block_format)

                        for start, length in result.right_differences:
                            if start < len(result.right_content):
                                actual_length = min(length, len(result.right_content) - start)
                                char_cursor = QTextCursor(right_block)
                                char_cursor.setPosition(right_block.position() + start)
                                char_cursor.setPosition(right_block.position() + start + actual_length, QTextCursor.MoveMode.KeepAnchor)
                                char_cursor.mergeCharFormat(diff_format)
        finally:
            self._is_updating_highlight = False

    def _save_left_file(self):
        if not self._left_file_path:
            return

        original_content = self._left_content
        try:
            content = self._left_text_edit.get_content()
            
            if original_content != content:
                with open(self._left_file_path, 'w', encoding='utf-8') as f:
                    f.write(content)

                self._left_content = content
                self._left_text_edit.set_original_content(content)
                self._left_modified = False
                self._save_left_btn.setEnabled(False)

                try:
                    history_manager = HistoryManager()
                    file_change = FileChangeRecord(
                        file_path=self._left_file_path,
                        original_content=original_content,
                        modified_content=content
                    )
                    history_manager.create_record(
                        operation_type=OperationType.DIFF_EDITOR_SAVE,
                        description=f"对比编辑保存左侧文件: {Path(self._left_file_path).name}",
                        file_changes=[file_change]
                    )
                except Exception:
                    pass

                QMessageBox.information(self, "保存成功", f"文件已保存:\n{self._left_file_path}")
            else:
                QMessageBox.information(self, "提示", "文件未发生变化，无需保存")

        except Exception as e:
            QMessageBox.critical(
                self,
                "保存失败",
                f"无法保存文件:\n{str(e)}",
                QMessageBox.StandardButton.Ok
            )

    def _save_right_file(self):
        if not self._right_file_path:
            return

        original_content = self._right_content
        try:
            content = self._right_text_edit.get_content()
            
            if original_content != content:
                with open(self._right_file_path, 'w', encoding='utf-8') as f:
                    f.write(content)

                self._right_content = content
                self._right_text_edit.set_original_content(content)
                self._right_modified = False
                self._save_right_btn.setEnabled(False)

                try:
                    history_manager = HistoryManager()
                    file_change = FileChangeRecord(
                        file_path=self._right_file_path,
                        original_content=original_content,
                        modified_content=content
                    )
                    history_manager.create_record(
                        operation_type=OperationType.DIFF_EDITOR_SAVE,
                        description=f"对比编辑保存右侧文件: {Path(self._right_file_path).name}",
                        file_changes=[file_change]
                    )
                except Exception:
                    pass

                QMessageBox.information(self, "保存成功", f"文件已保存:\n{self._right_file_path}")
            else:
                QMessageBox.information(self, "提示", "文件未发生变化，无需保存")

        except Exception as e:
            QMessageBox.critical(
                self,
                "保存失败",
                f"无法保存文件:\n{str(e)}",
                QMessageBox.StandardButton.Ok
            )

    def _sync_left_to_right(self):
        left_content = self._left_text_edit.get_content()
        self._right_text_edit.setPlainText(left_content)

    def has_modifications(self) -> bool:
        return self._left_modified or self._right_modified
