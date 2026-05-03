from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFileDialog, QMessageBox, QFrame, QGroupBox, QListWidget,
    QListWidgetItem, QLineEdit, QSplitter, QProgressBar, QSizePolicy
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal, QObject
from PyQt6.QtGui import QFont, QColor
from typing import Optional, List, Dict
from pathlib import Path
import os
import sys


class DocumentScanner(QObject):
    document_found = pyqtSignal(dict)
    scan_finished = pyqtSignal(int)
    error_occurred = pyqtSignal(str)
    progress_updated = pyqtSignal(int, int)

    DOCUMENT_EXTENSIONS = {
        '.doc', '.docx',
        '.pdf',
        '.xls', '.xlsx', '.xlsm', '.xlsb',
        '.txt',
        '.md',
    }

    EXTENSION_CATEGORIES = {
        'Word': {'.doc', '.docx'},
        'PDF': {'.pdf'},
        'Excel': {'.xls', '.xlsx', '.xlsm', '.xlsb'},
        'Text': {'.txt'},
        'Markdown': {'.md'},
    }

    def __init__(self, scan_path: str):
        super().__init__()
        self._scan_path = scan_path
        self._is_cancelled = False

    def cancel(self):
        self._is_cancelled = True

    def _get_category(self, suffix: str) -> str:
        for category, extensions in self.EXTENSION_CATEGORIES.items():
            if suffix.lower() in extensions:
                return category
        return 'Other'

    def run(self):
        try:
            scan_path = Path(self._scan_path)
            if not scan_path.exists():
                self.error_occurred.emit(f"路径不存在: {self._scan_path}")
                self.scan_finished.emit(0)
                return

            parent_dir = scan_path.parent
            scan_target = parent_dir if parent_dir != scan_path else scan_path

            all_files = []
            if scan_target.exists() and scan_target.is_dir():
                for item in scan_target.iterdir():
                    if self._is_cancelled:
                        break
                    if item.is_file():
                        if item.suffix.lower() in self.DOCUMENT_EXTENSIONS:
                            all_files.append(str(item))

            total_files = len(all_files)
            found_count = 0

            for idx, file_path in enumerate(all_files):
                if self._is_cancelled:
                    break

                self.progress_updated.emit(idx + 1, total_files)

                try:
                    file_path_obj = Path(file_path)
                    stat = file_path_obj.stat()
                    doc_info = {
                        'full_path': str(file_path_obj),
                        'name': file_path_obj.name,
                        'suffix': file_path_obj.suffix.lower(),
                        'category': self._get_category(file_path_obj.suffix.lower()),
                        'size': stat.st_size,
                        'modified_time': stat.st_mtime,
                    }
                    found_count += 1
                    self.document_found.emit(doc_info)

                except Exception:
                    continue

            self.scan_finished.emit(found_count)

        except Exception as e:
            self.error_occurred.emit(str(e))
            self.scan_finished.emit(0)


