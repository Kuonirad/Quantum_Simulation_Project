"""Command line for simulations. All file output is opt-in through this module."""

import argparse
import json
from pathlib import Path

import numpy as np

from .dynamics import simulate
from .wavepacket import save_quantum_state_for_blender, simulate_wavepacket


def run_simulation_and_save_results(
    output="results",
    *,
    model="two-level",
    steps=100,
    dt=0.01,
    plot=False,
    blender=False,
    **parameters,
):
    if model not in {"two-level", "packet"}:
        raise ValueError("Unknown model")
    if blender and model != "packet":
        raise ValueError("--blender requires the packet model")
    is_packet = model == "packet"
    simulate_model = simulate_wavepacket if is_packet else simulate
    result = simulate_model(steps, dt, **parameters)
    if plot:
        from .plots import packet_figure, trajectory_figure

        figure = packet_figure(result) if is_packet else trajectory_figure(result)

    folder = Path(output)
    folder.mkdir(parents=True, exist_ok=True)
    settings = dict(model=model, steps=steps, dt=dt, **parameters)
    (folder / "parameters.json").write_text(
        json.dumps(settings, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )
    result.save(folder / "simulation.npz")
    if plot:
        figure.savefig(folder / "simulation.png", dpi=150)
        figure.savefig(folder / "simulation.pdf")
    if blender:
        save_quantum_state_for_blender(
            result.psi, result.axis, result.axis, result.axis, folder / "density.json"
        )
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description="Simulate a closed system with hbar = 1.")
    parser.add_argument("--model", choices=["two-level", "packet"], default="two-level")
    parser.add_argument("--steps", type=int, default=100)
    parser.add_argument("--dt", type=float, default=0.01)
    parser.add_argument("--output", type=Path, default=Path("results"))
    parser.add_argument("--alpha", type=float, help="two-level drive coupling (default 0.5)")
    parser.add_argument("--omega", type=float, help="two-level frequency (default 1)")
    parser.add_argument("--points", type=int, help="packet grid points per axis (default 32)")
    parser.add_argument("--displacement", type=float, help="packet initial x offset (default 1)")
    parser.add_argument("--plot", action="store_true", help="save PNG and PDF with the plot extra")
    parser.add_argument("--blender", action="store_true", help="export the final packet density")
    args = parser.parse_args(argv)
    options = {
        "two-level": {"alpha": 0.5, "omega": 1.0},
        "packet": {"points": 32, "displacement": 1.0},
    }
    values = vars(args).copy()
    for model, defaults in options.items():
        for key, default in defaults.items():
            if model != args.model:
                if values.pop(key) is not None:
                    parser.error(f"--{key} requires --model {model}")
            elif values[key] is None:
                values[key] = default
    try:
        result = run_simulation_and_save_results(**values)
    except (OSError, ValueError, ImportError) as exc:
        parser.error(str(exc))
    norms = result.norms if args.model == "packet" else result.probabilities.sum(axis=1)
    print(
        f"Saved {args.output / 'simulation.npz'} | max probability drift {np.max(abs(norms - 1)):.3g}"
    )


if __name__ == "__main__":
    main()
