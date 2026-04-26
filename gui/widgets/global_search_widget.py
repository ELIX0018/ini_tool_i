from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFileDialog, QMessageBox, QFrame, QButtonGroup, QRadioButton,
    QGroupBox, QListWidget, QListWidgetItem, QLineEdit, QSplitter,
    QCheckBox, QProgressBar, QScrollArea, QSizePolicy
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal, QObject
from PyQt6.QtGui import QFont
from typing import Optional, List, Set
from pathlib import Path
import os


class SearchWorker(QObject):
    file_found = pyqtSignal(str)
    search_finished = pyqtSignal(int)
    error_occurred = pyqtSignal(str)
    progress_updated = pyqtSignal(int, int)

    def __init__(self, search_path: str, target_word: str, 
                 search_in_content: bool, search_in_filename: bool,
                 valid_extensions: Set[str]):
        super().__init__()
        self._search_path = search_path
        self._target_word = target_word
        self._search_in_content = search_in_content
        self._search_in_filename = search_in_filename
        self._valid_extensions = valid_extensions
        self._is_cancelled = False

    def cancel(self):
        self._is_cancelled = True

    def run(self):
        try:
            search_path = Path(self._search_path)
            if not search_path.exists():
                self.error_occurred.emit(f"路径不存在: {self._search_path}")
                self.search_finished.emit(0)
                return

            all_files = []
            for root, dirs, files in os.walk(search_path):
                if self._is_cancelled:
                    break
                for file_name in files:
                    file_path = Path(root) / file_name
                    if self._valid_extensions:
                        if file_path.suffix.lower() not in self._valid_extensions:
                            continue
                    all_files.append(str(file_path))

            total_files = len(all_files)
            found_count = 0

            for idx, file_path in enumerate(all_files):
                if self._is_cancelled:
                    break

                self.progress_updated.emit(idx + 1, total_files)

                try:
                    file_path_obj = Path(file_path)
                    matched = False

                    if self._search_in_filename:
                        if self._target_word.lower() in file_path_obj.name.lower():
                            matched = True

                    if not matched and self._search_in_content:
                        try:
                            with open(file_path, 'r', encoding='utf-8', errors='replace') as f:
                                content = f.read()
                                if self._target_word in content:
                                    matched = True
                        except Exception:
                            continue

                    if matched:
                        found_count += 1
                        relative_path = str(file_path_obj.relative_to(search_path))
                        self.file_found.emit(relative_path)

                except Exception:
                    continue

            self.search_finished.emit(found_count)

        except Exception as e:
            self.error_occurred.emit(str(e))
            self.search_finished.emit(0)


class ReplaceWorker(QObject):
    replace_progress = pyqtSignal(int, int, str)
    replace_finished = pyqtSignal(int, int)
    error_occurred = pyqtSignal(str)

    def __init__(self, search_path: str, target_word: str, replace_word: str,
                 files_to_replace: List[str], search_in_content: bool):
        super().__init__()
        self._search_path = search_path
        self._target_word = target_word
        self._replace_word = replace_word
        self._files_to_replace = files_to_replace
        self._search_in_content = search_in_content
        self._is_cancelled = False

    def cancel(self):
        self._is_cancelled = True

    def run(self):
        try:
            total_files = len(self._files_to_replace)
            success_count = 0
            failed_count = 0

            for idx, relative_path in enumerate(self._files_to_replace):
                if self._is_cancelled:
                    break

                try:
                    full_path = str(Path(self._search_path) / relative_path)
                    
                    if self._search_in_content:
                        with open(full_path, 'r', encoding='utf-8', errors='replace') as f:
                            content = f.read()
                        
                        if self._target_word in content:
                            new_content = content.replace(self._target_word, self._replace_word)
                            with open(full_path, 'w', encoding='utf-8') as f:
                                f.write(new_content)
                            success_count += 1
                        else:
                            success_count += 1
                    else:
                        file_path_obj = Path(full_path)
                        parent_dir = file_path_obj.parent
                        new_name = file_path_obj.name.replace(self._target_word, self._replace_word)
                        new_path = parent_dir / new_name
                        
                        if new_path != file_path_obj:
                            if not new_path.exists():
                                os.rename(str(file_path_obj), str(new_path))
                                success_count += 1
                            else:
                                failed_count += 1
                        else:
                            success_count += 1

                    self.replace_progress.emit(idx + 1, total_files, relative_path)

                except Exception as e:
                    failed_count += 1
                    self.replace_progress.emit(idx + 1, total_files, f"错误: {relative_path} - {str(e)}")

            self.replace_finished.emit(success_count, failed_count)

        except Exception as e:
            self.error_occurred.emit(str(e))
            self.replace_finished.emit(0, 0)


