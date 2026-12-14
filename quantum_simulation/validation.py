"""Shared validation at numerical boundaries."""

from numbers import Integral, Real

import numpy as np


def real(value, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, Real) or not np.isfinite(value):
        raise ValueError(f"{name} must be a finite real number")
    return float(value)


def integer(value, name: str, minimum: int = 1) -> int:
    if isinstance(value, bool) or not isinstance(value, Integral) or value < minimum:
        raise ValueError(f"{name} must be an integer >= {minimum}")
    return int(value)


def hermitian(matrix) -> np.ndarray:
    h = np.asarray(matrix, dtype=complex)
    if h.ndim != 2 or not h.size or h.shape[0] != h.shape[1]:
        raise ValueError("Expected a nonempty square matrix")
    if not np.isfinite(h).all() or not np.allclose(h, h.conj().T, atol=1e-12, rtol=0):
        raise ValueError("Expected a finite Hermitian matrix")
    return h


def time_grid(n_steps, dt) -> np.ndarray:
    n_steps = integer(n_steps, "n_steps", minimum=0)
    dt = real(dt, "dt")
    if dt <= 0 or not np.isfinite(n_steps * dt):
        raise ValueError("dt must be positive and final time finite")
    return np.arange(n_steps + 1) * dt
