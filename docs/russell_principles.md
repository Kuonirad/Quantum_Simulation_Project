# What the Russell-inspired operators compute

The original names record the motivation for the model. Its dynamics follow the
ordinary Schrödinger equation in units with ℏ = 1.

For Hermitian H₀ and real χ, the function `cosmic_duality_operator` returns

```math
C = \exp(i\chi H_0).
```

χ has inverse-energy units so the exponent is dimensionless. Each power of H₀
commutes with H₀, hence the exponential does too. Unitarity then gives

```math
C H_0 C^\dagger = H_0 C C^\dagger = H_0.
```

The identity holds for the entire matrix. It rules out any observable dependence
on χ in this construction. The legacy `enhanced_hamiltonian` accepts χ for
compatibility and evaluates the simplified expression directly.

```math
H(t) = H_0 + \alpha\omega\sin(\omega t)
\begin{pmatrix}0&1\\1&0\end{pmatrix}.
```

The second term is `rbi_operator`, a prescribed transverse drive. Its coupling α
is dimensionless. With H₀ = diag(1, −1), the levels are
±√(1 + [αω sin(ωt)]²). A scalar times the identity would shift both equally
and leave the energy gap unchanged.

For a check, set H₀ = 0 and begin in |0⟩. The Hamiltonian then commutes with itself
at different times. Integrating the drive gives θ(t) = α[1 − cos(ωt)].
The exact amplitudes are (cos θ, −i sin θ). The [numerical test](../tests/test_quantum_simulation.py)
compares both complex amplitudes and the convergence rate against that result.
