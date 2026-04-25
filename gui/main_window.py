from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QMenuBar, QMenu, QToolBar, QStatusBar,
    QFileDialog, QMessageBox, QSplitter, QLabel,
    QFrame, QPushButton, QSizePolicy
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QAction, QIcon, QFont
from pathlib import Path
from typing import Optional

from core import ConfigManager
from gui.widgets import ConfigEditorWidget, PathMappingDialog
from gui.state import GlobalState


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self._config_manager = ConfigManager()
        self._is_modified = False
        self._current_file_label: Optional[QLabel] = None
        
        self._setup_ui()
        self._setup_menu_bar()
        self._setup_toolbar()
        self._setup_status_bar()
        self._connect_signals()
        self._update_ui_state()

    def _setup_ui(self):
        self.setWindowTitle("配置文件编辑器")
        self.setMinimumSize(900, 600)
        self.resize(1000, 700)

        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        main_layout = QVBoxLayout(central_widget)
        main_layout.setSpacing(0)
        main_layout.setContentsMargins(0, 0, 0, 0)

        welcome_frame = QFrame()
        welcome_frame.setStyleSheet("background-color: #f0f0f0;")
        welcome_layout = QVBoxLayout(welcome_frame)
        welcome_layout.setSpacing(0)
        welcome_layout.setContentsMargins(20, 20, 20, 20)

        btn_layout = QHBoxLayout()
        btn_layout.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)

        self.path_mapping_btn = QPushButton("路径映射")
        self.path_mapping_btn.setMinimumSize(120, 45)
        self.path_mapping_btn.setFont(QFont("Microsoft YaHei", 11))
        self.path_mapping_btn.setStyleSheet("""
            QPushButton {
                background-color: #2196F3;
                color: white;
                border-radius: 5px;
                padding: 10px;
            }
            QPushButton:hover {
                background-color: #1976D2;
            }
        """)
        self.path_mapping_btn.clicked.connect(self._on_path_mapping_clicked)
        btn_layout.addWidget(self.path_mapping_btn)

        self.open_btn = QPushButton("PID修改")
        self.open_btn.setMinimumSize(120, 45)
        self.open_btn.setFont(QFont("Microsoft YaHei", 11))
        self.open_btn.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50;
                color: white;
                border-radius: 5px;
                padding: 10px;
            }
            QPushButton:hover {
                background-color: #45a049;
            }
        """)
        self.open_btn.clicked.connect(self._on_pid_modify_clicked)
        btn_layout.addWidget(self.open_btn)

        btn_layout.addStretch()
        welcome_layout.addLayout(btn_layout)
        welcome_layout.addStretch()

        self.welcome_frame = welcome_frame

        self.editor_widget = ConfigEditorWidget()
        self.editor_widget.hide()

        main_layout.addWidget(self.welcome_frame)
        main_layout.addWidget(self.editor_widget)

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

        help_menu = menu_bar.addMenu("帮助(&H)")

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

        self.save_action_toolbar = QAction("保存", self)
        self.save_action_toolbar.setShortcut("Ctrl+S")
        self.save_action_toolbar.triggered.connect(self._save_file)
        toolbar.addAction(self.save_action_toolbar)

        toolbar.addSeparator()

        self.close_action_toolbar = QAction("关闭", self)
        self.close_action_toolbar.setShortcut("Ctrl+W")
        self.close_action_toolbar.triggered.connect(self._close_file)
        toolbar.addAction(self.close_action_toolbar)

    def _setup_status_bar(self):
        status_bar = self.statusBar()
        status_bar.showMessage("就绪")

        self._current_file_label = QLabel("未打开文件")
        self._current_file_label.setStyleSheet("color: #666666; padding-left: 10px;")
        status_bar.addWidget(self._current_file_label)

    def _connect_signals(self):
        self.editor_widget.data_changed.connect(self._on_data_changed)

    def _update_ui_state(self):
        has_file = self._config_manager.current_file is not None

        self.welcome_frame.setVisible(not has_file)
        self.editor_widget.setVisible(has_file)

        self.save_action.setEnabled(has_file and self._is_modified)
        self.save_as_action.setEnabled(has_file)
        self.close_action.setEnabled(has_file)

        if not has_file:
            self.root_dir_action.setVisible(True)
            self.pid_select_action.setVisible(True)
            self.save_action_toolbar.setVisible(False)
            self.close_action_toolbar.setVisible(False)
        else:
            self.root_dir_action.setVisible(False)
            self.pid_select_action.setVisible(False)
            self.save_action_toolbar.setVisible(True)
            self.close_action_toolbar.setVisible(True)

        if has_file:
            file_name = Path(self._config_manager.current_file).name
            modified_indicator = " *" if self._is_modified else ""
            self.setWindowTitle(f"{file_name}{modified_indicator} - 配置文件编辑器")
            self._current_file_label.setText(f"当前文件: {self._config_manager.current_file}")
        else:
            self.setWindowTitle("配置文件编辑器")
            self._current_file_label.setText("未打开文件")

        if not has_file:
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

        try:
            modified_data = self.editor_widget.get_modified_data()
            for section, key_values in modified_data.items():
                for key, value in key_values.items():
                    self._config_manager.update_value(section, key, value)

            self._config_manager.save_changes()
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
        if self._is_modified:
            if not self._confirm_save_changes():
                return

        self._config_manager.close()
        self.editor_widget.set_data({})
        self._is_modified = False
        self._update_ui_state()
        self.statusBar().showMessage("文件已关闭")

    def _on_data_changed(self):
        self._is_modified = True
        self._update_ui_state()

    def _show_about(self):
        QMessageBox.about(
            self,
            "关于",
            "配置文件编辑器 v1.0\n\n"
            "支持 INI 和 JSON 格式的配置文件\n"
            "特性:\n"
            "- 支持特殊格式 [Option]key=\"value\";\n"
            "- 支持标准 INI 格式\n"
            "- 支持 JSON 格式\n"
            "- 可视化编辑界面\n"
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
