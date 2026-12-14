"""Three-dimensional harmonic trap on a periodic FFT grid."""

import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from scipy.fft import fftn, ifftn

from .validation import integer, real, time_grid


@dataclass(frozen=True)
class WavePacket:
    """The final complex field and a compact history of grid observables."""

    axis: np.ndarray
    psi: np.ndarray
    times: np.ndarray
    norms: np.ndarray
    mean_x: np.ndarray

    def save(self, path):
        np.savez_compressed(
            path,
            axis=self.axis,
            psi=self.psi,
            times=self.times,
            norms=self.norms,
            mean_x=self.mean_x,
        )


def simulate_wavepacket(n_steps=100, dt=0.01, *, points=32, displacement=1.0) -> WavePacket:
    """Propagate a displaced Gaussian by symmetric split steps, hbar = mass = omega = 1."""
    times = time_grid(n_steps, dt)
    points = integer(points, "points", 8)
    displacement = real(displacement, "displacement")
    if points > 128 or abs(displacement) > 4:
        raise ValueError("Use at most 128 points per axis and displacement within [-4, 4]")
    axis = np.linspace(-8, 8, points, endpoint=False)
    dx = axis[1] - axis[0]
    x, y, z = np.meshgrid(axis, axis, axis, indexing="ij", sparse=True)
    psi = np.exp(-0.5 * ((x - displacement) ** 2 + y**2 + z**2)).astype(complex)
    psi /= np.sqrt(np.sum(abs(psi) ** 2) * dx**3)
    if dt > np.finfo(float).max / (3 * (np.pi / dx) ** 2 + 3 * 8**2):
        raise ValueError("Time step is too large for this trap grid")
    half_kick = np.exp(-0.25j * dt * (x**2 + y**2 + z**2))
    k = 2 * np.pi * np.fft.fftfreq(points, d=dx)
    kx, ky, kz = np.meshgrid(k, k, k, sparse=True, indexing="ij")
    drift = np.exp(-0.5j * dt * (kx**2 + ky**2 + kz**2))
    norms, mean_x = np.empty_like(times), np.empty_like(times)
    for i in range(times.size):
        if i:
            psi = half_kick * ifftn(drift * fftn(half_kick * psi))
        marginal = np.sum(abs(psi) ** 2, axis=(1, 2)) * dx**3
        norms[i] = marginal.sum()
        mean_x[i] = axis @ marginal
    return WavePacket(axis, psi, times, norms, mean_x)


def save_quantum_state_for_blender(psi, x, y, z, filename="quantum_state_data.json"):
    """Export a real density grid indexed as density[x][y][z]."""
    axes = [np.asarray(a) for a in (x, y, z)]
    if any(
        a.ndim != 1
        or a.size < 2
        or not np.isrealobj(a)
        or not np.isfinite(a).all()
        or not np.all(np.diff(a) > 0)
        for a in axes
    ):
        raise ValueError("Expected three increasing, finite 1D axes")
    psi = np.asarray(psi, dtype=complex)
    if psi.shape != tuple(map(len, axes)) or not np.isfinite(psi).all():
        raise ValueError("State shape must match the grid and contain finite values")
    data = {key: axis.tolist() for key, axis in zip("xyz", axes, strict=True)}
    data["density"] = (abs(psi) ** 2).tolist()
    Path(filename).write_text(json.dumps(data, allow_nan=False), encoding="utf-8")
