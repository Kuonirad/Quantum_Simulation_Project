"""Compatibility entry point. Prefer python -m quantum_simulation."""

# Direct file execution puts src/quantum_simulation.py ahead of the package.
# Resolve the checkout only for this entry point, never during an import.
if __name__ == "__main__" and not __package__:
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from quantum_simulation.cli import main, run_simulation_and_save_results

__all__ = ["main", "run_simulation_and_save_results"]

if __name__ == "__main__":
    main()
