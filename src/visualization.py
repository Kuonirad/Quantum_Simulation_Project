"""Optional geometric examples. These patterns have no role in the physics solver."""

import numpy as np

from quantum_simulation.validation import integer


def walter_russell_principles_viz(enhanced_hamiltonian_func):
    """Plot sorted instantaneous eigenvalues for the specified drive."""
    from matplotlib.figure import Figure

    h = np.diag([1.0, -1.0])
    times = np.linspace(0, 10, 200)
    levels = np.array([np.linalg.eigvalsh(enhanced_hamiltonian_func(h, t)) for t in times])
    fig = Figure(layout="constrained")
    ax = fig.subplots()
    ax.plot(times, levels)
    for energy in np.linalg.eigvalsh(h):
        ax.axhline(energy, linestyle="--", color="gray")
    ax.set(xlabel="Time", ylabel="Energy", title="Instantaneous levels and undriven reference")
    fig.savefig("russell_energy_levels.png")
    return fig


def mandelbrot(h, w, max_iter):
    """Generate Mandelbrot set visualization."""
    y, x = np.ogrid[-1.4 : 1.4 : h * 1j, -2 : 0.8 : w * 1j]
    c = x + y * 1j
    z = np.zeros_like(c)
    divtime = max_iter + np.zeros(z.shape, dtype=int)
    for i in range(max_iter):
        z = z**2 + c
        diverge = np.abs(z) > 2
        div_now = diverge & (divtime == max_iter)
        divtime[div_now] = i + 1
        z[diverge] = 2
    return divtime


def menger_sponge(order, size):
    integer(order, "order", 0)

    def create_cube(center, size):
        half_size = size / 2
        x, y, z = center
        return [
            [x - half_size, y - half_size, z - half_size],
            [x + half_size, y - half_size, z - half_size],
            [x + half_size, y + half_size, z - half_size],
            [x - half_size, y + half_size, z - half_size],
            [x - half_size, y - half_size, z + half_size],
            [x + half_size, y - half_size, z + half_size],
            [x + half_size, y + half_size, z + half_size],
            [x - half_size, y + half_size, z + half_size],
        ]

    def subdivide(cube, order):
        if order == 0:
            return [cube]
        size = (cube[1][0] - cube[0][0]) / 3
        cubes = []
        for x in range(3):
            for y in range(3):
                for z in range(3):
                    if (x, y, z).count(1) < 2:
                        center = [
                            cube[0][0] + size / 2 + size * x,
                            cube[0][1] + size / 2 + size * y,
                            cube[0][2] + size / 2 + size * z,
                        ]
                        cubes.extend(subdivide(create_cube(center, size), order - 1))
        return cubes

    initial_cube = create_cube([0, 0, 0], size)
    return subdivide(initial_cube, order)
