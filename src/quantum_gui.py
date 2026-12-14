"""Checkout entry point for the Qt viewer."""

# Direct file execution puts src/quantum_simulation.py ahead of the package.
# Resolve the checkout only for this entry point, never during an import.
if __name__ == "__main__" and not __package__:
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from quantum_simulation.gui import QuantumSimulationGUI, main
from quantum_simulation.states import normalize_quantum_state, partial_trace

__all__ = ["QuantumSimulationGUI", "normalize_quantum_state", "partial_trace"]

if __name__ == "__main__":
    raise SystemExit(main())
