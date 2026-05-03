import sys
import os


class NullStream:
    def write(self, text):
        pass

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

if hasattr(sys, 'executable') and sys.executable:
    os.environ['PYTHONHOME'] = os.path.dirname(sys.executable)
