"""Midpoint propagation of a closed, driven two-level system."""

from dataclasses import dataclass

import numpy as np
from scipy.linalg import expm

from .validation import hermitian, real, time_grid

_X = np.array([[0.0, 1.0], [1.0, 0.0]])
_DEFAULT_H = ((1.0, 0.0), (0.0, -1.0))


@dataclass(frozen=True)
class Trajectory:
    """One row per time, including the initial state. Levels are in ascending order."""

    times: np.ndarray
    states: np.ndarray
    energies: np.ndarray
    levels: np.ndarray

    @property
    def probabilities(self) -> np.ndarray:
        return np.abs(self.states) ** 2

    def save(self, path) -> None:
        np.savez_compressed(
            path,
            times=self.times,
            states=self.states,
            energies=self.energies,
            levels=self.levels,
            probabilities=self.probabilities,
        )


def cosmic_duality_operator(chi, H):
    """Historical name for exp(i chi H). chi has inverse-energy units."""
    return expm(1j * real(chi, "chi") * hermitian(H))


def _two_level(H0):
    h = hermitian(H0)
    if h.shape != (2, 2):
        raise ValueError("The X drive requires a 2x2 Hamiltonian")
    return h


def _drive(t, omega, alpha):
    phase = omega * t
    amplitude = alpha * omega
    if not np.isfinite(phase).all() or not np.isfinite(amplitude):
        raise ValueError("Drive phase and amplitude must be finite")
    return amplitude * np.sin(phase) * _X


def rbi_operator(t, omega, alpha, H0):
    """Sinusoidal transverse drive in units with hbar = 1."""
    _two_level(H0)
    return _drive(real(t, "t"), real(omega, "omega"), real(alpha, "alpha"))


def enhanced_hamiltonian(H0, t, chi=0.1, omega=1.0, alpha=0.5):
    """Return H0 + drive. exp(i chi H0) commutes with H0 for every real chi."""
    real(chi, "chi")  # Retained for compatibility with the original expression.
    return _two_level(H0) + _drive(real(t, "t"), real(omega, "omega"), real(alpha, "alpha"))


def _propagator(h, dt):
    with np.errstate(over="ignore", invalid="ignore"):
        generator = -1j * dt * h
        if not np.isfinite(generator).all():
            raise ValueError("Non-finite generator. Reduce the energy or time step.")
        u = expm(generator)
    if not np.isfinite(u).all():
        raise ValueError("Non-finite propagator. Reduce the energy or time step.")
    return u


def simulate(
    n_steps=1000, dt=0.01, *, H0=_DEFAULT_H, initial_state=(1.0, 0.0), omega=1.0, alpha=0.5
) -> Trajectory:
    """Apply a unitary exponential at each interval midpoint without renormalizing."""
    h = _two_level(H0)
    omega, alpha = real(omega, "omega"), real(alpha, "alpha")
    psi = np.asarray(initial_state, dtype=complex)
    if psi.shape != (2,) or not np.isclose(np.linalg.norm(psi), 1, atol=1e-12, rtol=0):
        raise ValueError("initial_state must contain two normalized amplitudes")
    times = time_grid(n_steps, dt)
    states = np.empty((times.size, 2), dtype=complex)
    states[0] = psi
    static = _propagator(h, dt) if alpha == 0 or omega == 0 else None
    for i, t in enumerate(times[:-1]):
        u = static
        if u is None:
            midpoint = h + _drive(t + dt / 2, omega, alpha)
            u = _propagator(midpoint, dt)
        states[i + 1] = u @ states[i]

    # Sample observables at the output times, not the propagation midpoints.
    hamiltonians = h + _drive(times[:, None, None], omega, alpha)
    energies = np.einsum("ti,tij,tj->t", states.conj(), hamiltonians, states).real
    return Trajectory(times, states, energies, np.linalg.eigvalsh(hamiltonians))


def run_russell_simulation(n_steps=1000, dt=0.01, **options) -> Trajectory:
    """Run the repository's two-level model and return a Trajectory."""
    return simulate(n_steps, dt, **options)
