import sys

from PyQt5 import QtCore, QtGui
from PyQt5.QtWidgets import QApplication, QMainWindow
from PyQt5.QtCore import QTimer

from MAIN import Ui_MainWindow
from splash import SplashScreen
from ics_rc import *


class MainApp(QMainWindow, Ui_MainWindow):
    def __init__(self):
        super().__init__()
        self.setupUi(self)


def main():
    # Enable High DPI scaling
    QtCore.QCoreApplication.setAttribute(
        QtCore.Qt.AA_EnableHighDpiScaling
    )

    QtCore.QCoreApplication.setAttribute(
        QtCore.Qt.AA_UseHighDpiPixmaps
    )

    # Create Application
    app = QApplication(sys.argv)

    # Use icon from Qt resources
    app.setWindowIcon(QtGui.QIcon(":/appicon.ico"))

    # Set Application Font
    font = QtGui.QFont("Futura", 7)
    app.setFont(font)

    # Show Splash Screen
    splash = SplashScreen()
    splash.show()

    def load_main():
        main_window = MainApp()
        main_window.show()

        splash.close()

        # Prevent garbage collection
        app.main_window = main_window

    # Splash duration (milliseconds)
    QTimer.singleShot(1000, load_main)

    sys.exit(app.exec_())


if __name__ == "__main__":
    main()