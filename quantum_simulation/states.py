"""Pure states and qubit subsystems, numbered from the leftmost tensor factor."""

import numpy as np

from .validation import hermitian, integer


def normalize_quantum_state(state):
    """Normalize a discrete array of amplitudes with the Euclidean norm."""
    psi = np.asarray(state, dtype=complex)
    if not psi.ndim or not psi.size or not np.isfinite(psi).all():
        raise ValueError("Expected a nonempty array of finite amplitudes")
    scale = max(np.abs(psi.real).max(), np.abs(psi.imag).max())
    if scale == 0:
        raise ValueError("Cannot normalize a zero state")
    scaled = psi.real / scale + 1j * (psi.imag / scale)
    return scaled / np.linalg.norm(scaled)


def partial_trace(state, traced_systems):
    """Reduce a normalized vector or density matrix by tracing the indicated qubits."""
    a = np.asarray(state, dtype=complex)
    if a.ndim not in (1, 2) or len(a) < 2 or len(a) & (len(a) - 1):
        raise ValueError("Expected a qubit state of dimension 2**n")
    n = len(a).bit_length() - 1
    axes = [integer(i, "qubit index", 0) for i in traced_systems]
    if len(axes) != len(set(axes)) or any(i >= n for i in axes):
        raise ValueError("Traced qubits must be unique and in range")
    dim = 2 ** (n - len(axes))
    if a.ndim == 1:
        if not np.isclose(np.linalg.norm(a), 1.0, atol=1e-10, rtol=0):
            raise ValueError("Expected a normalized pure state")
        keep = [i for i in range(n) if i not in axes]
        coefficients = a.reshape((2,) * n).transpose(keep + axes).reshape(dim, -1)
        return coefficients @ coefficients.conj().T

    rho = hermitian(a)
    if not np.isclose(rho.trace(), 1.0, atol=1e-10, rtol=0) or np.linalg.eigvalsh(rho)[0] < -1e-10:
        raise ValueError("A density matrix must be positive semidefinite with trace one")
    tensor = rho.reshape((2,) * (2 * n))
    for axis in sorted(axes, reverse=True):
        tensor = tensor.trace(axis1=axis, axis2=axis + tensor.ndim // 2)
    return tensor.reshape(dim, dim)


def calculate_entanglement_entropy(psi, traced_systems):
    """Bipartite entropy in bits for a normalized pure qubit state."""
    if np.ndim(psi) != 1:
        raise ValueError("Entanglement entropy requires a pure state vector")
    p = np.linalg.eigvalsh(partial_trace(psi, traced_systems)).clip(0, 1)
    p = p[p > 0]
    return float(-p @ np.log2(p))
