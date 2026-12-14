# Methods and validation

## Reproducing a run

Install the [package](../README.md) and run commands from the root of the checkout.
The integration tests use computed reference values wherever possible. The checks below
cover specific initial states and parameter ranges. Passing them does not establish
experimental accuracy.

| Model | Calculation | Independent check |
| --- | --- | --- |
| Two levels | Midpoint exponential, ℏ = 1 | Static matrix exponential, constant energy without drive, analytic commuting drive and second-order convergence |
| 3D packet | Strang splitting of kinetic and potential energy | Integrated density and the displaced oscillator trajectory ⟨x⟩ = x₀ cos t |
| Infinite well | Dirichlet finite differences on [0, 1] | Lowest continuum energy π²/2 |
| Harmonic oscillator | Same stencil on [−8, 8] with V = x²/2 | Lowest infinite-domain energy 1/2, subject to truncation and grid errors |
| H₂ | Noiseless UCCSD VQE with Hartree–Fock initialization | Separate PySCF full configuration interaction calculation at 0.735 Å in STO-3G |
| Bipartite entropy | Eigenvalues of the reduced density matrix | One bit for a Bell pair and zero for a product of superpositions |

## Two levels

```python
import numpy as np
from quantum_simulation import simulate

result = simulate(n_steps=500, dt=0.02, H0=np.diag([1, -1]),
                  initial_state=(1, 0), omega=1.0, alpha=0.5)
print(result.states.shape, result.energies[-1])
```

Row zero is the initial condition. The two complex amplitudes give probabilities
through their squared moduli. The `levels` array contains sorted instantaneous
eigenvalues. The `energies` array contains the expectation in the evolving state.
A time-dependent drive can exchange energy with the system. No step renormalizes
the state. See [the drive derivation](russell_principles.md).

## Three-dimensional packet and Blender

The trap has unit mass and angular frequency. A displaced Gaussian evolves under
H = (p² + r²)/2 on the periodic cube [−8, 8)³. Each step applies half a potential
step, a full kinetic step in Fourier space and the other half potential step.
Resolve the packet on the grid and keep it away from the periodic boundary.
Refine the grid and time step separately when interpreting results.

```bash
quantum-sim --model packet --points 48 --displacement 1 --steps 100 --blender --output results/packet
blender --background --factory-startup --python-exit-code 1 --python src/blender_quantum_viz.py -- results/packet/density.json results/packet/slice.png
```

The archive stores the shared coordinate axis, final complex field `psi` in x,y,z
order, times, integrated probabilities `norms` and `mean_x`. Keeping only the
final field avoids storing a full volume per time step. The JSON export contains
real |ψ|² values. Blender renders the plane nearest z = 0 with height 12 times
the density. That vertical scale is a display choice.

## Measurement and noise

```python
from qiskit import QuantumCircuit
from qiskit.quantum_info import SparsePauliOp
from qiskit_aer import AerSimulator
from quantum_simulation.mitigation import ErrorMitigator

circuit = QuantumCircuit(2)
circuit.h(0)
circuit.cx(0, 1)
mitigator = ErrorMitigator(AerSimulator(seed_simulator=7))
value, standard_error = mitigator.apply_zero_noise_extrapolation(
    circuit, SparsePauliOp("ZZ"), shots=4096
)
print(value, standard_error)
```

The noiseless Bell circuit has ZZ expectation +1. Whole-circuit folds at factors
1, 3 and 5 insert inverse pairs. The extrapolation fits a line to the expectations
and estimates its intercept at factor zero. Folding preserves the ideal operation.
Actual noise need not grow linearly with gate count. Results can be biased or
outside the physical spectrum. The standard error propagates independent shot
variance only. It cannot bound total error.

Use bound gate circuits with optional terminal measurements. Measurements are
replaced by one register in qubit order. Only diagonal observables are supported
(up to 16 qubits). Readout calibration is separate. Call `calibrate_measurement(n)`
before `correct_measurement_errors(counts)`. The latter solves a nonnegative fit
and returns floating weights with the same total. Full calibration needs 2ⁿ
circuits and is capped at eight qubits. Recalibrate when the backend changes.

## State conventions and migration

- Use `quantum_simulation` as the installed package. The checkout retains selected
  `src.*` imports for earlier examples. Run those entry points with `python -m`.
- `run_russell_simulation` returns a two-level `Trajectory`. Use
  `quantum_simulation.wavepacket.simulate_wavepacket` for the spatial field.
  Neither path fabricates additional observables or launches external programs.
- `calculate_entanglement_entropy(psi, traced_systems)` accepts a normalized pure
  qubit vector and explicit subsystem indices. Index zero is the leftmost tensor
  factor. A histogram over position or basis outcomes alone cannot establish
  entanglement. Mixed inputs are supported by `partial_trace` only.
- The desktop viewer uses Qt and Matplotlib. Timeline playback displays actual
  samples. The old OpenCL, shader and LuxCore paths have been retired. Use the
  Blender export for a spatial surface. The optional Qt buffer returns a copy of
  the nearest stored sample and returns `None` outside the recorded interval.
- The chemistry example treats neutral singlets and can become expensive as the
  number of orbitals grows. VQE is variational and can converge to a local minimum.
  The H₂ check applies only to the geometry and finite basis shown above.

The [research proposal](theoretical_framework/enhanced_framework.md) and
[historical integration plans](proposals/integration_plan.md) describe ideas
outside the implemented models.
