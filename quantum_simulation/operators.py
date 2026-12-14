"""Algebraic helpers independent of the time evolution models."""

import numpy as np

from .validation import integer, real


def projection_operator(G, d_Gamma, chi_Gamma, R):
    """Project a finite group representation onto an irreducible isotypic component."""
    group = list(G)
    if not group:
        raise ValueError("A group must contain at least the identity")
    d = integer(d_Gamma, "representation dimension")
    terms = np.stack([np.conj(chi_Gamma(g)) * np.asarray(R(g)) for g in group])
    if terms.ndim != 3 or terms.shape[1] != terms.shape[2]:
        raise ValueError("Representation matrices must be square")
    return d / len(group) * terms.sum(axis=0)


def spin_orbit_hamiltonian(L, S, lambda_const):
    """Compute lambda L·S from vectors or operator triples on separate spaces."""
    orbital, spin = np.asarray(L), np.asarray(S)
    strength = real(lambda_const, "lambda_const")
    if orbital.shape == spin.shape == (3,):
        return strength * np.dot(orbital, spin)
    if any(a.ndim != 3 or a.shape[0] != 3 or a.shape[1] != a.shape[2] for a in (orbital, spin)):
        raise ValueError("Expected two vectors or two triples of square matrices")
    return strength * sum(np.kron(a, b) for a, b in zip(orbital, spin, strict=True))


def spin_orbit_energy(j, orbital, s, zeta):
    """Eigenvalue for coupled angular momenta in units with hbar = 1."""
    j, orbital, s = [real(q, "angular momentum") for q in (j, orbital, s)]
    if any(q < 0 or not (2 * q).is_integer() for q in (j, orbital, s)):
        raise ValueError("Expected nonnegative integers or half-integers")
    if not abs(orbital - s) <= j <= orbital + s or not (orbital + s - j).is_integer():
        raise ValueError("Invalid angular momentum coupling")
    return 0.5 * real(zeta, "zeta") * (j * (j + 1) - orbital * (orbital + 1) - s * (s + 1))


def orbital_hybridization(*psi_list, coeffs):
    """Compute an unnormalized linear combination of equal-shape orbitals."""
    weights = np.asarray(coeffs)
    if not psi_list or weights.shape != (len(psi_list),):
        raise ValueError("Expected one coefficient per orbital")
    return np.tensordot(weights, np.stack(psi_list), axes=1)
