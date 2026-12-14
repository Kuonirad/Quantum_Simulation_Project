"""One-dimensional Dirichlet ground states with mass and hbar set to one."""

from dataclasses import dataclass
from typing import Literal

import numpy as np
from scipy.linalg import eigh_tridiagonal

from .validation import integer

Potential = Literal["harmonic", "square_well"]


@dataclass(frozen=True)
class GroundState:
    x: np.ndarray
    wavefunction: np.ndarray
    energy: float


def ground_state(potential: Potential, points: int = 401) -> GroundState:
    """Use a centered second difference on a uniform mesh including both walls."""
    points = integer(points, "points", 5)
    if potential == "harmonic":
        x = np.linspace(-8, 8, points)
        v = 0.5 * x[1:-1] ** 2
    elif potential == "square_well":
        x = np.linspace(0, 1, points)
        v = np.zeros(points - 2)
    else:
        raise ValueError("Unknown potential")
    dx = x[1] - x[0]
    values, vectors = eigh_tridiagonal(
        v + 1 / dx**2, np.full(points - 3, -0.5 / dx**2), select="i", select_range=(0, 0)
    )
    psi = np.pad(vectors[:, 0], 1) / np.sqrt(dx)
    if psi[points // 2] < 0:
        psi *= -1
    return GroundState(x, psi, float(values[0]))
