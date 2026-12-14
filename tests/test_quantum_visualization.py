import os

import numpy as np
import pytest


def test_plots_show_computed_data(tmp_path):
    pytest.importorskip("matplotlib")
    from quantum_simulation.cli import run_simulation_and_save_results
    from quantum_simulation.plots import trajectory_figure

    result = run_simulation_and_save_results(tmp_path, steps=10, plot=True)
    figure = trajectory_figure(result)
    np.testing.assert_allclose(figure.axes[0].lines[1].get_ydata(), result.probabilities[:, 1])
    np.testing.assert_allclose(figure.axes[1].lines[2].get_ydata(), result.energies)
    assert (tmp_path / "simulation.pdf").read_bytes().startswith(b"%PDF")
    assert (tmp_path / "simulation.png").read_bytes().startswith(b"\x89PNG")


@pytest.fixture(scope="module")
def app():
    pytest.importorskip("PyQt5")
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PyQt5.QtWidgets import QApplication

    return QApplication.instance() or QApplication([])


def test_viewer_controls_and_export(app, monkeypatch, tmp_path):
    pytest.importorskip("matplotlib")
    from quantum_simulation.gui import QFileDialog, QuantumSimulationGUI

    gui = QuantumSimulationGUI()
    gui.show()
    app.processEvents()
    try:
        gui.play.click()
        assert gui.timer.isActive()
        gui.slider.setValue(gui.slider.maximum() - 1)
        gui.advance()
        assert not gui.timer.isActive()
        assert "10.00" in gui.readout.text()
        gui.alpha.setValue(0)
        assert gui.slider.value() == 0
        np.testing.assert_allclose(gui.result.probabilities[:, 1], 0)
        path = tmp_path / "gui.npz"
        monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *args: (str(path), ""))
        gui.export_data()
        with np.load(path) as data:
            np.testing.assert_array_equal(data["states"], gui.result.states)
    finally:
        gui.close()
        app.processEvents()


def test_history_copies_and_reentrant_signals(app):
    from src.quantum_state_buffer import QuantumStateBuffer

    history = QuantumStateBuffer(2)
    received = []
    history.state_updated.connect(lambda _: received.append(history.get_state_range(0, 3)))
    a = np.array([1.0, 0.0])
    history.add_state(a, 0)
    a[:] = 0
    assert received[0][0][0][0] == 1
    history.add_state([1, 0], 1)
    history.add_state([-1, 0], 2)
    assert history.get_state_at_time(0) is None
    sample = history.get_state_at_time(1.5)
    assert np.linalg.norm(sample) == 1
    sample[0] = 0
    assert history.get_state_at_time(1)[0] == 1
    with pytest.raises(ValueError):
        history.add_state([1, 0], 2)
    history.clear()
    assert history.get_state_range(0, 3) == ([], [])


def test_geometric_examples():
    from src.visualization import mandelbrot, menger_sponge

    assert np.shape(menger_sponge(1, 3)) == (20, 8, 3)
    assert mandelbrot(11, 20, 10).shape == (11, 20)
