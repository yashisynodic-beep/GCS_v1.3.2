import sys
from PyQt5.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QGridLayout,
    QPushButton, QHBoxLayout
)
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QFont
import pyqtgraph as pg
from serial_manager import SerialManager  # your serial manager


# ──────────────────────────────────────────────
#  Design tokens
# ──────────────────────────────────────────────
BG_BASE      = "#070b0f"
BG_PANEL     = "#0e1420"
BG_CARD      = "#0a1018"
BORDER_DIM   = "#1a2535"
BORDER_ACCENT= "#00e5ff"
BORDER_AMBER = "#f59e0b"
TEXT_PRIMARY = "#cdd6f4"
TEXT_MUTED   = "#4a5568"
TEXT_ACCENT  = "#00e5ff"
TEXT_AMBER   = "#f59e0b"

GLOW_ACTIVE  = "rgba(0, 229, 255, 160)"
GLOW_DIM     = "rgba(0, 229, 255, 35)"

STYLESHEET = f"""
/* ── Root window ── */
GraphsWindow {{
    background-color: {BG_BASE};
}}
QWidget {{
    background-color: {BG_BASE};
    color: {TEXT_PRIMARY};
    font-family: 'Inter', 'Segoe UI', sans-serif;
    font-size: 12px;
}}

/* ── Graph card ── */
QWidget#GraphCard {{
    background-color: {BG_CARD};
    border: 1px solid {BORDER_DIM};
    border-radius: 8px;
}}

/* ── Top status bar ── */
QWidget#StatusBar {{
    background-color: {BG_PANEL};
    border-bottom: 1px solid {BORDER_DIM};
}}

/* ── Control strip ── */
QWidget#ControlStrip {{
    background-color: {BG_PANEL};
    border-top: 1px solid {BORDER_DIM};
    border-radius: 0px;
}}

/* ── Buttons ── */
QPushButton {{
    background-color: transparent;
    color: {TEXT_MUTED};
    border: 1px solid {BORDER_DIM};
    border-radius: 5px;
    padding: 6px 20px;
    font-size: 11px;
    font-family: 'JetBrains Mono', 'Consolas', monospace;
    letter-spacing: 0.5px;
    font-weight: 600;
    text-transform: uppercase;
}}
QPushButton:hover {{
    background-color: rgba(0, 229, 255, 12);
    border-color: {BORDER_ACCENT};
    color: {TEXT_ACCENT};
}}
QPushButton:pressed {{
    background-color: rgba(0, 229, 255, 25);
    color: {TEXT_ACCENT};
}}
QPushButton#PauseBtn {{
    color: {TEXT_AMBER};
    border-color: rgba(245, 158, 11, 80);
}}
QPushButton#PauseBtn:hover {{
    background-color: rgba(245, 158, 11, 15);
    border-color: {BORDER_AMBER};
}}
QPushButton#ResumeBtn:hover {{
    background-color: rgba(0, 229, 255, 12);
    border-color: {BORDER_ACCENT};
    color: {TEXT_ACCENT};
}}
QPushButton#CloseBtn {{
    color: {TEXT_AMBER};
    border-color: rgba(245, 158, 11, 80);
    padding: 5px 16px;
    font-size: 11px;
}}
QPushButton#CloseBtn:hover {{
    background-color: rgba(245, 158, 11, 15);
    border-color: {BORDER_AMBER};
}}

/* ── Separator ── */
QFrame#Divider {{
    background-color: {BORDER_DIM};
    max-height: 1px;
}}
"""




class ClickablePlot(pg.PlotWidget):
    def mouseDoubleClickEvent(self, event):
        if hasattr(self, "expand_callback"):
            self.expand_callback(self)
        super().mouseDoubleClickEvent(event)