class GlobalSearchWidget(QWidget):
    go_back_requested = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._search_path: Optional[str] = None
        self._found_files: List[str] = []
        self._search_thread: Optional[QThread] = None
        self._search_worker: Optional[SearchWorker] = None
        self._replace_thread: Optional[QThread] = None
        self._replace_worker: Optional[ReplaceWorker] = None
        self._is_searching = False
        self._is_replacing = False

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
        title_label = QLabel("全局搜索")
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

        path_group = QGroupBox("搜索路径")
        path_layout = QHBoxLayout(path_group)
        path_layout.setSpacing(10)

        self._path_edit = QLineEdit()
        self._path_edit.setPlaceholderText("请选择或输入搜索路径（默认使用首页根目录）")
        self._path_edit.setMinimumHeight(30)
        path_layout.addWidget(self._path_edit, 1)

        self._browse_btn = QPushButton("浏览...")
        self._browse_btn.setMinimumSize(80, 30)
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

        search_options_group = QGroupBox("搜索选项")
        search_options_layout = QVBoxLayout(search_options_group)

        input_layout = QHBoxLayout()
        input_layout.setSpacing(20)

        target_layout = QHBoxLayout()
        target_label = QLabel("目标词:")
        target_label.setFont(QFont("Microsoft YaHei", 10))
        target_layout.addWidget(target_label)
        self._target_edit = QLineEdit()
        self._target_edit.setPlaceholderText("请输入要搜索的内容")
        self._target_edit.setMinimumHeight(30)
        self._target_edit.setMinimumWidth(200)
        target_layout.addWidget(self._target_edit)
        input_layout.addLayout(target_layout)

        replace_layout = QHBoxLayout()
        replace_label = QLabel("替换词:")
        replace_label.setFont(QFont("Microsoft YaHei", 10))
        replace_layout.addWidget(replace_label)
        self._replace_edit = QLineEdit()
        self._replace_edit.setPlaceholderText("请输入替换内容（可选）")
        self._replace_edit.setMinimumHeight(30)
        self._replace_edit.setMinimumWidth(200)
        replace_layout.addWidget(self._replace_edit)
        input_layout.addLayout(replace_layout)

        search_options_layout.addLayout(input_layout)

        range_layout = QHBoxLayout()
        range_layout.setSpacing(30)

        range_label = QLabel("搜索范围:")
        range_label.setFont(QFont("Microsoft YaHei", 10))
        range_layout.addWidget(range_label)

        self._search_range_group = QButtonGroup(self)
        self._content_radio = QRadioButton("文件内容")
        self._content_radio.setChecked(True)
        self._content_radio.setFont(QFont("Microsoft YaHei", 10))
        self._search_range_group.addButton(self._content_radio)
        range_layout.addWidget(self._content_radio)

        self._filename_radio = QRadioButton("文件名")
        self._filename_radio.setFont(QFont("Microsoft YaHei", 10))
        self._search_range_group.addButton(self._filename_radio)
        range_layout.addWidget(self._filename_radio)

        self._both_radio = QRadioButton("全部")
        self._both_radio.setFont(QFont("Microsoft YaHei", 10))
        self._search_range_group.addButton(self._both_radio)
        range_layout.addWidget(self._both_radio)

        range_layout.addStretch()
        search_options_layout.addLayout(range_layout)

        file_types_label = QLabel("文件类型:")
        file_types_label.setFont(QFont("Microsoft YaHei", 10))
        search_options_layout.addWidget(file_types_label)

        file_types_layout = QHBoxLayout()
        file_types_layout.setSpacing(15)

        self._txt_check = QCheckBox("文本文件 (*.txt)")
        self._txt_check.setChecked(True)
        self._txt_check.setFont(QFont("Microsoft YaHei", 10))
        file_types_layout.addWidget(self._txt_check)

        self._json_check = QCheckBox("JSON文件 (*.json)")
        self._json_check.setChecked(True)
        self._json_check.setFont(QFont("Microsoft YaHei", 10))
        file_types_layout.addWidget(self._json_check)

        self._md_check = QCheckBox("Markdown文件 (*.md)")
        self._md_check.setChecked(True)
        self._md_check.setFont(QFont("Microsoft YaHei", 10))
        file_types_layout.addWidget(self._md_check)

        self._ini_check = QCheckBox("INI文件 (*.ini)")
        self._ini_check.setChecked(True)
        self._ini_check.setFont(QFont("Microsoft YaHei", 10))
        file_types_layout.addWidget(self._ini_check)

        self._xml_check = QCheckBox("XML文件 (*.xml)")
        self._xml_check.setChecked(True)
        self._xml_check.setFont(QFont("Microsoft YaHei", 10))
        file_types_layout.addWidget(self._xml_check)

        self._all_files_check = QCheckBox("所有可解析文件")
        self._all_files_check.setChecked(False)
        self._all_files_check.setFont(QFont("Microsoft YaHei", 10))
        file_types_layout.addWidget(self._all_files_check)

        file_types_layout.addStretch()
        search_options_layout.addLayout(file_types_layout)

        main_layout.addWidget(search_options_group)

        action_layout = QHBoxLayout()
        action_layout.setSpacing(15)

        self._search_btn = QPushButton("开始搜索")
        self._search_btn.setMinimumSize(120, 40)
        self._search_btn.setFont(QFont("Microsoft YaHei", 11, QFont.Weight.Bold))
        self._search_btn.setStyleSheet("""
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
        action_layout.addWidget(self._search_btn)

        self._stop_btn = QPushButton("停止搜索")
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

        self._replace_all_btn = QPushButton("一键替换")
        self._replace_all_btn.setMinimumSize(120, 40)
        self._replace_all_btn.setFont(QFont("Microsoft YaHei", 11, QFont.Weight.Bold))
        self._replace_all_btn.setEnabled(False)
        self._replace_all_btn.setStyleSheet("""
            QPushButton {
                background-color: #FF9800;
                color: white;
                border-radius: 4px;
                padding: 8px 20px;
            }
            QPushButton:hover {
                background-color: #F57C00;
            }
            QPushButton:disabled {
                background-color: #cccccc;
                color: #666666;
            }
        """)
        action_layout.addWidget(self._replace_all_btn)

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

        results_group = QGroupBox("搜索结果")
        results_group.setSizePolicy(self._create_expanding_size_policy())
        results_layout = QVBoxLayout(results_group)
        results_layout.setSpacing(10)
        results_layout.setContentsMargins(10, 10, 10, 10)

        results_header = QHBoxLayout()
        self._results_label = QLabel("找到 0 个文件")
        self._results_label.setFont(QFont("Microsoft YaHei", 10, QFont.Weight.Bold))
        results_header.addWidget(self._results_label)
        results_header.addStretch()

        self._clear_btn = QPushButton("清空结果")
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
        results_header.addWidget(self._clear_btn)
        results_layout.addLayout(results_header)

        self._results_list = QListWidget()
        self._results_list.setSizePolicy(self._create_expanding_size_policy())
        self._results_list.setStyleSheet("""
            QListWidget {
                background-color: #ffffff;
                border: 1px solid #cccccc;
                border-radius: 4px;
            }
            QListWidget::item {
                padding: 5px;
                border-bottom: 1px solid #f0f0f0;
                font-family: Consolas, monospace;
                font-size: 12px;
                min-height: 20px;
            }
            QListWidget::item:selected {
                background-color: #e3f2fd;
                color: #333333;
            }
        """)
        results_layout.addWidget(self._results_list, 1)

        main_layout.addWidget(results_group, 1)

    def _connect_signals(self):
        self._back_btn.clicked.connect(self._on_back_clicked)
        self._browse_btn.clicked.connect(self._on_browse_clicked)
        self._search_btn.clicked.connect(self._on_search_clicked)
        self._stop_btn.clicked.connect(self._on_stop_clicked)
        self._clear_btn.clicked.connect(self._on_clear_clicked)
        self._replace_all_btn.clicked.connect(self._on_replace_all_clicked)
        self._all_files_check.toggled.connect(self._on_all_files_toggled)

    def _on_all_files_toggled(self, checked: bool):
        if checked:
            self._txt_check.setEnabled(False)
            self._json_check.setEnabled(False)
            self._md_check.setEnabled(False)
            self._ini_check.setEnabled(False)
            self._xml_check.setEnabled(False)
        else:
            self._txt_check.setEnabled(True)
            self._json_check.setEnabled(True)
            self._md_check.setEnabled(True)
            self._ini_check.setEnabled(True)
            self._xml_check.setEnabled(True)

    def _on_back_clicked(self):
        if self._is_searching or self._is_replacing:
            reply = QMessageBox.question(
                self,
                "确认返回",
                "搜索或替换操作正在进行中，是否确定返回首页？\n当前操作将被取消。",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No
            )
            if reply != QMessageBox.StandardButton.Yes:
                return

            self._cancel_operations()

        self.go_back_requested.emit()

    def _on_browse_clicked(self):
        dir_path = QFileDialog.getExistingDirectory(
            self,
            "选择搜索路径",
            "",
            QFileDialog.Option.ShowDirsOnly
        )
        if dir_path:
            self._search_path = dir_path
            self._path_edit.setText(dir_path)

    def _get_valid_extensions(self) -> Set[str]:
        if self._all_files_check.isChecked():
            return set()

        extensions = set()
        if self._txt_check.isChecked():
            extensions.add('.txt')
        if self._json_check.isChecked():
            extensions.add('.json')
        if self._md_check.isChecked():
            extensions.add('.md')
        if self._ini_check.isChecked():
            extensions.add('.ini')
        if self._xml_check.isChecked():
            extensions.add('.xml')

        return extensions

    def _on_search_clicked(self):
        target_word = self._target_edit.text().strip()
        if not target_word:
            QMessageBox.warning(
                self,
                "提示",
                "请输入目标词",
                QMessageBox.StandardButton.Ok
            )
            return

        search_path = self._path_edit.text().strip()
        if not search_path:
            from gui.state import GlobalState
            if GlobalState.root_directory:
                search_path = GlobalState.root_directory
                self._path_edit.setText(search_path)
            else:
                QMessageBox.warning(
                    self,
                    "提示",
                    "请选择搜索路径或在首页设置根目录",
                    QMessageBox.StandardButton.Ok
                )
                return

        self._search_path = search_path

        search_in_content = self._content_radio.isChecked() or self._both_radio.isChecked()
        search_in_filename = self._filename_radio.isChecked() or self._both_radio.isChecked()

        valid_extensions = self._get_valid_extensions()

        self._found_files.clear()
        self._results_list.clear()
        self._results_label.setText("找到 0 个文件")
        self._file_count_label.setText("")
        self._progress_bar.setValue(0)
        self._replace_all_btn.setEnabled(False)

        self._is_searching = True
        self._search_btn.setEnabled(False)
        self._stop_btn.setEnabled(True)
        self._browse_btn.setEnabled(False)
        self._progress_label.setText("正在搜索...")

        self._search_thread = QThread()
        self._search_worker = SearchWorker(
            search_path, target_word, search_in_content, 
            search_in_filename, valid_extensions
        )
        self._search_worker.moveToThread(self._search_thread)

        self._search_thread.started.connect(self._search_worker.run)
        self._search_worker.file_found.connect(self._on_file_found)
        self._search_worker.search_finished.connect(self._on_search_finished)
        self._search_worker.error_occurred.connect(self._on_search_error)
        self._search_worker.progress_updated.connect(self._on_progress_updated)
        self._search_worker.search_finished.connect(self._search_thread.quit)
        self._search_worker.search_finished.connect(self._search_worker.deleteLater)
        self._search_thread.finished.connect(self._search_thread.deleteLater)

        self._search_thread.start()

    def _on_stop_clicked(self):
        self._cancel_operations()

    def _cancel_operations(self):
        if self._search_worker:
            self._search_worker.cancel()
        if self._replace_worker:
            self._replace_worker.cancel()

    def _on_file_found(self, relative_path: str):
        self._found_files.append(relative_path)
        item = QListWidgetItem(relative_path)
        item.setData(Qt.ItemDataRole.UserRole, relative_path)
        self._results_list.addItem(item)
        self._results_label.setText(f"找到 {len(self._found_files)} 个文件")

    def _on_progress_updated(self, current: int, total: int):
        if total > 0:
            percentage = int((current / total) * 100)
            self._progress_bar.setValue(percentage)
        self._file_count_label.setText(f"已扫描 {current}/{total} 个文件")

    def _on_search_finished(self, found_count: int):
        self._is_searching = False
        self._search_btn.setEnabled(True)
        self._stop_btn.setEnabled(False)
        self._browse_btn.setEnabled(True)
        self._progress_bar.setValue(100)
        
        if found_count > 0:
            self._progress_label.setText(f"搜索完成，共找到 {found_count} 个文件")
            self._replace_all_btn.setEnabled(True)
        else:
            self._progress_label.setText("搜索完成，未找到匹配的文件")

    def _on_search_error(self, error_msg: str):
        self._is_searching = False
        self._search_btn.setEnabled(True)
        self._stop_btn.setEnabled(False)
        self._browse_btn.setEnabled(True)
        self._progress_label.setText("搜索出错")
        
        QMessageBox.critical(
            self,
            "搜索错误",
            f"搜索过程中发生错误:\n{error_msg}",
            QMessageBox.StandardButton.Ok
        )

    def _on_clear_clicked(self):
        self._found_files.clear()
        self._results_list.clear()
        self._results_label.setText("找到 0 个文件")
        self._file_count_label.setText("")
        self._progress_bar.setValue(0)
        self._progress_label.setText("就绪")
        self._replace_all_btn.setEnabled(False)

    def _on_replace_all_clicked(self):
        if not self._found_files:
            QMessageBox.warning(
                self,
                "提示",
                "没有找到可替换的文件",
                QMessageBox.StandardButton.Ok
            )
            return

        target_word = self._target_edit.text().strip()
        replace_word = self._replace_edit.text()

        if not target_word:
            QMessageBox.warning(
                self,
                "提示",
                "请输入目标词",
                QMessageBox.StandardButton.Ok
            )
            return

        search_in_content = self._content_radio.isChecked() or self._both_radio.isChecked()

        reply = QMessageBox.question(
            self,
            "确认替换",
            f"即将对 {len(self._found_files)} 个文件执行替换操作。\n\n"
            f"目标词: \"{target_word}\"\n"
            f"替换为: \"{replace_word}\"\n\n"
            "此操作将直接修改文件内容，是否继续？",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )

        if reply != QMessageBox.StandardButton.Yes:
            return

        self._is_replacing = True
        self._search_btn.setEnabled(False)
        self._replace_all_btn.setEnabled(False)
        self._browse_btn.setEnabled(False)
        self._progress_label.setText("正在替换...")
        self._progress_bar.setValue(0)

        self._replace_thread = QThread()
        self._replace_worker = ReplaceWorker(
            self._search_path, target_word, replace_word,
            self._found_files.copy(), search_in_content
        )
        self._replace_worker.moveToThread(self._replace_thread)

        self._replace_thread.started.connect(self._replace_worker.run)
        self._replace_worker.replace_progress.connect(self._on_replace_progress)
        self._replace_worker.replace_finished.connect(self._on_replace_finished)
        self._replace_worker.error_occurred.connect(self._on_replace_error)
        self._replace_worker.replace_finished.connect(self._replace_thread.quit)
        self._replace_worker.replace_finished.connect(self._replace_worker.deleteLater)
        self._replace_thread.finished.connect(self._replace_thread.deleteLater)

        self._replace_thread.start()

    def _on_replace_progress(self, current: int, total: int, file_path: str):
        if total > 0:
            percentage = int((current / total) * 100)
            self._progress_bar.setValue(percentage)
        self._progress_label.setText(f"正在处理: {file_path}")

    def _on_replace_finished(self, success_count: int, failed_count: int):
        self._is_replacing = False
        self._search_btn.setEnabled(True)
        self._replace_all_btn.setEnabled(True)
        self._browse_btn.setEnabled(True)
        self._progress_bar.setValue(100)
        self._progress_label.setText(f"替换完成")

        if failed_count > 0:
            QMessageBox.warning(
                self,
                "替换完成",
                f"操作完成！\n\n"
                f"成功: {success_count} 个文件\n"
                f"失败: {failed_count} 个文件",
                QMessageBox.StandardButton.Ok
            )
        else:
            QMessageBox.information(
                self,
                "替换完成",
                f"操作成功！\n\n"
                f"共替换 {success_count} 个文件",
                QMessageBox.StandardButton.Ok
            )

    def _on_replace_error(self, error_msg: str):
        self._is_replacing = False
        self._search_btn.setEnabled(True)
        self._replace_all_btn.setEnabled(True)
        self._browse_btn.setEnabled(True)
        self._progress_label.setText("替换出错")

        QMessageBox.critical(
            self,
            "替换错误",
            f"替换过程中发生错误:\n{error_msg}",
            QMessageBox.StandardButton.Ok
        )

    def set_default_path(self, path: str):
        if path:
            self._search_path = path
            self._path_edit.setText(path)
