import sys
import io
from pathlib import Path


class NullStream(io.IOBase):
    def write(self, text):
        return len(text)

    def writelines(self, lines):
        pass

    def flush(self):
        pass

    def isatty(self):
        return False

    def close(self):
        pass

    def readable(self):
        return False

    def writable(self):
        return True

    def seekable(self):
        return False


if sys.stdout is None:
    sys.stdout = NullStream()

if sys.stderr is None:
    sys.stderr = NullStream()

project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QFont

from gui import MainWindow


def main():
    app = QApplication(sys.argv)
    
    app.setApplicationName("配置文件编辑器")
    app.setApplicationVersion("1.0")
    
    font = QFont("Microsoft YaHei", 9)
    app.setFont(font)
    
    window = MainWindow()
    window.show()
    
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
