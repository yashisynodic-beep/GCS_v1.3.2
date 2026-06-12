from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QFont, QPixmap
from PyQt5.QtWidgets import (
    QApplication,
    QLabel,
    QMainWindow,
    QProgressBar,
    QVBoxLayout,
    QWidget,
    QHBoxLayout
)

import sys, os
from ics_rc import *
def resource_path(relative_path):
    if hasattr(sys, '_MEIPASS'):
        base_path = sys._MEIPASS
    else:
        base_path = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base_path, relative_path)



class SplashScreen(QMainWindow):

    def __init__(self):
        super().__init__()
        QApplication.instance().setFont(
            QFont("Segoe UI")
        )

        # =================================================
        # WINDOW
        # =================================================
        self.setFixedSize(760, 500)

        self.setWindowFlags(
            Qt.FramelessWindowHint |
            Qt.WindowStaysOnTopHint
        )

        # =================================================
        # CENTER SCREEN
        # =================================================
        screen = QApplication.primaryScreen().geometry()

        x = (screen.width() - self.width()) // 2
        y = (screen.height() - self.height()) // 2

        self.move(x, y)

        # =================================================
        # CENTRAL WIDGET
        # =================================================
        self.central_widget = QWidget()

        self.setCentralWidget(self.central_widget)

        self.central_widget.setObjectName("central_widget")

        # =================================================
        # BACKGROUND
        # =================================================
        self.central_widget.setStyleSheet("""
        #central_widget{
            border-image: url(:/icons/icons/splash_bg.png)
                          0 0 0 0 stretch stretch;
            border-radius:20px;
        }
        """)

        # =================================================
        # MAIN LAYOUT
        # =================================================
        self.main_layout = QVBoxLayout(self.central_widget)
        ############
        # Company Name (Top Left)
        self.company_label = QLabel("Synodic Space Labs Pvt. Ltd.")
        self.company_label.setStyleSheet("""
QLabel{
    color:rgba(255,255,255,0.85);
    font-size:13px;
    font-weight:600;
    background:transparent;
}
""")

        company_layout = QHBoxLayout()
        company_layout.addWidget(self.company_label, alignment=Qt.AlignLeft)
        company_layout.addStretch()

        self.main_layout.addLayout(company_layout)
        self.main_layout.setContentsMargins(
            30, 20, 30, 20
        )

        self.main_layout.setSpacing(0)

        # =================================================
        # TOP SPACE
        # =================================================
        self.main_layout.addSpacing(20)

        # =================================================
        # LOGO
        # =================================================
        self.logo = QLabel()

        self.logo.setPixmap(
            QPixmap(":/icons/icons/Tess-logo.png").scaled(
                120,
                120,
                Qt.KeepAspectRatio,
                Qt.SmoothTransformation
            )
        )

        self.logo.setAlignment(Qt.AlignCenter)

        self.main_layout.addWidget(
            self.logo,
            alignment=Qt.AlignCenter
        )

        # =================================================
        # SPACE AFTER LOGO
        # =================================================
        self.main_layout.addSpacing(20)

        # =================================================
        # TITLE
        # =================================================
        self.title = QLabel("T E S S")

        self.title.setAlignment(Qt.AlignCenter)

        self.title.setStyleSheet("""
        QLabel{
            color:#FFFFFF;
            font-size:32px;
            font-weight:700;
            letter-spacing:5px;
            background:transparent;
        }
        """)

        self.main_layout.addWidget(self.title)

        # =================================================
        # SUBTITLE
        # =================================================
        self.subtitle = QLabel(
            "GROUND CONTROL SOFTWARE"
        )

        self.subtitle.setAlignment(Qt.AlignCenter)

        self.subtitle.setStyleSheet("""
        QLabel{
            color:rgba(230,230,230,0.92);
            font-size:13px;
            letter-spacing:8px;
            background:transparent;
        }
        """)

        self.main_layout.addWidget(self.subtitle)

        # =================================================
        # TAGLINE
        # =================================================
        self.tagline = QLabel(
            "Plan. Launch. Monitor. Achieve."
        )

        self.tagline.setAlignment(Qt.AlignCenter)

        self.tagline.setStyleSheet("""
        QLabel{
            color:rgba(180,180,180,0.75);
            font-size:15px;
            letter-spacing:3px;
            margin-top:12px;
            background:transparent;
        }
        """)

        self.main_layout.addWidget(self.tagline)

        self.main_layout.addSpacing(15)

        # =================================================
        # PROGRESS BAR
        # =================================================
        self.progress = QProgressBar()

        self.progress.setFixedSize(420, 6)

        self.progress.setValue(0)

        self.progress.setTextVisible(False)

        self.progress.setStyleSheet("""
        QProgressBar{
            background-color:rgba(255,255,255,0.08);
            border-radius:4px;
            border:1px solid rgba(255,255,255,0.15);
        }

        QProgressBar::chunk{
            border-radius:4px;
            background-color:qlineargradient(
                x1:0, y1:0,
                x2:1, y2:0,
                stop:0 #B8BCC2,
                stop:0.5 #E5E7EB,
                stop:1 #FFFFFF
            );
        }
        """)

        progress_layout = QHBoxLayout()

        progress_layout.addStretch()

        progress_layout.addWidget(self.progress)

        progress_layout.addStretch()

        self.main_layout.addLayout(progress_layout)

        self.main_layout.addSpacing(20)

        # =================================================
        # LOADING TEXT
        # =================================================
        self.loading = QLabel("L O A D I N G . . .")

        self.loading.setAlignment(Qt.AlignCenter)

        self.loading.setStyleSheet("""
        QLabel{
            color:#F0F0F0;
            font-size:15px;
            letter-spacing:8px;
            background:transparent;
        }
        """)

        self.main_layout.addWidget(self.loading)

        self.main_layout.addSpacing(30)

        # =================================================
        # MENU SECTION
        # =================================================
        self.bottom_layout = QHBoxLayout()

        self.bottom_layout.setSpacing(20)

        menu_items = [
            "PLAN",
            "SIMULATE",
            "TELEMETRY",
            "TRACK",
            "ANALYZE"
        ]

        for item in menu_items:

            container = QVBoxLayout()

            # ================= ICON =================
            icon = QLabel("◉")

            icon.setAlignment(Qt.AlignCenter)

            icon.setStyleSheet("""
color:#D1D5DB;
font-size:18px;
background:transparent;
""")

            # ================= TEXT =================
            text = QLabel(item)

            text.setAlignment(Qt.AlignCenter)

            text.setStyleSheet("""
color:#F3F4F6;
font-size:15px;
letter-spacing:4px;
background:transparent;
""")

            container.addWidget(icon)
            container.addWidget(text)

            wrapper = QWidget()

            wrapper.setLayout(container)

            self.bottom_layout.addWidget(wrapper)

        self.main_layout.addLayout(
            self.bottom_layout
        )

        self.main_layout.addSpacing(20)

        

        # =================================================
        # TIMER
        # =================================================
        self.timer = QTimer()

        self.timer.timeout.connect(
            self.update_progress
        )

        self.timer.start(20)

    # =====================================================
    # UPDATE PROGRESS
    # =====================================================
    def update_progress(self):

        # Smooth staged loading
        if self.progress.value() < 85:

            self.progress.setValue(
                self.progress.value() + 2
            )

        elif self.progress.value() < 95:

            self.progress.setValue(
                self.progress.value() + 1
            )

        else:

            self.progress.setValue(
                self.progress.value() + 3
            )

        current = self.progress.value()

        # =================================================
        # STATUS TEXT
        # =================================================
        steps = [
            "Initializing systems...",
            "Loading modules...",
            "Connecting telemetry...",
            "Establishing link...",
            "Launching interface..."
        ]

        index = min(
            current // 20,
            len(steps) - 1
        )

        self.loading.setText(
            steps[index]
        )

        # =================================================
        # FINISH
        # =================================================
        if current >= 100:

            self.timer.stop()

            # OPEN MAIN WINDOW HERE
            # self.main = MainWindow()
            # self.main.show()

            self.close()


# =========================================================
# RUN APPLICATION
'''if __name__ == "__main__":

    app = QApplication(sys.argv)

    app.setFont(QFont("Segoe UI"))

    splash = SplashScreen()

    splash.show()

    sys.exit(app.exec_())'''