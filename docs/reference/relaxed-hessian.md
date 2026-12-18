# Relaxed-environment Hessian

A vibrational analysis of a solute in explicit solvent normally freezes every
solvent atom, which makes the solute too stiff — a real solvent shell *follows*
the solute, and following costs less energy than being dragged rigidly. Letting
the environment relax linearly gives the Schur complement

```text
H_eff = H_xx - H_xs H_ss^-1 H_sx
```

`mint.core.relaxed_hessian` computes this **matrix-free**: no block, no inverse,
and no `3N × 3N` matrix is ever built. Every block product comes from a
full-system Hessian-vector product against a vector that is zero outside one
partition, so the core is independent of the potential — it works with any ASE
calculator via finite differences of forces, and uses native autodiff when the
calculator exposes `get_hvp` (see `mint.calculators.hvp` for JAX/PyTorch
adapters).

```python
from mint.core.hessian_ops import (
    MassWeightedHessianOperator, ProjectedHessianOperator,
    PotentialHessianOperator, atom_dofs, lowest_eigenpairs)
from mint.core.relaxed_hessian import (
    RelaxedEnvironmentHessian, check_environment_stability,
    check_environment_stationarity)

solute_dofs = atom_dofs(range(120))
water_dofs  = atom_dofs(range(120, len(atoms)))

check_environment_stationarity(atoms, potential, water_dofs)   # grad_s E ≈ 0?

H = RelaxedEnvironmentHessian(
    base_operator = PotentialHessianOperator(atoms, potential),
    active_dofs   = solute_dofs,
    relaxed_dofs  = water_dofs,      # anything in neither list stays frozen
)
check_environment_stability(H, k=6)                            # H_ss ≻ 0?

H = MassWeightedHessianOperator(H, atoms[:120].get_masses())
H = ProjectedHessianOperator.translation_rotation(H, atoms[:120], shift='auto')

eigenvalues, modes = lowest_eigenpairs(H, k=10, method='lobpcg')
```

The two checks answer different questions and can disagree: stationarity is
first-order (`grad_s E = 0`, one force call), stability is second-order (`H_ss`
positive definite, an eigensolve). An environment can be exactly stationary and
still sit at a saddle — where "relaxation" slides downhill and `H_eff` can come
out *stiffer* than frozen `H_xx`, which no force check would ever reveal.

The stability verdict has five outcomes (`diag.status`). `certified_stable` means
the full spectrum was diagonalized (the `auto` route up to 1200 DOFs).
`probe_stable` means an iterative solver converged, its eigenpairs passed
independent residual and orthogonality checks, and the *k* lowest Ritz values
cleared the threshold. It is a practical check, not a proof (`certified=False`):
a single-vector Lanczos run can return accurate pairs from the wrong part of the
spectrum. `unstable` means a negative-curvature direction was verified; without
a full spectrum, `n_negative` is only a lower bound. `soft_modes` means a mode
fell within the tolerance. `inconclusive` means the solver did not converge, was
not validated, or certification was required (`require_certification=True`)
and only a partial spectrum was available. An inconclusive result is never
`stable`, and `raise_on_failure=True` rejects it. Above 1200 DOFs,
unpreconditioned LOBPCG often fails to reach `tol=1e-8`. Pass
`preconditioner=jacobi_preconditioner(diag)` rather than trusting the result.

`shift='auto'` parks the projected-out rigid-body modes at 10⁴ cm⁻¹, above every
real vibration, so the eigensolver's lowest modes are the physical ones; pass a
number with `shift_unit='cm-1'` or `'eigenvalue'` to set it yourself.
Inner-solve warm starting is opt-in (`warm_start=True`) because it makes
`matvec` depend on call history, which iterative eigensolvers assume it does
not — use it for sequences of independent solves, not inside a Lanczos/LOBPCG
run.

The Schur complement is the infinitesimal limit of the brute-force recipe
"displace a solute coordinate, freeze the solute, minimize the solvent, read the
solute forces, central-difference" — at one constrained optimization per solute
degree of freedom. It assumes the environment is stationary at the reference
geometry, so relax it first with the solute frozen
(`mint opt --freeze-atoms <solute>`); MINT warns rather than silently optimizing
inside a property evaluation. Runnable example:
[`examples/relaxed_environment_hessian.py`](https://github.com/calmchem/MINT/blob/master/examples/relaxed_environment_hessian.py).
