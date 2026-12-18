# Crystals and periodic systems

When the input geometry carries periodic boundary conditions (e.g. a `.cif`),
`mint opt` relaxes the cell contents with an ASE backend instead of geomeTRIC.

```bash
mint opt crystal.cif -c mace_off -m small                 # fixed cell, atoms only
mint opt crystal.cif -c mace_off -m small --relax-cell     # + lattice (variable cell)
```

`mint sp` on a cell also reports the lattice parameters, volume, density, space
group (spglib) and the stress tensor with its hydrostatic pressure — the max
force alone cannot tell you a crystal is relaxed, since the lattice can sit under
GPa of stress with vanishing atomic forces.

Variable-cell runs take five further controls:

| Flag | Effect |
|------|--------|
| `--ext-pressure GPA` | Minimize the enthalpy `H = E + pV` — relaxes to where the internal stress balances the applied pressure |
| `--cell-mask XX YY ZZ YZ XZ XY` | Voigt flags, `1` = relax that strain component, `0` = hold. `1 1 0 0 0 0` for a slab; `1 1 1 0 0 0` forbids shear, preserving the cell angles |
| `--constant-volume` | Relax the cell shape at fixed volume |
| `--fix-symmetry` | Constrain the relaxation to the input space group (ASE `FixSymmetry`), with `--symprec` as the tolerance |
| `--stress-tol GPA` | Converged only when the largest residual stress `|σ + pI|` on the cell components being relaxed is at most this (default from `--convergence`: GAU 0.1, GAU_LOOSE 0.5, GAU_TIGHT 0.01, GAU_VERYTIGHT 0.005 GPa) |

**Variable-cell convergence.** The cell is judged by its residual stress in GPa,
`σ + pI` restricted to the active cell degrees of freedom: only the trace with
hydrostatic strain, only the traceless part at constant volume, only the unmasked
Voigt components with `--cell-mask`. The force criterion is tested on the atoms
only. Before this change the cell entered as ASE's filter rows (virial/N) tested
against the force threshold, an effective stress tolerance of fmax / (volume per
atom): about 0.1 GPa for solid argon but about 0.5 GPa at 7.4 Å³/atom, where
forces-only runs stopped at 0.28–0.47 GPa residual stress. With displacement
convergence on (the default) the displacement test was usually the binding one,
so most earlier runs are unaffected; fixed-cell runs are unchanged.

```bash
mint opt crystal.cif -c mace_mp -m small --relax-cell --ext-pressure 10 --fix-symmetry
```

A relaxation that drops out of its input space group is flagged in the log. Both
coordinate engines support `--ext-pressure` and `--fix-symmetry`; `--cell-mask`
and `--constant-volume` are `--coords cart` only (the DLC engine carries the six
strain components in its own delocalized basis, not in ASE's cell filter).

Two coordinate engines are available via `--coords`:

| `--coords` | Engine |
|------------|--------|
| `cart` / `tric` (default) | Cartesian ASE LBFGS (+ `FrechetCellFilter` for `--relax-cell`) |
| `dlc` | Delocalized internal coordinates (Bučko, Hafner & Ángyán, *JCP* **122**, 124508 (2005)) |

The `dlc` engine builds bonds/angles/dihedrals plus inter-fragment inverse-
distance coordinates and an "extended" Wilson B-matrix whose lattice block lets
every atom contribute to the cell parameters, and steps in those coordinates
with a Lindh model Hessian. Variable-cell `dlc` relaxes the atoms at fixed cell
first, then turns on the lattice. Only Cartesian atom freezing (`--freeze-atoms`)
is supported as a constraint for periodic systems.

## Lattice dynamics

Γ-point phonons (`mint freq`) and supercell phonons (`mint phonon`) are covered in
[Frequencies and phonons](frequencies.md#crystals).

## Structure search

`mint goat` also runs on periodic input; see
[Periodic search](conformers.md#periodic-search).
