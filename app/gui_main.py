"""
STHIRA — GUI launcher.

Run with:  python app/gui_main.py
"""

import sys
from PySide6.QtWidgets import QApplication

from gui import SthiraMainWindow


def main():
    app = QApplication(sys.argv)
    window = SthiraMainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()