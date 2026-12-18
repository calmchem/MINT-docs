# Geometry optimisation

```bash
mint opt mol.xyz -c mace_off --convergence GAU_TIGHT --out-xyz opt.xyz -o opt.log
```

Molecules are optimised with geomeTRIC. Input with periodic boundary conditions is
handled by a different engine; see [Crystals](crystals.md).

## Convergence

`--convergence` takes a geomeTRIC preset. These are the limits on the largest force
and displacement:

| Preset | Max force (Hartree/Bohr) | Max displacement (Bohr) |
|---|---|---|
| `GAU_LOOSE` | 2.5e-3 | 1.0e-2 |
| `GAU` (default) | 4.5e-4 | 1.8e-3 |
| `GAU_TIGHT` | 1.5e-5 | 6.0e-5 |
| `GAU_VERYTIGHT` | 2.0e-6 | 6.0e-6 |
| `TURBOMOLE` | 1.0e-3 | 1.0e-3 |
| `INTERFRAG_TIGHT` | 1.0e-5 | 6.0e-4 |
| `NWCHEM_LOOSE` | 4.5e-3 | 5.4e-3 |

Use `GAU_TIGHT` before a frequency calculation on a floppy molecule. Raise
`--maxiter` (default 300) if a run stops before it converges.

## Coordinates

`--coords` selects `tric` (default), `dlc`, `hdlc` or `cart`. If a cluster of many
separate fragments stops making progress in `tric`, try `--coords cart`.

## Constraints

Atom indices are 1-based. All three options can be repeated, and they also work with
`optfreq`, `ts` and `scan`.

```bash
mint opt mol.xyz -c mace_off --freeze 1 2              # fix the 1–2 bond
mint opt mol.xyz -c mace_off --set 1 2 3 4 60.0        # set the dihedral to 60°
mint opt mol.xyz -c mace_off --freeze-atoms 1-150,160  # hold atoms in place
```

| Option | Arguments |
|---|---|
| `--freeze` | 2, 3 or 4 atoms: keep that bond, angle or dihedral at its current value |
| `--set` | the atoms, then the target value (Å or degrees) |
| `--freeze-atoms` | ranges or lists of atoms whose Cartesian positions stay fixed |

Crystals accept only `--freeze-atoms`.

## Optimise, then run frequencies

```bash
mint optfreq mol.xyz -c mace_off --convergence GAU_TIGHT --thermo-method qrrho
```

`optfreq` accepts the options of both `opt` and [`freq`](frequencies.md). Constraints
apply to the optimisation; the frequency step still builds the full Hessian.

## geomeTRIC speed-ups

MINT replaces geomeTRIC's slowest internals (SVD-based matrix inverses,
per-primitive Python loops, TRIC rotation derivatives) with numerically equivalent
batched versions, and caps BLAS threads during geomeTRIC's linear algebra. Steps of
`opt`, `ts`, `scan`, `goat --geometric` and the GOAT uphill kick become about 5x
cheaper on a 136-atom molecule, with the same steps and minima. A self-test turns this
off automatically on an incompatible geomeTRIC.

| Environment variable | Effect |
|---|---|
| `MINT_GEOMETRIC_ACCEL=0` | use stock geomeTRIC |
| `MINT_GEOMETRIC_THREADS=N` | BLAS thread cap; `0` leaves BLAS alone (default `min(4, cores/2)`) |
