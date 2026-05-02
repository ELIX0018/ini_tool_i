from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFileDialog, QMessageBox, QFrame, QButtonGroup, QRadioButton,
    QGroupBox, QListWidget, QListWidgetItem, QLineEdit, QSplitter,
    QScrollArea, QWidget
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont
from typing import Optional, List, Tuple, Dict
from pathlib import Path
import os

from core import HistoryManager, FileChangeRecord, OperationType


class BatchModifyDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._selected_files: List[str] = []
        self._selected_folder: Optional[str] = None
        self._rules: List[Tuple[str, str]] = []
        self._selection_mode: str = "files"

        self._setup_ui()
        self._connect_signals()

    def _setup_ui(self):
        self.setWindowTitle("批量修改")
        self.setMinimumSize(800, 600)
        self.resize(900, 650)

        main_layout = QVBoxLayout(self)
        main_layout.setSpacing(15)
        main_layout.setContentsMargins(20, 20, 20, 20)

        mode_group = QGroupBox("选择模式")
        mode_layout = QHBoxLayout(mode_group)
        mode_layout.setSpacing(30)

        self._files_radio = QRadioButton("选择文件")
        self._files_radio.setChecked(True)
        self._files_radio.setFont(QFont("Microsoft YaHei", 10))
        mode_layout.addWidget(self._files_radio)

        self._folder_radio = QRadioButton("选择文件夹")
        self._folder_radio.setFont(QFont("Microsoft YaHei", 10))
        mode_layout.addWidget(self._folder_radio)

        mode_layout.addStretch()

        main_layout.addWidget(mode_group)

        splitter = QSplitter(Qt.Orientation.Vertical)

        selection_frame = QFrame()
        selection_frame.setFrameStyle(QFrame.Shape.StyledPanel)
        selection_layout = QVBoxLayout(selection_frame)
        selection_layout.setSpacing(10)
        selection_layout.setContentsMargins(10, 10, 10, 10)

        selection_header = QHBoxLayout()
        selection_label = QLabel("选择的项目")
        selection_label.setFont(QFont("Microsoft YaHei", 10, QFont.Weight.Bold))
        selection_header.addWidget(selection_label)
        selection_header.addStretch()

        self._add_btn = QPushButton("添加文件")
        self._add_btn.setMinimumHeight(30)
        self._add_btn.setStyleSheet("""
            QPushButton {
                background-color: #2196F3;
                color: white;
                border-radius: 4px;
                padding: 5px 15px;
            }
            QPushButton:hover {
                background-color: #1976D2;
            }
        """)
        selection_header.addWidget(self._add_btn)

        self._remove_btn = QPushButton("移除选中")
        self._remove_btn.setMinimumHeight(30)
        self._remove_btn.setStyleSheet("""
            QPushButton {
                background-color: #f44336;
                color: white;
                border-radius: 4px;
                padding: 5px 15px;
            }
            QPushButton:hover {
                background-color: #d32f2f;
            }
        """)
        selection_header.addWidget(self._remove_btn)

        selection_layout.addLayout(selection_header)

        self._file_list = QListWidget()
        self._file_list.setMinimumHeight(120)
        self._file_list.setStyleSheet("""
            QListWidget {
                background-color: #ffffff;
                border: 1px solid #cccccc;
                border-radius: 4px;
                padding: 5px;
            }
            QListWidget::item {
                padding: 5px;
                border-bottom: 1px solid #f0f0f0;
            }
            QListWidget::item:selected {
                background-color: #e3f2fd;
                color: #333333;
            }
        """)
        selection_layout.addWidget(self._file_list)

        self._folder_display = QFrame()
        self._folder_display.setStyleSheet("""
            QFrame {
                background-color: #f5f5f5;
                border: 1px solid #cccccc;
                border-radius: 4px;
            }
        """)
        folder_layout = QVBoxLayout(self._folder_display)
        
        self._folder_label = QLabel("未选择文件夹")
        self._folder_label.setStyleSheet("color: #666666; padding: 10px;")
        self._folder_label.setFont(QFont("Microsoft YaHei", 10))
        self._folder_label.setWordWrap(True)
        folder_layout.addWidget(self._folder_label)

        self._select_folder_btn = QPushButton("选择文件夹")
        self._select_folder_btn.setMinimumHeight(30)
        self._select_folder_btn.setStyleSheet("""
            QPushButton {
                background-color: #2196F3;
                color: white;
                border-radius: 4px;
                padding: 5px 15px;
            }
            QPushButton:hover {
                background-color: #1976D2;
            }
        """)
        folder_layout.addWidget(self._select_folder_btn)

        selection_layout.addWidget(self._folder_display)
        self._folder_display.hide()

        splitter.addWidget(selection_frame)

        rules_frame = QFrame()
        rules_frame.setFrameStyle(QFrame.Shape.StyledPanel)
        rules_layout = QVBoxLayout(rules_frame)
        rules_layout.setSpacing(10)
        rules_layout.setContentsMargins(10, 10, 10, 10)

        rules_header = QHBoxLayout()
        rules_label = QLabel("替换规则")
        rules_label.setFont(QFont("Microsoft YaHei", 10, QFont.Weight.Bold))
        rules_header.addWidget(rules_label)
        rules_header.addStretch()

        self._add_rule_btn = QPushButton("添加规则")
        self._add_rule_btn.setMinimumHeight(30)
        self._add_rule_btn.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50;
                color: white;
                border-radius: 4px;
                padding: 5px 15px;
            }
            QPushButton:hover {
                background-color: #45a049;
            }
        """)
        rules_header.addWidget(self._add_rule_btn)

        rules_layout.addLayout(rules_header)

        self._rules_scroll = QScrollArea()
        self._rules_scroll.setWidgetResizable(True)
        self._rules_scroll.setStyleSheet("""
            QScrollArea {
                background-color: #ffffff;
                border: 1px solid #cccccc;
                border-radius: 4px;
            }
        """)

        self._rules_container = QWidget()
        self._rules_container_layout = QVBoxLayout(self._rules_container)
        self._rules_container_layout.setSpacing(10)
        self._rules_container_layout.setContentsMargins(10, 10, 10, 10)
        self._rules_container_layout.addStretch()

        self._rules_scroll.setWidget(self._rules_container)
        self._rules_scroll.setMinimumHeight(150)
        rules_layout.addWidget(self._rules_scroll)

        splitter.addWidget(rules_frame)
        splitter.setSizes([250, 250])

        main_layout.addWidget(splitter)

        info_label = QLabel("提示：选择文件或文件夹，然后添加替换规则，点击\"开始批量修改\"执行替换操作")
        info_label.setStyleSheet("color: #666666;")
        info_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        main_layout.addWidget(info_label)

        button_layout = QHBoxLayout()
        button_layout.addStretch()

        self._cancel_btn = QPushButton("取消")
        self._cancel_btn.setMinimumSize(100, 40)
        self._cancel_btn.setStyleSheet("""
            QPushButton {
                background-color: #f5f5f5;
                color: #333333;
                border-radius: 4px;
                padding: 8px 20px;
                border: 1px solid #cccccc;
            }
            QPushButton:hover {
                background-color: #e0e0e0;
            }
        """)
        button_layout.addWidget(self._cancel_btn)

        self._execute_btn = QPushButton("开始批量修改")
        self._execute_btn.setMinimumSize(140, 40)
        self._execute_btn.setFont(QFont("Microsoft YaHei", 10, QFont.Weight.Bold))
        self._execute_btn.setEnabled(False)
        self._execute_btn.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50;
                color: white;
                border-radius: 4px;
                padding: 8px 20px;
            }
            QPushButton:disabled {
                background-color: #cccccc;
                color: #666666;
            }
            QPushButton:hover:enabled {
                background-color: #45a049;
            }
        """)
        button_layout.addWidget(self._execute_btn)

        main_layout.addLayout(button_layout)

    def _connect_signals(self):
        self._files_radio.toggled.connect(self._on_mode_changed)
        self._folder_radio.toggled.connect(self._on_mode_changed)
        self._add_btn.clicked.connect(self._add_files)
        self._remove_btn.clicked.connect(self._remove_selected_files)
        self._select_folder_btn.clicked.connect(self._select_folder)
        self._add_rule_btn.clicked.connect(self._add_rule)
        self._cancel_btn.clicked.connect(self.reject)
        self._execute_btn.clicked.connect(self._execute_batch_modify)

    def _on_mode_changed(self):
        if self._files_radio.isChecked():
            self._selection_mode = "files"
            self._file_list.show()
            self._add_btn.show()
            self._remove_btn.show()
            self._folder_display.hide()
        else:
            self._selection_mode = "folder"
            self._file_list.hide()
            self._add_btn.hide()
            self._remove_btn.hide()
            self._folder_display.show()
        self._check_can_execute()

    def _add_files(self):
        file_paths, _ = QFileDialog.getOpenFileNames(
            self,
            "选择文件",
            "",
            "所有文件 (*.*);;INI文件 (*.ini);;JSON文件 (*.json);;文本文件 (*.txt)"
        )
        if file_paths:
            for file_path in file_paths:
                if file_path not in self._selected_files:
                    self._selected_files.append(file_path)
                    item = QListWidgetItem(file_path)
                    item.setData(Qt.ItemDataRole.UserRole, file_path)
                    self._file_list.addItem(item)
            self._check_can_execute()

    def _remove_selected_files(self):
        selected_items = self._file_list.selectedItems()
        for item in selected_items:
            file_path = item.data(Qt.ItemDataRole.UserRole)
            if file_path in self._selected_files:
                self._selected_files.remove(file_path)
            self._file_list.takeItem(self._file_list.row(item))
        self._check_can_execute()

    def _select_folder(self):
        dir_path = QFileDialog.getExistingDirectory(
            self,
            "选择文件夹",
            "",
            QFileDialog.Option.ShowDirsOnly
        )
        if dir_path:
            self._selected_folder = dir_path
            self._folder_label.setText(f"已选择文件夹:\n{dir_path}")
            self._folder_label.setStyleSheet("color: #333333; padding: 10px; background-color: #e3f2fd; border-radius: 4px;")
            self._check_can_execute()

    def _add_rule(self):
        self._rules.append(("", ""))
        self._refresh_rules_display()
        self._check_can_execute()

    def _refresh_rules_display(self):
        for i in reversed(range(self._rules_container_layout.count() - 1)):
            item = self._rules_container_layout.itemAt(i)
            if item.widget():
                item.widget().setParent(None)

        for index, (before, after) in enumerate(self._rules):
            rule_frame = QFrame()
            rule_frame.setStyleSheet("""
                QFrame {
                    background-color: #f9f9f9;
                    border: 1px solid #e0e0e0;
                    border-radius: 4px;
                    padding: 5px;
                }
            """)
            rule_layout = QHBoxLayout(rule_frame)
            rule_layout.setSpacing(10)

            index_label = QLabel(f"规则 {index + 1}")
            index_label.setMinimumWidth(50)
            index_label.setStyleSheet("color: #666666; font-weight: bold;")
            rule_layout.addWidget(index_label)

            before_label = QLabel("查找:")
            before_label.setStyleSheet("color: #333333;")
            rule_layout.addWidget(before_label)

            before_edit = QLineEdit()
            before_edit.setText(before)
            before_edit.setPlaceholderText("输入要查找的文本")
            before_edit.setMinimumWidth(150)
            before_edit.textChanged.connect(
                lambda text, idx=index: self._on_rule_before_changed(idx, text)
            )
            rule_layout.addWidget(before_edit, 1)

            after_label = QLabel("替换为:")
            after_label.setStyleSheet("color: #333333;")
            rule_layout.addWidget(after_label)

            after_edit = QLineEdit()
            after_edit.setText(after)
            after_edit.setPlaceholderText("输入替换后的文本")
            after_edit.setMinimumWidth(150)
            after_edit.textChanged.connect(
                lambda text, idx=index: self._on_rule_after_changed(idx, text)
            )
            rule_layout.addWidget(after_edit, 1)

            delete_btn = QPushButton("删除")
            delete_btn.setMinimumHeight(28)
            delete_btn.setStyleSheet("""
                QPushButton {
                    background-color: #f44336;
                    color: white;
                    border-radius: 4px;
                    padding: 3px 10px;
                    font-size: 11px;
                }
                QPushButton:hover {
                    background-color: #d32f2f;
                }
            """)
            delete_btn.clicked.connect(
                lambda checked, idx=index: self._delete_rule(idx)
            )
            rule_layout.addWidget(delete_btn)

            self._rules_container_layout.insertWidget(
                self._rules_container_layout.count() - 1, rule_frame
            )

    def _on_rule_before_changed(self, index: int, text: str):
        if index < len(self._rules):
            self._rules[index] = (text, self._rules[index][1])
            self._check_can_execute()

    def _on_rule_after_changed(self, index: int, text: str):
        if index < len(self._rules):
            self._rules[index] = (self._rules[index][0], text)

    def _delete_rule(self, index: int):
        if index < len(self._rules):
            del self._rules[index]
            self._refresh_rules_display()
            self._check_can_execute()

    def _check_can_execute(self):
        has_selection = False
        if self._selection_mode == "files":
            has_selection = len(self._selected_files) > 0
        else:
            has_selection = self._selected_folder is not None

        has_valid_rules = any(before for before, after in self._rules)

        can_execute = has_selection and has_valid_rules
        self._execute_btn.setEnabled(can_execute)

    def _execute_batch_modify(self):
        if self._selection_mode == "files":
            files_to_process = self._selected_files
        else:
            files_to_process = []
            folder_path = Path(self._selected_folder)
            for root, dirs, files in os.walk(folder_path):
                for file_name in files:
                    files_to_process.append(str(Path(root) / file_name))

        if not files_to_process:
            QMessageBox.warning(
                self,
                "提示",
                "没有找到要处理的文件",
                QMessageBox.StandardButton.Ok
            )
            return

        valid_rules = [(before, after) for before, after in self._rules if before]
        if not valid_rules:
            QMessageBox.warning(
                self,
                "提示",
                "请至少添加一个有效的替换规则（查找内容不能为空）",
                QMessageBox.StandardButton.Ok
            )
            return

        reply = QMessageBox.question(
            self,
            "确认操作",
            f"即将对 {len(files_to_process)} 个文件执行批量替换操作。\n"
            f"替换规则数量: {len(valid_rules)}\n\n"
            "此操作将直接修改文件内容，是否继续？",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )

        if reply != QMessageBox.StandardButton.Yes:
            return

        success_count = 0
        failed_count = 0
        error_messages = []
        modified_files_content: Dict[str, Tuple[str, str]] = {}

        for file_path in files_to_process:
            try:
                file_modified = False
                with open(file_path, 'r', encoding='utf-8', errors='replace') as f:
                    content = f.read()

                original_content = content
                for before, after in valid_rules:
                    if before in content:
                        content = content.replace(before, after)
                        file_modified = True

                if file_modified:
                    with open(file_path, 'w', encoding='utf-8') as f:
                        f.write(content)
                    success_count += 1
                    modified_files_content[file_path] = (original_content, content)
            except Exception as e:
                failed_count += 1
                error_messages.append(f"{file_path}: {str(e)}")

        if modified_files_content:
            try:
                history_manager = HistoryManager()
                file_changes = []
                
                for file_path, (original_content, modified_content) in modified_files_content.items():
                    file_change = FileChangeRecord(
                        file_path=file_path,
                        original_content=original_content,
                        modified_content=modified_content
                    )
                    file_changes.append(file_change)
                
                file_names = [Path(p).name for p in modified_files_content.keys()]
                desc_files = ", ".join(file_names[:3])
                if len(file_names) > 3:
                    desc_files += f" 等{len(file_names)}个文件"
                
                history_manager.create_record(
                    operation_type=OperationType.BATCH_MODIFY,
                    description=f"批量修改: {desc_files}",
                    file_changes=file_changes
                )
            except Exception:
                pass

        if failed_count > 0:
            error_summary = "\n".join(error_messages[:10])
            if len(error_messages) > 10:
                error_summary += f"\n... 还有 {len(error_messages) - 10} 个错误"
            
            QMessageBox.warning(
                self,
                "批量修改完成",
                f"操作完成！\n\n"
                f"成功修改: {success_count} 个文件\n"
                f"失败: {failed_count} 个文件\n\n"
                f"错误详情:\n{error_summary}",
                QMessageBox.StandardButton.Ok
            )
        else:
            QMessageBox.information(
                self,
                "批量修改完成",
                f"操作成功！\n\n"
                f"共修改 {success_count} 个文件",
                QMessageBox.StandardButton.Ok
            )
