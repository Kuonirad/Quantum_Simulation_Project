"""Compatibility entry point. Prefer python -m quantum_simulation."""

from quantum_simulation.cli import main, run_simulation_and_save_results

__all__ = ["main", "run_simulation_and_save_results"]

if __name__ == "__main__":
    main()
