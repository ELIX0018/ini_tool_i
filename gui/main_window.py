from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QMenuBar, QMenu, QToolBar, QStatusBar,
    QFileDialog, QMessageBox, QSplitter, QLabel,
    QFrame, QPushButton, QSizePolicy, QStackedWidget, QDialog
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QAction, QIcon, QFont
from pathlib import Path
from typing import Optional

from core import ConfigManager, HistoryManager, FileChangeRecord, OperationType
from gui.widgets import (
    ConfigEditorWidget, PathMappingDialog,
    DiffEditorWidget, FolderComparisonWidget, FileComparisonDialog,
    BatchModifyDialog, GlobalSearchWidget, HistoryDialog,
    DocumentViewerWidget
)
from gui.state import GlobalState


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self._config_manager = ConfigManager()
        self._is_modified = False
        self._current_file_label: Optional[QLabel] = None
        self._current_view: str = "welcome"

        self._setup_ui()
        self._setup_menu_bar()
        self._setup_toolbar()
        self._setup_status_bar()
        self._connect_signals()
        self._update_ui_state()

    def _setup_ui(self):
        self.setWindowTitle("配置文件编辑器")
        self.setMinimumSize(1000, 700)
        self.resize(1200, 800)

        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        main_layout = QVBoxLayout(central_widget)
        main_layout.setSpacing(0)
        main_layout.setContentsMargins(0, 0, 0, 0)

        self._stacked_widget = QStackedWidget()

        welcome_frame = QFrame()
        welcome_frame.setStyleSheet("background-color: #f0f0f0;")
        welcome_layout = QVBoxLayout(welcome_frame)
        welcome_layout.setSpacing(0)
        welcome_layout.setContentsMargins(20, 20, 20, 20)

        btn_layout = QHBoxLayout()
        btn_layout.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        btn_layout.setSpacing(20)

        self.path_mapping_btn = QPushButton("路径映射")
        self.path_mapping_btn.setMinimumSize(140, 60)
        self.path_mapping_btn.setFont(QFont("Microsoft YaHei", 11))
        self.path_mapping_btn.setStyleSheet("""
            QPushButton {
                background-color: #2196F3;
                color: white;
                border-radius: 8px;
                padding: 10px;
            }
            QPushButton:hover {
                background-color: #1976D2;
            }
        """)
        self.path_mapping_btn.clicked.connect(self._on_path_mapping_clicked)
        btn_layout.addWidget(self.path_mapping_btn)

        self.pid_modify_btn = QPushButton("PID修改")
        self.pid_modify_btn.setMinimumSize(140, 60)
        self.pid_modify_btn.setFont(QFont("Microsoft YaHei", 11))
        self.pid_modify_btn.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50;
                color: white;
                border-radius: 8px;
                padding: 10px;
            }
            QPushButton:hover {
                background-color: #45a049;
            }
        """)
        self.pid_modify_btn.clicked.connect(self._on_pid_modify_clicked)
        btn_layout.addWidget(self.pid_modify_btn)

        self.file_compare_btn = QPushButton("文件对比")
        self.file_compare_btn.setMinimumSize(140, 60)
        self.file_compare_btn.setFont(QFont("Microsoft YaHei", 11))
        self.file_compare_btn.setStyleSheet("""
            QPushButton {
                background-color: #FF9800;
                color: white;
                border-radius: 8px;
                padding: 10px;
            }
            QPushButton:hover {
                background-color: #F57C00;
            }
        """)
        self.file_compare_btn.clicked.connect(self._on_file_compare_clicked)
        btn_layout.addWidget(self.file_compare_btn)

        self.batch_modify_btn = QPushButton("批量修改")
        self.batch_modify_btn.setMinimumSize(140, 60)
        self.batch_modify_btn.setFont(QFont("Microsoft YaHei", 11))
        self.batch_modify_btn.setStyleSheet("""
            QPushButton {
                background-color: #9C27B0;
                color: white;
                border-radius: 8px;
                padding: 10px;
            }
            QPushButton:hover {
                background-color: #7B1FA2;
            }
        """)
        self.batch_modify_btn.clicked.connect(self._on_batch_modify_clicked)
        btn_layout.addWidget(self.batch_modify_btn)

        self.history_btn = QPushButton("修改历史")
        self.history_btn.setMinimumSize(140, 60)
        self.history_btn.setFont(QFont("Microsoft YaHei", 11))
        self.history_btn.setStyleSheet("""
            QPushButton {
                background-color: #607D8B;
                color: white;
                border-radius: 8px;
                padding: 10px;
            }
            QPushButton:hover {
                background-color: #546E7A;
            }
        """)
        self.history_btn.clicked.connect(self._on_history_clicked)
        btn_layout.addWidget(self.history_btn)

        self.doc_viewer_btn = QPushButton("文档阅览")
        self.doc_viewer_btn.setMinimumSize(140, 60)
        self.doc_viewer_btn.setFont(QFont("Microsoft YaHei", 11))
        self.doc_viewer_btn.setStyleSheet("""
            QPushButton {
                background-color: #00BCD4;
                color: white;
                border-radius: 8px;
                padding: 10px;
            }
            QPushButton:hover {
                background-color: #0097A7;
            }
        """)
        self.doc_viewer_btn.clicked.connect(self._on_doc_viewer_clicked)
        btn_layout.addWidget(self.doc_viewer_btn)

        welcome_layout.addLayout(btn_layout)
        welcome_layout.addStretch()

        self.welcome_frame = welcome_frame
        self._stacked_widget.addWidget(welcome_frame)

        self.editor_widget = ConfigEditorWidget()
        self._stacked_widget.addWidget(self.editor_widget)

        self._folder_comparison_widget = FolderComparisonWidget()
        self._stacked_widget.addWidget(self._folder_comparison_widget)

        self._diff_editor_widget = DiffEditorWidget()
        self._stacked_widget.addWidget(self._diff_editor_widget)

        self._global_search_widget = GlobalSearchWidget()
        self._stacked_widget.addWidget(self._global_search_widget)

        self._document_viewer_widget = DocumentViewerWidget()
        self._stacked_widget.addWidget(self._document_viewer_widget)

        main_layout.addWidget(self._stacked_widget)

    def _setup_menu_bar(self):
        menu_bar = self.menuBar()

        file_menu = menu_bar.addMenu("文件(&F)")

        self.open_action = QAction("打开(&O)", self)
        self.open_action.setShortcut("Ctrl+O")
        self.open_action.triggered.connect(self._open_file)
        file_menu.addAction(self.open_action)

        file_menu.addSeparator()

        self.save_action = QAction("保存(&S)", self)
        self.save_action.setShortcut("Ctrl+S")
        self.save_action.triggered.connect(self._save_file)
        file_menu.addAction(self.save_action)

        self.save_as_action = QAction("另存为(&A)...", self)
        self.save_as_action.setShortcut("Ctrl+Shift+S")
        self.save_as_action.triggered.connect(self._save_file_as)
        file_menu.addAction(self.save_as_action)

        file_menu.addSeparator()

        self.close_action = QAction("关闭(&C)", self)
        self.close_action.setShortcut("Ctrl+W")
        self.close_action.triggered.connect(self._close_file)
        file_menu.addAction(self.close_action)

        file_menu.addSeparator()

        exit_action = QAction("退出(&X)", self)
        exit_action.setShortcut("Ctrl+Q")
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)

        compare_menu = menu_bar.addMenu("对比(&C)")

        self.compare_files_action = QAction("文件对比(&F)", self)
        self.compare_files_action.setShortcut("Ctrl+Shift+F")
        self.compare_files_action.triggered.connect(self._on_file_compare_clicked)
        compare_menu.addAction(self.compare_files_action)

        self.compare_folders_action = QAction("文件夹对比(&D)", self)
        self.compare_folders_action.setShortcut("Ctrl+Shift+D")
        self.compare_folders_action.triggered.connect(self._on_folder_compare_clicked)
        compare_menu.addAction(self.compare_folders_action)

        compare_menu.addSeparator()

        self.go_back_action = QAction("返回首页(&B)", self)
        self.go_back_action.setShortcut("Ctrl+B")
        self.go_back_action.triggered.connect(self._go_back_to_welcome)
        compare_menu.addAction(self.go_back_action)

        search_menu = menu_bar.addMenu("搜索(&S)")

        self.global_search_action = QAction("全局搜索(&G)", self)
        self.global_search_action.setShortcut("Ctrl+Shift+G")
        self.global_search_action.triggered.connect(self._on_global_search_clicked)
        search_menu.addAction(self.global_search_action)

        help_menu = menu_bar.addMenu("帮助(&H)")

        self.history_action = QAction("修改历史(&H)", self)
        self.history_action.setShortcut("Ctrl+Alt+H")
        self.history_action.triggered.connect(self._on_history_clicked)
        help_menu.addAction(self.history_action)

        help_menu.addSeparator()

        about_action = QAction("关于(&A)", self)
        about_action.triggered.connect(self._show_about)
        help_menu.addAction(about_action)

    def _setup_toolbar(self):
        toolbar = self.addToolBar("主工具栏")
        toolbar.setMovable(False)
        toolbar.setStyleSheet("QToolBar { padding: 5px; }")

        self.root_dir_action = QAction("根目录", self)
        self.root_dir_action.triggered.connect(self._select_root_directory)
        toolbar.addAction(self.root_dir_action)

        toolbar.addSeparator()

        self.pid_select_action = QAction("PID选择", self)
        self.pid_select_action.triggered.connect(self._select_pid_file)
        toolbar.addAction(self.pid_select_action)

        toolbar.addSeparator()

        self.file_compare_action = QAction("文件对比", self)
        self.file_compare_action.triggered.connect(self._on_file_compare_clicked)
        toolbar.addAction(self.file_compare_action)

        toolbar.addSeparator()

        self.save_action_toolbar = QAction("保存", self)
        self.save_action_toolbar.setShortcut("Ctrl+S")
        self.save_action_toolbar.triggered.connect(self._save_file)
        toolbar.addAction(self.save_action_toolbar)

        toolbar.addSeparator()

        self.close_action_toolbar = QAction("关闭", self)
        self.close_action_toolbar.setShortcut("Ctrl+W")
        self.close_action_toolbar.triggered.connect(self._close_file)
        toolbar.addAction(self.close_action_toolbar)

        toolbar.addSeparator()

        self.history_action_toolbar = QAction("修改历史", self)
        self.history_action_toolbar.setShortcut("Ctrl+Alt+H")
        self.history_action_toolbar.triggered.connect(self._on_history_clicked)
        toolbar.addAction(self.history_action_toolbar)

        toolbar.addSeparator()

        self.go_home_action = QAction("首页", self)
        self.go_home_action.setShortcut("Ctrl+H")
        self.go_home_action.triggered.connect(self._go_back_to_welcome)
        toolbar.addAction(self.go_home_action)

    def _setup_status_bar(self):
        status_bar = self.statusBar()
        status_bar.showMessage("就绪")

        self._current_file_label = QLabel("未打开文件")
        self._current_file_label.setStyleSheet("color: #666666; padding-left: 10px;")
        status_bar.addWidget(self._current_file_label)

    def _connect_signals(self):
        self.editor_widget.data_changed.connect(self._on_data_changed)
        self._folder_comparison_widget.open_file_comparison.connect(self._open_file_comparison)
        self._diff_editor_widget.content_changed.connect(self._on_diff_content_changed)
        self._global_search_widget.go_back_requested.connect(self._go_back_to_welcome)
        self._document_viewer_widget.go_back_requested.connect(self._go_back_to_welcome)

    def _update_ui_state(self):
        has_file = self._config_manager.current_file is not None

        if has_file:
            self._current_view = "editor"
            self._stacked_widget.setCurrentWidget(self.editor_widget)
        elif self._current_view == "folder_compare":
            self._stacked_widget.setCurrentWidget(self._folder_comparison_widget)
        elif self._current_view == "diff_editor":
            self._stacked_widget.setCurrentWidget(self._diff_editor_widget)
        elif self._current_view == "global_search":
            self._stacked_widget.setCurrentWidget(self._global_search_widget)
        elif self._current_view == "document_viewer":
            self._stacked_widget.setCurrentWidget(self._document_viewer_widget)
        else:
            self._current_view = "welcome"
            self._stacked_widget.setCurrentWidget(self.welcome_frame)

        self.save_action.setEnabled(has_file and self._is_modified)
        self.save_as_action.setEnabled(has_file)
        self.close_action.setEnabled(has_file)

        if not has_file and self._current_view == "welcome":
            self.root_dir_action.setVisible(True)
            self.pid_select_action.setVisible(True)
            self.file_compare_action.setVisible(True)
            self.save_action_toolbar.setVisible(False)
            self.close_action_toolbar.setVisible(False)
            self.go_home_action.setVisible(False)
        else:
            self.root_dir_action.setVisible(False)
            self.pid_select_action.setVisible(False)
            self.file_compare_action.setVisible(False)
            self.save_action_toolbar.setVisible(has_file)
            self.close_action_toolbar.setVisible(has_file or self._current_view != "welcome")
            self.go_home_action.setVisible(self._current_view != "welcome")

        if has_file:
            file_name = Path(self._config_manager.current_file).name
            modified_indicator = " *" if self._is_modified else ""
            self.setWindowTitle(f"{file_name}{modified_indicator} - 配置文件编辑器")
            self._current_file_label.setText(f"当前文件: {self._config_manager.current_file}")
        elif self._current_view == "folder_compare":
            self.setWindowTitle("文件夹对比 - 配置文件编辑器")
            self._current_file_label.setText("文件夹对比模式")
        elif self._current_view == "diff_editor":
            self.setWindowTitle("文件内容对比 - 配置文件编辑器")
            self._current_file_label.setText("文件内容对比模式")
        elif self._current_view == "global_search":
            self.setWindowTitle("全局搜索 - 配置文件编辑器")
            self._current_file_label.setText("全局搜索模式")
        elif self._current_view == "document_viewer":
            self.setWindowTitle("文档阅览 - 配置文件编辑器")
            self._current_file_label.setText("文档阅览模式")
        else:
            self.setWindowTitle("配置文件编辑器")
            self._current_file_label.setText("未打开文件")

        if not has_file and self._current_view == "welcome":
            self.statusBar().showMessage("就绪")

    def _open_file(self):
        if self._is_modified:
            if not self._confirm_save_changes():
                return

        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "打开配置文件",
            "",
            "配置文件 (*.ini *.json);;INI文件 (*.ini);;JSON文件 (*.json);;所有文件 (*.*)"
        )

        if not file_path:
            return

        try:
            self._config_manager.load_file(file_path)
            self.editor_widget.set_data(self._config_manager.get_all_data())
            self._is_modified = False
            self._current_view = "editor"
            self._update_ui_state()
            self.statusBar().showMessage(f"已打开: {file_path}")
        except Exception as e:
            QMessageBox.critical(
                self,
                "打开文件失败",
                f"无法打开文件:\n{str(e)}",
                QMessageBox.StandardButton.Ok
            )

    def _confirm_save_changes(self) -> bool:
        reply = QMessageBox.question(
            self,
            "保存更改",
            "文件已被修改，是否保存更改？",
            QMessageBox.StandardButton.Save |
            QMessageBox.StandardButton.Discard |
            QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.Save
        )

        if reply == QMessageBox.StandardButton.Save:
            return self._save_file()
        elif reply == QMessageBox.StandardButton.Discard:
            return True
        else:
            return False

    def _save_file(self) -> bool:
        if not self._config_manager.current_file:
            return False

        file_path = self._config_manager.current_file
        original_content = ""
        
        try:
            with open(file_path, 'r', encoding='utf-8', errors='replace') as f:
                original_content = f.read()
        except Exception:
            original_content = ""

        try:
            modified_data = self.editor_widget.get_modified_data()
            for section, key_values in modified_data.items():
                for key, value in key_values.items():
                    self._config_manager.update_value(section, key, value)

            self._config_manager.save_changes()
            
            try:
                with open(file_path, 'r', encoding='utf-8', errors='replace') as f:
                    modified_content = f.read()
                
                if original_content != modified_content:
                    history_manager = HistoryManager()
                    file_change = FileChangeRecord(
                        file_path=file_path,
                        original_content=original_content,
                        modified_content=modified_content
                    )
                    history_manager.create_record(
                        operation_type=OperationType.SAVE,
                        description=f"保存文件: {Path(file_path).name}",
                        file_changes=[file_change]
                    )
            except Exception:
                pass

            self._is_modified = False
            self.editor_widget.clear_modified_flags()
            self._update_ui_state()
            self.statusBar().showMessage(f"已保存: {self._config_manager.current_file}")
            return True
        except Exception as e:
            QMessageBox.critical(
                self,
                "保存文件失败",
                f"无法保存文件:\n{str(e)}",
                QMessageBox.StandardButton.Ok
            )
            return False

    def _save_file_as(self):
        if not self._config_manager.current_file:
            return

        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "另存为",
            "",
            "配置文件 (*.ini *.json);;INI文件 (*.ini);;JSON文件 (*.json);;所有文件 (*.*)"
        )

        if not file_path:
            return

        try:
            current_ext = Path(file_path).suffix.lower()
            original_ext = Path(self._config_manager.current_file).suffix.lower()

            if current_ext not in ['.ini', '.json']:
                QMessageBox.warning(
                    self,
                    "不支持的格式",
                    "请选择 .ini 或 .json 格式的文件",
                    QMessageBox.StandardButton.Ok
                )
                return

            modified_data = self.editor_widget.get_modified_data()
            
            if current_ext == '.json':
                from core.config_parser import ConfigParser
                ConfigParser.save_json(file_path, modified_data)
            else:
                from core.config_parser import ConfigParser
                ConfigParser.save_standard_ini(file_path, modified_data)

            self._is_modified = False
            self._config_manager.load_file(file_path)
            self._update_ui_state()
            self.statusBar().showMessage(f"已另存为: {file_path}")
        except Exception as e:
            QMessageBox.critical(
                self,
                "保存文件失败",
                f"无法保存文件:\n{str(e)}",
                QMessageBox.StandardButton.Ok
            )

    def _close_file(self):
        if self._current_view == "diff_editor":
            if self._diff_editor_widget.has_modifications():
                reply = QMessageBox.question(
                    self,
                    "保存更改",
                    "对比的文件有未保存的修改，是否返回首页？",
                    QMessageBox.StandardButton.Yes |
                    QMessageBox.StandardButton.No,
                    QMessageBox.StandardButton.No
                )
                if reply != QMessageBox.StandardButton.Yes:
                    return
            self._current_view = "welcome"
            self._update_ui_state()
            self.statusBar().showMessage("已返回首页")
        elif self._current_view == "folder_compare":
            self._current_view = "welcome"
            self._update_ui_state()
            self.statusBar().showMessage("已返回首页")
        else:
            if self._is_modified:
                if not self._confirm_save_changes():
                    return

            self._config_manager.close()
            self.editor_widget.set_data({})
            self._is_modified = False
            self._current_view = "welcome"
            self._update_ui_state()
            self.statusBar().showMessage("文件已关闭")

    def _on_data_changed(self):
        self._is_modified = True
        self._update_ui_state()

    def _show_about(self):
        QMessageBox.about(
            self,
            "关于",
            "配置文件编辑器 v2.0\n\n"
            "支持 INI 和 JSON 格式的配置文件\n\n"
            "特性:\n"
            "- 支持特殊格式 [Option]key=\"value\";\n"
            "- 支持标准 INI 格式\n"
            "- 支持 JSON 格式\n"
            "- 可视化编辑界面\n"
            "- 路径映射管理\n"
            "- 文件对比功能（文件内容对比、文件夹MD5对比）\n"
            "- 自动保存格式"
        )

    def closeEvent(self, event):
        if self._is_modified:
            if not self._confirm_save_changes():
                event.ignore()
                return

        event.accept()

    def _select_root_directory(self):
        dir_path = QFileDialog.getExistingDirectory(
            self,
            "选择根目录",
            "",
            QFileDialog.Option.ShowDirsOnly
        )

        if not dir_path:
            return

        GlobalState.root_directory = dir_path
        self.statusBar().showMessage(f"已设置根目录: {dir_path}")

    def _select_pid_file(self):
        start_dir = ""
        if GlobalState.root_directory:
            dsconfig_path = Path(GlobalState.root_directory) / "platform" / "platform" / "dsconfig"
            if dsconfig_path.exists():
                start_dir = str(dsconfig_path)
            else:
                start_dir = GlobalState.root_directory

        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "选择PID文件",
            start_dir,
            "配置文件 (*.ini *.json);;INI文件 (*.ini);;JSON文件 (*.json);;所有文件 (*.*)"
        )

        if not file_path:
            return

        GlobalState.pid_file_path = file_path
        self.statusBar().showMessage(f"已选择PID文件: {file_path}")

    def _on_path_mapping_clicked(self):
        dialog = PathMappingDialog(self)
        dialog.exec()

    def _on_pid_modify_clicked(self):
        if GlobalState.pid_file_path:
            if self._is_modified:
                if not self._confirm_save_changes():
                    return

            try:
                self._config_manager.load_file(GlobalState.pid_file_path)
                self.editor_widget.set_data(self._config_manager.get_all_data())
                self._is_modified = False
                self._current_view = "editor"
                self._update_ui_state()
                self.statusBar().showMessage(f"已打开: {GlobalState.pid_file_path}")
            except Exception as e:
                QMessageBox.critical(
                    self,
                    "打开文件失败",
                    f"无法打开文件:\n{str(e)}",
                    QMessageBox.StandardButton.Ok
                )
        else:
            QMessageBox.information(
                self,
                "提示",
                "请先通过工具栏的\"PID选择\"按钮选择一个PID文件",
                QMessageBox.StandardButton.Ok
            )

    def _on_file_compare_clicked(self):
        dialog = FileComparisonDialog(self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            left_path, right_path, mode = dialog.get_selection()

            if mode == "files":
                self._open_file_comparison(left_path, right_path)
            else:
                self._current_view = "folder_compare"
                self._folder_comparison_widget.set_folders(left_path, right_path)
                self._update_ui_state()
                self.statusBar().showMessage(f"正在对比文件夹: {left_path} vs {right_path}")

    def _on_folder_compare_clicked(self):
        left_dir = QFileDialog.getExistingDirectory(
            self,
            "选择第一个文件夹",
            "",
            QFileDialog.Option.ShowDirsOnly
        )

        if not left_dir:
            return

        right_dir = QFileDialog.getExistingDirectory(
            self,
            "选择第二个文件夹",
            "",
            QFileDialog.Option.ShowDirsOnly
        )

        if not right_dir:
            return

        self._current_view = "folder_compare"
        self._folder_comparison_widget.set_folders(left_dir, right_dir)
        self._update_ui_state()
        self.statusBar().showMessage(f"正在对比文件夹: {left_dir} vs {right_dir}")

    def _open_file_comparison(self, left_path: str, right_path: str):
        try:
            self._diff_editor_widget.set_files(left_path, right_path)
            self._current_view = "diff_editor"
            self._update_ui_state()
            self.statusBar().showMessage(f"正在对比文件: {Path(left_path).name} vs {Path(right_path).name}")
        except Exception as e:
            QMessageBox.critical(
                self,
                "打开文件失败",
                f"无法打开文件进行对比:\n{str(e)}",
                QMessageBox.StandardButton.Ok
            )

    def _on_diff_content_changed(self):
        self.statusBar().showMessage("文件内容已修改，点击保存按钮保存更改")

    def _go_back_to_welcome(self):
        if self._current_view == "diff_editor" and self._diff_editor_widget.has_modifications():
            reply = QMessageBox.question(
                self,
                "确认返回",
                "对比的文件有未保存的修改，是否返回首页？\n未保存的修改将会丢失。",
                QMessageBox.StandardButton.Yes |
                QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No
            )
            if reply != QMessageBox.StandardButton.Yes:
                return

        if self._current_view == "editor" and self._is_modified:
            if not self._confirm_save_changes():
                return
            self._config_manager.close()
            self.editor_widget.set_data({})
            self._is_modified = False

        self._current_view = "welcome"
        self._update_ui_state()
        self.statusBar().showMessage("已返回首页")

    def _on_batch_modify_clicked(self):
        dialog = BatchModifyDialog(self)
        dialog.exec()

    def _on_global_search_clicked(self):
        if self._is_modified:
            if not self._confirm_save_changes():
                return

        if GlobalState.root_directory:
            self._global_search_widget.set_default_path(GlobalState.root_directory)

        self._current_view = "global_search"
        self._update_ui_state()
        self.statusBar().showMessage("全局搜索模式")

    def _on_history_clicked(self):
        dialog = HistoryDialog(self)
        dialog.exec()

    def _on_doc_viewer_clicked(self):
        if self._is_modified:
            if not self._confirm_save_changes():
                return

        if GlobalState.root_directory:
            self._document_viewer_widget.set_default_path(GlobalState.root_directory)

        self._current_view = "document_viewer"
        self._update_ui_state()
        self.statusBar().showMessage("文档阅览模式")
