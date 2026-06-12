

from PyQt5 import QtCore, QtGui, QtWidgets
from ics_rc import *
from PyQt5.QtWidgets import QWidget
from stl_view import STLView
import os
import sys




def resource_path(relative_path):
    if hasattr(sys, '_MEIPASS'):
        base_path = sys._MEIPASS
    else:
        base_path = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base_path, relative_path)


# ─────────────────────────────────────────────────────────────────────────────
#  Design tokens
# ─────────────────────────────────────────────────────────────────────────────
BG_BASE    = "#08090c"
BG_PANEL   = "#0e1117"
BG_CARD    = "#141920"
BG_ROW     = "#1a2030"
BORDER     = "#252d3d"
BORDER_LIT = "#2e3d55"
ACCENT_B   = "#3b82f6"   # blue   — primary values
ACCENT_G   = "#22c55e"   # green  — nominal / good
ACCENT_Y   = "#eab308"   # yellow — warning / angles
ACCENT_R   = "#ef4444"   # red    — alert
ACCENT_V   = "#a78bfa"   # violet — gyro
ACCENT_C   = "#06b6d4"   # cyan   — GPS / mag
TEXT_PRI   = "#e2e8f0"
TEXT_SEC   = "#64748b"
TEXT_DIM   = "#334155"

GLOBAL_SS = f"""
QWidget {{
    background-color: {BG_BASE};
    color: {TEXT_PRI};
    font-family: 'Segoe UI', 'Inter', sans-serif;
    font-size: 12px;
}}
QScrollArea, QScrollArea > QWidget > QWidget {{
    background: transparent;
    border: none;
}}
QScrollBar:vertical {{
    background: {BG_PANEL};
    width: 6px;
    border-radius: 3px;
}}
QScrollBar::handle:vertical {{
    background: {BORDER_LIT};
    border-radius: 3px;
    min-height: 20px;
}}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0px; }}
QProgressBar {{
    background-color: {BG_ROW};
    border-radius: 2px;
    border: none;
    max-height: 4px;
}}
QProgressBar::chunk {{ border-radius: 2px; background-color: {ACCENT_B}; }}
"""


# ─────────────────────────────────────────────────────────────────────────────
#  Reusable UI helpers
# ─────────────────────────────────────────────────────────────────────────────

def _sep(parent):
    """1-px horizontal divider."""
    f = QtWidgets.QFrame(parent)
    f.setFrameShape(QtWidgets.QFrame.HLine)
    f.setFrameShadow(QtWidgets.QFrame.Plain)
    f.setFixedHeight(1)
    f.setStyleSheet(f"background:{BORDER}; border:none;")
    return f


def _card(parent, radius=10, padding=(10, 10, 10, 10)):
    """Returns (QFrame, QVBoxLayout)."""
    f = QtWidgets.QFrame(parent)
    f.setFrameShape(QtWidgets.QFrame.NoFrame)
    f.setStyleSheet(
        f"QFrame {{ background-color:{BG_CARD}; border-radius:{radius}px;"
        f" border:1px solid {BORDER}; }}"
    )
    lay = QtWidgets.QVBoxLayout(f)
    lay.setContentsMargins(*padding)
    lay.setSpacing(6)
    return f, lay


def _lbl(parent, text="", color=TEXT_SEC, size=11, weight=400,
         align=QtCore.Qt.AlignLeft | QtCore.Qt.AlignVCenter):
    w = QtWidgets.QLabel(text, parent)
    w.setAlignment(align)
    w.setStyleSheet(
        f"background:transparent; border:none; color:{color};"
        f" font-size:{size}px; font-weight:{weight}; padding:0;"
    )
    return w


def _val(parent, text="—", color=TEXT_PRI, size=16, weight=700):
    w = QtWidgets.QLabel(text, parent)
    w.setAlignment(QtCore.Qt.AlignLeft | QtCore.Qt.AlignVCenter)
    w.setStyleSheet(
        f"background:transparent; border:none; color:{color};"
        f" font-size:{size}px; font-weight:{weight};"
        f" font-family:'Consolas','Courier New',monospace; padding:0;"
    )
    return w


