import os
import sys
import csv                          # lightweight – keep at top
from pathlib import Path
from datetime import datetime

# ── CRITICAL: must be set BEFORE QApplication / QGuiApplication is created ──
# QWebEngineView (used in map.py) requires AA_ShareOpenGLContexts up-front.
# Calling setAttribute on the class before any QApplication instance exists is
# the only safe place to do this.
import PyQt5.QtCore as _QtCoreEarly
_QtCoreEarly.QCoreApplication.setAttribute(_QtCoreEarly.Qt.AA_ShareOpenGLContexts)
_QtCoreEarly.QCoreApplication.setAttribute(_QtCoreEarly.Qt.AA_EnableHighDpiScaling)
_QtCoreEarly.QCoreApplication.setAttribute(_QtCoreEarly.Qt.AA_UseHighDpiPixmaps)

# PyQt5 core – must be at top level so QApplication exists before anything else
from PyQt5 import QtCore, QtGui, QtWidgets
from PyQt5.QtCore import QSize, QPropertyAnimation, QEasingCurve
from PyQt5.QtGui import QColor, QMovie
from PyQt5.QtWidgets import (
    QApplication,
    QFileDialog,
    QMessageBox,
    QGraphicsDropShadowEffect,
    QSplitter,
)
# Also pre-import QWebEngineWidgets here so the QtWebEngine subsystem is
# initialised before QApplication is constructed (required by Qt).
try:
    from PyQt5.QtWebEngineWidgets import QWebEngineView as _QWebEngineView  # noqa: F401
except ImportError:
    pass  # QtWebEngine not installed – map page will show an error at runtime

# OPTIMISATION: defer heavy third-party imports to first use
# serial.tools.list_ports, SerialManager, STLView, NotificationWindow and the
# page modules (db, cs, gp, map, tr) are now imported inside the methods that
# need them, so the exe window appears ~0.5-1 s faster.
from ics_rc import *                # Qt resources – must stay here

def resource_path(relative_path):
    if hasattr(sys, '_MEIPASS'):
        base_path = sys._MEIPASS
    else:
        base_path = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base_path, relative_path)

class SidePanel(QtWidgets.QFrame):
    # Simple sidebar - just a dark panel with a right border line

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setStyleSheet("""
            QFrame {
                background-color: #0d1117;
                border: none;
                border-right: 1px solid #21262d;
            }
        """)
        
class TitleBar(QtWidgets.QFrame):
    def __init__(self, parent=None):
        super().__init__(parent)

        self._drag_pos = None

        self.setObjectName("titleBar")
        self.setFixedHeight(40)

        self.setStyleSheet("""
        QFrame#titleBar {
            background-color: #010409;
            border-bottom: 1px solid #21262d;
        }
        QLabel#titleLogo {
            background: transparent;
            border: none;
        }
        QLabel#windowTitleLabel {
            color: #c9d1d9;
            font-size: 10pt;
            font-weight: 600;
            background: transparent;
            border: none;
            letter-spacing: 2px;
        }
        QPushButton#titleButton,
        QPushButton#closeButton {
            background: transparent;
            border: none;
            color: #484f58;
            font-size: 11pt;
            font-family: 'Segoe UI';
            border-radius: 0px;
        }
        QPushButton#titleButton:hover {
            background-color: #161b22;
            color: #c9d1d9;
        }
        QPushButton#closeButton:hover {
            background-color: #b91c1c;
            color: #ffffff;
        }
        """)
        # Main layout - horizontal, logo left, title center, buttons right
        self.mainLayout = QtWidgets.QHBoxLayout(self)
        self.mainLayout.setContentsMargins(12, 0, 0, 0)
        self.mainLayout.setSpacing(0)

        # Logo on the far left
        self.logoLabel = QtWidgets.QLabel()
        self.logoLabel.setObjectName("titleLogo")
        self.logoLabel.setFixedSize(22, 22)

        pix = QtGui.QPixmap(":/icons/icons/Tess-logo.png")
        if not pix.isNull():
            self.logoLabel.setPixmap(
                pix.scaled(22, 22, QtCore.Qt.KeepAspectRatio, QtCore.Qt.SmoothTransformation)
            )

        self.mainLayout.addWidget(self.logoLabel, 0, QtCore.Qt.AlignVCenter)
        self.mainLayout.addSpacing(10)

        # Title in center
        self.mainLayout.addStretch()

        self.titleLabel = QtWidgets.QLabel("TESS")
        self.titleLabel.setObjectName("windowTitleLabel")
        self.titleLabel.setAlignment(QtCore.Qt.AlignCenter)
        self.mainLayout.addWidget(self.titleLabel)

        self.mainLayout.addStretch()

        # Window control buttons on the right
        self.minBtn = QtWidgets.QPushButton("—")
        self.minBtn.setObjectName("titleButton")

        self.maxBtn = QtWidgets.QPushButton("□")
        self.maxBtn.setObjectName("titleButton")

        self.closeBtn = QtWidgets.QPushButton("✕")
        self.closeBtn.setObjectName("closeButton")

        for btn in (self.minBtn, self.maxBtn, self.closeBtn):
            btn.setFixedSize(46, 40)  # match new titlebar height
            btn.setFocusPolicy(QtCore.Qt.NoFocus)

        self.mainLayout.addWidget(self.minBtn)
        self.mainLayout.addWidget(self.maxBtn)
        self.mainLayout.addWidget(self.closeBtn)

        # ==================================================
        # Signals
        # ==================================================
        self.minBtn.clicked.connect(self.on_minimize)
        self.maxBtn.clicked.connect(self.on_maximize_restore)
        self.closeBtn.clicked.connect(self.on_close)

    # ==================================================
    # Window Controls
    # ==================================================
    def on_minimize(self):
        self.window().showMinimized()

    def on_maximize_restore(self):
        window = self.window()

        if window.isMaximized():
            window.showNormal()
            self.maxBtn.setText("□")
        else:
            window.showMaximized()
            self.maxBtn.setText("❐")

    def on_close(self):
        self.window().close()

    # ==================================================
    # Dragging
    # ==================================================
    def mousePressEvent(self, event):
        if event.button() == QtCore.Qt.LeftButton:
            self._drag_pos = (
                event.globalPos()
                - self.window().frameGeometry().topLeft()
            )
            event.accept()

        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if (
            self._drag_pos is not None
            and event.buttons() & QtCore.Qt.LeftButton
        ):
            window = self.window()

            # Restore and drag if maximized
            if window.isMaximized():
                cursor_x = event.pos().x()
                ratio = cursor_x / float(max(self.width(), 1))

                window.showNormal()
                self.maxBtn.setText("□")

                self._drag_pos = QtCore.QPoint(
                    int(window.width() * ratio),
                    15
                )

            window.move(
                event.globalPos() - self._drag_pos
            )

            event.accept()

        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        self._drag_pos = None
        super().mouseReleaseEvent(event)

    # ==================================================
    # Double Click Maximize / Restore
    # ==================================================
    def mouseDoubleClickEvent(self, event):
        if event.button() == QtCore.Qt.LeftButton:
            self.on_maximize_restore()

        super().mouseDoubleClickEvent(event)

    # ==================================================
    # Keep Button Icon Synced
    # ==================================================
    def showEvent(self, event):
        super().showEvent(event)

        if self.window().isMaximized():
            self.maxBtn.setText("❐")
        else:
            self.maxBtn.setText("□")
            
class BodyFrame(QtWidgets.QFrame):
    # This is the toolbar area at the top - just a simple dark bar
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setStyleSheet("""
            QFrame {
                background-color: #010409;
                border: none;
                border-bottom: 1px solid #21262d;
            }
            QFrame#frame_9, QFrame#baudFrame {
                background-color: #161b22;
                border: 1px solid #30363d;
                border-radius: 6px;
            }
            QFrame#unFrame {
                background-color: #161b22;
                border: 1px solid #30363d;
                border-radius: 6px;
            }
        """)          


class ModeRatio:
    WIDTH = 1
    HEIGHT = 2
    BOTH = WIDTH | HEIGHT
    
class SizeManager(QtCore.QObject):
    def __init__(self, widget, mode):
        super().__init__(widget)
        self.widget = widget
        self.mode = mode

        self.window = self.widget.window()

        # Store initial ratios ONCE
        self.width_ratio = self.widget.width() / self.window.width()
        self.height_ratio = self.widget.height() / self.window.height()

        self.window.installEventFilter(self)

    def eventFilter(self, obj, event):
        if obj is self.window and event.type() == QtCore.QEvent.Resize:
            self.apply_resize()
        return super().eventFilter(obj, event)

    def apply_resize(self):
        new_width = self.widget.width()
        new_height = self.widget.height()

        if self.mode & ModeRatio.WIDTH:
            new_width = self.window.width() * self.width_ratio

        if self.mode & ModeRatio.HEIGHT:
            new_height = self.window.height() * self.height_ratio

        self.widget.resize(int(new_width), int(new_height))

class AutoFontScaler(QtCore.QObject):
    def __init__(self, window):
        super().__init__(window)

        self.window = window
        self.base_width = max(window.width(), window.sizeHint().width())

        self.widgets = []
        self.base_fonts = {}
        self._last_scale = 1.0

        self.collect_widgets(window)

        self.window.installEventFilter(self)

    def collect_widgets(self, parent):
        for child in parent.findChildren(QtWidgets.QWidget):

            # skip widgets without text relevance
            if not hasattr(child, "font"):
                continue

            font = child.font()
            size = font.pointSize()

            # skip invalid font sizes
            if size <= 0:
                continue

            self.widgets.append(child)
            self.base_fonts[child] = size

    def eventFilter(self, obj, event):
        if obj is self.window and event.type() == QtCore.QEvent.Resize:
            self.apply_scaling()
        return super().eventFilter(obj, event)

    def apply_scaling(self):
        scale = self.window.width() / self.base_width

        if abs(scale - self._last_scale) < 0.05:
            return

        self._last_scale = scale

        for w in self.widgets:
            base_size = self.base_fonts[w]

            # boost base by 1.15 so text is always slightly larger
            boosted_base = int(base_size * 1.15)

            new_size = max(
                boosted_base,
                min(int(boosted_base * scale), int(boosted_base * 1.3))
            )

            font = w.font()
            font.setPointSize(new_size)
            w.setFont(font)
                
