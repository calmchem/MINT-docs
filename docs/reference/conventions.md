# Numerical conventions

What MINT means by "converged", "verified" and "linear", and the limits of each
numerical approximation.

!!! note "Results from before December 2026"
    These definitions were corrected in December 2026 and change some results or result
    fields. Each has regression tests.

## Linear molecules

*Scope:* `mint freq`, thermochemistry, TS checks.

A molecule is
linear when its smallest/largest principal moment ratio is below `1e-6`
(`mint.core.hessian.rigid_body_geometry`), the same test everywhere. Before,
any off-axis noise (1e-6 Å was enough) made CO₂ "nonlinear": 6 projected modes,
one real bend lost, rotational entropy wrong. CO₂ with 1e-3 Å noise now gives
4 modes, S = 53.04 cal/(mol K) (was 30–44).

## Inner linear solves

*Scope:* relaxed Hessian, `mint.core.linear_solvers`.

`converged` now means the *true* residual `‖b − Ax‖ ≤ tol‖b‖` was verified.
SciPy's MINRES stops on a backward-error test that can leave `‖r‖/‖b‖` near
`cond × tol`. The backend's own verdict is kept in `backend_converged`,
`backend_info`. MINRES now refines the residual (≤ 10 passes within the iteration
budget). Cost: CG +1 operator product per solve; MINRES about 2× at cond 1e2,
3× at 1e4 and 4× at 1e5. Systems beyond about cond 1e6 are reported unconverged
(strict mode raises) instead of passing silently.

## NEB

*Scope:* `mint neb`.

The geomeTRIC backend takes its spring in kcal/mol/Å²; MINT
passed the eV/Å² value unconverted (a spring 23× too weak). It is now converted
once at the backend boundary; the ASE backend is unchanged. `NEBResult.converged`
now means *backend converged AND MINT's criterion met*: max per-atom NEB force
(`neb_fmax`) ≤ fmax. geomeTRIC tests per-image RMS gradients, which a few
high-force atoms can pass. New fields: `backend_converged`, `neb_fmax`,
`neb_frms`, `criterion_met`, `climbing_image`.

## TS verification

*Scope:* `mint ts`.

`TSResult.converged` is the optimizer's verdict
only. `ts_status` ∈ {`verified`, `unverified`, `not_converged`, `wrong_order`,
`inconclusive`}; only `verified` (needs `--check-hessian`) certifies the saddle
order. `mint.stem.verify` classifies the modes:

* imaginary below −20 cm⁻¹ count toward the saddle order;
* soft imaginary modes within 20 cm⁻¹ make the result inconclusive;
* rigid-body curvature in the unprojected Hessian above 20 cm⁻¹ means the point
    is not stationary.

`n_imaginary` keeps its old meaning (every negative eigenvalue).

## GOAT free-energy reweighting

*Scope:* `mint goat --free-energy`.

Each conformer gets
its own rotational symmetry number σ (`mint.core.symmetry`, proper rotations
only, stored on `Conformer.symmetry_number`). This adds `+RT ln σ` to its G, so
a C₂ conformer sits 0.41 kcal/mol above an otherwise identical C₁ one. Before,
σ = 1 was applied to all, and the docs had the sign backwards.
`--free-energy-symmetry-number` forces one σ for every conformer. No enantiomer
factor is added: mirror-image conformers are separate ensemble entries.

## `check_hvp`

`check_hvp` requires `forces=` and compares `H d` against
`−∂F/∂d` by central differences along random directions. Without a force
reference it returns `ok=False` (`verified=False`): symmetry and linearity
cannot detect a negated or rescaled Hessian.

## Finite-difference HVP step

*Scope:* `PotentialHessianOperator(mode='fd')`, δ = 0.01 Å, unchanged.

The operator is exactly odd and degree-1 homogeneous,
but not additive or symmetric at O(δ²). On a 20-atom Morse cluster, at
δ = 0.01 Å:

* matvec relative error is 2e-4;
* eigenvalue error is about 1e-3 eV/Å²;
* Lanczos produces spurious near-zero Ritz values about −5e-4 eV/Å².

δ = 1e-3 Å is about 100× more accurate for noise-free float64 forces, but with
1e-5 eV/Å force noise (float32 MLPs) δ = 0.01 Å is optimal. Use δ ≈ 1e-3 Å only
for analytic float64 models, and treat |eigenvalues| below about 1e-3 eV/Å² as
sign-indeterminate.

## Relaxed-Hessian frequencies

The static Schur complement is the
zero-frequency limit of `K(ω²) = H_xx − H_xs (H_ss − ω² M_s)⁻¹ H_sx`.

* It is exact for stability (inertia additivity).
* It is an approximation for frequencies, valid when the coupled environment
    modes are faster than the solute mode, which is a timescale and coupling
    condition, not a mass ratio.
* See the `mint.core.relaxed_hessian` docstring.
