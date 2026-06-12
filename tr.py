
import math
from PyQt5 import QtCore, QtGui, QtWidgets
from ics_rc import *
import numpy as np



class MotionWidget(QtWidgets.QWidget):
    
    def __init__(self, serial_manager, stl_view):
        super().__init__()
        self.serial_manager = serial_manager 
        self.stl_view = stl_view
        
        #self.serial_manager.start()
        self.trajectory = []
        self.lat0 = None
        self.lon0 = None

       # self.serial_manager.data_received.connect(self.on_serial_data)
        
        # -------- Telemetry Fields (filtered from ESP32) --------
        # Only fields needed for motion display
        self.telemetry_fields = [
            "Flight Uptime",   
            "Altitude",
            "Euler X",          # maps to 'roll'
            "Euler Y",          # maps to 'pitch'
            "Euler Z",          # maps to 'yaw'
            "SystemMode"        # maps to 'phase'
        ]
        
        # -------- Media Player State --------
        self.data_buffer = []       
        self.current_index = 0     
        self.is_playing = True      
        self.last_data_time = QtCore.QTime.currentTime()

 
        self.setupUi(self)
        self.serial_manager.data_received.connect(self.on_serial_data)
        
        #self.update_timer = QtCore.QTimer(self)
        #self.update_timer.timeout.connect(self.poll_serial)
        #QtCore.QTimer.singleShot(500, lambda: self.update_timer.start(100))

        
    def setupUi(self, mainWidget):
        mainWidget.setObjectName("mainWidget")
        mainWidget.setMinimumSize(0, 0)
        mainWidget.setStyleSheet("""
        QWidget {
            background-color: #0d1117;
            color: #e6edf3;
            font-family: 'Segoe UI';
        }
        QFrame#frame_2 {
            background-color: #161b22;
            border-radius: 10px;
            border: 1px solid #30363d;
        }
        QFrame#frame_3 {
            background-color: #161b22;
            border-radius: 10px;
            border: 1px solid #30363d;
        }
        QFrame#frame_4 {
            background-color: #0d1117;
            border-radius: 8px;
            border: 1px solid #30363d;
        }
        QFrame#playBtnFrame {
            background-color: #161b22;
            border-radius: 8px;
            border: 1px solid #30363d;
        }
        QGroupBox {
            background-color: transparent;
            border: 1px solid #30363d;
            border-radius: 8px;
            margin-top: 16px;
            padding: 10px;
            font-size: 13px;
            color: #c9d1d9;
        }
        QGroupBox::title {
            background: transparent;
            color: #c9d1d9;
            font-size: 13px;
            font-weight: 600;
            subcontrol-origin: margin;
            subcontrol-position: top left;
            padding-left: 8px;
        }
        
        QLabel {
            background: transparent;
            color: #c9d1d9;
            font-size: 13px;
            font-weight: 600;
            border: none;
            padding: 2px 4px;
        }
        
        QLabel#label_2, QLabel#label_6, QLabel#label_8,
        QLabel#label_10, QLabel#label_12, QLabel#label_13 {
            color: #e6edf3;
            font-size: 13px;
            font-weight: 600;
        }
        QLabel#label_20, QLabel#label_33,
        QLabel#label_31, QLabel#label_30 {
            color: #3fb950;
            font-weight: 700;
            font-size: 13px;
        }
        QPushButton {
            background-color: #21262d;
            color: #e6edf3;
            border: 1px solid #30363d;
            border-radius: 6px;
            padding: 6px 14px;
            font-size: 13px;
            font-weight: 500;
        }
        QPushButton:hover {
            background-color: #30363d;
            border-color: #58a6ff;
            color: #58a6ff;
        }
        QPushButton:pressed {
            background-color: #161b22;
        }
        QPushButton:disabled {
            background-color: #161b22;
            color: #484f58;
            border-color: #21262d;
        }
        QProgressBar {
            background-color: #21262d;
            border-radius: 3px;
            border: none;
            height: 5px;
        }
        QProgressBar::chunk {
            border-radius: 3px;
            background-color: #58a6ff;
        }
    """)
        self.verticalLayout = QtWidgets.QVBoxLayout(mainWidget)
        self.verticalLayout.setContentsMargins(5, 5, 5, 5)
        self.verticalLayout.setSpacing(6)
        self.verticalLayout.setObjectName("verticalLayout")
        self.frame = QtWidgets.QFrame(mainWidget)
        self.frame.setSizePolicy(
             QtWidgets.QSizePolicy.Expanding,
             QtWidgets.QSizePolicy.Expanding
)
        self.frame.setFrameShape(QtWidgets.QFrame.Box)
        self.frame.setFrameShadow(QtWidgets.QFrame.Sunken)
        self.frame.setObjectName("frame")
        self.horizontalLayout = QtWidgets.QHBoxLayout(self.frame)
        self.horizontalLayout.setStretch(0, 2)   # left panel
        self.horizontalLayout.setStretch(1, 5)   # right panel
        self.horizontalLayout.setObjectName("horizontalLayout")
        self.frame_2 = QtWidgets.QFrame(self.frame)
        self.frame_2.setMinimumWidth(260)
        self.frame_2.setMaximumWidth(420)
        self.frame_2.setSizePolicy(
    QtWidgets.QSizePolicy.Preferred,
    QtWidgets.QSizePolicy.Expanding
)
        self.frame_2.setFrameShape(QtWidgets.QFrame.Box)
        self.frame_2.setFrameShadow(QtWidgets.QFrame.Sunken)
        self.frame_2.setObjectName("frame_2")
        self.verticalLayout_5 = QtWidgets.QVBoxLayout(self.frame_2)
        self.verticalLayout_5.setObjectName("verticalLayout_5")
        self.groupBox_2 = QtWidgets.QGroupBox(self.frame_2)
        self.groupBox_2.setMinimumSize(QtCore.QSize(0, 0))
        font = QtGui.QFont()
        font.setFamily("Segoe UI")
        font.setPointSize(10)
        font.setBold(True)
        font.setBold(True)
        font.setUnderline(True)
        font.setWeight(75)
        self.groupBox_2.setFont(font)
        self.groupBox_2.setStyleSheet("")
        self.groupBox_2.setObjectName("groupBox_2")
        self.verticalLayout_4 = QtWidgets.QVBoxLayout(self.groupBox_2)
        self.verticalLayout_4.setObjectName("verticalLayout_4")
        self.gridLayout = QtWidgets.QGridLayout()
        self.gridLayout.setContentsMargins(0, 0, 0, 8)
        self.gridLayout.setSpacing(9)
        self.gridLayout.setColumnStretch(0, 2)
        self.gridLayout.setColumnStretch(1, 3)

        self.gridLayout.setColumnMinimumWidth(0, 100)
        self.gridLayout.setColumnMinimumWidth(1, 120)
        self.gridLayout.setObjectName("gridLayout")
        self.label_11 = QtWidgets.QLabel(self.groupBox_2)
        self.label_11.setAlignment(QtCore.Qt.AlignCenter)
        self.label_11.setObjectName("label_11")
        self.gridLayout.addWidget(self.label_11, 4, 0, 1, 1)
        self.label = QtWidgets.QLabel(self.groupBox_2)
        self.label.setAlignment(QtCore.Qt.AlignCenter)
        self.label.setObjectName("label")
        self.gridLayout.addWidget(self.label, 0, 0, 1, 1)
        self.label_2 = QtWidgets.QLabel(self.groupBox_2)
        self.label_2.setText("")
        self.label_2.setObjectName("label_2")
        self.gridLayout.addWidget(self.label_2, 0, 1, 1, 1)
        self.label_5 = QtWidgets.QLabel(self.groupBox_2)
        self.label_5.setAlignment(QtCore.Qt.AlignCenter)
        self.label_5.setObjectName("label_5")
        self.gridLayout.addWidget(self.label_5, 1, 0, 1, 1)
        self.label_6 = QtWidgets.QLabel(self.groupBox_2)
        self.label_6.setText("")
        self.label_6.setObjectName("label_6")
        self.gridLayout.addWidget(self.label_6, 1, 1, 1, 1)
        self.label_7 = QtWidgets.QLabel(self.groupBox_2)
        self.label_7.setAlignment(QtCore.Qt.AlignCenter)
        self.label_7.setObjectName("label_7")
        self.gridLayout.addWidget(self.label_7, 2, 0, 1, 1)
        self.label_10 = QtWidgets.QLabel(self.groupBox_2)
        self.label_10.setText("")
        self.label_10.setObjectName("label_10")
        self.gridLayout.addWidget(self.label_10, 3, 1, 1, 1)
        self.label_8 = QtWidgets.QLabel(self.groupBox_2)
        self.label_8.setText("")
        self.label_8.setObjectName("label_8")
        self.gridLayout.addWidget(self.label_8, 2, 1, 1, 1)
        self.label_14 = QtWidgets.QLabel(self.groupBox_2)
        self.label_14.setAlignment(QtCore.Qt.AlignCenter)
        self.label_14.setObjectName("label_14")
        self.gridLayout.addWidget(self.label_14, 5, 0, 1, 1)
        self.label_13 = QtWidgets.QLabel(self.groupBox_2)
        self.label_13.setText("")
        self.label_13.setObjectName("label_13")
        self.gridLayout.addWidget(self.label_13, 5, 1, 1, 1)
        self.label_9 = QtWidgets.QLabel(self.groupBox_2)
        self.label_9.setAlignment(QtCore.Qt.AlignCenter)
        self.label_9.setObjectName("label_9")
        self.gridLayout.addWidget(self.label_9, 3, 0, 1, 1)
        self.label_12 = QtWidgets.QLabel(self.groupBox_2)
        self.label_12.setText("")
        self.label_12.setObjectName("label_12")
        self.gridLayout.addWidget(self.label_12, 4, 1, 1, 1)
        self.label_19 = QtWidgets.QLabel(self.groupBox_2)
        self.label_19.setAlignment(QtCore.Qt.AlignLeft | QtCore.Qt.AlignVCenter)
        self.label_19.setObjectName("label_19")
        self.gridLayout.addWidget(self.label_19, 6, 0, 1, 1)
        self.label_20 = QtWidgets.QLabel(self.groupBox_2)
        self.label_20.setAlignment(QtCore.Qt.AlignLeft | QtCore.Qt.AlignVCenter)
        self.label_20.setObjectName("label_20")
        self.gridLayout.addWidget(self.label_20, 6, 1, 1, 1)
        self.label_34 = QtWidgets.QLabel(self.groupBox_2)
        self.label_34.setAlignment(QtCore.Qt.AlignLeft | QtCore.Qt.AlignVCenter)
        self.label_34.setObjectName("label_34")
        self.gridLayout.addWidget(self.label_34, 7, 0, 1, 1)
        self.label_33 = QtWidgets.QLabel(self.groupBox_2)
        self.label_33.setAlignment(QtCore.Qt.AlignLeft | QtCore.Qt.AlignVCenter)
        self.label_33.setObjectName("label_33")
        self.gridLayout.addWidget(self.label_33, 7, 1, 1, 1)
        self.label_29 = QtWidgets.QLabel(self.groupBox_2)
        self.label_29.setAlignment(QtCore.Qt.AlignLeft | QtCore.Qt.AlignVCenter)
        self.label_29.setObjectName("label_29")
        self.gridLayout.addWidget(self.label_29, 8, 0, 1, 1)
        self.label_31 = QtWidgets.QLabel(self.groupBox_2)
        self.label_31.setAlignment(QtCore.Qt.AlignLeft | QtCore.Qt.AlignVCenter)
        self.label_31.setObjectName("label_31")
        self.gridLayout.addWidget(self.label_31, 8, 1, 1, 1)
        self.label_27 = QtWidgets.QLabel(self.groupBox_2)
        self.label_27.setAlignment(QtCore.Qt.AlignLeft | QtCore.Qt.AlignVCenter)
        self.label_27.setObjectName("label_27")
        self.gridLayout.addWidget(self.label_27, 9, 0, 1, 1)
        self.label_30 = QtWidgets.QLabel(self.groupBox_2)
        self.label_30.setAlignment(QtCore.Qt.AlignLeft | QtCore.Qt.AlignVCenter)
        self.label_30.setObjectName("label_30")
        self.gridLayout.addWidget(self.label_30, 9, 1, 1, 1)
        self.verticalLayout_4.addLayout(self.gridLayout)
        # ── Flight Data label styles ──────────────────────────────────
        # Header labels (Yaw, Pitch, Roll, Altitude, Time, Phase, Telemetry, GPS, IMU, Link)
        for _lbl in [
            self.label, self.label_5, self.label_7,
            self.label_9, self.label_11, self.label_14,
            self.label_19, self.label_34, self.label_29, self.label_27
        ]:
            _lbl.setStyleSheet("""
                background-color: #0d1117;
                border: 1px solid #30363d;
                border-radius: 6px;
                color: #c9d1d9;
                font-size: 13px;
                font-weight: 600;
                padding: 4px 8px;
            """)

        # Value labels (actual data values)
        for _lbl in [
            self.label_2, self.label_6, self.label_8,
            self.label_10, self.label_12, self.label_13
        ]:
            _lbl.setStyleSheet("""
                background-color: #0d1117;
                border: 1px solid #30363d;
                border-radius: 6px;
                color: #58a6ff;
                font-size: 13px;
                font-weight: 700;
                padding: 4px 8px;
            """)

        # Status value labels (GREEN/RED)
        for _lbl in [
            self.label_20, self.label_33,
            self.label_31, self.label_30
        ]:
            _lbl.setStyleSheet("""
                background-color: #0d1117;
                border: 1px solid #30363d;
                border-radius: 6px;
                color: #3fb950;
                font-size: 13px;
                font-weight: 700;
                padding: 4px 8px;
            """)
        self.verticalLayout_5.addWidget(self.groupBox_2)
        self.horizontalLayout.addWidget(self.frame_2)
        self.frame_3 = QtWidgets.QFrame(self.frame)
        #SizePolicy of frame_3
        self.frame_3.setSizePolicy(
              QtWidgets.QSizePolicy.Expanding,
              QtWidgets.QSizePolicy.Expanding
)
        self.frame_3.setFrameShape(QtWidgets.QFrame.Box)
        self.frame_3.setFrameShadow(QtWidgets.QFrame.Sunken)
        self.frame_3.setObjectName("frame_3")
        self.verticalLayout_2 = QtWidgets.QVBoxLayout(self.frame_3)
        self.verticalLayout_2.setObjectName("verticalLayout_2")
        self.frame_4 = QtWidgets.QFrame(self.frame_3)
        #SizePolicy of frame_4
        self.frame_4.setSizePolicy(
    QtWidgets.QSizePolicy.Expanding,
    QtWidgets.QSizePolicy.Expanding
)

        layout = QtWidgets.QVBoxLayout(self.frame_4)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.stl_view)

        self.frame_4.setFrameShape(QtWidgets.QFrame.Box)
        self.frame_4.setFrameShadow(QtWidgets.QFrame.Sunken)
        self.frame_4.setObjectName("frame_4")
        self.verticalLayout_2.addWidget(self.frame_4)
        self.playBtnFrame = QtWidgets.QFrame(self.frame_3)
        self.playBtnFrame.setFrameShape(QtWidgets.QFrame.Box)
        self.playBtnFrame.setFrameShadow(QtWidgets.QFrame.Raised)
        self.playBtnFrame.setObjectName("playBtnFrame")
        self.playBtnFrame.setSizePolicy(QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Fixed)
        self.playBtnFrame.setMaximumHeight(80)
        self.playBtnFrame.setMinimumHeight(50)
        self.horizontalLayout_3 = QtWidgets.QHBoxLayout(self.playBtnFrame)
        self.horizontalLayout_3.setAlignment(QtCore.Qt.AlignCenter)
        self.horizontalLayout_3.setSpacing(12)
        self.horizontalLayout_3.setContentsMargins(12, 8, 12, 8)
        self.horizontalLayout_3.setObjectName("horizontalLayout_3")
        self.pushButton = QtWidgets.QPushButton(self.playBtnFrame)
        self.pushButton.setEnabled(True)
        sizePolicy = QtWidgets.QSizePolicy(QtWidgets.QSizePolicy.Minimum, QtWidgets.QSizePolicy.Fixed)
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(self.pushButton.sizePolicy().hasHeightForWidth())
        self.pushButton.setSizePolicy(sizePolicy)
        self.pushButton.setMinimumWidth(100)
        self.pushButton.setObjectName("pushButton")
        self.horizontalLayout_3.addWidget(self.pushButton)
        self.pushButton_2 = QtWidgets.QPushButton(self.playBtnFrame)
        self.pushButton_2.setEnabled(True)
        sizePolicy = QtWidgets.QSizePolicy(QtWidgets.QSizePolicy.Minimum, QtWidgets.QSizePolicy.Fixed)
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(self.pushButton_2.sizePolicy().hasHeightForWidth())
        self.pushButton_2.setSizePolicy(sizePolicy)
        self.pushButton_2.setMinimumWidth(100)
        self.pushButton_2.setObjectName("pushButton_2")
        self.horizontalLayout_3.addWidget(self.pushButton_2)
        self.pushButton_3 = QtWidgets.QPushButton(self.playBtnFrame)
        self.pushButton_3.setEnabled(True)
        sizePolicy = QtWidgets.QSizePolicy(QtWidgets.QSizePolicy.Minimum, QtWidgets.QSizePolicy.Fixed)
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(self.pushButton_3.sizePolicy().hasHeightForWidth())
        self.pushButton_3.setSizePolicy(sizePolicy)
        self.pushButton_3.setMinimumWidth(100)
        self.pushButton_3.setObjectName("pushButton_3")
        self.horizontalLayout_3.addWidget(self.pushButton_3)
        self.horizontalLayout_3.addSpacing(15)   # after view buttons
        self.pushButton_4 = QtWidgets.QPushButton(self.playBtnFrame)
        self.pushButton_4.setEnabled(True)
        #self.pushButton_4.setFixedSize(40, 40)
        self.pushButton_4.setStyleSheet("")
        self.pushButton_4.setText("")
        icon = QtGui.QIcon()
        icon.addPixmap(QtGui.QPixmap(":/icons/icons/pause-play.png"), QtGui.QIcon.Normal, QtGui.QIcon.Off)
        self.pushButton_4.setIcon(icon)
        self.pushButton_4.setIconSize(QtCore.QSize(32, 32))
        self.pushButton_4.setCheckable(True)
        self.pushButton_4.setObjectName("pushButton_4")
        #sizePolicy = QtWidgets.QSizePolicy(QtWidgets.QSizePolicy.Minimum, QtWidgets.QSizePolicy.Fixed)
        self.horizontalLayout_3.addWidget(self.pushButton_4)
        self.progressBar = QtWidgets.QProgressBar(self.playBtnFrame)
        self.progressBar.setFixedHeight(18)
        self.progressBar.setTextVisible(False)
        self.progressBar.setFixedSize(300, 18)
        self.progressBar.setValue(0)
        

        self.progressBar.setObjectName("progressBar")
        self.progressBar.setStyleSheet("""
QProgressBar {
    background: rgba(0, 0, 0, 80);
    border-radius: 9px;
    border: 1px solid rgba(0,255,255,120);
}
QProgressBar::chunk {
    border-radius: 9px;
    background: qlineargradient(
        x1:0, y1:0, x2:1, y2:0,
        stop:0 #00e5ff,
        stop:1 #00ffaa
    );
}
    
  
QPushButton #pushButton_4 {
    background: qlineargradient(
        x1:0, y1:0, x2:0, y2:1,
        stop:0 #00e5ff,
        stop:1 #00bcd4
    );
    border-radius: 24px;
    border: 2px solid #e6feff;
}
QPushButton:hover {
    background: #00ffff;
}
QPushButton:pressed {
    background: #0097a7;
}

}
""")
        self.horizontalLayout_3.addWidget(self.progressBar)
        self.pushButton_5 = QtWidgets.QPushButton(self.playBtnFrame)
        self.pushButton_5.setEnabled(True)
        #self.pushButton_5.setFixedSize(40, 40)
        self.pushButton_5.setStyleSheet("")
        self.pushButton_5.setText("")
        icon1 = QtGui.QIcon()
        icon1.addPixmap(QtGui.QPixmap(":/icons/icons/rewind.png"), QtGui.QIcon.Normal, QtGui.QIcon.Off)
        self.pushButton_5.setIcon(icon1)
        self.pushButton_5.setIconSize(QtCore.QSize(32, 32))
        self.pushButton_5.setCheckable(True)
        self.pushButton_5.setObjectName("pushButton_5")
        self.horizontalLayout_3.addWidget(self.pushButton_5)
        self.pushButton_6 = QtWidgets.QPushButton(self.playBtnFrame)
        self.pushButton_6.setEnabled(True)
        #self.pushButton_6.setFixedSize(40, 40)
        self.pushButton_6.setText("")
        icon2 = QtGui.QIcon()
        icon2.addPixmap(QtGui.QPixmap(":/icons/icons/fast-forward.png"), QtGui.QIcon.Normal, QtGui.QIcon.Off)
        self.pushButton_6.setIcon(icon2)
        self.pushButton_6.setIconSize(QtCore.QSize(32, 32))
        self.pushButton_6.setCheckable(True)
        self.pushButton_6.setObjectName("pushButton_6")
        for btn in [self.pushButton_4, self.pushButton_5, self.pushButton_6]:
            btn.setSizePolicy(QtWidgets.QSizePolicy.Fixed, QtWidgets.QSizePolicy.Fixed)
            btn.setMinimumSize(40, 40)
            
        self.horizontalLayout_3.addWidget(self.pushButton_6)
        self.horizontalLayout_3.addStretch()
       
        
        # Normalize button sizes
        for btn in [self.pushButton, self.pushButton_2, self.pushButton_3]:
            btn.setMinimumWidth(120)
            btn.setFixedHeight(36)

        for btn in [self.pushButton_4, self.pushButton_5, self.pushButton_6]:
            #btn.setFixedSize(42, 42)
            btn.setFixedSize(42, 42)
        self.verticalLayout_2.addWidget(self.playBtnFrame)
        self.horizontalLayout.addWidget(self.frame_3)
        self.verticalLayout.addWidget(self.frame)
        
        
        all_labels = [
            self.label, self.label_2,
            self.label_5, self.label_6,
            self.label_7, self.label_8,
            self.label_9, self.label_10,
            self.label_11, self.label_12,
            self.label_13, self.label_14,
            self.label_19, self.label_20,
            self.label_27, self.label_30,
            self.label_29, self.label_31,
            self.label_34, self.label_33
        ]

        for lbl in all_labels:
            lbl.setMinimumHeight(32)
            lbl.setWordWrap(True)
            
        for lbl in [self.label_20, self.label_33,
            self.label_31, self.label_30]:
            lbl.setMinimumWidth(80)
            lbl.setAlignment(QtCore.Qt.AlignCenter)

        self.retranslateUi(mainWidget)
        
