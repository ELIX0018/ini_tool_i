from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QSplitter, 
    QFrame, QPushButton, QTableWidget, QTableWidgetItem,
    QHeaderView, QMessageBox, QFileDialog, QMenu
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFont, QColor, QAction
from typing import Dict, List, Optional
from pathlib import Path

from core import FileComparison, FileComparisonResult


class FolderComparisonWidget(QWidget):
    open_file_comparison = pyqtSignal(str, str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._left_folder_path: Optional[str] = None
        self._right_folder_path: Optional[str] = None
        self._comparison_results: List[FileComparisonResult] = []
        
        self._setup_ui()
        self._connect_signals()

    def _setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setSpacing(10)
        main_layout.setContentsMargins(10, 10, 10, 10)

        header_frame = QFrame()
        header_frame.setFrameStyle(QFrame.Shape.StyledPanel)
        header_layout = QHBoxLayout(header_frame)
        header_layout.setSpacing(15)

        left_select_frame = QFrame()
        left_select_layout = QVBoxLayout(left_select_frame)
        left_select_layout.setSpacing(5)

        left_label = QLabel("左侧文件夹:")
        left_label.setFont(QFont("Microsoft YaHei", 9, QFont.Weight.Bold))
        left_select_layout.addWidget(left_label)

        left_path_layout = QHBoxLayout()
        self._left_path_label = QLabel("未选择")
        self._left_path_label.setStyleSheet("color: #666666; padding: 5px; background-color: #f5f5f5; border-radius: 3px;")
        self._left_path_label.setMinimumWidth(300)
        left_path_layout.addWidget(self._left_path_label)

        self._select_left_btn = QPushButton("选择文件夹")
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
        left_path_layout.addWidget(self._select_left_btn)
        left_select_layout.addLayout(left_path_layout)

        header_layout.addWidget(left_select_frame)

        self._compare_btn = QPushButton("开始对比")
        self._compare_btn.setMinimumSize(100, 40)
        self._compare_btn.setFont(QFont("Microsoft YaHei", 11, QFont.Weight.Bold))
        self._compare_btn.setEnabled(False)
        self._compare_btn.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50;
                color: white;
                border-radius: 5px;
                padding: 10px 20px;
            }
            QPushButton:disabled {
                background-color: #cccccc;
                color: #666666;
            }
            QPushButton:hover:enabled {
                background-color: #45a049;
            }
        """)
        header_layout.addWidget(self._compare_btn)

        right_select_frame = QFrame()
        right_select_layout = QVBoxLayout(right_select_frame)
        right_select_layout.setSpacing(5)

        right_label = QLabel("右侧文件夹:")
        right_label.setFont(QFont("Microsoft YaHei", 9, QFont.Weight.Bold))
        right_select_layout.addWidget(right_label)

        right_path_layout = QHBoxLayout()
        self._right_path_label = QLabel("未选择")
        self._right_path_label.setStyleSheet("color: #666666; padding: 5px; background-color: #f5f5f5; border-radius: 3px;")
        self._right_path_label.setMinimumWidth(300)
        right_path_layout.addWidget(self._right_path_label)

        self._select_right_btn = QPushButton("选择文件夹")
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
        right_path_layout.addWidget(self._select_right_btn)
        right_select_layout.addLayout(right_path_layout)

        header_layout.addWidget(right_select_frame)

        main_layout.addWidget(header_frame)

        legend_frame = QFrame()
        legend_layout = QHBoxLayout(legend_frame)
        legend_layout.setSpacing(20)
        legend_layout.setContentsMargins(10, 5, 10, 5)

        legend_label = QLabel("图例:")
        legend_label.setFont(QFont("Microsoft YaHei", 9, QFont.Weight.Bold))
        legend_layout.addWidget(legend_label)

        diff_label = QLabel("● 内容不同")
        diff_label.setStyleSheet("color: #FF0000;")
        legend_layout.addWidget(diff_label)

        left_only_label = QLabel("● 仅左侧存在")
        left_only_label.setStyleSheet("color: #FF9800;")
        legend_layout.addWidget(left_only_label)

        right_only_label = QLabel("● 仅右侧存在")
        right_only_label.setStyleSheet("color: #2196F3;")
        legend_layout.addWidget(right_only_label)

        same_label = QLabel("● 内容相同")
        same_label.setStyleSheet("color: #4CAF50;")
        legend_layout.addWidget(same_label)

        legend_layout.addStretch()

        main_layout.addWidget(legend_frame)

        table_frame = QFrame()
        table_frame.setFrameStyle(QFrame.Shape.StyledPanel)
        table_layout = QVBoxLayout(table_frame)
        table_layout.setContentsMargins(0, 0, 0, 0)

        self._table_widget = QTableWidget()
        self._table_widget.setColumnCount(4)
        self._table_widget.setHorizontalHeaderLabels([
            "状态", "文件名", "左侧文件", "右侧文件"
        ])
        self._table_widget.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self._table_widget.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self._table_widget.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        self._table_widget.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        self._table_widget.verticalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        self._table_widget.setMinimumHeight(400)
        self._table_widget.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self._table_widget.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self._table_widget.setAlternatingRowColors(True)
        self._table_widget.setStyleSheet("""
            QTableWidget {
                gridline-color: #e0e0e0;
                selection-background-color: #b3d7ff;
            }
            QTableWidget::item {
                padding: 5px;
            }
        """)

        table_layout.addWidget(self._table_widget)
        main_layout.addWidget(table_frame)

    def _connect_signals(self):
        self._select_left_btn.clicked.connect(self._select_left_folder)
        self._select_right_btn.clicked.connect(self._select_right_folder)
        self._compare_btn.clicked.connect(self._run_comparison)
        self._table_widget.cellDoubleClicked.connect(self._on_cell_double_clicked)
        self._table_widget.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self._table_widget.customContextMenuRequested.connect(self._show_context_menu)

    def _select_left_folder(self):
        dir_path = QFileDialog.getExistingDirectory(
            self,
            "选择左侧文件夹",
            "",
            QFileDialog.Option.ShowDirsOnly
        )

        if dir_path:
            self._left_folder_path = dir_path
            self._left_path_label.setText(dir_path)
            self._left_path_label.setStyleSheet("color: #333333; padding: 5px; background-color: #e3f2fd; border-radius: 3px;")
            self._check_can_compare()

    def _select_right_folder(self):
        dir_path = QFileDialog.getExistingDirectory(
            self,
            "选择右侧文件夹",
            "",
            QFileDialog.Option.ShowDirsOnly
        )

        if dir_path:
            self._right_folder_path = dir_path
            self._right_path_label.setText(dir_path)
            self._right_path_label.setStyleSheet("color: #333333; padding: 5px; background-color: #e3f2fd; border-radius: 3px;")
            self._check_can_compare()

    def _check_can_compare(self):
        can_compare = bool(self._left_folder_path) and bool(self._right_folder_path)
        self._compare_btn.setEnabled(can_compare)

    def _run_comparison(self):
        if not self._left_folder_path or not self._right_folder_path:
            return

        try:
            self._comparison_results = FileComparison.compare_directories(
                self._left_folder_path,
                self._right_folder_path
            )
            self._populate_table()
        except Exception as e:
            QMessageBox.critical(
                self,
                "对比失败",
                f"文件夹对比失败:\n{str(e)}",
                QMessageBox.StandardButton.Ok
            )

    def _populate_table(self):
        self._table_widget.clearContents()
        self._table_widget.setRowCount(len(self._comparison_results))

        for row, result in enumerate(self._comparison_results):
            status_item = QTableWidgetItem()
            if result.is_only_in_left:
                status_item.setText("仅左侧")
                status_item.setForeground(QColor("#FF9800"))
            elif result.is_only_in_right:
                status_item.setText("仅右侧")
                status_item.setForeground(QColor("#2196F3"))
            elif result.is_different:
                status_item.setText("不同")
                status_item.setForeground(QColor("#FF0000"))
            else:
                status_item.setText("相同")
                status_item.setForeground(QColor("#4CAF50"))
            self._table_widget.setItem(row, 0, status_item)

            name_item = QTableWidgetItem(result.file_name)
            if result.is_different:
                name_item.setForeground(QColor("#FF0000"))
                font = name_item.font()
                font.setBold(True)
                name_item.setFont(font)
            self._table_widget.setItem(row, 1, name_item)

            left_path_item = QTableWidgetItem(result.left_path or "-")
            if result.is_only_in_left:
                left_path_item.setForeground(QColor("#FF9800"))
            elif not result.left_path:
                left_path_item.setForeground(QColor("#999999"))
            self._table_widget.setItem(row, 2, left_path_item)

            right_path_item = QTableWidgetItem(result.right_path or "-")
            if result.is_only_in_right:
                right_path_item.setForeground(QColor("#2196F3"))
            elif not result.right_path:
                right_path_item.setForeground(QColor("#999999"))
            self._table_widget.setItem(row, 3, right_path_item)

    def _on_cell_double_clicked(self, row: int, column: int):
        if row < 0 or row >= len(self._comparison_results):
            return

        result = self._comparison_results[row]
        
        if result.left_path and result.right_path:
            self.open_file_comparison.emit(result.left_path, result.right_path)
        elif result.left_path:
            QMessageBox.information(
                self,
                "提示",
                f"该文件仅存在于左侧文件夹中:\n{result.left_path}",
                QMessageBox.StandardButton.Ok
            )
        elif result.right_path:
            QMessageBox.information(
                self,
                "提示",
                f"该文件仅存在于右侧文件夹中:\n{result.right_path}",
                QMessageBox.StandardButton.Ok
            )

    def _show_context_menu(self, pos):
        selected_rows = self._table_widget.selectedItems()
        if not selected_rows:
            return

        row = self._table_widget.currentRow()
        if row < 0 or row >= len(self._comparison_results):
            return

        result = self._comparison_results[row]

        menu = QMenu(self)

        if result.left_path and result.right_path:
            compare_action = QAction("对比文件内容", self)
            compare_action.triggered.connect(
                lambda: self.open_file_comparison.emit(result.left_path, result.right_path)
            )
            menu.addAction(compare_action)
            menu.addSeparator()

        if result.left_path:
            open_left_action = QAction("打开左侧文件", self)
            open_left_action.triggered.connect(
                lambda: self._open_file_in_explorer(result.left_path)
            )
            menu.addAction(open_left_action)

        if result.right_path:
            open_right_action = QAction("打开右侧文件", self)
            open_right_action.triggered.connect(
                lambda: self._open_file_in_explorer(result.right_path)
            )
            menu.addAction(open_right_action)

        menu.exec(self._table_widget.mapToGlobal(pos))

    def _open_file_in_explorer(self, file_path: str):
        import os
        import platform

        path = Path(file_path)
        if platform.system() == "Windows":
            os.startfile(str(path.parent))
        elif platform.system() == "Darwin":
            import subprocess
            subprocess.Popen(["open", str(path.parent)])
        else:
            import subprocess
            subprocess.Popen(["xdg-open", str(path.parent)])

    def set_folders(self, left_path: str, right_path: str):
        self._left_folder_path = left_path
        self._right_folder_path = right_path
        
        self._left_path_label.setText(left_path)
        self._left_path_label.setStyleSheet("color: #333333; padding: 5px; background-color: #e3f2fd; border-radius: 3px;")
        
        self._right_path_label.setText(right_path)
        self._right_path_label.setStyleSheet("color: #333333; padding: 5px; background-color: #e3f2fd; border-radius: 3px;")
        
        self._check_can_compare()
        self._run_comparison()
