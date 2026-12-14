"""Small, closed-shell molecular examples on a noiseless statevector simulator."""

import numpy as np

from .validation import integer


class ElectronicStructureSolver:
    """Neutral singlet molecules with coordinates in angstroms."""

    def __init__(self, atom_string: str, basis: str = "sto3g"):
        if not isinstance(atom_string, str) or not atom_string.strip():
            raise ValueError("An atom specification is required")
        if not isinstance(basis, str) or not basis.strip():
            raise ValueError("A basis set is required")
        self.atom_string = atom_string
        self.basis = basis
        self.problem = None
        self.mapper = None

    def _setup_problem_and_mapper(self):
        from qiskit_nature.second_q.drivers import PySCFDriver
        from qiskit_nature.second_q.mappers import ParityMapper
        from qiskit_nature.units import DistanceUnit

        driver = PySCFDriver(
            atom=self.atom_string, basis=self.basis, charge=0, spin=0, unit=DistanceUnit.ANGSTROM
        )
        problem = driver.run()
        self.mapper = ParityMapper(num_particles=problem.num_particles)
        self.problem = problem

    def calculate_ground_state_energy(self, *, maxiter: int = 200) -> dict:
        """Return UCCSD VQE total energy including nuclear repulsion."""
        from qiskit.primitives import StatevectorEstimator
        from qiskit_algorithms.minimum_eigensolvers import VQE
        from qiskit_nature.second_q.algorithms import GroundStateEigensolver
        from qiskit_nature.second_q.circuit.library import UCCSD, HartreeFock
        from scipy.optimize import minimize

        maxiter = integer(maxiter, "maxiter")
        if self.problem is None:
            self._setup_problem_and_mapper()
        orbitals = self.problem.num_spatial_orbitals
        particles = self.problem.num_particles
        if orbitals <= max(particles):
            raise ValueError("UCCSD requires virtual orbitals. Choose a larger basis.")
        reference = HartreeFock(orbitals, particles, self.mapper)
        ansatz = UCCSD(orbitals, particles, self.mapper, initial_state=reference)

        def optimizer(fun, x0, jac=None, bounds=None):
            outcome = minimize(
                fun,
                x0,
                jac=jac,
                bounds=bounds,
                method="SLSQP",
                options={"maxiter": maxiter, "ftol": 1e-10},
            )
            if not outcome.success:
                raise RuntimeError(f"VQE optimization failed: {outcome.message}")
            return outcome

        solver = VQE(
            StatevectorEstimator(), ansatz, optimizer, initial_point=np.zeros(ansatz.num_parameters)
        )
        result = GroundStateEigensolver(self.mapper, solver).solve(self.problem)
        energy = float(result.total_energies[0])
        if not np.isfinite(energy):
            raise ArithmeticError("VQE returned a non-finite total energy")
        return {"total_energy_hartree": energy, "raw_qiskit_nature_result": result}
