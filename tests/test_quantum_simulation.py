import json
import subprocess
import sys

import numpy as np
import pytest
from scipy.linalg import expm

from quantum_simulation import (
    calculate_entanglement_entropy,
    cosmic_duality_operator,
    enhanced_hamiltonian,
    normalize_quantum_state,
    partial_trace,
    rbi_operator,
    simulate,
)
from quantum_simulation.cli import main
from quantum_simulation.operators import (
    orbital_hybridization,
    projection_operator,
    spin_orbit_energy,
    spin_orbit_hamiltonian,
)
from quantum_simulation.spectrum import ground_state
from quantum_simulation.wavepacket import simulate_wavepacket
from src.blender_quantum_viz import surface

H = np.array([[1, 0.5j], [-0.5j, -1]])
X = np.array([[0, 1], [1, 0]])


def test_import_does_not_touch_environment_or_load_integrations():
    code = """
import os, sys, logging
import numpy, scipy.linalg
initial = dict(os.environ), list(sys.path), list(logging.root.handlers)
import src
import quantum_simulation
assert initial == (dict(os.environ), sys.path, logging.root.handlers)
assert not {'torch', 'qiskit', 'PyQt5', 'matplotlib', 'bpy'}.intersection(sys.modules)
"""
    result = subprocess.run([sys.executable, "-c", code], capture_output=True, check=True)
    assert not result.stdout and not result.stderr


def test_chi_has_no_effect_even_for_complex_hamiltonian():
    c = cosmic_duality_operator(0.7, H)
    np.testing.assert_allclose(c @ H @ c.conj().T, H, atol=1e-13)
    np.testing.assert_allclose(
        enhanced_hamiltonian(H, 1, chi=0), enhanced_hamiltonian(H, 1, chi=20)
    )


def test_rbi_is_an_operator_with_the_expected_period_and_scale():
    t = np.pi / 4
    drive = rbi_operator(t, 2, 0.3, H)
    np.testing.assert_allclose(drive, 0.6 * X)
    np.testing.assert_allclose(rbi_operator(t + np.pi, 2, 0.3, H), drive)
    np.testing.assert_allclose(drive, drive.conj().T)


def test_unforced_evolution_conserves_energy_and_matches_exact_exponential():
    result = simulate(200, 0.01, H0=H, alpha=0)
    np.testing.assert_allclose(result.states[-1], expm(-2j * H)[:, 0], atol=1e-12)
    np.testing.assert_allclose(result.energies, 1.0, atol=1e-12, rtol=0)
    np.testing.assert_allclose(result.probabilities.sum(axis=1), 1.0, atol=1e-12, rtol=0)


def test_driven_system_matches_commuting_solution_with_second_order_convergence():
    # Integral of alpha * omega * sin(omega t) from 0 to T.
    angle = 0.7 * (1 - np.cos(1.3))
    exact = [np.cos(angle), -1j * np.sin(angle)]
    errors = []
    for count in [20, 40, 80]:
        result = simulate(count, 1 / count, H0=np.zeros((2, 2)), alpha=0.7, omega=1.3)
        errors.append(np.linalg.norm(result.states[-1] - exact))
        np.testing.assert_allclose(result.probabilities.sum(axis=1), 1.0, atol=1e-12, rtol=0)
    np.testing.assert_allclose(np.divide(errors[:-1], errors[1:]), 4.0, rtol=0.002)


def test_energy_is_instantaneous_expectation_not_eigenvalue():
    result = simulate(100, 0.02)
    assert np.ptp(result.energies) > 0.01
    for t, psi, energy, levels in zip(
        result.times, result.states, result.energies, result.levels, strict=True
    ):
        h = enhanced_hamiltonian(np.diag([1, -1]), t)
        assert energy == pytest.approx(np.vdot(psi, h @ psi))
        np.testing.assert_allclose(levels, np.linalg.eigvalsh(h))


@pytest.mark.parametrize(
    "kwargs",
    [
        {"H0": [[0, 1], [0, 0]]},
        {"H0": np.eye(3)},
        {"H0": [[np.inf, 0], [0, 0]]},
        {"initial_state": [1, 1]},
        {"initial_state": [np.nan, 0]},
        {"initial_state": [1]},
        {"dt": 0},
        {"dt": np.nan},
        {"alpha": 1j},
        {"omega": np.inf},
        {"n_steps": -1},
        {"n_steps": 1.5},
        {"n_steps": True},
    ],
)
def test_invalid_input(kwargs):
    with pytest.raises(ValueError):
        simulate(**kwargs)


def test_entanglement_is_distinct_from_basis_uncertainty():
    plus_plus = np.ones(4) / 2
    bell = normalize_quantum_state([1, 0, 0, 1j])
    assert calculate_entanglement_entropy(plus_plus, [1]) == pytest.approx(0, abs=1e-12)
    assert calculate_entanglement_entropy(bell, [0]) == pytest.approx(1.0)
    np.testing.assert_allclose(partial_trace(bell, [0]), np.eye(2) / 2)


