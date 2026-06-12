import serial
import serial.tools.list_ports
from PyQt5.QtCore import QThread, pyqtSignal
import time


class SerialManager(QThread):
    data_received = pyqtSignal(str)
    connection_status = pyqtSignal(bool)
    status_text = pyqtSignal(str)

    def __init__(self, port_name=None, baud_rate=115200):
        super().__init__()
        self.serial = None
        self.port_name = port_name
        self.baud_rate = baud_rate
        self.running = False          # True only during an active mission
        self._target_port = None      # Port we want to stay connected to
        self._target_baud = 115200

    # ------------------------------------------------------------------ #
    #  MISSION START / END                                                 #
    # ------------------------------------------------------------------ #

    def start_mission(self, port_name, baud_rate=115200):
        """
        Call this instead of connect_port().
        The thread will keep trying to connect (and reconnect) until
        stop_mission() is called — regardless of cable disconnects.
        """
        if self.running:
            return  # mission already active

        self._target_port = port_name
        self._target_baud = baud_rate
        self.running = True

        if not self.isRunning():
            self.start()

        self.status_text.emit(f"Mission started — connecting to {port_name}…")

    def stop_mission(self):
        """
        Call this (e.g. on 'End Mission' button click).
        This is the ONLY way to stop data flow and close the port.
        """
        self.running = False
        self._close_port()
        self.connection_status.emit(False)
        self.status_text.emit("Mission ended.")

    # ------------------------------------------------------------------ #
    #  INTERNAL HELPERS                                                    #
    # ------------------------------------------------------------------ #

    def _try_connect(self):
        """Try once to open the target port. Returns True on success."""
        try:
            self.serial = serial.Serial(
                self._target_port,
                self._target_baud,
                timeout=1,
                dsrdtr=False,
                rtscts=False,
            )
            try:
                self.serial.setDTR(False)
                self.serial.setRTS(False)
            except Exception:
                pass

            self.connection_status.emit(True)
            self.status_text.emit(
                f"Connected to {self._target_port} @ {self._target_baud}"
            )
            print(f"[SerialManager] Connected to {self._target_port}")
            return True

        except Exception as e:
            self.serial = None
            return False

    def _close_port(self):
        """Close the serial port silently."""
        try:
            if self.serial and self.serial.is_open:
                self.serial.close()
        except Exception:
            pass
        self.serial = None

    # ------------------------------------------------------------------ #
    #  THREAD LOOP                                                         #
    # ------------------------------------------------------------------ #

    def run(self):
        """
        Keeps running as long as self.running is True (i.e. mission is active).
        If port drops, it retries every second until reconnected.
        Data resumes automatically — CSV/UI state is never touched here.
        """
        while self.running:

            # ---- NOT CONNECTED: try to reconnect ----
            if not self.serial or not self.serial.is_open:
                self.connection_status.emit(False)
                self.status_text.emit(
                    f"Reconnecting to {self._target_port}…"
                )
                if not self._try_connect():
                    time.sleep(1)   # wait before next attempt
                continue            # re-evaluate loop condition

            # ---- CONNECTED: read data ----
            try:
                if self.serial.in_waiting > 0:
                    line = (
                        self.serial.readline()
                        .decode("utf-8", errors="ignore")
                        .strip()
                    )
                    if line:
                        self.data_received.emit(line)
                else:
                    time.sleep(0.02)

            # ---- PORT DROPPED: don't stop, just reconnect ----
            except Exception as e:
                print(f"[SerialManager] Port lost: {e}")
                self.status_text.emit("Port lost — reconnecting…")
                self._close_port()
                # loop continues → hits the NOT CONNECTED branch above

    # ------------------------------------------------------------------ #
    #  SEND DATA                                                           #
    # ------------------------------------------------------------------ #

    def send_data(self, data_bytes):
        try:
            if self.serial and self.serial.is_open:
                self.serial.write(data_bytes)
                print(f"[SerialManager] Sent: {data_bytes}")
            else:
                print("[SerialManager] Port not open — queued send dropped")
        except Exception as e:
            print(f"[SerialManager] Send error: {e}")

    # ------------------------------------------------------------------ #
    #  LEGACY / UTILITY                                                    #
    # ------------------------------------------------------------------ #

    def stop(self):
        """Alias for stop_mission() — keeps old call-sites working."""
        self.stop_mission()

    @staticmethod
    def list_ports():
        return [port.device for port in serial.tools.list_ports.comports()]