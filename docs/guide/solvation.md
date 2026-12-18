# Implicit solvation

Add `--solvent` to a command to include an implicit solvent:

```bash
mint opt     mol.xyz -c mace_off --solvent water --out-xyz opt.xyz
mint optfreq mol.xyz -c aimnet2  --solvent dmso --thermo-method qrrho
```

MINT adds a GFN2-xTB ALPB correction, the difference between xTB in solvent and in the
gas phase, to the energy, forces and Hessian of any base calculator. It needs
[tblite](../getting-started/installation.md), works for non-periodic systems only, and
accepts tblite's ALPB solvent names.

The correction runs an xTB calculation at every step, so it can dominate the cost of a
fast potential.

## Options

| Option | Use |
|---|---|
| `--solvent-max-iter N` | raise it (for example to 500) if a run fails with "SCF not converged in 250 cycles" |
| `--solvent-accuracy X` | larger values loosen a stubborn SCF; smaller ones tighten it |
| `--solvent-state` | ALPB solution state: `gsolv`, `bar1mol` or `reference` |
| `--solvent-hessian-workers N` | compute the numerical solvation Hessian in N processes |
| `--solvent-no-relax` | leave out the solvent force |

Solvated frequencies need about 12N xTB calculations for N atoms. On a many-core
machine, set `--solvent-hessian-workers`.

`--solvent-no-relax` makes energy and forces inconsistent, so MINT rejects it for jobs
that follow forces (`opt`, `optfreq`, `ts`, `scan`, `neb`). Use it with `mint sp` on a
gas-phase geometry.