class GraphsWindow(QWidget):
    def __init__(self, serial_manager=None):
        super().__init__()

        self.serial_manager = serial_manager
        self.paused = False
        self.interval = 40

        # ── Window ──────────────────────────────────
        self.setWindowTitle("Telemetry Dashboard")
        self.resize(1300, 800)
        self.setStyleSheet(STYLESHEET)

        # ── Root layout ─────────────────────────────
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        self.setLayout(root)

        # ── Content area (expand + grid) ────────────
        content = QWidget()
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(12, 10, 12, 6)
        content_layout.setSpacing(8)
        root.addWidget(content, stretch=1)

        self.expand_container = QWidget()
        self.expand_container_layout = QVBoxLayout(self.expand_container)
        self.expand_container_layout.setContentsMargins(0, 0, 0, 0)
        self.expand_container.hide()
        content_layout.addWidget(self.expand_container)

        self.grid_container = QWidget()
        self.grid_layout = QGridLayout(self.grid_container)
        self.grid_layout.setSpacing(8)
        content_layout.addWidget(self.grid_container, stretch=1)

        # ── Graphs ──────────────────────────────────
        self.curves = {}
        self.data = {}
        self.graph_info = {}
        self.expanded = None
        self.close_btn = None

        graph_items = [
            ("Altitude (m)",          False, ["alt"]),
            ("Pressure (Pa)",         False, ["press"]),
            ("Acceleration (X,Y,Z)",  True,  ["acc_x", "acc_y", "acc_z"]),
            ("Gyroscope (X,Y,Z)",     True,  ["gyr_x", "gyr_y", "gyr_z"]),
            ("Magnetometer (X,Y,Z)",  True,  ["mag_x", "mag_y", "mag_z"]),
            ("Current (mA)",          False, ["curr"]),
        ]

        color_map = {
            "acc_x": "#ff5f57", "acc_y": "#28c840", "acc_z": "#5b9cf6",
            "gyr_x": "#f59e0b", "gyr_y": "#c084fc", "gyr_z": "#00e5ff",
            "mag_x": "#ff5f57", "mag_y": "#28c840", "mag_z": "#5b9cf6",
            "alt":   "#00e5ff", "press": "#fde68a", "speed": "#ff5f57",
            "curr":  "#00e5ff",
        }

        row, col = 0, 0
        for title, three_axis, keys in graph_items:
            frame, plot = self._make_graph(title, three_axis=three_axis)
            for key in keys:
                pen_color = color_map.get(key, "#00e5ff")
                self.curves[key] = plot.plot(
                    pen=pg.mkPen(color=pen_color, width=2), name=key
                )
                self.data[key] = {"x": [], "y": []}

            self.grid_layout.addWidget(frame, row, col)
            self.graph_info[plot] = (frame, row, col)
            col += 1
            if col >= 3:
                col = 0
                row += 1

        # ── Control strip ───────────────────────────
        ctrl_strip = QWidget()
        ctrl_strip.setObjectName("ControlStrip")
        ctrl_strip.setFixedHeight(48)
        btn_layout = QHBoxLayout(ctrl_strip)
        btn_layout.setContentsMargins(16, 0, 16, 0)
        btn_layout.setSpacing(8)

        self.pause_btn   = QPushButton("⏸  Pause")
        self.resume_btn  = QPushButton("▶  Resume")
        self.speed_up_btn= QPushButton("⚡  Speed ×2")
        self.refresh_btn = QPushButton("↺  Clear Data")

        self.pause_btn.setObjectName("PauseBtn")
        self.resume_btn.setObjectName("ResumeBtn")

        for btn in (self.pause_btn, self.resume_btn, self.speed_up_btn, self.refresh_btn):
            btn_layout.addWidget(btn)

        btn_layout.addStretch()
        root.addWidget(ctrl_strip)

        self.pause_btn.clicked.connect(self._on_pause)
        self.resume_btn.clicked.connect(self._on_resume)
        self.speed_up_btn.clicked.connect(self.speed_up)
        self.refresh_btn.clicked.connect(self.refresh_graphs)

        # ── Timer ───────────────────────────────────
        self.timer = QTimer()
        self.timer.timeout.connect(self.update_plots)
        self.timer.start(self.interval)

        # ── Serial signal ───────────────────────────
        if self.serial_manager:
            self.serial_manager.data_received.connect(self.on_serial_data)

    # ── Internal helpers ────────────────────────────────────────────────────

    def _on_pause(self):
        self.paused = True

    def _on_resume(self):
        self.paused = False

    # ── Graph factory ───────────────────────────────────────────────────────
    def _make_graph(self, title, three_axis=False):
        card = QWidget()
        card.setObjectName("GraphCard")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(4)

        plot = ClickablePlot()
        plot.expand_callback = self.expand_graph

        plot.setTitle(
            f'<span style="color:{TEXT_MUTED}; font-family:JetBrains Mono,Consolas,monospace; '
            f'font-size:10pt; letter-spacing:1px;">{title.upper()}</span>',
            size="10pt"
        )
        plot.showGrid(x=True, y=True, alpha=0.12)
        plot.setLabel("bottom", "Time (s)",
                      **{"color": TEXT_MUTED, "font-size": "9pt"})
        plot.setLabel("left", title,
                      **{"color": TEXT_MUTED, "font-size": "9pt"})
        plot.setBackground(BG_CARD)
        plot.enableAutoRange(axis='y', enable=True)

        # Axis tick styling
        for axis in ("bottom", "left"):
            ax = plot.getAxis(axis)
            ax.setTextPen(pg.mkPen(color=TEXT_MUTED))
            ax.setPen(pg.mkPen(color=BORDER_DIM))
            ax.setStyle(tickFont=QFont("JetBrains Mono", 8))

        if three_axis:
            legend = plot.addLegend(offset=(8, 8))
            legend.setLabelTextColor(TEXT_MUTED)

        plot.setMouseEnabled(x=True, y=True)
        layout.addWidget(plot)
        return card, plot

    # graph is an alias so the original attribute name still works inside restore_graph
    def graph(self, title, three_axis=False):
        return self._make_graph(title, three_axis=three_axis)

    # ── Plot update ─────────────────────────────────────────────────────────
    def update_plots(self):
        if self.paused:
            return

        for key, curve in self.curves.items():
            if self.data[key]["x"]:
                curve.setData(self.data[key]["x"], self.data[key]["y"])
                y = self.data[key]["y"]
                if y:
                    min_y, max_y = min(y), max(y)
                    if min_y == max_y:
                        max_y += 1
                    curve.getViewBox().setYRange(min_y, max_y, padding=0.3)

    # ── Serial data ──────────────────────────────────────────────────────────
    def on_serial_data(self, line: str):
        if self.paused:
            return
        parts = line.strip().split(",")
        if len(parts) < 5:
            return
        try:
            try:
                h, m, s = map(int, parts[1].split(":"))
                t = h * 3600 + m * 60 + s
            except:
                t = len(self.data["alt"]["x"]) if "alt" in self.data else 0

            mapping = {
                "alt": 2, "press": 3,
                "acc_x": 8,  "acc_y": 9,  "acc_z": 10,
                "gyr_x": 11, "gyr_y": 12, "gyr_z": 13,
                "mag_x": 14, "mag_y": 15, "mag_z": 16,
                "batt": 21,  "curr": 5,
            }

            for key, idx in mapping.items():
                try:
                    val = float(parts[idx])
                    if key not in self.data:
                        continue
                    self.data[key]["x"].append(t)
                    self.data[key]["y"].append(val)
                except:
                    continue

        except Exception as e:
            print(f"Error parsing line: {line} ({e})")

    # ── Speed control ────────────────────────────────────────────────────────
    def speed_up(self):
        self.interval = max(5, self.interval // 2)
        self.timer.start(self.interval)

    # ── Expand / restore ─────────────────────────────────────────────────────
    def expand_graph(self, plot):
        if self.expanded:
            return

        frame, row, col = self.graph_info[plot]
        self.expanded = plot

        self.grid_layout.removeWidget(frame)
        frame.setParent(None)
        self.grid_container.hide()

        while self.expand_container_layout.count():
            item = self.expand_container_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        # Close button row
        close_row = QWidget()
        close_row.setObjectName("ControlStrip")
        close_row_layout = QHBoxLayout(close_row)
        close_row_layout.setContentsMargins(0, 4, 0, 4)

        self.close_btn = QPushButton("✕  Collapse")
        self.close_btn.setObjectName("CloseBtn")
        self.close_btn.setFixedWidth(130)
        self.close_btn.clicked.connect(self.restore_graph)

        close_row_layout.addWidget(self.close_btn)
        close_row_layout.addStretch()

        self.expand_container_layout.addWidget(close_row)
        self.expand_container_layout.addWidget(frame)
        self.expand_container.show()

    def restore_graph(self):
        plot = self.expanded
        frame, row, col = self.graph_info[plot]
        frame._orig_size_policy = frame.sizePolicy()
        frame._orig_min = frame.minimumSize()
        frame._orig_max = frame.maximumSize()
        self.expand_container_layout.removeWidget(frame)
        frame.setParent(None)
        if hasattr(frame, "_orig_size_policy"):
            frame.setSizePolicy(frame._orig_size_policy)
            if hasattr(frame, "_orig_min"):
                frame.setMinimumSize(frame._orig_min)
                if hasattr(frame, "_orig_max"):
                    frame.setMaximumSize(frame._orig_max)
                    self.grid_layout.addWidget(frame, row, col)
                    for r in range(self.grid_layout.rowCount()):
                        self.grid_layout.setRowStretch(r, 1)
                        for c in range(self.grid_layout.columnCount()):
                            self.grid_layout.setColumnStretch(c, 1)
                        self.grid_container.updateGeometry()
                        self.grid_layout.invalidate()
                        self.grid_container.update()
                        self.expand_container.hide()
                        self.grid_container.show()
                        if self.close_btn:
                            self.close_btn.deleteLater()
                            self.close_btn = None
                        self.expanded = None

    # ── Refresh ──────────────────────────────────────────────────────────────
    def refresh_graphs(self):
        self.paused = True
        for key in self.data:
            self.data[key]["x"].clear()
            self.data[key]["y"].clear()
        for curve in self.curves.values():
            curve.setData([], [])
        if self.expanded:
            self.restore_graph()
        self.paused = False
        print("Graphs refreshed")


# ── Main ─────────────────────────────────────────────────────────────────────
'''if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = GraphsWindow()
    window.show()
    sys.exit(app.exec_())'''
