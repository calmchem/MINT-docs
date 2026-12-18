# Transition states and paths

Use `mint ts` when you have a good guess of the saddle point, `mint neb` when you have
only the reactant and product, and `mint scan` to build a guess by driving a
coordinate. All three are for molecules, not crystals.

## Refine a guess

```bash
mint ts guess.xyz -c mace_off --check-hessian --out-xyz ts.xyz
```

The default optimiser is Sella; `--optimizer geometric` uses geomeTRIC's P-RFO. Both
start from a Hessian computed by MINT (`--hessian-method auto`), analytical when the
calculator provides one. Avoid `--hessian-method none` for floppy or multi-fragment
systems: the cheap model Hessian can fail to lock onto the reactive mode.

### Check that it is a transition state

An optimiser that converges has found a stationary point, not necessarily a saddle of
the right order. Pass `--check-hessian` and read the status:

| Status | Meaning |
|---|---|
| `verified` | converged, and the Hessian has the requested number of imaginary modes |
| `unverified` | no Hessian check was run |
| `not_converged` | the optimiser did not converge |
| `wrong_order` | converged to a minimum or to a saddle of another order |
| `inconclusive` | soft imaginary modes leave the order open |

The thresholds are in [Numerical conventions](../reference/conventions.md#ts-verification).
Also animate the imaginary mode (write `--gaussian-log` and open it in GaussView) to
confirm that it follows your reaction.

## Nudged elastic band

```bash
mint neb reactant.xyz product.xyz -c mace_off --images 11 \
         --out-traj band.xyz --out-ts ts.xyz
```

Both endpoints must be optimised with the same calculator and list their atoms in the
same order. `--images` counts the endpoints. The path starts from an IDPP
interpolation, a climbing image moves towards the saddle, and the highest image is
then refined as in `mint ts`.

| Option | Use |
|---|---|
| `--backend ase` | ASE band optimiser instead of geomeTRIC; needed for `--dyneb`, `--optimizer` and `--all-paths` |
| `--fmax` | band convergence in eV/Å (default 0.05) |
| `--no-refine` | stop after the band |
| `--refine-unconverged` | refine even if the band did not converge (skipped by default) |

## Relaxed scans

Give 2, 3 or 4 atoms, then start, stop and the number of steps. This stretches the 1–2
bond from 1.0 to 2.0 Å in 20 steps, which gives 21 points:

```bash
mint scan mol.xyz -c mace_off --scan 1 2 1.0 2.0 20 --out-traj scan.xyz
```

Angles and dihedrals are in degrees. Everything else relaxes at each point. The
highest point of a bond scan is often a usable guess for `mint ts`.