class Ui_MainWindow(object):
    
    
    def apply_glow(self, widget):

        glow = QGraphicsDropShadowEffect(widget)  # attach to widget
        glow.setOffset(0, 0)

        # --- Sci-fi purple glow ---
        glow.setBlurRadius(50)  
        glow.setColor(QColor(170, 0, 255, 200))  

        widget.setGraphicsEffect(glow)

        # store reference (IMPORTANT)
        widget._glow = glow
        
        
    # load_stl_file is defined once further below on this class
            
    def setupUi(self, MainWindow):
        MainWindow.setObjectName("SYNODIC GCS")
        MainWindow.setWindowIcon(QtGui.QIcon(":/icons/icons/Tess-logo.png"))
        MainWindow.setWindowFlags(QtCore.Qt.FramelessWindowHint | QtCore.Qt.WindowSystemMenuHint)
        self.window_width, self.window_height = 1200, 800
        MainWindow.setMinimumSize(self.window_width, self.window_height)
        screen = QtWidgets.QApplication.primaryScreen()
        size = screen.availableGeometry()

        MainWindow.resize(int(size.width() * 0.85), int(size.height() * 0.85))
        self.centralwidget = QtWidgets.QWidget(MainWindow)

        # OPTIMISATION: import SerialManager only when setupUi runs (not at module
        # load time), so the exe window appears before pyserial is fully imported.
        from serial_manager import SerialManager
        self.serial_manager = SerialManager()

        self.login_time = QtCore.QDateTime.currentDateTime()
        self.serial_start_time = None

        # -------- USER DATA LOGGING / MISSION STATE --------
        # (consolidated – removed the duplicate block that appeared below)
        self.logging_enabled = False
        self.current_user = None
        self.log_file = None
        self.log_writer = None
        self.mission_start = None
        self.mission_user = None
        self.current_mission_id = None
        self.notify_window = None

        self.serial_manager.data_received.connect(self.route_serial_data)
        self.serial_manager.data_received.connect(self.on_new_serial_data)
        self.serial_manager.status_text.connect(self.show_notification)

        self.centralwidget.setStyleSheet("""
            QWidget {
                background-color: #0d1117;
                color: #c9d1d9;
                font-family: 'Segoe UI';
            }
            QWidget#centralwidget {
                background-color: #0d1117;
            }
            QFrame {
                border: none;
                border-radius: 0px;
            }
            QFrame#frame_9, QFrame#baudFrame {
                background-color: #010409;
                border: 1px solid #21262d;
                border-radius: 6px;
                padding: 2px 4px;
            }
            QFrame#unFrame {
                background-color: #010409;
                border: 1px solid #21262d;
                border-radius: 6px;
            }
            QFrame#themeframe {
                background: transparent;
                border: none;
            }
            QLineEdit {
                background-color: #161b22;
                border: 1px solid #30363d;
                border-radius: 5px;
                padding: 5px 10px;
                color: #c9d1d9;
                font-size: 11px;
            }
            QLineEdit:focus {
                border-color: #388bfd;
                background-color: #0d1117;
            }
            QComboBox {
                background-color: #161b22;
                color: #c9d1d9;
                padding: 5px 8px;
                border: 1px solid #30363d;
                border-radius: 5px;
                font-size: 11px;
            }
            QComboBox::drop-down { border: none; }
            QComboBox QAbstractItemView {
                background-color: #161b22;
                color: #c9d1d9;
                border: 1px solid #30363d;
                selection-background-color: #21262d;
                outline: none;
            }
            QPushButton {
                background-color: #161b22;
                color: #c9d1d9;
                border: 1px solid #30363d;
                border-radius: 6px;
                padding: 6px 14px;
                font-size: 11px;
            }
            QPushButton:hover {
                background-color: #21262d;
                border-color: #388bfd;
                color: #79c0ff;
            }
            QPushButton:pressed {
                background-color: #0d1117;
            }
            QPushButton#dbBtn,
            QPushButton#csBtn,
            QPushButton#gpBtn,
            QPushButton#mBtn,
            QPushButton#trBtn {
                background-color: transparent;
                border: none;
                border-radius: 8px;
            }
            QPushButton#dbBtn:hover,
            QPushButton#csBtn:hover,
            QPushButton#gpBtn:hover,
            QPushButton#mBtn:hover,
            QPushButton#trBtn:hover {
                background-color: #161b22;
                border: 1px solid #30363d;
            }
            QPushButton#dbBtn:checked,
            QPushButton#csBtn:checked,
            QPushButton#gpBtn:checked,
            QPushButton#mBtn:checked,
            QPushButton#trBtn:checked {
                background-color: #162032;
                border: 1px solid #388bfd;
            }
            QPushButton#lightBtn {
                background-color: #1a7f37;
                color: #ffffff;
                border: 1px solid #238636;
                border-radius: 6px;
                font-weight: 600;
                font-size: 10px;
                padding: 6px 14px;
                letter-spacing: 1px;
            }
            QPushButton#lightBtn:hover {
                background-color: #238636;
                border-color: #2ea043;
            }
            QLabel {
                background: transparent;
                color: #6e7681;
                border: none;
                border-radius: 0px;
                padding: 2px;
                font-size: 11px;
            }
            QProgressBar {
                background-color: #161b22;
                border-radius: 3px;
                border: none;
                min-height: 5px;
                max-height: 5px;
            }
            QProgressBar::chunk {
                border-radius: 3px;
                background-color: #388bfd;
            }
            QToolTip {
                background-color: #161b22;
                color: #c9d1d9;
                border: 1px solid #30363d;
                border-radius: 4px;
                padding: 5px 8px;
                font-size: 11px;
            }
        """)
        
        self.centralwidget.setObjectName("centralwidget")
        self.verticalLayoutMain = QtWidgets.QVBoxLayout(self.centralwidget)
        self.verticalLayoutMain.setContentsMargins(0, 0, 0, 0)
        self.verticalLayoutMain.setSpacing(0)
        self.verticalLayoutMain.setObjectName("verticalLayoutMain")
        self.titleBar = TitleBar(self.centralwidget)
        self.verticalLayoutMain.addWidget(self.titleBar)
        self.horizontalLayout_5 = QtWidgets.QHBoxLayout()
        self.horizontalLayout_5.setContentsMargins(0, 0, 0, 0)
        self.horizontalLayout_5.setSpacing(0)
        self.horizontalLayout_5.setObjectName("horizontalLayout_5")
        self.frame = QtWidgets.QFrame(self.centralwidget)
        self.frame.setStyleSheet("QFrame#frame{\n"
"background-color: transparent;\n"
"border: none;\n"
"}")
        self.frame.setFrameShape(QtWidgets.QFrame.StyledPanel)
        self.frame.setFrameShadow(QtWidgets.QFrame.Raised)
        self.frame.setObjectName("frame")
        self.horizontalLayout_2 = QtWidgets.QHBoxLayout(self.frame)
        self.horizontalLayout_2.setContentsMargins(0,0,0,0)
        self.horizontalLayout_2.setSpacing(0)
        self.horizontalLayout_2.setObjectName("horizontalLayout_2")
        self.sideFrame = SidePanel(self.frame)

        sizePolicy = QtWidgets.QSizePolicy(QtWidgets.QSizePolicy.Preferred, QtWidgets.QSizePolicy.Expanding)
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(self.sideFrame.sizePolicy().hasHeightForWidth())
        self.sideFrame.setSizePolicy(sizePolicy)
    
        self.sideFrame.setMaximumWidth(120) 
        #self.sideFrame.setMaximumWidth(200)
        #self.sideFrame.setFrameShape(QtWidgets.QFrame.Box)
        self.sideFrame.setFrameShadow(QtWidgets.QFrame.Raised)
        self.sideFrame.setObjectName("sideFrame")
        self.verticalLayout_2 = QtWidgets.QVBoxLayout(self.sideFrame)
        self.verticalLayout_2.setContentsMargins(0, 23, 8, 9)
        self.verticalLayout_2.setSpacing(0)
        self.verticalLayout_2.setAlignment(QtCore.Qt.AlignHCenter)
        self.verticalLayout_2.setObjectName("verticalLayout_2")
        
        self.logoFrame = QtWidgets.QFrame(self.sideFrame)
        self.logoFrame.setSizePolicy(
            QtWidgets.QSizePolicy.Expanding,
            QtWidgets.QSizePolicy.Fixed
        )
        self.logoFrame.setMinimumSize(90, 60)
        self.logoFrame.setMaximumSize(100, 80)
        self.logoFrame.setStyleSheet("QFrame{\n"
"background-color: transparent;\n"
"border: none;\n"
"}")
        self.logoFrame.setFrameShape(QtWidgets.QFrame.StyledPanel)
        self.logoFrame.setFrameShadow(QtWidgets.QFrame.Raised)
        self.logoFrame.setObjectName("logoFrame")
        self.horizontalLayout_9 = QtWidgets.QHBoxLayout(self.logoFrame)
        self.horizontalLayout_9.setContentsMargins(0, 0, 10, 0)
        self.horizontalLayout_9.setSpacing(0)
        self.horizontalLayout_9.setObjectName("horizontalLayout_9")
        self.label_2 = QtWidgets.QLabel(self.logoFrame)
        self.label_2.setSizePolicy(
            QtWidgets.QSizePolicy.Expanding,
            QtWidgets.QSizePolicy.Fixed
        )
        self.label_2.setFixedSize(90, 60)
        font = QtGui.QFont()
        #font.setPointSize(14)
        font.setPointSize(max(8, 14))
        self.label_2.setFont(font)
        self.label_2.setAutoFillBackground(False)
        self.label_2.setText("")
        self.label_2.setPixmap(QtGui.QPixmap(":/icons/icons/WhatsApp_Image_2025-11-28_at_14.29.41_8941b3a5-removebg-preview.png"))
        self.label_2.setScaledContents(True)
        self.label_2.setObjectName("label_2")
        self.horizontalLayout_9.addWidget(self.label_2)
        self.verticalLayout_2.addWidget(self.logoFrame, 0, QtCore.Qt.AlignTop)
        self.frame_11 = QtWidgets.QFrame(self.sideFrame)
        self.frame_11.setMinimumHeight(300)
        self.frame_11.setSizePolicy(
            QtWidgets.QSizePolicy.Expanding,
            QtWidgets.QSizePolicy.Preferred
        )
        self.frame_11.setStyleSheet("QFrame { background-color: transparent; border: none; }")
        self.frame_11.setFrameShape(QtWidgets.QFrame.NoFrame)
        self.frame_11.setObjectName("frame_11")
        self.verticalLayout_4 = QtWidgets.QVBoxLayout(self.frame_11)
        self.verticalLayout_4.setAlignment(QtCore.Qt.AlignTop | QtCore.Qt.AlignHCenter)
        self.verticalLayout_4.setContentsMargins(8, 8, 8, 8)
        self.verticalLayout_4.setSpacing(6)
        self.verticalLayout_4.setObjectName("verticalLayout_4")
        self.frame_13 = QtWidgets.QFrame(self.frame_11)
        self.frame_13.setFrameShape(QtWidgets.QFrame.NoFrame)
        self.frame_13.setFixedSize(64, 64)
        self.frame_13.setObjectName("frame_13")
        self.horizontalLayout_10 = QtWidgets.QHBoxLayout(self.frame_13)
        self.horizontalLayout_10.setContentsMargins(0, 0, 0, 0)
        self.horizontalLayout_10.setSpacing(0)
        self.horizontalLayout_10.setObjectName("horizontalLayout_10")
        self.dbBtn = QtWidgets.QPushButton(self.frame_13)
        self.dbBtn.setFixedSize(50, 50)
        self.dbBtn.setText("")
        icon = QtGui.QIcon()
        icon.addPixmap(QtGui.QPixmap(":/icons/icons/db-removebg-preview.png"), QtGui.QIcon.Normal, QtGui.QIcon.Off)
        self.dbBtn.setIcon(icon)
        self.dbBtn.setIconSize(QtCore.QSize(40, 40))
        self.dbBtn.setCheckable(True)
        self.dbBtn.setAutoExclusive(True)
        self.dbBtn.setObjectName("dbBtn")
        self.horizontalLayout_10.addWidget(self.dbBtn, 0, QtCore.Qt.AlignCenter)
        self.verticalLayout_4.addWidget(self.frame_13, 0, QtCore.Qt.AlignHCenter)
        self.frame_16 = QtWidgets.QFrame(self.frame_11)
        self.frame_16.setMinimumSize(QtCore.QSize(80, 80))
        self.frame_16.setFrameShape(QtWidgets.QFrame.NoFrame)
        self.frame_16.setFrameShadow(QtWidgets.QFrame.Plain)
        self.frame_16.setObjectName("frame_16")
        self.horizontalLayout_14 = QtWidgets.QHBoxLayout(self.frame_16)
        self.horizontalLayout_14.setContentsMargins(0, 0, 0, 0)
        self.horizontalLayout_14.setSpacing(0)
        self.horizontalLayout_14.setObjectName("horizontalLayout_14")
        self.csBtn = QtWidgets.QPushButton(self.frame_16)
        #self.csBtn.setMinimumSize(QtCore.QSize(50, 50))
        self.csBtn.setFixedSize(50, 50)
        self.csBtn.setIconSize(QtCore.QSize(40, 40))
        font = QtGui.QFont()
        font.setFamily("Segoe Print")
        #font.setPointSize(14)
        font.setPointSize(max(8, 14))
        font.setBold(True)
        font.setWeight(75)
        self.csBtn.setFont(font)
        self.csBtn.setToolTipDuration(0)
        self.csBtn.setText("")
        icon1 = QtGui.QIcon()
        self.csBtn.setIcon(QtGui.QIcon(":/icons/icons/3-removebg-preview.png"))
        self.csBtn.setIconSize(QtCore.QSize(40, 40))
        '''icon1.addPixmap(QtGui.QPixmap(":/icons2/icons/ae611c1f902e7b91204fde7c659d4a36_X-Design.png"), QtGui.QIcon.Normal, QtGui.QIcon.Off)
        self.csBtn.setIcon(icon1)
        self.csBtn.setIconSize(QtCore.QSize(40, 40))'''
        self.csBtn.setCheckable(True)
        self.csBtn.setAutoExclusive(True)
        self.csBtn.setObjectName("csBtn")
        self.horizontalLayout_14.addWidget(self.csBtn, 0, QtCore.Qt.AlignCenter)
        self.verticalLayout_4.addWidget(self.frame_16, 0, QtCore.Qt.AlignHCenter)
        self.frame_14 = QtWidgets.QFrame(self.frame_11)
        self.frame_14.setMinimumSize(QtCore.QSize(80, 80))
        self.frame_14.setFrameShape(QtWidgets.QFrame.NoFrame)
        self.frame_14.setFrameShadow(QtWidgets.QFrame.Plain)
        self.frame_14.setObjectName("frame_14")
        self.horizontalLayout_11 = QtWidgets.QHBoxLayout(self.frame_14)
        self.horizontalLayout_11.setContentsMargins(0, 0, 0, 0)
        self.horizontalLayout_11.setSpacing(0)
        self.horizontalLayout_11.setObjectName("horizontalLayout_11")
        self.gpBtn = QtWidgets.QPushButton(self.frame_14)
        #self.gpBtn.setMinimumSize(QtCore.QSize(50, 50))
        self.gpBtn.setFixedSize(50, 50)
        self.gpBtn.setIconSize(QtCore.QSize(40, 40))
        font = QtGui.QFont()
        font.setFamily("Segoe Print")
        font.setPointSize(max(8, 14))
        font.setBold(True)
        font.setWeight(75)
        self.gpBtn.setFont(font)
        self.gpBtn.setToolTipDuration(0)
        self.gpBtn.setText("")
        icon2 = QtGui.QIcon()
        self.gpBtn.setIcon(QtGui.QIcon(":/icons/icons/7-removebg-preview.png"))
        self.gpBtn.setIconSize(QtCore.QSize(40, 40))
        '''icon2.addPixmap(QtGui.QPixmap(":/icons2/icons/f3c1651032969d16b8416aa423dae5ec_X-Design.png"), QtGui.QIcon.Normal, QtGui.QIcon.Off)
        self.gpBtn.setIcon(icon2)
        self.gpBtn.setIconSize(QtCore.QSize(40, 40))'''
        self.gpBtn.setCheckable(True)
        self.gpBtn.setAutoExclusive(True)
        self.gpBtn.setObjectName("gpBtn")
        self.horizontalLayout_11.addWidget(self.gpBtn, 0, QtCore.Qt.AlignCenter)
        self.verticalLayout_4.addWidget(self.frame_14, 0, QtCore.Qt.AlignHCenter)
        self.frame_17 = QtWidgets.QFrame(self.frame_11)
        self.frame_17.setMinimumSize(QtCore.QSize(80, 80))
        self.frame_17.setFrameShape(QtWidgets.QFrame.NoFrame)
        self.frame_17.setFrameShadow(QtWidgets.QFrame.Plain)
        self.frame_17.setObjectName("frame_17")
        self.horizontalLayout_13 = QtWidgets.QHBoxLayout(self.frame_17)
        self.horizontalLayout_13.setContentsMargins(0, 0, 0, 0)
        self.horizontalLayout_13.setSpacing(0)
        self.horizontalLayout_13.setObjectName("horizontalLayout_13")
        self.mBtn = QtWidgets.QPushButton(self.frame_17)
        #self.mBtn.setMinimumSize(QtCore.QSize(50, 50))
        self.mBtn.setFixedSize(50, 50)
        self.mBtn.setIconSize(QtCore.QSize(40, 40))
        font = QtGui.QFont()
        font.setFamily("Segoe Print")
        font.setPointSize(max(8, 14))
        font.setBold(True)
        font.setWeight(75)
        self.mBtn.setFont(font)
        self.mBtn.setToolTipDuration(0)
        self.mBtn.setText("")
        icon3 = QtGui.QIcon()
        self.mBtn.setIcon(QtGui.QIcon(":/icons/icons/5-removebg-preview.png"))
        self.mBtn.setIconSize(QtCore.QSize(40, 40))
        '''icon3.addPixmap(QtGui.QPixmap(":/icons2/icons/image (1).png"), QtGui.QIcon.Normal, QtGui.QIcon.Off)
        self.mBtn.setIcon(icon3)
        self.mBtn.setIconSize(QtCore.QSize(40, 40))'''
        self.mBtn.setCheckable(True)
        self.mBtn.setAutoExclusive(True)
        self.mBtn.setObjectName("mBtn")
        self.horizontalLayout_13.addWidget(self.mBtn, 0, QtCore.Qt.AlignCenter)
        self.verticalLayout_4.addWidget(self.frame_17, 0, QtCore.Qt.AlignHCenter)
        self.frame_15 = QtWidgets.QFrame(self.frame_11)
        self.frame_15.setMinimumSize(QtCore.QSize(80, 80))
        self.frame_15.setFrameShape(QtWidgets.QFrame.NoFrame)
        self.frame_15.setFrameShadow(QtWidgets.QFrame.Plain)
        self.frame_15.setObjectName("frame_15")
        self.horizontalLayout_12 = QtWidgets.QHBoxLayout(self.frame_15)
        self.horizontalLayout_12.setContentsMargins(0, 0, 0, 0)
        self.horizontalLayout_12.setSpacing(0)
        self.horizontalLayout_12.setObjectName("horizontalLayout_12")
        self.trBtn = QtWidgets.QPushButton(self.frame_15)
        #self.trBtn.setMinimumSize(QtCore.QSize(50, 50))
        self.trBtn.setFixedSize(50, 50)
        self.trBtn.setIconSize(QtCore.QSize(40, 40))
        font = QtGui.QFont()
        font.setFamily("Segoe Print")
        font.setPointSize(max(8, 14))
        font.setBold(True)
        font.setWeight(75)
        self.trBtn.setFont(font)
        self.trBtn.setToolTipDuration(-1)
        self.trBtn.setText("")
        icon4 = QtGui.QIcon()
        self.trBtn.setIcon(QtGui.QIcon(":/icons/icons/1-removebg-preview.png"))
        self.trBtn.setIconSize(QtCore.QSize(40, 40))
        '''icon4.addPixmap(QtGui.QPixmap(":/icons2/icons/3d-view.svg"), QtGui.QIcon.Normal, QtGui.QIcon.Off)
        self.trBtn.setIcon(icon4)
        self.trBtn.setIconSize(QtCore.QSize(40, 40))'''
        self.trBtn.setCheckable(True)
        self.trBtn.setAutoExclusive(True)
        self.trBtn.setObjectName("trBtn")
        self.horizontalLayout_12.addWidget(self.trBtn, 0, QtCore.Qt.AlignCenter)
        self.verticalLayout_4.addWidget(self.frame_15, 0, QtCore.Qt.AlignHCenter)
        '''self.verticalLayout_2.setStretch(0, 0)  # logo
        self.verticalLayout_2.setStretch(1, 1)  # buttons
        self.verticalLayout_2.setStretch(2, 0)  # gif expands ONLY'''
        self.verticalLayout_2.addWidget(self.logoFrame, 0)
        self.verticalLayout_2.addWidget(self.frame_11, 0, QtCore.Qt.AlignHCenter)  # buttons grow
        #self.verticalLayout_2.addWidget(self.iconFrame, 0)
        self.iconFrame = QtWidgets.QFrame(self.sideFrame)
        
        self.iconFrame.setStyleSheet("QFrame{\n"
"background-color: transparent;\n"
"border: none;\n"
"}")
        
        self.iconFrame.setSizePolicy(
             QtWidgets.QSizePolicy.Expanding,
             QtWidgets.QSizePolicy.Fixed   #  stops vertical stretching
)

        self.iconFrame.setMinimumHeight(80) 
        self.iconFrame.setFrameShape(QtWidgets.QFrame.StyledPanel)
        self.iconFrame.setFrameShadow(QtWidgets.QFrame.Raised)
        self.iconFrame.setObjectName("iconFrame")
        self.horizontalLayout_8 = QtWidgets.QHBoxLayout(self.iconFrame)
        self.horizontalLayout_8.setContentsMargins(0, 0, 0, 0)
        self.horizontalLayout_8.setSpacing(0)
        self.horizontalLayout_8.setObjectName("horizontalLayout_8")
        self.label_3 = QtWidgets.QLabel(self.iconFrame)
        self.label_3.setMinimumSize(80, 80)
        self.label_3.setSizePolicy(
             QtWidgets.QSizePolicy.Expanding,
             QtWidgets.QSizePolicy.Expanding
)

        self.label_3.setMaximumSize(100, 100)  # prevents overflow
        self.label_3.setScaledContents(True)
        self.label_3.setFrameShape(QtWidgets.QFrame.StyledPanel)
        self.label_3.setFrameShadow(QtWidgets.QFrame.Raised)
        self.label_3.setText("")
        self.label_3.setPixmap(QtGui.QPixmap(":/icons/icons/Untitled design (2).gif"))
        self.label_3.setScaledContents(True)
        self.label_3.setAlignment(QtCore.Qt.AlignCenter)
        self.horizontalLayout_8.addWidget(self.label_3, alignment=QtCore.Qt.AlignCenter)
        self.label_3.setObjectName("label_3")
        # OPTIMISATION: start the animated GIF after the window is shown so it
        # does not block the initial paint.  A 0-ms singleShot fires as soon as
        # the event loop is free (after the first frame is visible).
        self._movie_path = ":/icons/Untitled design (2).gif"
        QtCore.QTimer.singleShot(0, self._start_sidebar_movie)
        
        self.verticalLayout_2.addWidget(self.iconFrame)
        #self.horizontalLayout_2.addWidget(self.sideFrame)
        self.mainSplitter = QtWidgets.QSplitter(QtCore.Qt.Horizontal)
        self.mainSplitter.addWidget(self.sideFrame)
        self.frame_3 = QtWidgets.QFrame(self.frame)
        self.frame_3.setStyleSheet("")
        self.frame_3.setFrameShape(QtWidgets.QFrame.NoFrame)
        self.frame_3.setFrameShadow(QtWidgets.QFrame.Raised)
        self.frame_3.setObjectName("frame_3")
        self.frame_3.setSizePolicy(
             QtWidgets.QSizePolicy.Expanding,
             QtWidgets.QSizePolicy.Expanding
)
        self.verticalLayout = QtWidgets.QVBoxLayout(self.frame_3)
        self.verticalLayout.setSpacing(0)
        self.verticalLayout.setContentsMargins(0,0,0,10)
        self.verticalLayout.setObjectName("verticalLayout")
        self.bodnFrame = QtWidgets.QFrame(self.frame_3)
        #self.bodnFrame.setFrameShape(QtWidgets.QFrame.Box)
        #self.bodnFrame.setFrameShadow(QtWidgets.QFrame.Raised)
        self.bodnFrame.setObjectName("bodnFrame")
        self.bodnFrame.setSizePolicy(
            QtWidgets.QSizePolicy.Expanding,
            QtWidgets.QSizePolicy.Fixed
        )

        self.bodnFrame.setFixedHeight(50)
        self.verticalLayout_3 = QtWidgets.QVBoxLayout(self.bodnFrame)
        self.verticalLayout_3.setContentsMargins(0, 0, 0, 0)
        self.verticalLayout_3.setSpacing(0)
        self.verticalLayout_3.setObjectName("verticalLayout_3")
        self.frame_6 = BodyFrame(self.bodnFrame)
        self.frame_6.setMinimumSize(QtCore.QSize(0, 50))
        self.frame_6.setMinimumHeight(50)
        self.frame_6.setSizePolicy(
            QtWidgets.QSizePolicy.Expanding,
            QtWidgets.QSizePolicy.Fixed
        )

        self.frame_6.setFixedHeight(42)
        self.frame_6.setStyleSheet("QFrame{\n"
        "background-color: transparent;\n"
        "border: none;\n"
        "}")
        #self.frame_6.setFrameShape(QtWidgets.QFrame.StyledPanel)
        #self.frame_6.setFrameShadow(QtWidgets.QFrame.Raised)
        self.frame_6.setObjectName("frame_6")
        self.horizontalLayout_7 = QtWidgets.QHBoxLayout(self.frame_6)
        self.horizontalLayout_7.setContentsMargins(6, 2, 6, 2)
        self.horizontalLayout_7.setSpacing(5)       
        self.horizontalLayout_7.setObjectName("horizontalLayout_7")
        self.label = QtWidgets.QLabel(self.frame_6)
        self.label.setStyleSheet("""
            color: #e6edf3;
            font-size: 15px;
            font-weight: 700;
            font-family: 'Segoe UI';
            background: transparent;
            border: none;
            padding: 2px 6px;
        """)
        self.label.setSizePolicy(QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Preferred)
        
        self.label.setObjectName("label")
        self.horizontalLayout_7.addWidget(self.label)
        #self.verticalLayout_2.addStretch()
        self.unFrame = QtWidgets.QFrame(self.frame_6)
        sizePolicy = QtWidgets.QSizePolicy(
            QtWidgets.QSizePolicy.Expanding,
            QtWidgets.QSizePolicy.Fixed
        )

        self.unFrame.setFixedSize(230, 32)       
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(self.unFrame.sizePolicy().hasHeightForWidth())
        self.unFrame.setSizePolicy(sizePolicy)
        self.unFrame.setMinimumSize(QtCore.QSize(0, 40))
        self.unFrame.setFrameShape(QtWidgets.QFrame.StyledPanel)
        self.unFrame.setFrameShadow(QtWidgets.QFrame.Raised)
        self.unFrame.setObjectName("unFrame")
        self.verticalLayout_11 = QtWidgets.QVBoxLayout(self.unFrame)
        self.verticalLayout_11.setContentsMargins(8, 2, 0, 5)
        self.verticalLayout_11.setSpacing(0)
        self.verticalLayout_11.setObjectName("verticalLayout_11")
        self.lineEdit = QtWidgets.QLineEdit(self.unFrame)
        self.lineEdit.setMinimumWidth(220)
        self.lineEdit.setMaximumWidth(280)
        self.lineEdit.setFixedHeight(28)
        self.lineEdit.setAlignment(QtCore.Qt.AlignmentFlag.AlignCenter)
        self.lineEdit.setSizePolicy(QtWidgets.QSizePolicy.Preferred, QtWidgets.QSizePolicy.Fixed)
        self.lineEdit.setObjectName("lineEdit")
        self.lineEdit.setPlaceholderText("enter name to create file")
        self.verticalLayout_11.addWidget(self.lineEdit, 0, QtCore.Qt.AlignCenter)
        #  for user input field and connect Enter key to create user file
        self.userLineEdit = self.lineEdit
        self.userLineEdit.returnPressed.connect(self.create_user_file)
        self.horizontalLayout_7.addWidget(self.unFrame, 0, QtCore.Qt.AlignTop)
        self.frame_8 = QtWidgets.QFrame(self.frame_6)
        self.frame_8.setFrameShape(QtWidgets.QFrame.StyledPanel)
        self.frame_8.setFrameShadow(QtWidgets.QFrame.Plain)
        self.frame_8.setObjectName("frame_8")
        self.horizontalLayout_6 = QtWidgets.QHBoxLayout(self.frame_8)
        self.horizontalLayout_6.setContentsMargins(0, 0, 0, 0)
        self.horizontalLayout_6.setSpacing(0)
        self.horizontalLayout_6.setObjectName("horizontalLayout_6")
        self.frame_9 = QtWidgets.QFrame(self.frame_8)
        self.frame_9.setMinimumSize(QtCore.QSize(150, 0))
        self.frame_9.setSizePolicy(
            QtWidgets.QSizePolicy.Preferred,
            QtWidgets.QSizePolicy.Fixed
        )

        self.frame_9.setFixedHeight(34)
        self.frame_9.setFrameShape(QtWidgets.QFrame.StyledPanel)
        self.frame_9.setFrameShadow(QtWidgets.QFrame.Plain)
        self.frame_9.setObjectName("frame_9")
        self.horizontalLayout_3 = QtWidgets.QHBoxLayout(self.frame_9)
        self.horizontalLayout_3.setContentsMargins(0, 0, 0, 0)
        self.horizontalLayout_3.setSpacing(5)
        self.horizontalLayout_3.setObjectName("horizontalLayout_3")
        self.portBtn = QtWidgets.QPushButton(self.frame_9)
        self.portBtn.setFixedSize(32, 32)
        self.portBtn.setSizePolicy(QtWidgets.QSizePolicy.Fixed, QtWidgets.QSizePolicy.Fixed)
        self.portBtn.setText("")
        icon5 = QtGui.QIcon()
        icon5.addPixmap(QtGui.QPixmap(":/icons/icons/8848ee68ea738abadd3f2740df920522_X-Design.png"), QtGui.QIcon.Normal, QtGui.QIcon.Off)
        self.portBtn.setIcon(icon5)
        self.portBtn.setIconSize(QtCore.QSize(24, 24))
        self.portBtn.setObjectName("portBtn")
        #self.portBtn.setToolTip("click to refresh port")
        self.horizontalLayout_3.addWidget(self.portBtn, 0, QtCore.Qt.AlignVCenter)
        self.portCombo = QtWidgets.QComboBox(self.frame_9)
        self.portCombo.setMinimumSize(QtCore.QSize(80, 20))
        self.portCombo.setObjectName("portCombo")
        self.portCombo.setStyleSheet("""
            QComboBox {
                background-color: #161b22;
                color: #e6edf3;
                padding: 4px 10px;
                border: 1px solid #30363d;
                border-radius: 6px;
                font-size: 11px;
                font-family: 'Segoe UI';
            }
            QComboBox::drop-down { border: none; }
            QComboBox QAbstractItemView {
                background-color: #161b22;
                color: #e6edf3;
                border: 1px solid #30363d;
                selection-background-color: #21262d;
            }
        """)        
        self.horizontalLayout_3.addWidget(self.portCombo)
        self.horizontalLayout_6.addWidget(self.frame_9)
        self.baudFrame = QtWidgets.QFrame(self.frame_8)
        self.baudFrame.setFixedHeight(34)
        self.baudFrame.setSizePolicy(QtWidgets.QSizePolicy.Minimum, QtWidgets.QSizePolicy.Minimum)
        self.baudFrame.setFrameShape(QtWidgets.QFrame.Box)
        self.baudFrame.setFrameShadow(QtWidgets.QFrame.Raised)
        self.baudFrame.setObjectName("baudFrame")
        self.horizontalLayout_4 = QtWidgets.QHBoxLayout(self.baudFrame)
        self.horizontalLayout_4.setContentsMargins(0, 0, 0, 0)
        self.horizontalLayout_4.setSpacing(5)
        self.horizontalLayout_4.setObjectName("horizontalLayout_4")
        self.rateBtn = QtWidgets.QPushButton(self.baudFrame)
        self.rateBtn.setFixedSize(32, 32)
        self.rateBtn.setIconSize(QtCore.QSize(24, 24))
        self.rateBtn.setText("")
        icon6 = QtGui.QIcon()
        icon6.addPixmap(QtGui.QPixmap(":/icons/icons/ae611c1f902e7b91204fde7c659d4a36_X-Design.png"), QtGui.QIcon.Normal, QtGui.QIcon.Off)
        self.rateBtn.setIcon(icon6)
        self.rateBtn.setIconSize(QtCore.QSize(24, 24))
        self.rateBtn.setObjectName("rateBtn")
        self.horizontalLayout_4.addWidget(self.rateBtn)
        self.baudCombo = QtWidgets.QComboBox(self.baudFrame)
        self.baudCombo.setMinimumSize(QtCore.QSize(100, 0))
        self.baudCombo.setSizePolicy(QtWidgets.QSizePolicy.Minimum, QtWidgets.QSizePolicy.Minimum)
        self.baudCombo.setObjectName("baudCombo")
        # Add standard baudrate options
        self.baudCombo.addItems([
            
            "115200",
            "9600",
            "14400",
            "19200",
            
        ])
        self.baudCombo.setCurrentText("115200")  # Set default
        self.horizontalLayout_4.addWidget(self.baudCombo)
        self.horizontalLayout_6.addWidget(self.baudFrame)
        self.horizontalLayout_7.addWidget(self.frame_8)
        self.notifyBtn = QtWidgets.QPushButton(self.frame_6)
        self.notifyBtn.setFixedSize(32, 32)
        self.notifyBtn.setSizePolicy(QtWidgets.QSizePolicy.Minimum, QtWidgets.QSizePolicy.Minimum)
        self.notifyBtn.setText("")
        icon7 = QtGui.QIcon()
        icon7.addPixmap(QtGui.QPixmap(":/icons/icons/message.png"), QtGui.QIcon.Normal, QtGui.QIcon.Off)
        self.notifyBtn.setIcon(icon7)
        self.notifyBtn.setIconSize(QtCore.QSize(24, 24))
        self.notifyBtn.setCheckable(True)
        self.notifyBtn.setAutoExclusive(True)
        self.notifyBtn.setObjectName("notifyBtn")
        self.notifyBtn.clicked.connect(self.load_stl_file)
        self.horizontalLayout_7.addWidget(self.notifyBtn, 0, QtCore.Qt.AlignVCenter)
        self.themeframe = QtWidgets.QFrame(self.frame_6)
        self.themeframe.setMinimumSize(QtCore.QSize(100, 0))
        self.themeframe.setSizePolicy(QtWidgets.QSizePolicy.Fixed, QtWidgets.QSizePolicy.Fixed)
        self.themeframe.setFrameShape(QtWidgets.QFrame.StyledPanel)
        self.themeframe.setFrameShadow(QtWidgets.QFrame.Raised)
        self.themeframe.setObjectName("themeframe")
        self.horizontalLayout = QtWidgets.QHBoxLayout(self.themeframe)
        self.horizontalLayout.setContentsMargins(0, 0, 0, 0)
        self.horizontalLayout.setSpacing(0)
        self.horizontalLayout.setObjectName("horizontalLayout")
        self.lightBtn = QtWidgets.QPushButton(self.themeframe)
        self.lightBtn.setFixedHeight(34)
        self.lightBtn.setSizePolicy(QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Expanding)
        self.lightBtn.setText("START MISSION")
        icon8 = QtGui.QIcon()
        icon8.addPixmap(QtGui.QPixmap(":/icons/icons/power-button.png"), QtGui.QIcon.Normal, QtGui.QIcon.Off)
        self.lightBtn.setIcon(icon8)
        self.lightBtn.setIconSize(QtCore.QSize(22, 22))
        self.lightBtn.setCheckable(True)
        self.lightBtn.setAutoExclusive(True)
        self.lightBtn.setObjectName("lightBtn")
        self.lightBtn.setStyleSheet("""
            QPushButton {
                background-color: #238636;
                border: 1px solid #2ea043;
                border-radius: 6px;
                color: #ffffff;
                font-weight: 600;
                font-size: 10px;
                padding: 4px 12px;
                font-family: 'Segoe UI';
            }
            QPushButton:hover {
                background-color: #2ea043;
                border-color: #3fb950;
            }
        """)
        self.horizontalLayout.addWidget(self.lightBtn)
        
         # ===== MISSION CONTROL SETUP =====
        self.mission_active = False
        self.lightBtn.setCheckable(True)
        self.lightBtn.setChecked(False)
        self.lightBtn.setText("START MISSION")
        self.lightBtn.clicked.connect(self.toggle_mission)
        