class DocumentViewerWidget(QWidget):
    go_back_requested = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._documents: List[Dict] = []
        self._scan_thread: Optional[QThread] = None
        self._scanner: Optional[DocumentScanner] = None
        self._is_scanning = False

        self._setup_ui()
        self._connect_signals()

    def _create_expanding_size_policy(self) -> QSizePolicy:
        size_policy = QSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Expanding
        )
        size_policy.setHorizontalStretch(0)
        size_policy.setVerticalStretch(0)
        return size_policy

    def _setup_ui(self):
        self.setMinimumSize(1000, 700)

        main_layout = QVBoxLayout(self)
        main_layout.setSpacing(15)
        main_layout.setContentsMargins(20, 20, 20, 20)

        header_layout = QHBoxLayout()
        title_label = QLabel("文档阅览")
        title_label.setFont(QFont("Microsoft YaHei", 16, QFont.Weight.Bold))
        header_layout.addWidget(title_label)
        header_layout.addStretch()

        self._back_btn = QPushButton("返回首页")
        self._back_btn.setMinimumSize(100, 35)
        self._back_btn.setStyleSheet("""
            QPushButton {
                background-color: #757575;
                color: white;
                border-radius: 4px;
                padding: 5px 15px;
            }
            QPushButton:hover {
                background-color: #616161;
            }
        """)
        header_layout.addWidget(self._back_btn)
        main_layout.addLayout(header_layout)

        path_group = QGroupBox("扫描路径")
        path_layout = QHBoxLayout(path_group)
        path_layout.setSpacing(10)

        self._path_edit = QLineEdit()
        self._path_edit.setPlaceholderText("请选择根目录（将自动扫描同级目录下的文档）")
        self._path_edit.setMinimumHeight(30)
        self._path_edit.setReadOnly(True)
        path_layout.addWidget(self._path_edit, 1)

        self._browse_btn = QPushButton("选择根目录...")
        self._browse_btn.setMinimumSize(100, 30)
        self._browse_btn.setStyleSheet("""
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
        path_layout.addWidget(self._browse_btn)

        main_layout.addWidget(path_group)

        action_layout = QHBoxLayout()
        action_layout.setSpacing(15)

        self._scan_btn = QPushButton("开始扫描")
        self._scan_btn.setMinimumSize(120, 40)
        self._scan_btn.setFont(QFont("Microsoft YaHei", 11, QFont.Weight.Bold))
        self._scan_btn.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50;
                color: white;
                border-radius: 4px;
                padding: 8px 20px;
            }
            QPushButton:hover {
                background-color: #45a049;
            }
            QPushButton:disabled {
                background-color: #cccccc;
                color: #666666;
            }
        """)
        action_layout.addWidget(self._scan_btn)

        self._stop_btn = QPushButton("停止扫描")
        self._stop_btn.setMinimumSize(120, 40)
        self._stop_btn.setFont(QFont("Microsoft YaHei", 11, QFont.Weight.Bold))
        self._stop_btn.setEnabled(False)
        self._stop_btn.setStyleSheet("""
            QPushButton {
                background-color: #f44336;
                color: white;
                border-radius: 4px;
                padding: 8px 20px;
            }
            QPushButton:hover {
                background-color: #d32f2f;
            }
            QPushButton:disabled {
                background-color: #cccccc;
                color: #666666;
            }
        """)
        action_layout.addWidget(self._stop_btn)

        action_layout.addStretch()

        self._refresh_btn = QPushButton("刷新")
        self._refresh_btn.setMinimumSize(100, 40)
        self._refresh_btn.setFont(QFont("Microsoft YaHei", 11, QFont.Weight.Bold))
        self._refresh_btn.setStyleSheet("""
            QPushButton {
                background-color: #FF9800;
                color: white;
                border-radius: 4px;
                padding: 8px 20px;
            }
            QPushButton:hover {
                background-color: #F57C00;
            }
        """)
        action_layout.addWidget(self._refresh_btn)

        main_layout.addLayout(action_layout)

        progress_frame = QFrame()
        progress_frame.setFrameStyle(QFrame.Shape.StyledPanel)
        progress_layout = QVBoxLayout(progress_frame)
        progress_layout.setSpacing(10)

        progress_info_layout = QHBoxLayout()
        self._progress_label = QLabel("就绪")
        self._progress_label.setFont(QFont("Microsoft YaHei", 10))
        progress_info_layout.addWidget(self._progress_label)
        progress_info_layout.addStretch()
        self._file_count_label = QLabel("")
        self._file_count_label.setFont(QFont("Microsoft YaHei", 10))
        progress_info_layout.addWidget(self._file_count_label)
        progress_layout.addLayout(progress_info_layout)

        self._progress_bar = QProgressBar()
        self._progress_bar.setMinimumHeight(20)
        self._progress_bar.setValue(0)
        progress_layout.addWidget(self._progress_bar)

        main_layout.addWidget(progress_frame)

        documents_group = QGroupBox("文档列表（双击打开）")
        documents_group.setSizePolicy(self._create_expanding_size_policy())
        documents_layout = QVBoxLayout(documents_group)
        documents_layout.setSpacing(10)
        documents_layout.setContentsMargins(10, 10, 10, 10)

        documents_header = QHBoxLayout()
        self._documents_label = QLabel("找到 0 个文档")
        self._documents_label.setFont(QFont("Microsoft YaHei", 10, QFont.Weight.Bold))
        documents_header.addWidget(self._documents_label)
        documents_header.addStretch()

        self._clear_btn = QPushButton("清空列表")
        self._clear_btn.setMinimumSize(80, 30)
        self._clear_btn.setStyleSheet("""
            QPushButton {
                background-color: #757575;
                color: white;
                border-radius: 4px;
                padding: 5px 10px;
            }
            QPushButton:hover {
                background-color: #616161;
            }
        """)
        documents_header.addWidget(self._clear_btn)
        documents_layout.addLayout(documents_header)

        self._documents_list = QListWidget()
        self._documents_list.setSizePolicy(self._create_expanding_size_policy())
        self._documents_list.setStyleSheet("""
            QListWidget {
                background-color: #ffffff;
                border: 1px solid #cccccc;
                border-radius: 4px;
            }
            QListWidget::item {
                padding: 8px;
                border-bottom: 1px solid #f0f0f0;
                font-family: "Microsoft YaHei", sans-serif;
                font-size: 13px;
                min-height: 25px;
            }
            QListWidget::item:selected {
                background-color: #e3f2fd;
                color: #333333;
            }
            QListWidget::item:hover {
                background-color: #f5f5f5;
            }
        """)
        documents_layout.addWidget(self._documents_list, 1)

        main_layout.addWidget(documents_group, 1)

        hint_label = QLabel("提示：双击文档将使用系统默认程序打开")
        hint_label.setFont(QFont("Microsoft YaHei", 9))
        hint_label.setStyleSheet("color: #666666;")
        main_layout.addWidget(hint_label)

    def _connect_signals(self):
        self._back_btn.clicked.connect(self._on_back_clicked)
        self._browse_btn.clicked.connect(self._on_browse_clicked)
        self._scan_btn.clicked.connect(self._on_scan_clicked)
        self._stop_btn.clicked.connect(self._on_stop_clicked)
        self._refresh_btn.clicked.connect(self._on_refresh_clicked)
        self._clear_btn.clicked.connect(self._on_clear_clicked)
        self._documents_list.itemDoubleClicked.connect(self._on_item_double_clicked)

    def _on_back_clicked(self):
        if self._is_scanning:
            reply = QMessageBox.question(
                self,
                "确认返回",
                "扫描操作正在进行中，是否确定返回首页？\n当前操作将被取消。",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No
            )
            if reply != QMessageBox.StandardButton.Yes:
                return

            self._cancel_scan()

        self.go_back_requested.emit()

    def _on_browse_clicked(self):
        from gui.state import GlobalState
        start_dir = GlobalState.root_directory if GlobalState.root_directory else ""

        dir_path = QFileDialog.getExistingDirectory(
            self,
            "选择根目录",
            start_dir,
            QFileDialog.Option.ShowDirsOnly
        )
        if dir_path:
            self._path_edit.setText(dir_path)

    def set_default_path(self, path: str):
        if path:
            self._path_edit.setText(path)

    def _format_file_size(self, size: int) -> str:
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size < 1024.0:
                return f"{size:.1f} {unit}"
            size /= 1024.0
        return f"{size:.1f} TB"

    def _on_scan_clicked(self):
        scan_path = self._path_edit.text().strip()
        if not scan_path:
            from gui.state import GlobalState
            if GlobalState.root_directory:
                scan_path = GlobalState.root_directory
                self._path_edit.setText(scan_path)
            else:
                QMessageBox.warning(
                    self,
                    "提示",
                    "请先选择根目录或在首页设置根目录",
                    QMessageBox.StandardButton.Ok
                )
                return

        self._documents.clear()
        self._documents_list.clear()
        self._documents_label.setText("找到 0 个文档")
        self._file_count_label.setText("")
        self._progress_bar.setValue(0)

        self._is_scanning = True
        self._scan_btn.setEnabled(False)
        self._stop_btn.setEnabled(True)
        self._browse_btn.setEnabled(False)
        self._refresh_btn.setEnabled(False)
        self._progress_label.setText("正在扫描...")

        self._scan_thread = QThread()
        self._scanner = DocumentScanner(scan_path)
        self._scanner.moveToThread(self._scan_thread)

        self._scan_thread.started.connect(self._scanner.run)
        self._scanner.document_found.connect(self._on_document_found)
        self._scanner.scan_finished.connect(self._on_scan_finished)
        self._scanner.error_occurred.connect(self._on_scan_error)
        self._scanner.progress_updated.connect(self._on_progress_updated)
        self._scanner.scan_finished.connect(self._scan_thread.quit)
        self._scanner.scan_finished.connect(self._scanner.deleteLater)
        self._scan_thread.finished.connect(self._scan_thread.deleteLater)

        self._scan_thread.start()

    def _on_stop_clicked(self):
        self._cancel_scan()

    def _cancel_scan(self):
        if self._scanner:
            self._scanner.cancel()

    def _on_document_found(self, doc_info: dict):
        self._documents.append(doc_info)

        display_text = (
            f"[{doc_info['category']}] {doc_info['name']} "
            f"({self._format_file_size(doc_info['size'])})"
        )
        item = QListWidgetItem(display_text)
        item.setData(Qt.ItemDataRole.UserRole, doc_info['full_path'])
        item.setData(Qt.ItemDataRole.UserRole + 1, doc_info['category'])

        category_colors = {
            'Word': QColor(25, 118, 210),
            'PDF': QColor(198, 40, 40),
            'Excel': QColor(46, 125, 50),
            'Text': QColor(96, 125, 139),
            'Markdown': QColor(106, 27, 154),
        }
        item.setForeground(category_colors.get(doc_info['category'], QColor(0, 0, 0)))

        self._documents_list.addItem(item)
        self._documents_label.setText(f"找到 {len(self._documents)} 个文档")

    def _on_progress_updated(self, current: int, total: int):
        if total > 0:
            percentage = int((current / total) * 100)
            self._progress_bar.setValue(percentage)
        self._file_count_label.setText(f"已扫描 {current}/{total} 个文件")

    def _on_scan_finished(self, found_count: int):
        self._is_scanning = False
        self._scan_btn.setEnabled(True)
        self._stop_btn.setEnabled(False)
        self._browse_btn.setEnabled(True)
        self._refresh_btn.setEnabled(True)
        self._progress_bar.setValue(100)

        if found_count > 0:
            self._progress_label.setText(f"扫描完成，共找到 {found_count} 个文档")
        else:
            self._progress_label.setText("扫描完成，未找到文档")

    def _on_scan_error(self, error_msg: str):
        self._is_scanning = False
        self._scan_btn.setEnabled(True)
        self._stop_btn.setEnabled(False)
        self._browse_btn.setEnabled(True)
        self._refresh_btn.setEnabled(True)
        self._progress_label.setText("扫描出错")

        QMessageBox.critical(
            self,
            "扫描错误",
            f"扫描过程中发生错误:\n{error_msg}",
            QMessageBox.StandardButton.Ok
        )

    def _on_refresh_clicked(self):
        self._on_scan_clicked()

    def _on_clear_clicked(self):
        self._documents.clear()
        self._documents_list.clear()
        self._documents_label.setText("找到 0 个文档")
        self._file_count_label.setText("")
        self._progress_bar.setValue(0)
        self._progress_label.setText("就绪")

    def _open_file_with_system(self, file_path: str):
        file_path_obj = Path(file_path)
        if not file_path_obj.exists():
            QMessageBox.warning(
                self,
                "文件不存在",
                f"文件不存在或已被删除:\n{file_path}",
                QMessageBox.StandardButton.Ok
            )
            return

        try:
            if sys.platform == 'win32':
                os.startfile(str(file_path_obj))
            elif sys.platform == 'darwin':
                import subprocess
                subprocess.run(['open', str(file_path_obj)], check=False)
            else:
                import subprocess
                subprocess.run(['xdg-open', str(file_path_obj)], check=False)
        except Exception as e:
            QMessageBox.warning(
                self,
                "打开文件失败",
                f"无法打开文件:\n{file_path}\n\n错误信息: {str(e)}",
                QMessageBox.StandardButton.Ok
            )

    def _on_item_double_clicked(self, item: QListWidgetItem):
        file_path = item.data(Qt.ItemDataRole.UserRole)
        if file_path:
            self._open_file_with_system(file_path)
