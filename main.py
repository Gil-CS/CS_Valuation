import sys
from dotenv import load_dotenv
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication
from ui.main_window import MainWindow
from ui.styles import GLOBAL_STYLESHEET

def main():
    # Load environment variables
    load_dotenv()

    # Initialize PySide6 Application
    app = QApplication(sys.argv)

    # Apply global stylesheet
    app.setStyleSheet(GLOBAL_STYLESHEET)

    # Launch MainWindow
    window = MainWindow()
    window.show()
    QTimer.singleShot(0, window.restore_recovery)

    # Run Qt Event Loop
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