def _section_title(parent, text, accent=ACCENT_B):
    outer = QtWidgets.QWidget(parent)
    outer.setStyleSheet("background:transparent;")
    h = QtWidgets.QHBoxLayout(outer)
    h.setContentsMargins(0, 0, 0, 0)
    h.setSpacing(7)
    bar = QtWidgets.QFrame(outer)
    bar.setFixedSize(3, 13)
    bar.setStyleSheet(f"background:{accent}; border-radius:1px; border:none;")
    lbl = QtWidgets.QLabel(text.upper(), outer)
    lbl.setStyleSheet(
        f"background:transparent; border:none; color:{TEXT_SEC};"
        f" font-size:12px; font-weight:700; letter-spacing:1.5px;"
    )
    h.addWidget(bar)
    h.addWidget(lbl)
    h.addStretch()
    return outer


def _sensor_row(parent, axis, color=ACCENT_B):
    """Returns (QWidget row, value QLabel)."""
    row = QtWidgets.QWidget(parent)
    row.setStyleSheet(f"background:{BG_ROW}; border-radius:6px;")
    h = QtWidgets.QHBoxLayout(row)
    h.setContentsMargins(12, 6, 12, 6)
    h.setSpacing(0)
    h.addWidget(_lbl(row, axis, color=TEXT_SEC, size=12, weight=500))
    h.addStretch()
    v = _lbl(row, "—", color=color, size=13, weight=700,
             align=QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter)
    v.setStyleSheet(
        f"background:transparent; border:none; color:{color};"
        f" font-size:13px; font-weight:700;"
        f" font-family:'Consolas','Courier New',monospace; padding:0;"
    )
    h.addWidget(v)
    return row, v


def _metric_row(parent, name, bar_color=ACCENT_B):
    """Returns (QWidget, value QLabel, QProgressBar)."""
    outer = QtWidgets.QWidget(parent)
    outer.setStyleSheet("background:transparent;")
    v = QtWidgets.QVBoxLayout(outer)
    v.setContentsMargins(0, 0, 0, 0)
    v.setSpacing(4)

    top = QtWidgets.QWidget(outer)
    top.setStyleSheet("background:transparent;")
    th = QtWidgets.QHBoxLayout(top)
    th.setContentsMargins(0, 0, 0, 0)
    th.setSpacing(4)
    th.addWidget(_lbl(top, name, color=TEXT_PRI, size=12, weight=500))
    th.addStretch()
    val = _lbl(top, "—", color=TEXT_SEC, size=12, weight=600,
               align=QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter)
    th.addWidget(val)

    pb = QtWidgets.QProgressBar(outer)
    pb.setRange(0, 100)
    pb.setValue(0)
    pb.setTextVisible(False)
    pb.setFixedHeight(4)
    pb.setStyleSheet(
        f"QProgressBar {{ background:{BG_ROW}; border-radius:2px; border:none; }}"
        f"QProgressBar::chunk {{ background:{bar_color}; border-radius:2px; }}"
    )

    v.addWidget(top)
    v.addWidget(pb)
    return outer, val, pb


