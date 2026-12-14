import numpy as np
import pytest

qiskit = pytest.importorskip("qiskit")
aer = pytest.importorskip("qiskit_aer")

from qiskit.quantum_info import Operator, SparsePauliOp  # noqa: E402
from qiskit_aer.noise import NoiseModel, ReadoutError  # noqa: E402

from quantum_simulation.mitigation import ErrorMitigator, fold_circuit  # noqa: E402


@pytest.fixture
def mitigator():
    return ErrorMitigator(aer.AerSimulator(seed_simulator=7, max_parallel_threads=1))


@pytest.mark.parametrize("scale", [1, 3, 5])
def test_folding_preserves_unitary(scale):
    qc = qiskit.QuantumCircuit(2)
    qc.ry(1.2, 0)
    qc.cx(0, 1)
    qc.s(1)
    folded = fold_circuit(qc, scale)
    assert Operator(folded).equiv(Operator(qc))
    assert folded.count_ops()["cx"] == scale


def test_readout_preserves_asymmetric_bit_order_and_zero_counts(mitigator):
    mitigator.calibrate_measurement(2, shots=128)
    np.testing.assert_array_equal(mitigator.cal_matrix, np.eye(4))
    assert mitigator.correct_measurement_errors({"01": 10}) == {"00": 0, "01": 10, "10": 0, "11": 0}
    for counts in ({}, {"01": -5}, {"1": 10}, {"11": 0}):
        with pytest.raises(ValueError):
            mitigator.correct_measurement_errors(counts)


def test_calibration_uses_real_backend_and_correct_orientation():
    noise = NoiseModel()
    noise.add_readout_error(ReadoutError([[0.8, 0.2], [0.05, 0.95]]), [0])
    backend = aer.AerSimulator(noise_model=noise, seed_simulator=1, max_parallel_threads=1)
    mitigator = ErrorMitigator(backend)
    mitigator.calibrate_measurement(1, shots=20000)
    assert mitigator.backend is backend
    np.testing.assert_allclose(mitigator.cal_matrix, [[0.8, 0.05], [0.2, 0.95]], atol=0.02)
    corrected = mitigator.correct_measurement_errors({"0": 800, "1": 200})
    assert sum(corrected.values()) == pytest.approx(1000)
    assert corrected["0"] > 970


def test_final_measurements_and_correlated_state(mitigator):
    qc = qiskit.QuantumCircuit(2, 2)
    qc.h(0)
    qc.cx(0, 1)
    qc.rz(np.pi / 4, 1)
    qc.measure_all()
    before = qc.copy()
    value, sigma = mitigator.apply_zero_noise_extrapolation(qc, SparsePauliOp("ZZ"), shots=128)
    assert value == pytest.approx(1.0)
    assert sigma == pytest.approx(0.0)
    assert qc == before


def test_observable_and_requested_shot_count(mitigator, monkeypatch):
    qc = qiskit.QuantumCircuit(1)
    qc.h(0)
    run = mitigator.backend.run

    def checked_run(circuits, shots):
        assert shots == 4096
        return run(circuits, shots=shots)

    monkeypatch.setattr(mitigator.backend, "run", checked_run)
    mean, error = mitigator.apply_zero_noise_extrapolation(qc, [1, -1], shots=4096)
    assert abs(mean) < 0.08
    assert error == pytest.approx(np.sqrt((35 / 24) / 4095), rel=0.01)


@pytest.mark.parametrize("bad", [SparsePauliOp("X"), [[0, 1], [1, 0]], [1], [1, 1j], [np.nan, 0]])
def test_bad_observable_rejected(mitigator, bad):
    with pytest.raises(ValueError):
        mitigator.apply_zero_noise_extrapolation(qiskit.QuantumCircuit(1), bad)


def test_nonunitary_circuit_and_even_scale_rejected():
    qc = qiskit.QuantumCircuit(1)
    with pytest.raises(ValueError):
        fold_circuit(qc, 2)
    qc.reset(0)
    with pytest.raises(ValueError):
        fold_circuit(qc, 3)
