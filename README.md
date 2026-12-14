# Quantum Simulation Project

Run a driven two-level system, propagate a three-dimensional wave packet or explore
one-dimensional ground states. The core package needs Python 3.11 or newer, NumPy
and SciPy. The desktop, browser, circuit and chemistry examples are optional.

## First run

From the repository root, create and activate a virtual environment.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e .
quantum-sim --steps 500 --dt 0.02 --output results/spin
quantum-sim --model packet --steps 100 --dt 0.01 --output results/packet
```

On Windows PowerShell, activate with `.\.venv\Scripts\Activate.ps1`.
The equivalent module command is `python -m quantum_simulation`.
Each command writes settings to `parameters.json` and arrays to `simulation.npz`.
Choose separate output directories to keep multiple runs.

```python
import numpy as np

with np.load("results/spin/simulation.npz", allow_pickle=False) as run:
    print(run["times"][-1], run["probabilities"][-1])
    print(np.max(np.abs(run["probabilities"].sum(axis=1) - 1)))
```

The last number measures probability drift. Check convergence independently by halving
the step size and doubling the number of steps to keep the same final time.

## Choose an interface

| Install from the checkout | Run | Output |
| --- | --- | --- |
| `python -m pip install -e ".[plot]"` | `quantum-sim --plot --output results/plot` | PNG and PDF plots of computed values |
| `python -m pip install -e ".[desktop]"` | `quantum-gui` | Two-level playback, drive controls and data export |
| `python -m pip install -e ".[web]"` | `python -m uvicorn quantum_simulation.api:app` | Local ground-state API for the [React client](frontend/README.md) |
| `python -m pip install -e ".[chemistry]"` | `python -m src.electronic_structure_solver` | Hydrogen molecule VQE total energy in hartree |
| `python -m pip install -e ".[circuits]"` | [Circuit example](docs/README.md#measurement-and-noise) | Readout calibration and a linear zero-noise estimate |

The optional `ml` extra provides an untrained PyTorch LSTM example. It has no trained
weights, accuracy benchmark or role in numerical time evolution.

## Models and limits

The two-level model evolves a normalized state under a Hermitian Hamiltonian and a
sinusoidal X drive. Its historical Russell-inspired operator names are retained in the
[mathematical notes](docs/russell_principles.md). The wave packet uses a separate
harmonic-trap solver. The web example assumes noninteracting bosons in one orbital.

These are numerical models. The repository supplies no laboratory measurements
establishing an effect of consciousness, improved coherence or a new physical law.
See the [methods and validation guide](docs/README.md) for assumptions, analytical
checks, Blender export and migration notes.

## Development

```bash
python -m pip install -e ".[dev]"
make check
```

This runs linting, formatting checks and tests. Optional modules report skips when
their dependencies are absent. For all integrations on Linux, install the requirements
and a CPU build of PyTorch before running the checks.

```bash
python -m pip install -r requirements.txt
python -m pip install --index-url https://download.pytorch.org/whl/cpu "torch>=2.4,<3"
make check
make web
make build
```

The web check uses Node.js 24 and npm. A local Conda environment can also be
created with `conda env create -f environment.yml`. That environment follows
`requirements.txt` and leaves the ML example optional.

[MIT license](LICENSE) · [Security reports](SECURITY.md)
