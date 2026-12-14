"""Compatibility import and hydrogen example."""

# Direct file execution puts src/quantum_simulation.py ahead of the package.
# Resolve the checkout only for this entry point, never during an import.
if __name__ == "__main__" and not __package__:
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from quantum_simulation.chemistry import ElectronicStructureSolver

if __name__ == "__main__":
    result = ElectronicStructureSolver("H 0 0 0; H 0 0 0.735").calculate_ground_state_energy()
    print(f"H2 VQE total energy = {result['total_energy_hartree']:.8f} hartree")
