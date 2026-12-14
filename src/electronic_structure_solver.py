"""Compatibility import and hydrogen example."""

from quantum_simulation.chemistry import ElectronicStructureSolver

if __name__ == "__main__":
    result = ElectronicStructureSolver("H 0 0 0; H 0 0 0.735").calculate_ground_state_energy()
    print(f"H2 VQE total energy = {result['total_energy_hartree']:.8f} hartree")
