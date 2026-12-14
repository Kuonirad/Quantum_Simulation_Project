"""Qt viewer for the same trajectories used by the command line."""

from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtWidgets import (
    QApplication,
    QDoubleSpinBox,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QSlider,
    QVBoxLayout,
    QWidget,
)

from .dynamics import simulate
from .plots import trajectory_figure


class QuantumSimulationGUI(QMainWindow):
    """Scrub or play a precomputed, normalized trajectory at a fixed time step."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Quantum Simulation Project · Two-level dynamics")
        panel = QWidget()
        self.setCentralWidget(panel)
        self.layout_box = QVBoxLayout(panel)
        controls = QHBoxLayout()
        self.layout_box.addLayout(controls)
        self.alpha = QDoubleSpinBox()
        self.omega = QDoubleSpinBox()
        for label, spin, default in (
            ("Coupling α", self.alpha, 0.5),
            ("Frequency ω", self.omega, 1.0),
        ):
            spin.setRange(0, 10)
            spin.setSingleStep(0.1)
            spin.setValue(default)
            controls.addWidget(QLabel(label))
            controls.addWidget(spin)
            spin.valueChanged.connect(self.recompute)
        self.play = QPushButton("Play")
        controls.addWidget(self.play)
        self.timer = QTimer(self)
        self.timer.setInterval(30)
        self.timer.timeout.connect(self.advance)
        self.play.clicked.connect(self.toggle)
        save = QPushButton("Save data")
        save.clicked.connect(self.export_data)
        controls.addWidget(save)
        self.slider = QSlider(Qt.Horizontal)
        self.slider.valueChanged.connect(self.show_frame)
        self.layout_box.addWidget(self.slider)
        self.readout = QLabel()
        self.layout_box.addWidget(self.readout)
        self.canvas = None
        self.recompute()

    def recompute(self):
        self.stop()
        self.result = simulate(500, 0.02, alpha=self.alpha.value(), omega=self.omega.value())
        if self.canvas is not None:
            self.layout_box.removeWidget(self.canvas)
            self.canvas.deleteLater()
        figure = trajectory_figure(self.result)
        self.canvas = FigureCanvasQTAgg(figure)
        self.layout_box.insertWidget(1, self.canvas)
        self.cursors = [ax.axvline(0, color="teal", linewidth=1) for ax in figure.axes]
        self.slider.setRange(0, len(self.result.times) - 1)
        self.slider.setValue(0)
        self.show_frame(0)

    def show_frame(self, index):
        t = self.result.times[index]
        p0, p1 = abs(self.result.states[index]) ** 2
        self.readout.setText(f"t = {t:.2f}     P(0) = {p0:.5f}     P(1) = {p1:.5f}")
        for cursor in self.cursors:
            cursor.set_xdata([t, t])
        self.canvas.draw_idle()

    def advance(self):
        self.slider.setValue(self.slider.value() + 1)
        if self.slider.value() == self.slider.maximum():
            self.stop()

    def stop(self):
        self.timer.stop()
        self.play.setText("Play")

    def toggle(self):
        if self.timer.isActive():
            self.stop()
            return
        if self.slider.value() == self.slider.maximum():
            self.slider.setValue(0)
        self.timer.start()
        self.play.setText("Pause")

    def export_data(self):
        path, _ = QFileDialog.getSaveFileName(
            self, "Save trajectory", "simulation.npz", "NumPy (*.npz)"
        )
        if path:
            try:
                self.result.save(path)
            except OSError as exc:
                QMessageBox.warning(self, "Could not save trajectory", str(exc))

    def closeEvent(self, event):
        self.stop()
        super().closeEvent(event)


def main():
    app = QApplication.instance() or QApplication([])
    window = QuantumSimulationGUI()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
