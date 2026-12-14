"""Plot computed results without opening a window or changing global backends."""

import numpy as np
from matplotlib.figure import Figure

from .dynamics import Trajectory
from .wavepacket import WavePacket


def trajectory_figure(result: Trajectory) -> Figure:
    fig = Figure(figsize=(8, 6), layout="constrained")
    populations, energy = fig.subplots(2, 1, sharex=True)
    populations.plot(result.times, result.probabilities, label=["|0⟩", "|1⟩"])
    populations.set(ylabel="Probability", ylim=(-0.03, 1.03), title="Two-level dynamics")
    populations.legend(loc="upper right")
    energy.plot(result.times, result.levels, linestyle="--", label=["Lower level", "Upper level"])
    energy.plot(result.times, result.energies, color="black", label="Mean energy")
    energy.set(xlabel="Time", ylabel="Energy")
    energy.legend(loc="lower right")
    return fig


def packet_figure(result: WavePacket) -> Figure:
    fig = Figure(figsize=(9, 4), layout="constrained")
    spatial, motion = fig.subplots(1, 2)
    middle = np.argmin(np.abs(result.axis))
    image = spatial.pcolormesh(
        result.axis, result.axis, abs(result.psi[:, :, middle].T) ** 2, shading="nearest"
    )
    spatial.set(
        xlabel="x", ylabel="y", aspect="equal", title=f"Density at z = {result.axis[middle]:g}"
    )
    fig.colorbar(image, ax=spatial, shrink=0.75)
    motion.plot(result.times, result.mean_x)
    motion.set(title="Motion in the harmonic trap", xlabel="Time", ylabel="Mean x")
    return fig
