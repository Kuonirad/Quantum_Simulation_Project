"""Calibration and first-order zero-noise estimates for small Qiskit circuits."""

import numpy as np
from qiskit import QuantumCircuit, transpile
from qiskit.circuit import Gate
from qiskit.quantum_info import SparsePauliOp
from scipy.optimize import nnls

from .validation import integer


def _distribution(counts, labels):
    if not counts or set(counts).difference(labels):
        raise ValueError("Expected bit strings matching the circuit width")
    values = np.array([counts.get(label, 0) for label in labels], dtype=float)
    total = values.sum()
    if not np.isfinite(total) or np.any(values < 0) or total <= 0:
        raise ValueError("Counts must be nonnegative and have positive finite total")
    return values / total, total


def _diagonal(observable, width):
    size = 1 << width
    if isinstance(observable, SparsePauliOp):
        if observable.num_qubits != width or np.any(observable.paulis.x):
            raise ValueError("Only matching I/Z Pauli terms can be read from Z counts")
        # Construct the diagonal directly without allocating a dense operator.
        a = np.zeros(size, dtype=complex)
        indices = np.arange(size)
        for label, coefficient in observable.to_list():
            signs = np.ones(size)
            for qubit, op in enumerate(reversed(label)):
                if op == "Z":
                    signs *= 1 - 2 * ((indices >> qubit) & 1)
            a += coefficient * signs
    else:
        a = np.asarray(observable, dtype=complex)
        if a.shape == (size, size):
            if not np.allclose(a, np.diag(a.diagonal()), rtol=0, atol=1e-12):
                raise ValueError("Observable must be diagonal in the computational basis")
            a = a.diagonal()
    if a.shape != (size,) or not np.isfinite(a).all() or np.any(abs(a.imag) > 1e-12):
        raise ValueError("Expected one finite real observable value per basis state")
    return a.real


def fold_circuit(circuit, scale):
    """Preserve the ideal unitary by folding U into U (U† U)^k before measuring."""
    scale = integer(scale, "scale")
    if scale % 2 == 0 or circuit.num_parameters:
        raise ValueError("Folding needs an odd scale and bound parameters")
    clean = circuit.remove_final_measurements(inplace=False)
    if any(
        not isinstance(op.operation, Gate) and op.operation.name != "barrier" for op in clean.data
    ):
        raise ValueError("Expected gates and optional final measurements only")
    unitary = QuantumCircuit(clean.num_qubits)
    unitary.global_phase = clean.global_phase
    for op in clean.data:
        unitary.append(op.operation, [clean.find_bit(q).index for q in op.qubits])
    folded = unitary.copy()
    for _ in range((scale - 1) // 2):
        folded.barrier()
        folded.compose(unitary.inverse(), inplace=True)
        folded.barrier()
        folded.compose(unitary, inplace=True)
    return folded


class ErrorMitigator:
    """Use one backend for calibration and execution. Calibration scales exponentially."""

    zne_scales = (1, 3, 5)

    def __init__(self, backend):
        self.backend = backend
        self.cal_matrix = None

    @staticmethod
    def _run(backend, circuits, shots):
        compiled = transpile(circuits, backend, optimization_level=0, num_processes=1)
        return backend.run(compiled, shots=shots).result()

    def calibrate_measurement(self, num_qubits: int, shots=8192):
        """Estimate A[measured, prepared] in Qiskit's displayed bit order."""
        width = integer(num_qubits, "num_qubits")
        if width > 8:
            raise ValueError("Full readout calibration supports up to 8 qubits")
        labels = [format(i, f"0{width}b") for i in range(1 << width)]
        circuits = []
        for i in range(len(labels)):
            qc = QuantumCircuit(width)
            for bit in range(width):
                if i & (1 << bit):
                    qc.x(bit)
            qc.measure_all()
            circuits.append(qc)
        result = self._run(self.backend, circuits, integer(shots, "shots"))
        matrix = np.column_stack(
            [_distribution(result.get_counts(i), labels)[0] for i in range(len(labels))]
        )
        if np.linalg.matrix_rank(matrix) != len(labels):
            raise ValueError("Singular readout calibration")
        self.state_labels, self.cal_matrix = labels, matrix

    def correct_measurement_errors(self, counts):
        """Solve a nonnegative least-squares problem and preserve the total shot weight."""
        if self.cal_matrix is None:
            raise ValueError("Calibrate measurement first")
        observed, total = _distribution(counts, self.state_labels)
        weights, _ = nnls(self.cal_matrix, observed)
        corrected = total * weights / weights.sum()
        return dict(zip(self.state_labels, corrected.tolist(), strict=True))

    def apply_zero_noise_extrapolation(self, circuit, observable, backend=None, shots=8192):
        """Fit a linear intercept versus fold factor and propagate independent shot variance.

        Final measurements are replaced by one full-width measurement in qubit order.
        The returned standard error excludes model bias and calibration uncertainty.
        """
        shots = integer(shots, "shots", 2)
        width = circuit.num_qubits
        if not 1 <= width <= 16:
            raise ValueError("Use between 1 and 16 qubits")
        diagonal = _diagonal(observable, width)
        labels = [format(i, f"0{width}b") for i in range(1 << width)]
        circuits = [fold_circuit(circuit, scale) for scale in self.zne_scales]
        for folded in circuits:
            folded.measure_all()
        result = self._run(self.backend if backend is None else backend, circuits, shots)
        means, variances = [], []
        for i in range(len(circuits)):
            p, n = _distribution(result.get_counts(i), labels)
            if n < 2:
                raise ValueError("Insufficient samples for a variance estimate")
            mean = p @ diagonal
            means.append(mean)
            variances.append(p @ (diagonal - mean) ** 2 / (n - 1))
        design = np.column_stack((np.ones(len(circuits)), self.zne_scales))
        weights = np.linalg.pinv(design)[0]
        return float(weights @ means), float(np.sqrt(weights**2 @ variances))

    def execute_with_mitigation(self, func, circuit, observable=None):
        if circuit is None or observable is None:
            return func()
        return self.apply_zero_noise_extrapolation(circuit, observable)[0]
