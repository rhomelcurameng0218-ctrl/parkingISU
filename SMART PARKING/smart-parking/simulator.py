import PySimpleGUI as sg
import random, threading, time
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg


# ---------- Matplotlib helpers ----------
def draw_figure(canvas, figure):
    fig_canvas_agg = FigureCanvasTkAgg(figure, canvas)
    fig_canvas_agg.draw()
    fig_canvas_agg.get_tk_widget().pack(side='top', fill='both', expand=1)
    return fig_canvas_agg


# ---------- Simulation logic ----------
class UltrasonicSimulator:
    def __init__(self, groups=3, sensors_per_group=2):
        self.groups = groups
        self.sensors_per_group = sensors_per_group
        self.running = False
        self.readings = {
            f"G{g+1}S{s+1}": [] for g in range(groups) for s in range(sensors_per_group)
        }

    def generate_distance(self):
        return round(random.uniform(5.0, 400.0), 2)

    def start(self):  self.running = True
    def stop(self):   self.running = False

    def simulate(self, callback):
        while self.running:
            for k in self.readings:
                d = self.generate_distance()
                self.readings[k].append(d)
                if len(self.readings[k]) > 50:
                    self.readings[k].pop(0)
                callback(k, d)
            time.sleep(0.5)


# ---------- GUI ----------
def create_gui():
    layout = [
        [sg.Text("🔧 Ultrasonic Circuit Simulator", font=("Arial", 16, "bold"))],
        [
            sg.Text("Groups:"), sg.Input("3", key="-GROUPS-", size=(5, 1)),
            sg.Text("Sensors per Group:"), sg.Input("2", key="-SENSORS-", size=(5, 1)),
        ],
        [
            sg.Button("Start Simulation", key="-START-", size=(15, 1), button_color=("white", "green")),
            sg.Button("Stop", key="-STOP-", size=(10, 1), button_color=("white", "red")),
            sg.Button("Exit", key="-EXIT-", size=(10, 1), button_color=("white", "gray")),
        ],
        [sg.Text("Simulation Log:")],
        [sg.Multiline(size=(70, 10), key="-LOG-", autoscroll=True, disabled=True)],
        [sg.Canvas(key="-CANVAS-")],
    ]

    window = sg.Window("Ultrasonic Circuit Simulator", layout, finalize=True)
    sim = UltrasonicSimulator()

    fig, ax = plt.subplots(figsize=(6, 3))
    fig_agg = draw_figure(window["-CANVAS-"].TKCanvas, fig)

    def update_log(k, d):
        window["-LOG-"].update(f"{k}: {d} cm\n", append=True)
        ax.cla()
        for name, vals in sim.readings.items():
            ax.plot(vals, label=name)
        ax.legend()
        fig_agg.draw()

    thread = None
    while True:
        ev, vals = window.read(timeout=100)
        if ev in (sg.WIN_CLOSED, "-EXIT-"):
            sim.stop()
            break
        elif ev == "-START-":
            try:
                g = int(vals["-GROUPS-"])
                s = int(vals["-SENSORS-"])
                sim = UltrasonicSimulator(g, s)
            except ValueError:
                sg.popup("Enter valid numbers.")
                continue
            if not sim.running:
                sim.start()
                thread = threading.Thread(target=sim.simulate, args=(update_log,), daemon=True)
                thread.start()
        elif ev == "-STOP-":
            sim.stop()

    window.close()


if __name__ == "__main__":
    create_gui()
