import numpy as np
import pytest

from quantum_simulation.chemistry import ElectronicStructureSolver


def test_requires_geometry():
    with pytest.raises(ValueError):
        ElectronicStructureSolver("  ")


def test_h2_against_independent_full_ci():
    pytest.importorskip("qiskit_nature")
    pytest.importorskip("pyscf")
    from pyscf import fci, gto, scf

    geometry = "H 0 0 0; H 0 0 0.735"
    molecule = gto.M(atom=geometry, basis="sto3g", unit="Angstrom", verbose=0)
    hf = scf.RHF(molecule).run()
    reference, _ = fci.FCI(hf).kernel()
    solver = ElectronicStructureSolver(geometry)
    energy = solver.calculate_ground_state_energy()["total_energy_hartree"]
    assert energy == pytest.approx(reference, abs=1e-6)
    assert reference - 1e-8 <= energy < hf.e_tot
    h = solver.mapper.map(solver.problem.hamiltonian.second_q_op()).to_matrix()
    np.testing.assert_allclose(h, h.conj().T, atol=1e-12)
    with pytest.raises(RuntimeError, match="optimization failed"):
        solver.calculate_ground_state_energy(maxiter=1)
