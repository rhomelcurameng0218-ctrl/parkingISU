import sys
import serial
import serial.tools.list_ports
import time
from PyQt5.QtWidgets import (
    QApplication,
    QWidget,
    QVBoxLayout,
    QLabel,
    QPushButton,
    QHBoxLayout,
    QCheckBox,
)
from PyQt5.QtCore import QTimer, Qt
import pyqtgraph as pg
import csv


class SensorMonitor(QWidget):
    def __init__(self, port="COM9", baudrate=9600):
        super().__init__()
        self.port = port
        self.baudrate = baudrate
        self.arduino = None
        self.csv_file = None
        self.csv_writer = None

        self.init_ui()
        self.connect_arduino()

        self.timer = QTimer()
        self.timer.timeout.connect(self.read_data)
        self.timer.start(100)  # read every 100ms

    # -------------------- UI SETUP --------------------
    def init_ui(self):
        self.setWindowTitle("3-Sensor Serial Monitor")
        self.setGeometry(200, 200, 700, 500)

        layout = QVBoxLayout()

        # Labels
        self.status_label = QLabel("Connecting to Arduino...")
        self.status_label.setStyleSheet("color: orange; font-weight: bold;")
        layout.addWidget(self.status_label)

        self.sensor_labels = [
            QLabel("Sensor1: -- cm"),
            QLabel("Sensor2: -- cm"),
            QLabel("Sensor3: -- cm"),
        ]
        for lbl in self.sensor_labels:
            lbl.setAlignment(Qt.AlignCenter)
            lbl.setStyleSheet("font-size: 18px;")
            layout.addWidget(lbl)

        # Graph setup
        self.graph = pg.PlotWidget()
        self.graph.setTitle("Live Sensor Readings")
        self.graph.addLegend()
        self.graph.showGrid(x=True, y=True)
        self.graph.setLabel("left", "Distance (cm)")
        self.graph.setLabel("bottom", "Time (samples)")

        self.data = [[], [], [], []]  # x, s1, s2, s3
        self.curves = [
            self.graph.plot(pen=pg.mkPen("r", width=2), name="Sensor 1"),
            self.graph.plot(pen=pg.mkPen("g", width=2), name="Sensor 2"),
            self.graph.plot(pen=pg.mkPen("b", width=2), name="Sensor 3"),
        ]
        layout.addWidget(self.graph)

        # Bottom controls
        control_layout = QHBoxLayout()
        self.log_checkbox = QCheckBox("Enable CSV Logging")
        self.connect_btn = QPushButton("Reconnect")
        self.connect_btn.clicked.connect(self.reconnect)

        control_layout.addWidget(self.log_checkbox)
        control_layout.addWidget(self.connect_btn)
        layout.addLayout(control_layout)

        self.setLayout(layout)

    # -------------------- SERIAL HANDLING --------------------
    def connect_arduino(self):
        try:
            self.arduino = serial.Serial(self.port, self.baudrate, timeout=1)
            time.sleep(2)
            self.status_label.setText(f"Connected to {self.port}")
            self.status_label.setStyleSheet("color: green; font-weight: bold;")
        except serial.SerialException:
            self.status_label.setText("Connection failed. Check COM port.")
            self.status_label.setStyleSheet("color: red; font-weight: bold;")

    def reconnect(self):
        if self.arduino:
            self.arduino.close()
        self.connect_arduino()

    # -------------------- DATA READING --------------------
    def read_data(self):
        if not self.arduino or not self.arduino.is_open:
            return

        try:
            if self.arduino.in_waiting > 0:
                line = self.arduino.readline().decode("utf-8").strip()
                if not line:
                    return

                parts = line.split(",")
                if len(parts) != 3:
                    return

                d1, d2, d3 = map(float, parts)
                self.update_display(d1, d2, d3)

        except (ValueError, serial.SerialException):
            pass  # skip malformed or lost data

    # -------------------- DISPLAY UPDATE --------------------
    def update_display(self, d1, d2, d3):
        values = [d1, d2, d3]
        for i, val in enumerate(values):
            self.sensor_labels[i].setText(f"Sensor{i+1}: {val:.2f} cm")

        # update graph
        x = len(self.data[0])
        self.data[0].append(x)
        for i in range(3):
            self.data[i + 1].append(values[i])
            self.curves[i].setData(self.data[0], self.data[i + 1])

        # log to CSV if enabled
        if self.log_checkbox.isChecked():
            self.log_to_csv(values)

    # -------------------- CSV LOGGING --------------------
    def log_to_csv(self, values):
        if not self.csv_file:
            self.csv_file = open("sensor_data.csv", "w", newline="")
            self.csv_writer = csv.writer(self.csv_file)
            self.csv_writer.writerow(["Sensor1", "Sensor2", "Sensor3"])

        self.csv_writer.writerow(values)
        self.csv_file.flush()

    # -------------------- CLEANUP --------------------
    def closeEvent(self, event):
        if self.arduino and self.arduino.is_open:
            self.arduino.close()
        if self.csv_file:
            self.csv_file.close()
        event.accept()


# -------------------- MAIN --------------------
if __name__ == "__main__":
    app = QApplication(sys.argv)
    monitor = SensorMonitor(port="COM9")  # or COM9 depending on your Arduino
    monitor.show()
    sys.exit(app.exec_())