# ─────────────────────────────────────────────────────────────────────────────
#  Main window
# ─────────────────────────────────────────────────────────────────────────────
class DbWindow(QtWidgets.QWidget):

    def __init__(self, serial_manager, stl_view):
        super().__init__()
       
        self.serial_manager = serial_manager
        self.stl_view = stl_view

        self.setupUi(self)

        self.stl_view.setMinimumSize(0, 0)
        self.stl_view.setMaximumSize(QtCore.QSize(16777215, 16777215))
        self.stl_view.setSizePolicy(
            QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Expanding
        )

        if self.serial_manager is not None:
            self.serial_manager.data_received.connect(self.update_data)
            self.serial_manager.data_received.connect(
                lambda data: self.update_stl_from_serial(data)
            )

        for pb in [self.progressBar_10, self.progressBar_11,
                   self.progressBar_12, self.progressBar_13, self.progressBar_14]:
            pb.setMaximum(100)

        self.last_update_time    = 0
        self.update_interval_ms  = 200
        self.last_energy_time    = QtCore.QDateTime.currentMSecsSinceEpoch()
        self.total_energy_Wh     = 0.0
        self.battery_capacity_Wh = 11.1 * 2.2  # 24.42 Wh

        self.telemetry_fields = [
            "Rocket_ID", "Mission Time", "Packet Count",
            "Altitude", "Pressure", "Load Voltage", "Load Current",
            "GPS Latitude", "GPS Longitude",
            "Accel X", "Accel Y", "Accel Z",
            "Gyro X",  "Gyro Y",  "Gyro Z",
            "Mag X",   "Mag Y",   "Mag Z",
            "Euler X", "Euler Y", "Euler Z",
            "State", "Battery",
        ]

        self.field_widgets = {
            "Rocket_ID":     self.label_59,
            "Mission Time":  self.label_61,
            "Packet Count":  self.label_17,
            "Altitude":      self.label_19,
            "Pressure":      self.label_21,
            "Load Voltage":  self.label_23,
            "Load Current":  self.label_25,
            "GPS Latitude":  self.label_27,
            "GPS Longitude": self.label_141,
            "Accel X":  self.label_88,
            "Accel Y":  self.label_91,
            "Accel Z":  self.label_89,
            "Gyro X":   self.label_99,
            "Gyro Y":   self.label_101,
            "Gyro Z":   self.label_103,
            "Mag X":    self.label_93,
            "Mag Y":    self.label_95,
            "Mag Z":    self.label_97,
            "Euler X":  self.label_105,
            "Euler Y":  self.label_107,
            "Euler Z":  self.label_109,
            "State":    self.label_62,
            "Battery":  self.progressBar_10,
        }

        self.state_map = {
            "0": "BOOT",        "1": "TESTING",  "2": "LAUNCH",
            "3": "ASCENT",      "4": "APOGEE",   "5": "AERO RELEASE",
            "6": "DESCENT",     "7": "IMPACT",   "8": "RECOVERY",
        }

    # ─────────────────────────────────────────────────────────────────────────
    def setupUi(self, Form):
        Form.setObjectName("Form")
        Form.resize(1100, 680)
        Form.setSizePolicy(
            QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Expanding
        )
        Form.setStyleSheet(GLOBAL_SS)

        root = QtWidgets.QHBoxLayout(Form)
        root.setContentsMargins(10, 10, 10, 10)
        root.setSpacing(10)

        root.addWidget(self._build_left(Form),   stretch=2)
        root.addWidget(self._build_centre(Form), stretch=4)
        root.addWidget(self._build_right(Form),  stretch=2)

        QtCore.QMetaObject.connectSlotsByName(Form)
        self.retranslateUi(Form)

    # ── Left panel ─────────────────────────────────────────────────────────
    def _build_left(self, parent):
        panel = QtWidgets.QWidget(parent)
        panel.setStyleSheet(
            f"background:{BG_PANEL}; border-radius:12px; border:1px solid {BORDER};"
        )
        v = QtWidgets.QVBoxLayout(panel)
        v.setContentsMargins(12, 12, 12, 12)
        v.setSpacing(8)

        # ── Identity card ──────────────────────────────────────────────────
        id_card, id_lay = _card(panel, radius=8, padding=(12, 14, 12, 14))
        id_lay.setSpacing(4)

        id_lay.addWidget(_lbl(id_card, "ROCKET ID", color=TEXT_DIM, size=11, weight=600))

        self.label_59 = QtWidgets.QLineEdit(id_card)
        self.label_59.setText("TRI-100M")
        self.label_59.setPlaceholderText("Enter Rocket ID")
        self.label_59.setAlignment(QtCore.Qt.AlignLeft)
        self.label_59.setObjectName("label_59")
        self.label_59.setStyleSheet(
            f"background:transparent; border:none; color:{ACCENT_B};"
            f" font-size:22px; font-weight:800; letter-spacing:1.5px;"
            f" font-family:'Consolas','Courier New',monospace; padding:0;"
        )
        id_lay.addWidget(self.label_59)
        id_lay.addWidget(_sep(id_card))

        # Sub-stats row — two equal pill-boxes side by side
        sub = QtWidgets.QWidget(id_card)
        sub.setStyleSheet("background:transparent;")
        sh = QtWidgets.QHBoxLayout(sub)
        sh.setContentsMargins(0, 4, 0, 0)
        sh.setSpacing(8)

        for obj_name, caption, color in [
            ("label_61", "MISSION TIME", ACCENT_G),
            ("label_17", "PKT COUNT",    TEXT_SEC),
        ]:
            col = QtWidgets.QWidget(sub)
            col.setStyleSheet(f"background:{BG_ROW}; border-radius:6px;")
            col.setSizePolicy(
                QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Fixed
            )
            cv = QtWidgets.QVBoxLayout(col)
            cv.setContentsMargins(8, 6, 8, 6)
            cv.setSpacing(3)
            cv.addWidget(_lbl(col, caption, color=TEXT_DIM, size=10, weight=600))
            val = _val(col, "—", color=color, size=15, weight=700)
            val.setObjectName(obj_name)
            setattr(self, obj_name, val)
            cv.addWidget(val)
            sh.addWidget(col, stretch=1)

        id_lay.addWidget(sub)
        v.addWidget(id_card)

        # ── Telemetry cards grid ───────────────────────────────────────────
        grid_w = QtWidgets.QWidget(panel)
        grid_w.setStyleSheet("background:transparent;")
        grid = QtWidgets.QGridLayout(grid_w)
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setSpacing(8)

        tele_cards = [
            (0, 0, "△", "ALTITUDE",      "label_19",  ACCENT_B, "m"),
            (0, 1, "◈", "PRESSURE",      "label_21",  ACCENT_Y, "kPa"),
            (1, 0, "⚡", "VOLTAGE",       "label_23",  ACCENT_G, "V"),
            (1, 1, "↯",  "CURRENT",       "label_25",  ACCENT_C, "A"),
            (2, 0, "◉", "GPS LAT",       "label_27",  ACCENT_C, "°N"),
            (2, 1, "◉", "GPS LON",       "label_141", ACCENT_C, "°E"),
        ]

        for r, c, icon, caption, obj, color, unit in tele_cards:
            cw, cl = _card(grid_w, radius=8, padding=(12, 10, 12, 10))
            cl.setSpacing(6)

            # Icon badge pill + caption row
            top = QtWidgets.QWidget(cw)
            top.setStyleSheet("background:transparent;")
            th = QtWidgets.QHBoxLayout(top)
            th.setContentsMargins(0, 0, 0, 0)
            th.setSpacing(6)

            icon_pill = QtWidgets.QLabel(icon, cw)
            icon_pill.setFixedSize(22, 22)
            icon_pill.setAlignment(QtCore.Qt.AlignCenter)
            icon_pill.setStyleSheet(
                f"background:{color}18; border-radius:5px; border:none;"
                f" color:{color}; font-size:11px; font-weight:700; padding:0;"
            )
            caption_lbl = _lbl(top, caption, color=TEXT_SEC, size=11, weight=700)
            unit_lbl    = _lbl(top, unit, color=TEXT_DIM, size=10,
                               align=QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter)

            th.addWidget(icon_pill)
            th.addWidget(caption_lbl)
            th.addStretch()
            th.addWidget(unit_lbl)
            cl.addWidget(top)

            vl = _val(cw, "—", color=color, size=15, weight=700)
            vl.setObjectName(obj)
            setattr(self, obj, vl)
            cl.addWidget(vl)

            grid.addWidget(cw, r, c)

        for i in range(3):
            grid.setRowStretch(i, 1)
        grid.setColumnStretch(0, 1)
        grid.setColumnStretch(1, 1)
        v.addWidget(grid_w, stretch=1)

        # ── State badge ────────────────────────────────────────────────────
        sc, sl = _card(panel, radius=8, padding=(10, 12, 10, 12))
        sl.setSpacing(3)
        sl.addWidget(_lbl(sc, "FLIGHT STATE", color=TEXT_DIM, size=11, weight=600))
        self.label_62 = _val(sc, "—", color=ACCENT_G, size=14, weight=800)
        self.label_62.setObjectName("label_62")
        sl.addWidget(self.label_62)
        v.addWidget(sc)

        return panel

    # ── Centre panel ───────────────────────────────────────────────────────
    def _build_centre(self, parent):
        panel = QtWidgets.QWidget(parent)
        panel.setStyleSheet(
            f"background:{BG_PANEL}; border-radius:12px; border:1px solid {BORDER};"
        )
        v = QtWidgets.QVBoxLayout(panel)
        v.setContentsMargins(12, 12, 12, 12)
        v.setSpacing(10)

        # ── 3-D viewer ─────────────────────────────────────────────────────
        viewer_card, vl = _card(panel, radius=8, padding=(0, 0, 0, 0))
        vl.setSpacing(0)

        hdr = QtWidgets.QWidget(viewer_card)
        hdr.setStyleSheet("background:transparent;")
        hh = QtWidgets.QHBoxLayout(hdr)
        hh.setContentsMargins(12, 8, 12, 8)
        hh.setSpacing(8)
        dot = QtWidgets.QFrame(hdr)
        dot.setFixedSize(6, 6)
        dot.setStyleSheet(f"background:{ACCENT_G}; border-radius:3px; border:none;")
        hh.addWidget(dot)
        hh.addWidget(_lbl(hdr, "3D ATTITUDE VIEWER", color=TEXT_SEC, size=12, weight=700))
        hh.addStretch()
        vl.addWidget(hdr)
        vl.addWidget(_sep(viewer_card))

        stl_wrap = QtWidgets.QWidget(viewer_card)
        stl_wrap.setStyleSheet(f"background:{BG_BASE}; border-radius:0px;")
        sw = QtWidgets.QVBoxLayout(stl_wrap)
        sw.setContentsMargins(0, 0, 0, 0)
        sw.setSpacing(0)
        sw.addWidget(self.stl_view)
        vl.addWidget(stl_wrap)

        v.addWidget(viewer_card, stretch=4)

        # ── Sensor grid ─────────────────────────────────────────────────────
        sg_w = QtWidgets.QWidget(panel)
        sg_w.setStyleSheet("background:transparent;")
        sg = QtWidgets.QGridLayout(sg_w)
        sg.setContentsMargins(0, 0, 0, 0)
        sg.setSpacing(8)

        sensor_groups = [
            (0, 0, "ACCELEROMETER", "m/s²",  ACCENT_B, [
                ("X", "label_88"), ("Y", "label_91"), ("Z", "label_89"),
            ]),
            (0, 1, "GYROSCOPE",     "°/s",   ACCENT_V, [
                ("X", "label_99"), ("Y", "label_101"), ("Z", "label_103"),
            ]),
            (1, 0, "MAGNETOMETER",  "µT",    ACCENT_C, [
                ("X", "label_93"), ("Y", "label_95"),  ("Z", "label_97"),
            ]),
            (1, 1, "ORIENTATION",   "°",     ACCENT_Y, [
                ("Roll",  "label_105"), ("Pitch", "label_107"), ("Yaw", "label_109"),
            ]),
        ]

        for gr, gc, title, unit, accent, axes in sensor_groups:
            gc_w, gcl = _card(sg_w, radius=8, padding=(0, 0, 0, 8))
            gcl.setSpacing(4)

            # Header row
            ghdr = QtWidgets.QWidget(gc_w)
            ghdr.setStyleSheet("background:transparent;")
            ghh = QtWidgets.QHBoxLayout(ghdr)
            ghh.setContentsMargins(14, 10, 14, 6)
            ghh.setSpacing(8)
            bar = QtWidgets.QFrame(ghdr)
            bar.setFixedSize(3, 14)
            bar.setStyleSheet(f"background:{accent}; border-radius:2px; border:none;")
            ghh.addWidget(bar)
            ghh.addWidget(_lbl(ghdr, title, color=TEXT_PRI, size=12, weight=700))
            ghh.addStretch()
            ghh.addWidget(_lbl(ghdr, unit, color=TEXT_DIM, size=10,
                               align=QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter))
            gcl.addWidget(ghdr)
            gcl.addWidget(_sep(gc_w))

            rows_w = QtWidgets.QWidget(gc_w)
            rows_w.setStyleSheet("background:transparent;")
            rv = QtWidgets.QVBoxLayout(rows_w)
            rv.setContentsMargins(10, 4, 10, 4)
            rv.setSpacing(3)

            for axis_name, obj_name in axes:
                rw, val_lbl = _sensor_row(rows_w, axis_name, color=accent)
                val_lbl.setObjectName(obj_name)
                setattr(self, obj_name, val_lbl)
                rv.addWidget(rw)

            gcl.addWidget(rows_w)
            sg.addWidget(gc_w, gr, gc)

        for i in range(2):
            sg.setRowStretch(i, 1)
        sg.setColumnStretch(0, 1)
        sg.setColumnStretch(1, 1)
        v.addWidget(sg_w, stretch=3)

        return panel

    # ── Right panel ─────────────────────────────────────────────────────────
    def _build_right(self, parent):
        panel = QtWidgets.QWidget(parent)
        panel.setStyleSheet(
            f"background:{BG_PANEL}; border-radius:12px; border:1px solid {BORDER};"
        )
        v = QtWidgets.QVBoxLayout(panel)
        v.setContentsMargins(12, 12, 12, 12)
        v.setSpacing(10)

        v.addWidget(_section_title(panel, "System Status"))

        # ── Progress metrics card ──────────────────────────────────────────
        mc, ml = _card(panel, radius=8, padding=(12, 14, 12, 14))
        ml.setSpacing(14)

        metrics_cfg = [
            ("Battery",      "progressBar_10", "label_63", ACCENT_G),
            ("Altitude",     "progressBar_11", "label_64", ACCENT_B),
            ("Power",        "progressBar_12", "label_65", ACCENT_Y),
            ("Load Voltage", "progressBar_13", "label_66", ACCENT_B),
            ("Pressure",     "progressBar_14", "label_67", ACCENT_V),
        ]

        for mname, pb_obj, val_obj, color in metrics_cfg:
            row_w, val_lbl, pb = _metric_row(mc, mname, bar_color=color)
            val_lbl.setObjectName(val_obj)
            setattr(self, val_obj, val_lbl)
            pb.setObjectName(pb_obj)
            setattr(self, pb_obj, pb)
            ml.addWidget(row_w)

        v.addWidget(mc)

        # ── Attitude mini card ─────────────────────────────────────────────
        v.addWidget(_section_title(panel, "Attitude"))

        ac, al = _card(panel, radius=8, padding=(12, 14, 12, 14))
        al.setSpacing(6)

        for axis_name, color in [("Roll", ACCENT_Y), ("Pitch", ACCENT_Y), ("Yaw", ACCENT_Y)]:
            rw = QtWidgets.QWidget(ac)
            rw.setStyleSheet(f"background:{BG_ROW}; border-radius:6px;")
            rh = QtWidgets.QHBoxLayout(rw)
            rh.setContentsMargins(10, 5, 10, 5)
            rh.setSpacing(0)
            rh.addWidget(_lbl(rw, axis_name.upper(), color=TEXT_SEC, size=12, weight=500))
            rh.addStretch()
            obj = f"_att_{axis_name.lower()}"
            vl2 = _lbl(rw, "—", color=color, size=12, weight=700,
                       align=QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter)
            vl2.setStyleSheet(
                f"background:transparent; border:none; color:{color};"
                f" font-size:12px; font-weight:700;"
                f" font-family:'Consolas','Courier New',monospace; padding:0;"
            )
            vl2.setObjectName(obj)
            setattr(self, obj, vl2)
            rh.addWidget(vl2)
            al.addWidget(rw)

        v.addWidget(ac)
        v.addStretch()

        # ── Config chip ────────────────────────────────────────────────────
        chip = QtWidgets.QWidget(panel)
        chip.setStyleSheet(
            f"background:{BG_CARD}; border-radius:6px; border:1px solid {BORDER};"
        )
        ch = QtWidgets.QHBoxLayout(chip)
        ch.setContentsMargins(10, 6, 10, 6)
        ch.setSpacing(0)
        ch.addWidget(_lbl(chip, "CONFIG", color=TEXT_DIM, size=9, weight=600))
        ch.addStretch()
        ch.addWidget(_lbl(chip, "V1.3.2", color=TEXT_SEC, size=10, weight=600,
                          align=QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter))
        v.addWidget(chip)

        return panel

    # ─────────────────────────────────────────────────────────────────────────
    def retranslateUi(self, Form):
        _t = QtCore.QCoreApplication.translate
        Form.setWindowTitle(_t("Form", "Mission Control — TRI-100M"))

    # ─────────────────────────────────────────────────────────────────────────
    #  Data update
    # ─────────────────────────────────────────────────────────────────────────
    @QtCore.pyqtSlot(str)
    @QtCore.pyqtSlot(object)
    def update_data(self, data):
        current_time = QtCore.QDateTime.currentMSecsSinceEpoch()
        self.last_update_time = current_time

        try:
            values       = data.strip().split(",")
            expected_len = len(values)
            if len(values) < expected_len:
                return
            telemetry = dict(zip(self.telemetry_fields[1:], values))

            for field, widget in self.field_widgets.items():
                if field in telemetry and isinstance(widget, QtWidgets.QLabel):
                    if field == "Rocket_ID":
                        widget.setText("TRI-100M")
                    elif field == "State":
                        state_text = self.state_map.get(
                            telemetry.get("State", "").strip(), "UNKNOWN"
                        )
                        widget.setText(state_text)
                    else:
                        widget.setText(str(telemetry.get(field, "")))

            altitude = float(telemetry.get("Altitude",     0))
            pressure = float(telemetry.get("Pressure",     0))
            voltage  = float(telemetry.get("Load Voltage", 0))
            current  = float(telemetry.get("Load Current", 0))
            power    = voltage * current

            now = QtCore.QDateTime.currentMSecsSinceEpoch()
            dt  = (now - self.last_energy_time) / 3_600_000.0
            self.last_energy_time  = now
            self.total_energy_Wh  += power * dt

            battery_pct  = max(0, min(100, int((voltage * 100) - 700)))
            altitude_pct = max(0, min(100, int((altitude / 1000) * 100)))
            pressure_pct = max(0, min(100, int((pressure / 1100) * 100)))
            power_pct    = max(0, min(100, int((power    / 50  ) * 100)))
            voltage_pct  = max(0, min(100, int((voltage  / 12  ) * 100)))

            self.progressBar_10.setValue(battery_pct)
            self.progressBar_11.setValue(altitude_pct)
            self.progressBar_12.setValue(power_pct)
            self.progressBar_13.setValue(voltage_pct)
            self.progressBar_14.setValue(pressure_pct)

            self.label_63.setText(f"{battery_pct}%")
            self.label_64.setText(f"{altitude:.0f} m")
            self.label_65.setText(f"{power:.1f} W")
            self.label_66.setText(f"{voltage:.2f} V")
            self.label_67.setText(f"{pressure:.1f} kPa")

            try:
                parts = data.strip().split(",")
                if len(parts) >= 21:
                    self._att_roll.setText( f"{float(parts[17]):+.1f}°")
                    self._att_pitch.setText(f"{float(parts[18]):+.1f}°")
                    self._att_yaw.setText(  f"{float(parts[19]):+.1f}°")
            except Exception:
                pass

            self.update_stl_from_serial(data)

        except Exception as e:
            print("Telemetry parse error:", e)

    def parse(self, line):
        try:
            return dict(item.split(":") for item in line.split(","))
        except Exception:
            return None

    def on_serial_data(self, data):
        try:
            parts = data.split(",")
            for part in parts:
                if ":" not in part:
                    continue
                key, value = part.split(":", 1)
                key, value = key.strip(), value.strip()
                if key in self.field_widgets:
                    widgets = self.field_widgets[key]
                    if "label" in widgets:
                        widgets["label"].setText(value)
                    if "progress" in widgets:
                        try:
                            nv = int(float(value))
                            pb = widgets["progress"]
                            pb.setValue(max(pb.minimum(), min(nv, pb.maximum())))
                        except ValueError:
                            pass
        except Exception as e:
            print("Serial update error:", e)

    def update_stl_from_serial(self, data):
        try:
            if isinstance(data, dict):
                roll  = float(data.get("roll",  0))
                pitch = float(data.get("pitch", 0))
                yaw   = float(data.get("yaw",   0))
            else:
                parts = data.strip().split(",")
                if len(parts) < 21:
                    return
                roll  = float(parts[17])
                pitch = float(parts[18])
                yaw   = float(parts[19])
            self.stl_view.update_orientation({"roll": roll, "pitch": pitch, "yaw": yaw})
        except Exception as e:
            print("DB STL error:", e)

    def get_rocket_id(self):
        return self.label_59.text().strip()


'''if __name__ == "__main__":
    app = QtWidgets.QApplication(sys.argv)
    serial_manager = SerialManager()
    stl_view = STLView()
    ui = DbWindow(serial_manager, stl_view)
    ui.show()
    sys.exit(app.exec_())'''