# Initial state
        self.lightBtn.setEnabled(True)   # START enabled
        #self.darkBtn.setEnabled(False)  # END disabled

        self.horizontalLayout_7.addWidget(self.themeframe)
        
        
        self.verticalLayout_3.addWidget(self.frame_6)
        #self.verticalLayout.addWidget(self.bodnFrame)
        self.verticalSplitter = QtWidgets.QSplitter(QtCore.Qt.Vertical)
        self.verticalSplitter.addWidget(self.bodnFrame) 
        self.verticalSplitter.setHandleWidth(0)
        self.verticalSplitter.setStyleSheet("""
        QSplitter::handle {
           background: transparent;
             border: none;
             }
""")
        self.frame_5 = QtWidgets.QFrame(self.frame_3)
        sizePolicy = QtWidgets.QSizePolicy(QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Expanding)
        sizePolicy.setHeightForWidth(self.frame_5.sizePolicy().hasHeightForWidth())
        self.frame_5.setSizePolicy(sizePolicy)
        self.frame_5.setStyleSheet("QFrame#frame_5{\n"
"background-color: transparent;\n"
"border: none;\n"
"}")
        self.frame_5.setFrameShape(QtWidgets.QFrame.StyledPanel)
        self.frame_5.setFrameShadow(QtWidgets.QFrame.Raised)
        self.frame_5.setObjectName("frame_5")
        self.verticalLayout_5 = QtWidgets.QVBoxLayout(self.frame_5)
        self.stackedWidget = QtWidgets.QStackedWidget(self.frame_5)
        self.verticalLayout_5.setContentsMargins(0,0,0,0)
        self.verticalLayout_5.setSpacing(0)
        self.verticalLayout_5.setObjectName("verticalLayout_5")
        self.stackedWidget.setContentsMargins(0,0,0,0)

        self.stackedWidget.setStyleSheet("QFrame{\n"
"background-color: transparent;\n"
"border: none;\n"
"}")
        self.stackedWidget.setObjectName("stackedWidget")
        #self.stackedWidget.setMinimumSize(QtCore.QSize(0, 380))      
        self.stackedWidget.setSizePolicy(
            QtWidgets.QSizePolicy.Expanding,
            QtWidgets.QSizePolicy.Expanding
)
        self.db = QtWidgets.QWidget()
        self.db.setObjectName("db")
        self.verticalLayout_6 = QtWidgets.QVBoxLayout(self.db)
        self.verticalLayout_6.setObjectName("verticalLayout_6")
        self.frame_18 = QtWidgets.QFrame(self.db)
        self.frame_18.setFrameShape(QtWidgets.QFrame.StyledPanel)
        self.frame_18.setFrameShadow(QtWidgets.QFrame.Raised)
        self.frame_18.setObjectName("frame_18")
        self.verticalLayout_6.addWidget(self.frame_18)
        self.stackedWidget.addWidget(self.db)
        self.cs = QtWidgets.QWidget()
        self.cs.setObjectName("cs")
        self.verticalLayout_7 = QtWidgets.QVBoxLayout(self.cs)
        self.verticalLayout_7.setObjectName("verticalLayout_7")
        self.frame_19 = QtWidgets.QFrame(self.cs)
        self.frame_19.setFrameShape(QtWidgets.QFrame.StyledPanel)
        self.frame_19.setFrameShadow(QtWidgets.QFrame.Raised)
        self.frame_19.setObjectName("frame_19")
        self.verticalLayout_7.addWidget(self.frame_19)
        self.stackedWidget.addWidget(self.cs)
        self.gp = QtWidgets.QWidget()
        self.gp.setObjectName("gp")
        self.verticalLayout_8 = QtWidgets.QVBoxLayout(self.gp)
        self.verticalLayout_8.setObjectName("verticalLayout_8")
        self.frame_20 = QtWidgets.QFrame(self.gp)
        self.frame_20.setFrameShape(QtWidgets.QFrame.StyledPanel)
        self.frame_20.setFrameShadow(QtWidgets.QFrame.Raised)
        self.frame_20.setObjectName("frame_20")
        self.verticalLayout_8.addWidget(self.frame_20)
        self.stackedWidget.addWidget(self.gp)
        self.map = QtWidgets.QWidget()
        self.map.setObjectName("map")
        self.verticalLayout_9 = QtWidgets.QVBoxLayout(self.map)
        self.verticalLayout_9.setObjectName("verticalLayout_9")
        self.frame_21 = QtWidgets.QFrame(self.map)
        self.frame_21.setFrameShape(QtWidgets.QFrame.StyledPanel)
        self.frame_21.setFrameShadow(QtWidgets.QFrame.Raised)
        self.frame_21.setObjectName("frame_21")
        self.label_12 = QtWidgets.QLabel(self.frame_21)
        self.label_12.setGeometry(QtCore.QRect(200, 110, 331, 91))
        font = QtGui.QFont()
        font.setFamily("Segoe Print")
        font.setBold(True)
        font.setWeight(75)
        self.label_12.setFont(font)
        self.label_12.setObjectName("label_12")
        self.verticalLayout_9.addWidget(self.frame_21)
        self.stackedWidget.addWidget(self.map)
        self.motion = QtWidgets.QWidget()
        self.motion.setObjectName("motion")
        self.verticalLayout_10 = QtWidgets.QVBoxLayout(self.motion)
        self.verticalLayout_10.setObjectName("verticalLayout_10")
        self.frame_22 = QtWidgets.QFrame(self.motion)
        self.frame_22.setFrameShape(QtWidgets.QFrame.StyledPanel)
        self.frame_22.setFrameShadow(QtWidgets.QFrame.Raised)
        self.frame_22.setObjectName("frame_22")
        self.verticalLayout_10.addWidget(self.frame_22)
        self.stackedWidget.addWidget(self.motion)
        # --- replace placeholder pages with real pages ---
        # --- create TWO separate STL views ---
        self.stlView_dashboard = None
        self.stlView_motion = None

        self.dashboardPage = None
        self.consolePage = None
        self.graphPage = None
        self.mapPage = None
        self.motionPage = None

        QtCore.QTimer.singleShot(100, self.load_dashboard_page)

        self.verticalLayout_5.addWidget(self.stackedWidget)
        #self.verticalLayout.addWidget(self.frame_5)
        #self.verticalLayout.setStretch(0, 0)  # bodnFrame (header)
        #self.verticalLayout.setStretch(1, 1)  # frame_5 (stackedWidget)
        self.verticalSplitter.addWidget(self.frame_5)     # stacked widget
        self.verticalSplitter.setStretchFactor(0, 0)  # header
        self.verticalSplitter.setStretchFactor(1, 1)  # content
        self.verticalSplitter.setChildrenCollapsible(False)
        self.verticalLayout.addWidget(self.verticalSplitter)
        self.frame_5.raise_()
        self.bodnFrame.raise_()
        #self.horizontalLayout_2.addWidget(self.frame_3)
        #self.horizontalLayout_2.setStretch(0, 0)
        #self.horizontalLayout_2.setStretch(1, 1)  
        self.mainSplitter.addWidget(self.frame_3)

        self.mainSplitter.setStretchFactor(0, 2) 
        self.mainSplitter.setStretchFactor(1, 8) 

        self.mainSplitter.setChildrenCollapsible(False)
        self.mainSplitter.setHandleWidth(0)
        self.mainSplitter.setSizes([200, 800])
        self.mainSplitter.setStyleSheet("""
         QSplitter::handle {
          background: transparent;
          border: none;}
""")
        
        self.horizontalLayout_2.addWidget(self.mainSplitter)
        self.horizontalLayout_5.addWidget(self.frame)
        self.verticalLayoutMain.addLayout(self.horizontalLayout_5)
        MainWindow.setCentralWidget(self.centralwidget)
    
        self.retranslateUi(MainWindow)
        # Set default page to Dashboard (index 0)
        self.dbBtn.setChecked(True)
        self.stackedWidget.setCurrentIndex(0)
        QtCore.QMetaObject.connectSlotsByName(MainWindow)
        self.auto_font_scaler = AutoFontScaler(MainWindow)
        self.main_window = MainWindow
        MainWindow.installEventFilter(self.main_window)
        
        # ===== APPLY JARVIS GLOW TO BUTTONS =====
        
        
        #-----------Page Animations-----------#
        self.dbBtn.clicked.connect(self.load_dashboard_page)
        self.csBtn.clicked.connect(self.load_console_page)
        self.gpBtn.clicked.connect(self.load_graph_page)
        self.mBtn.clicked.connect(self.load_map_page)
        self.trBtn.clicked.connect(self.load_motion_page)
        
        self.portCombo.currentIndexChanged.connect(self.auto_connect_port)
        self.portBtn.clicked.connect(self.load_serial_ports)
        # OPTIMISATION: scan serial ports *after* the window is visible so the
        # user sees the UI immediately.  100 ms is enough for the first paint.
        QtCore.QTimer.singleShot(100, self.load_serial_ports)
        self.notifyBtn.clicked.connect(self.open_notify_window)

    # ------------------------------------------------------------------
    # Helpers created during deferred initialisation
    # ------------------------------------------------------------------
    def _start_sidebar_movie(self):
        """Start the sidebar GIF after the first frame has been painted."""
        self.movie = QMovie(self._movie_path)
        self.label_3.setMovie(self.movie)
        self.movie.start()
        
    

    def load_serial_ports(self):
        import serial.tools.list_ports

        # Only reset logging/user state if no active mission
        if not getattr(self, "mission_active", False):
            if self.log_file:
                self.log_file.close()
                self.log_file = None
            self.log_writer = None
            self.logging_enabled = False
            self.current_user = None
            self.lineEdit.clear()

        # Disconnect signal BEFORE clearing combo — prevents auto_connect_port
        # firing on every removeItem() call during repopulation
        try:
            self.portCombo.currentIndexChanged.disconnect(self.auto_connect_port)
        except TypeError:
            pass  # already disconnected

        current_port = self.portCombo.currentText()
        self.portCombo.clear()

        ports = serial.tools.list_ports.comports()
        for port in ports:
            self.portCombo.addItem(port.device)

        # Restore previous selection silently
        index = self.portCombo.findText(current_port)
        if index >= 0:
            self.portCombo.setCurrentIndex(index)

        # Reconnect signal only AFTER combo is fully populated
        self.portCombo.currentIndexChanged.connect(self.auto_connect_port)
                    
    def set_active_button(self, clicked_btn):
        for btn in self.frame_11.findChildren(QtWidgets.QPushButton):
            btn.setGraphicsEffect(None)
        self.apply_breathing_glow(clicked_btn)

    def apply_breathing_glow(self, widget):
        """Apply a pulsing blue glow to the active sidebar nav button."""
        glow = QGraphicsDropShadowEffect(widget)
        glow.setOffset(0, 0)
        glow.setBlurRadius(18)
        glow.setColor(QColor(56, 139, 253, 180))   # #388bfd at 70 % opacity
        widget.setGraphicsEffect(glow)
        widget._glow = glow
        
    # load_dashboard_page is defined once below (the authoritative version that
    # uses the module-level lazy-import pattern)


    def load_dashboard_page(self):
        from db import DbWindow
        from stl_view import STLView

        if self.dashboardPage is None:          # was: hasattr() — always True, page never created
            self.dashboardPage = DbWindow(self.serial_manager, STLView())
            self.stackedWidget.removeWidget(self.db)   # remove placeholder widget
            self.stackedWidget.insertWidget(0, self.dashboardPage)

        self.switch_page_animated(0)

    def load_console_page(self):

        if self.consolePage is None:

            from cs import ConsoleWindow

            self.consolePage = ConsoleWindow(
                self.serial_manager
            )

            self.stackedWidget.removeWidget(self.cs)
            self.stackedWidget.insertWidget(1, self.consolePage)

        self.switch_page_animated(1)


    def load_graph_page(self):

        if self.graphPage is None:

            from gp import GraphsWindow

            self.graphPage = GraphsWindow(
                self.serial_manager
            )

            self.stackedWidget.removeWidget(self.gp)
            self.stackedWidget.insertWidget(2, self.graphPage)

        self.switch_page_animated(2)


    def load_map_page(self):

        if self.mapPage is None:
            try:
                from map import MapWindow
            except ImportError as e:
                QMessageBox.critical(
                    None,
                    "Map Unavailable",
                    f"Could not load map module:\n{e}\n\n"
                    "Make sure PyQt5.QtWebEngineWidgets is installed and that\n"
                    "AA_ShareOpenGLContexts was set before QApplication was created."
                )
                return

            self.mapPage = MapWindow(self.serial_manager)
            self.stackedWidget.removeWidget(self.map)
            self.stackedWidget.insertWidget(3, self.mapPage)

        self.switch_page_animated(3)


    def load_motion_page(self):

        if self.motionPage is None:

            from tr import MotionWidget

            if self.stlView_motion is None:
                from stl_view import STLView

                self.stlView_motion = STLView(
                    resource_path("gcs_rocket.STL"),
                    self.serial_manager
                )

            self.motionPage = MotionWidget(
                self.serial_manager,
                self.stlView_motion
            )

            self.stackedWidget.removeWidget(self.motion)
            self.stackedWidget.insertWidget(4, self.motionPage)

        self.switch_page_animated(4)

    
    def switch_page_animated(self, index):
        current_index = self.stackedWidget.currentIndex()
        if current_index == index:
            return

        current_widget = self.stackedWidget.currentWidget()
        next_widget = self.stackedWidget.widget(index)

        width = self.stackedWidget.frameRect().width()

        # Direction
        direction = 1 if index > current_index else -1

        next_widget.setGeometry(
            direction * width,
            0,
            width,
            self.stackedWidget.height()
        )
        next_widget.show()

        self.anim_current = QtCore.QPropertyAnimation(current_widget, b"pos")
        self.anim_current.setDuration(300)
        self.anim_current.setStartValue(QtCore.QPoint(0, 0))
        self.anim_current.setEndValue(QtCore.QPoint(-direction * width, 0))
        self.anim_current.setEasingCurve(QtCore.QEasingCurve.OutCubic)

        self.anim_next = QtCore.QPropertyAnimation(next_widget, b"pos")
        self.anim_next.setDuration(300)
        self.anim_next.setStartValue(QtCore.QPoint(direction * width, 0))
        self.anim_next.setEndValue(QtCore.QPoint(0, 0))
        self.anim_next.setEasingCurve(QtCore.QEasingCurve.OutCubic)

        self.anim_group = QtCore.QParallelAnimationGroup()
        self.anim_group.addAnimation(self.anim_current)
        self.anim_group.addAnimation(self.anim_next)

        def on_finished():
            self.stackedWidget.setCurrentIndex(index)
            current_widget.move(0, 0)

        self.anim_group.finished.connect(on_finished)
        self.anim_group.start()
        
        self.update_titlebar()
        
    def retranslateUi(self, MainWindow):
        _translate = QtCore.QCoreApplication.translate
        MainWindow.setWindowTitle(_translate("MainWindow", "TESS"))
        self.dbBtn.setToolTip(_translate("MainWindow", "DashBoard"))
        self.csBtn.setToolTip(_translate("MainWindow", "Console"))
        self.gpBtn.setToolTip(_translate("MainWindow", "Graphs"))
        self.mBtn.setToolTip(_translate("MainWindow", "Map"))
        self.trBtn.setToolTip(_translate("MainWindow", "3D Motion"))
        self.label.setText(_translate("MainWindow", "Back on Deck,Navigator!"))
        self.portBtn.setToolTip(_translate("MainWindow", "Port: Click to refresh and detect connected devices"))
        self.rateBtn.setToolTip(_translate("MainWindow", "Baudrate"))
        self.notifyBtn.setToolTip(_translate("MainWindow", "Messages"))
        self.label_12.setText(_translate("MainWindow", "TextLabel 4"))
        self.csBtn.setToolTip(_translate("MainWindow", "Console"))
        self.gpBtn.setToolTip(_translate("MainWindow", "Graphs"))
        self.mBtn.setToolTip(_translate("MainWindow", "Map"))
        self.trBtn.setToolTip(_translate("MainWindow", "3D Motion"))
        self.label.setText(_translate("MainWindow", "Back on Deck,Navigator!"))
        self.portBtn.setToolTip(_translate("MainWindow", "Port: Click to refresh and detect connected devices"))
        self.rateBtn.setToolTip(_translate("MainWindow", "Baudrate: Click to select data transmission speed"))
        self.notifyBtn.setToolTip(_translate("MainWindow", "Select STL file to load and display"))
        self.label_12.setText(_translate("MainWindow", "TextLabel 4"))
        
    def eventFilter(self, obj, event):

        if event.type() == QtCore.QEvent.Resize:

            if getattr(self, "stlView_dashboard", None):
                self.stlView_dashboard.update()

            if getattr(self, "stlView_motion", None):
                self.stlView_motion.update()

        return False
    
    def start_mission(self):
        if self.mission_active:
            return

        port = self.portCombo.currentText()
        baud = int(self.baudCombo.currentText())

        if not port:
            QMessageBox.warning(None, "Telemetry", "Select a port first.")
            return

        # Disconnect the auto-connect signal for the entire mission duration
        # so port combo interactions never interfere with the mission thread
        try:
            self.portCombo.currentIndexChanged.disconnect(self.auto_connect_port)
        except TypeError:
            pass

        self.serial_manager.start_mission(port, baud)

        self.mission_active = True
        print("MISSION STARTED")
        self.mission_start = datetime.now().strftime("%d-%m-%Y %H:%M:%S")
        self.serial_start_time = QtCore.QDateTime.currentDateTime()
        
    def end_mission(self):
        if not self.mission_active:
            return

        self.mission_active = False
        print("MISSION ENDED")

        if getattr(self, "logging_enabled", False):
            self.stop_logging()

        self.serial_manager.stop_mission()

        if self.serial_manager.isRunning():
            self.serial_manager.wait(2000)

        # Re-enable auto-connect signal after mission ends
        try:
            self.portCombo.currentIndexChanged.disconnect(self.auto_connect_port)
        except TypeError:
            pass
        self.portCombo.currentIndexChanged.connect(self.auto_connect_port)

    
    def auto_connect_port(self):
        """
        Only fires on manual combo change when NO mission is active.
        During a mission the SerialManager handles reconnect internally.
        """
        if getattr(self, "mission_active", False):
            return

        port = self.portCombo.currentText()
        if not port:
            return

        baud = int(self.baudCombo.currentText())

        # Don't reconnect if already on this exact port
        if (self.serial_manager.serial
                and self.serial_manager.serial.is_open
                and self.serial_manager.port_name == port):
            return

        # Disconnect old port cleanly before opening new one
        if self.serial_manager.serial and self.serial_manager.serial.is_open:
            self.serial_manager.disconnect_port()

        self.serial_manager.connect_port(port, baud)
        print("AUTO CONNECT:", port)

    def get_downloads_folder(self):
        return str(Path.home() / "Downloads")
  
    def route_serial_data(self, data):
        # OPTIMISATION: use direct attribute checks instead of hasattr() –
        # all page attributes are initialised to None in setupUi so this is safe
        # and avoids the overhead of hasattr on every incoming serial packet.
        if self.logging_enabled:
            try:
               data_list = data.strip().split(",")
               self.log_data(data_list)
            except Exception as e:
                print("CSV Parse Error:", e)

        if self.notify_window is not None and self.notify_window.isVisible():
           self.notify_window.add_serial_data(data)

        if self.dashboardPage is not None:
           self.dashboardPage.update_data(data)

        if self.consolePage is not None:
           self.consolePage.append_text(data)

        if self.graphPage is not None:
           self.graphPage.update_data(data)

        if self.mapPage is not None:
           self.mapPage.update_gps(data)

        if self.motionPage is not None:
           self.motionPage.on_serial_data(data)
           
           
    def on_new_serial_data(self, data):
        if self.mission_active:
            self.resume_logging(data)

    def show_notification(self, text):
    # With auto-reconnect, ignore "disconnected" noise during active mission
        if getattr(self, "mission_active", False):
            # Just update status quietly — don't pop a dialog or stop mission
            print(f"[Status during mission]: {text}")
            return

        # Original notification logic for when mission is NOT active
        login_time = getattr(self, "login_time", QtCore.QDateTime.currentDateTime())
        login_str = login_time.toString("dd-MM-yyyy hh:mm:ss")

        serial_start_time = getattr(self, "serial_start_time", None)
        serial_str = serial_start_time.toString("dd-MM-yyyy hh:mm:ss") if serial_start_time else "Not started"

        msg = f"""
    Login Time: {login_str}
    Serial Started: {serial_str}

    🛰 Status:
    {text}
    """
        QMessageBox.information(None, "Notifications", msg)
        
    def create_user_file(self):
        username = self.userLineEdit.text().strip()
        if not username:
            QMessageBox.warning(None, "Error", "Enter username first")
            return

        

        downloads = Path.home() / "Downloads"
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        file_path = downloads / f"{username}_{timestamp}.csv"

        self.log_file = open(file_path, "a", newline="", encoding="utf-8")
        self.log_writer = csv.writer(self.log_file)

        # FIXED ROCKET ID (GLOBAL FOR FILE)
        self.rocket_id = self.dashboardPage.get_rocket_id() if self.dashboardPage else ""
        self.titleBar.titleLabel.setText(
            f"TESS GCS | {username} | {self.rocket_id}"
        )

        # ===============================
        #  FILE HEADER SECTION
        # ===============================
        self.log_writer.writerow(["=============================================="])
        self.log_writer.writerow([" SYNODIC GCS FLIGHT LOG"])
        self.log_writer.writerow(["=============================================="])
        self.log_writer.writerow(["Username:", username])
        self.log_writer.writerow(["Rocket ID:", self.rocket_id])   # ✅ ADDED
        self.log_writer.writerow(["Log Start Time:", datetime.now().strftime("%d-%m-%Y %H:%M:%S")])
        self.log_writer.writerow(["Mission Status:", "ACTIVE"])
        self.log_writer.writerow([])

        # ===============================
        #  DATA HEADER SECTION
        # ===============================
        self.log_writer.writerow([
        "Rocket ID",                  
        "Mission Time",
        "Packet Count",
        "Altitude",
        "Pressure",
        "Load Voltage",
        "Load Current",
        "GPS Latitude",
        "GPS Longitude",
        "Accel X",
        "Accel Y",
        "Accel Z",
        "Gyro X",
        "Gyro Y",
        "Gyro Z",
        "Mag X",
        "Mag Y",
        "Mag Z",
        "Euler X",
        "Euler Y",
        "Euler Z",
        "State",
        "Battery"
    ])
        self.logging_enabled = True
        self.current_user = username

        QMessageBox.information(
            None,
            "Logging Started",
            f"Structured CSV logging started:\n{file_path}"
        )

        self.label_12.setText(f"Logging: {username}")

    '''def log_data(self, data_list):
        if not hasattr(self, "log_file") or not self.log_file:
            return

        try:
            self.log_writer.writerow(data_list)
            self.log_file.flush()

            # Store last logged data
            self.last_logged_data = data_list

        except Exception as e:
            print("Logging failed:", e)'''
            
    def log_data(self, data_list):
        if not hasattr(self, "log_file") or not self.log_file:
            return

        try:
            row = [self.rocket_id] + list(data_list)
            self.log_writer.writerow(row)
            self.log_file.flush()
            self.last_logged_data = row

        except Exception as e:
            print("Logging failed:", e)
            
        self.update_titlebar()
            
    def resume_logging(self, new_data):
        """
        Resume logging after reconnection.
        Prevents duplicate data and ensures continuity.
        """
        if not hasattr(self, "last_logged_data"):
            self.log_data(new_data)
            return

        try:
            # Example logic: skip duplicate row
            if new_data != self.last_logged_data:
                self.log_data(new_data)
            else:
                # Duplicate detected → skip
                pass

        except Exception as e:
            print("Resume logging failed:", e)
            
    def stop_logging(self):
        if hasattr(self, "log_file") and self.log_file:

        # Write footer
            self.log_writer.writerow([])
            self.log_writer.writerow(["Mission Status:", "ENDED"])
            end_time = datetime.now().strftime("%d-%m-%Y %H:%M:%S")
            self.log_writer.writerow(["Log End Time:", end_time])

            self.log_file.flush()
            self.log_file.close()

            self.log_file = None
            self.logging_enabled = False

            print("CSV LOGGING STOPPED")
            self.label_12.setText("Logging: OFF")
            self.titleBar.titleLabel.setText("TESS GCS")
            self.update_titlebar()

            
    def show_mission_history(self):

        dialog = QtWidgets.QDialog()
        dialog.setWindowTitle("📌 Mission History")
        dialog.resize(650, 400)

        layout = QtWidgets.QVBoxLayout(dialog)

        table = QtWidgets.QTableWidget()
        layout.addWidget(table)

    #  Load missions from DatabaseManager
        rows = self.db_manager.get_missions()

        table.setRowCount(len(rows))
        table.setColumnCount(3)
        table.setHorizontalHeaderLabels(["Mission ID", "User", "Start Time"])

        for r, (mid, user, start_time) in enumerate(rows):
            table.setItem(r, 0, QtWidgets.QTableWidgetItem(str(mid)))
            table.setItem(r, 1, QtWidgets.QTableWidgetItem(user))
            table.setItem(r, 2, QtWidgets.QTableWidgetItem(start_time))

    # Connect ONCE outside the loop — cellDoubleClicked passes (row, col)
        table.cellDoubleClicked.connect(
            lambda row, col: self.show_mission_data(rows[row][0])
        )

        dialog.exec_()

    def show_mission_data(self, mission_id):

        dialog = QtWidgets.QDialog()
        dialog.setWindowTitle(f"Telemetry Data - Mission {mission_id}")
        dialog.resize(900, 500)

        layout = QtWidgets.QVBoxLayout(dialog)

        table = QtWidgets.QTableWidget()
        layout.addWidget(table)

    #  Fetch telemetry rows
        telemetry_rows = self.db_manager.get_telemetry_for_mission(mission_id)

        if not telemetry_rows:
            QMessageBox.information(None, "No Data", "No telemetry found for this mission.")
            return

        headers = [
        "Uptime", "Altitude", "Pressure", "Temp",
        "Voltage", "Battery", "Current",
        "Lat", "Lon", "Mode"
    ]

        table.setColumnCount(len(headers))
        table.setHorizontalHeaderLabels(headers)
        table.setRowCount(len(telemetry_rows))

        for r, row in enumerate(telemetry_rows):

            uptime   = row[2]
            altitude = row[3]
            pressure = row[4]
            temp     = row[5]
            volt     = row[6]
            batt     = row[7]
            current  = row[8]
            lat      = row[9]
            lon      = row[10]
            mode     = row[-1]

            values = [uptime, altitude, pressure, temp,
                  volt, batt, current,
                  lat, lon, mode]

            for c, val in enumerate(values):
                table.setItem(r, c, QtWidgets.QTableWidgetItem(str(val)))

        dialog.exec_()
        

    def open_notify_window(self):
        username = self.userLineEdit.text().strip()
        if not username:
           QtWidgets.QMessageBox.warning(self, "Error", "Please enter a username first!")
           return

        # OPTIMISATION: import NotificationWindow lazily (db_manager pulls in
        # SQLite ORM code that is not needed until the user opens this window)
        if not hasattr(self, "notify_window") or self.notify_window is None:
            from db_manager import NotificationWindow
            self.notify_window = NotificationWindow(username=username)

        self.notify_window.show()
        self.notify_window.raise_()
        self.notify_window.activateWindow()
        
    def toggle_mission(self):
        if self.lightBtn.isChecked():
            self.lightBtn.setText("  END MISSION")
            self.lightBtn.setIcon(QtGui.QIcon(":/icons/icons/play.png"))
            self.lightBtn.setStyleSheet("""
                QPushButton {
                    background-color: #b91c1c;
                    border: 1px solid #dc2626;
                    border-radius: 6px;
                    color: #ffffff;
                    font-weight: 600;
                    font-size: 11px;
                    padding: 6px 16px;
                }
                QPushButton:hover {
                    background-color: #dc2626;
                    border-color: #ef4444;
                }
            """)
            self.start_mission()
        else:
            self.lightBtn.setText("  START MISSION")
            self.lightBtn.setIcon(QtGui.QIcon(":/icons/icons/power-button.png"))
            self.lightBtn.setStyleSheet("""
                QPushButton {
                    background-color: #238636;
                    border: 1px solid #2ea043;
                    border-radius: 6px;
                    color: #ffffff;
                    font-weight: 600;
                    font-size: 11px;
                    padding: 6px 16px;
                }
                QPushButton:hover {
                    background-color: #2ea043;
                    border-color: #3fb950;
                }
            """)
            self.end_mission()

        self.lightBtn.repaint()
        
    def load_stl_file(self):

        file_path, _ = QtWidgets.QFileDialog.getOpenFileName(
            None,
            "Select STL File",
            "",
            "STL Files (*.stl *.STL)"
        )

        # User cancelled → keep default rocket
        if not file_path:
            return

        try:
            # Replace only after user selects STL
            self.stlView_dashboard.load_new_stl(
                file_path
            )

            self.stlView_motion.load_new_stl(
                file_path
            )

            QMessageBox.information(
                None,
                "Success",
                "New STL Loaded"
            )

        except Exception as e:
            print("STL Upload Error:", e)
            
    def update_titlebar(self):
        username = self.userLineEdit.text().strip()

        try:
            rocket_id = self.dashboardPage.get_rocket_id()
        except:
            rocket_id = ""

        text = "TESS GCS"

        if username:
            text += f" | {username}"

        if rocket_id:
            text += f" | {rocket_id}"

        self.titleBar.titleLabel.setText(text)
            
    

'''if __name__ == "__main__":
    # AA_Share/HighDpi attributes are set at the top of this file before any
    # QApplication is created, so we do NOT repeat them here.
    app = QtWidgets.QApplication(sys.argv)
    app.setFont(QtGui.QFont("Segoe UI", 10))
    MainWindow = QtWidgets.QMainWindow()
    ui = Ui_MainWindow()
    ui.setupUi(MainWindow)
    MainWindow.show()
    sys.exit(app.exec_())'''
    
    
    
    
    
    
'''Select Port
↓
Auto Connect happens
↓
Press Start Mission
↓
connect_port() called AGAIN'''