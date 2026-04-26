from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFileDialog, QMessageBox, QFrame, QButtonGroup, QRadioButton,
    QGroupBox
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont
from typing import Optional, Tuple
from pathlib import Path


class FileComparisonDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._left_path: Optional[str] = None
        self._right_path: Optional[str] = None
        self._comparison_mode: str = "files"

        self._setup_ui()
        self._connect_signals()

    def _setup_ui(self):
        self.setWindowTitle("文件对比")
        self.setMinimumSize(600, 450)
        self.resize(600, 450)

        main_layout = QVBoxLayout(self)
        main_layout.setSpacing(15)
        main_layout.setContentsMargins(20, 20, 20, 20)

        mode_group = QGroupBox("选择对比模式")
        mode_layout = QHBoxLayout(mode_group)
        mode_layout.setSpacing(30)

        self._files_radio = QRadioButton("文件对比")
        self._files_radio.setChecked(True)
        self._files_radio.setFont(QFont("Microsoft YaHei", 10))
        mode_layout.addWidget(self._files_radio)

        self._folders_radio = QRadioButton("文件夹对比")
        self._folders_radio.setFont(QFont("Microsoft YaHei", 10))
        mode_layout.addWidget(self._folders_radio)

        mode_layout.addStretch()

        main_layout.addWidget(mode_group)

        selection_frame = QFrame()
        selection_frame.setFrameStyle(QFrame.Shape.StyledPanel)
        selection_layout = QVBoxLayout(selection_frame)
        selection_layout.setSpacing(20)

        left_group = QGroupBox("选择第一个文件/文件夹")
        left_layout = QHBoxLayout(left_group)
        left_layout.setSpacing(10)

        self._left_path_label = QLabel("未选择")
        self._left_path_label.setStyleSheet("color: #666666; padding: 8px; background-color: #f5f5f5; border-radius: 4px;")
        self._left_path_label.setMinimumWidth(300)
        left_layout.addWidget(self._left_path_label, 1)

        self._select_left_btn = QPushButton("浏览...")
        self._select_left_btn.setMinimumHeight(30)
        self._select_left_btn.setStyleSheet("""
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
        left_layout.addWidget(self._select_left_btn)

        selection_layout.addWidget(left_group)

        swap_btn = QPushButton("⬆ 交换 ⬇")
        swap_btn.setMinimumHeight(30)
        swap_btn.setStyleSheet("""
            QPushButton {
                background-color: #FF9800;
                color: white;
                border-radius: 4px;
                padding: 5px 20px;
            }
            QPushButton:hover {
                background-color: #F57C00;
            }
        """)
        swap_btn.setMaximumWidth(150)
        swap_layout = QHBoxLayout()
        swap_layout.addStretch()
        swap_layout.addWidget(swap_btn)
        swap_layout.addStretch()
        selection_layout.addLayout(swap_layout)
        self._swap_btn = swap_btn

        right_group = QGroupBox("选择第二个文件/文件夹")
        right_layout = QHBoxLayout(right_group)
        right_layout.setSpacing(10)

        self._right_path_label = QLabel("未选择")
        self._right_path_label.setStyleSheet("color: #666666; padding: 8px; background-color: #f5f5f5; border-radius: 4px;")
        self._right_path_label.setMinimumWidth(300)
        right_layout.addWidget(self._right_path_label, 1)

        self._select_right_btn = QPushButton("浏览...")
        self._select_right_btn.setMinimumHeight(30)
        self._select_right_btn.setStyleSheet("""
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
        right_layout.addWidget(self._select_right_btn)

        selection_layout.addWidget(right_group)

        main_layout.addWidget(selection_frame)

        info_label = QLabel("提示：选择两个文件进行内容对比，或选择两个文件夹批量对比文件MD5")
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

        self._confirm_btn = QPushButton("开始对比")
        self._confirm_btn.setMinimumSize(120, 40)
        self._confirm_btn.setFont(QFont("Microsoft YaHei", 10, QFont.Weight.Bold))
        self._confirm_btn.setEnabled(False)
        self._confirm_btn.setStyleSheet("""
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
        button_layout.addWidget(self._confirm_btn)

        main_layout.addLayout(button_layout)

    def _connect_signals(self):
        self._files_radio.toggled.connect(self._on_mode_changed)
        self._folders_radio.toggled.connect(self._on_mode_changed)
        self._select_left_btn.clicked.connect(self._select_left)
        self._select_right_btn.clicked.connect(self._select_right)
        self._swap_btn.clicked.connect(self._swap_paths)
        self._cancel_btn.clicked.connect(self.reject)
        self._confirm_btn.clicked.connect(self._on_confirm)

    def _on_mode_changed(self):
        self._left_path = None
        self._right_path = None
        self._left_path_label.setText("未选择")
        self._right_path_label.setText("未选择")
        self._left_path_label.setStyleSheet("color: #666666; padding: 8px; background-color: #f5f5f5; border-radius: 4px;")
        self._right_path_label.setStyleSheet("color: #666666; padding: 8px; background-color: #f5f5f5; border-radius: 4px;")
        self._check_can_confirm()

    def _select_left(self):
        if self._files_radio.isChecked():
            file_path, _ = QFileDialog.getOpenFileName(
                self,
                "选择第一个文件",
                "",
                "所有文件 (*.*);;配置文件 (*.ini *.json);;INI文件 (*.ini);;JSON文件 (*.json)"
            )
            if file_path:
                self._left_path = file_path
                self._update_path_label(self._left_path_label, file_path)
                self._check_can_confirm()
        else:
            dir_path = QFileDialog.getExistingDirectory(
                self,
                "选择第一个文件夹",
                "",
                QFileDialog.Option.ShowDirsOnly
            )
            if dir_path:
                self._left_path = dir_path
                self._update_path_label(self._left_path_label, dir_path)
                self._check_can_confirm()

    def _select_right(self):
        if self._files_radio.isChecked():
            file_path, _ = QFileDialog.getOpenFileName(
                self,
                "选择第二个文件",
                "",
                "所有文件 (*.*);;配置文件 (*.ini *.json);;INI文件 (*.ini);;JSON文件 (*.json)"
            )
            if file_path:
                self._right_path = file_path
                self._update_path_label(self._right_path_label, file_path)
                self._check_can_confirm()
        else:
            dir_path = QFileDialog.getExistingDirectory(
                self,
                "选择第二个文件夹",
                "",
                QFileDialog.Option.ShowDirsOnly
            )
            if dir_path:
                self._right_path = dir_path
                self._update_path_label(self._right_path_label, dir_path)
                self._check_can_confirm()

    def _update_path_label(self, label: QLabel, path: str):
        label.setText(path)
        label.setStyleSheet("color: #333333; padding: 8px; background-color: #e3f2fd; border-radius: 4px;")

    def _swap_paths(self):
        self._left_path, self._right_path = self._right_path, self._left_path
        left_text = self._left_path_label.text()
        right_text = self._right_path_label.text()
        left_style = self._left_path_label.styleSheet()
        right_style = self._right_path_label.styleSheet()
        
        self._left_path_label.setText(right_text)
        self._right_path_label.setText(left_text)
        self._left_path_label.setStyleSheet(right_style)
        self._right_path_label.setStyleSheet(left_style)

    def _check_can_confirm(self):
        can_confirm = bool(self._left_path and self._right_path)
        self._confirm_btn.setEnabled(can_confirm)

    def _on_confirm(self):
        if not self._left_path or not self._right_path:
            QMessageBox.warning(
                self,
                "提示",
                "请先选择两个文件或文件夹",
                QMessageBox.StandardButton.Ok
            )
            return

        left_path = Path(self._left_path)
        right_path = Path(self._right_path)

        if self._files_radio.isChecked():
            if not left_path.is_file():
                QMessageBox.warning(
                    self,
                    "错误",
                    f"第一个路径不是有效的文件:\n{self._left_path}",
                    QMessageBox.StandardButton.Ok
                )
                return
            if not right_path.is_file():
                QMessageBox.warning(
                    self,
                    "错误",
                    f"第二个路径不是有效的文件:\n{self._right_path}",
                    QMessageBox.StandardButton.Ok
                )
                return
            self._comparison_mode = "files"
        else:
            if not left_path.is_dir():
                QMessageBox.warning(
                    self,
                    "错误",
                    f"第一个路径不是有效的文件夹:\n{self._left_path}",
                    QMessageBox.StandardButton.Ok
                )
                return
            if not right_path.is_dir():
                QMessageBox.warning(
                    self,
                    "错误",
                    f"第二个路径不是有效的文件夹:\n{self._right_path}",
                    QMessageBox.StandardButton.Ok
                )
                return
            self._comparison_mode = "folders"

        self.accept()

    def get_selection(self) -> Tuple[str, str, str]:
        return self._left_path, self._right_path, self._comparison_mode