# ----------------- STL View Button Connections -----------------
        self.pushButton.clicked.connect(self.stl_view.reset_view)       # Reset view
        self.pushButton_2.clicked.connect(self.stl_view.set_top_view)    # Top view
        self.pushButton_3.clicked.connect(self.stl_view.set_side_view)   # Side view
        self.pushButton_4.toggled.connect(self.toggle_playback)          # Pause/Play toggle button
        self.pushButton_5.clicked.connect(self.previous_frame)  # Previous/Next frame buttons
        self.pushButton_6.clicked.connect(self.next_frame)
        QtCore.QMetaObject.connectSlotsByName(mainWidget)

    def retranslateUi(self, mainWidget):
        _translate = QtCore.QCoreApplication.translate
        mainWidget.setWindowTitle(_translate("motionWidget", "Form"))
        self.groupBox_2.setTitle(_translate("motionWidget", "Flight Data"))
        self.label_11.setText(_translate("motionWidget", "Time"))
        self.label.setText(_translate("motionWidget", "Yaw"))
        self.label_5.setText(_translate("motionWidget", "Pitch"))
        self.label_7.setText(_translate("motionWidget", "Roll"))
        self.label_14.setText(_translate("motionWidget", "Phase"))
        self.label_9.setText(_translate("motionWidget", "Altitude"))
        self.label_20.setText(_translate("motionWidget", "GREEN"))
        self.label_19.setText(_translate("motionWidget", "Telemetry"))
        self.label_34.setText(_translate("motionWidget", "GPS"))
        self.label_33.setText(_translate("motionWidget", "GREEN"))
        self.label_31.setText(_translate("motionWidget", "GREEN"))
        self.label_29.setText(_translate("motionWidget", "IMU"))
        self.label_30.setText(_translate("motionWidget", "GREEN"))
        self.label_27.setText(_translate("motionWidget", "Link"))
        self.pushButton.setText(_translate("motionWidget", "Reset view"))
        self.pushButton_2.setText(_translate("motionWidget", "Top View"))
        self.pushButton_3.setText(_translate("motionWidget", "Side View"))
        import ics_rc


    def update_flight_data(self, data):
        try:
            self.label_2.setText(f"{data.get('yaw', 0):.2f}")
            self.label_6.setText(f"{data.get('pitch', 0):.2f}")
            self.label_8.setText(f"{data.get('roll', 0):.2f}")
            self.label_10.setText(f"{data.get('altitude', 0):.2f}")
            self.label_12.setText(str(data.get('time', '0')))
            self.label_13.setText(str(data.get('phase', 'IDLE')))  # FIXED

        except Exception as e:
            print("Flight data UI update error:", e)
       
       
    def update_status_ui(self, status):

        def set_status(label, ok):
            if ok:
                label.setText("GREEN")
                label.setStyleSheet("color: #00ff00;")
            else:
                label.setText("RED")
                label.setStyleSheet("color: #ff0000;")

        try:
        
           set_status(self.label_20, status.get('telemetry', False))
           set_status(self.label_33, status.get('gps', False))
           set_status(self.label_31, status.get('imu', False))
           set_status(self.label_30, status.get('link', False))

        except Exception as e:
            print("Status UI update error:", e)


    def on_serial_data(self, data):
        try:
            if isinstance(data, str):
               data = self.parse_serial_data(data)

            if not isinstance(data, dict):
               return

            self.data_buffer.append(data)
            self.last_data_time = QtCore.QTime.currentTime()
            # -------- Trajectory System --------
           

            status_data = {
            "telemetry": True,
            "gps": bool(data.get("gpsLat")),
            "imu": True,
            "link": True
        }

            self.update_status_ui(status_data)

           
            self.current_index = len(self.data_buffer) - 1

            # -------- ADD THIS BLOCK --------


            lat = data.get("gpsLat")
            lon = data.get("gpsLon")
            alt = data.get("altitude", 0)

            if lat is not None and lon is not None:

                if self.lat0 is None:
                    self.lat0 = lat
                    self.lon0 = lon

                x = (lon - self.lon0) * 111320 * math.cos(math.radians(self.lat0))
                y = (lat - self.lat0) * 110540
                z = alt

                self.trajectory.append((x, y, z))

                try:
                    self.stl_view.update_position((x, y, z))
                except Exception as e:
                    print("STL position error:", e)

            # Only auto-render if playing
            if self.is_playing:
                self.render_frame(self.current_index)

        except Exception as e:
            print("❌ Serial handling error:", e)


    def poll_serial(self):
        # No longer needed; data comes via data_received signal
        pass

    def parse_serial_data(self, line):
        try:
            parts = line.strip().split(",")
            if len(parts) < 21:
               return None

            return {
            
            "time": parts[0],
            "altitude": float(parts[2]),
            "roll":  float(parts[17]),
            "pitch": float(parts[18]),
            "yaw":   float(parts[19]),
            "phase": parts[20],
            "gpsLat": float(parts[6]),
            "gpsLon": float(parts[7]),
                        
        }

        except Exception as e:
             print("❌ Serial parsing error:", e)
             return None
        
    def render_frame(self, index):
        if 0 <= index < len(self.data_buffer):
            data = self.data_buffer[index]
            self.update_flight_data(data)

            try:
                self.stl_view.update_orientation({
                    "roll": float(data.get("roll", 0)),
                    "pitch": float(data.get("pitch", 0)),
                    "yaw": float(data.get("yaw", 0)),
                })
            except Exception as e:
                print("❌ STL error:", e)
            # -------- ADD POSITION FOR REPLAY --------

                x = (data.get("gpsLon", 0) - self.lon0) * 111320 * math.cos(math.radians(self.lat0))
                y = (data.get("gpsLat", 0) - self.lat0) * 110540
                z = data.get("altitude", 0)

                try:
                    self.stl_view.update_position((x, y, z))
                except Exception as e:
                    print("Replay STL error:", e)
            
            self.progressBar.setMaximum(len(self.data_buffer))
            self.progressBar.setValue(index + 1)
    def toggle_playback(self, checked):
        # checked = True → paused
        self.is_playing = not checked

        if self.is_playing:
            # Resume → show latest frame
            if self.data_buffer:
                self.current_index = len(self.data_buffer) - 1
                #self.render_frame(self.current_index)
               
         
    def previous_frame(self):
        if self.current_index > 0:
            self.current_index -= 1
            self.render_frame(self.current_index)
           
    def next_frame(self):
        if self.current_index < len(self.data_buffer) - 1:
            self.current_index += 1
            self.render_frame(self.current_index)


'''if __name__ == "__main__":
    import sys

    app = QtWidgets.QApplication(sys.argv)

    # create serial manager
    serial_manager = SerialManager()

    # create main widget
    mainWidget = MotionWidget(serial_manager)
    mainWidget.show()

    sys.exit(app.exec_())'''