def test_multiple_traces_and_qubit_order():
    ket = np.eye(8)[2]  # |010>
    for state in (ket, np.outer(ket, ket)):
        np.testing.assert_array_equal(partial_trace(state, [0, 2]), np.diag([0, 1]))
        np.testing.assert_array_equal(partial_trace(state, [2, 1]), np.diag([1, 0]))
        np.testing.assert_array_equal(partial_trace(state, [0, 1, 2]), [[1]])


@pytest.mark.parametrize(
    ("state", "axes"),
    [
        ([1, 1], [0]),
        ([1, 0], [1]),
        ([1, 0], [0, 0]),
        (np.diag([-1, 2]), [0]),
        (np.eye(2), [0]),
        ([1, 0, 0], []),
        ([1, 0], [-1]),
    ],
)
def test_invalid_subsystems(state, axes):
    with pytest.raises(ValueError):
        partial_trace(state, axes)


def test_packet_norm_and_centroid_follow_oscillator():
    result = simulate_wavepacket(80, 0.0125)
    np.testing.assert_allclose(result.norms, 1.0, atol=1e-12, rtol=0)
    np.testing.assert_allclose(result.mean_x, np.cos(result.times), atol=2e-5)


def test_packet_export_is_derived_from_the_final_complex_state(tmp_path):
    main(
        [
            "--model",
            "packet",
            "--steps",
            "3",
            "--points",
            "16",
            "--output",
            str(tmp_path),
            "--blender",
        ]
    )
    vertices, faces = surface(tmp_path / "density.json")
    assert len(faces) == 15 * 15
    with np.load(tmp_path / "simulation.npz", allow_pickle=False) as saved:
        assert np.iscomplexobj(saved["psi"])
        heights = np.array(vertices)[:, 2].reshape(16, 16)
        np.testing.assert_allclose(heights, 12 * abs(saved["psi"][:, :, 8]) ** 2)


def test_cli_initial_condition_and_invalid_options(tmp_path):
    main(["--steps", "0", "--output", str(tmp_path)])
    with np.load(tmp_path / "simulation.npz", allow_pickle=False) as data:
        np.testing.assert_array_equal(data["states"], [[1, 0]])
    assert json.loads((tmp_path / "parameters.json").read_text())["alpha"] == 0.5
    for args in [
        ["--model", "packet", "--omega", "2"],
        ["--points", "10"],
        ["--dt", "-1"],
        ["--blender"],
    ]:
        with pytest.raises(SystemExit) as exc:
            main([*args, "--output", str(tmp_path)])
        assert exc.value.code == 2


def test_orbital_and_group_helpers():
    assert spin_orbit_energy(1.5, 1, 0.5, 0.1) == pytest.approx(0.05)
    assert spin_orbit_hamiltonian([0, 0, 1], [0, 0, 0.5], 0.1) == pytest.approx(0.05)
    np.testing.assert_array_equal(orbital_hybridization([1, 0], [0, 1], coeffs=[2, -1]), [2, -1])
    with pytest.raises(ValueError):
        orbital_hybridization([1, 0], coeffs=[])
    p = projection_operator([1, -1], 1, lambda g: 1, lambda g: np.diag([1, g]))
    np.testing.assert_array_equal(p, np.diag([1, 0]))


@pytest.mark.parametrize(
    ("potential", "energy"), [("harmonic", 0.5), ("square_well", np.pi**2 / 2)]
)
def test_spectral_convergence(potential, energy):
    coarse = ground_state(potential, 101)
    fine = ground_state(potential, 201)
    assert abs((coarse.energy - energy) / (fine.energy - energy)) == pytest.approx(4.0, rel=0.01)
    np.testing.assert_array_equal(fine.wavefunction[[0, -1]], [0.0, 0.0])


def test_legacy_script_runs_from_outside_checkout(tmp_path):
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    script = root / "src" / "run_quantum_simulation.py"
    subprocess.run([sys.executable, str(script), "--steps", "2"], cwd=tmp_path, check=True)
    with np.load(tmp_path / "results" / "simulation.npz") as run:
        assert run["states"].shape == (3, 2)


def test_extreme_values_cannot_create_nonfinite_output():
    with pytest.raises(ValueError):
        simulate(1, dt=1e308, H0=H * 10, alpha=0)
    with pytest.raises(ValueError):
        simulate_wavepacket(1, dt=1e308)
    for amplitude in (1e-315, 1.5e308):
        psi = normalize_quantum_state([complex(amplitude, amplitude), 0])
        np.testing.assert_allclose(psi, [(1 + 1j) / np.sqrt(2), 0])
