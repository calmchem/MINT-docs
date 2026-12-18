# Python API

Every workflow takes an ASE `Atoms` object and a *potential*: a calculator loaded by
MINT, or any ASE calculator.

```python
from ase.io import read
from mint.calculators.registry import load_calculator
from mint.grow import optimize
from mint.thyme import frequencies

atoms = read('mol.xyz')
potential = load_calculator('mace_off', model='medium')

opt = optimize(atoms, potential, convergence='GAU_TIGHT')
print(opt.converged, opt.energy)            # energy in eV

res = frequencies(opt.atoms, potential, temperature=298.15)
print(res.wavenumbers)                      # cm⁻¹, imaginary modes are negative
print(res.thermo['G'])                     # Gibbs energy in Hartree
```

Library calls print nothing unless you pass a logger as `log=`.

## Main entry points

| Import | Purpose | Command |
|---|---|---|
| `mint.calculators.registry.load_calculator` | load a potential by name | `-c` |
| `mint.grow.optimize` | optimise a molecule or crystal | `opt` |
| `mint.stem.refine_ts` | refine a transition state | `ts` |
| `mint.stem.run_neb` | nudged elastic band | `neb` |
| `mint.stem.run_scan` | relaxed scan | `scan` |
| `mint.thyme.frequencies` | frequencies and thermochemistry | `freq` |
| `mint.thyme.compute_phonons` | supercell phonons | `phonon` |
| `mint.goat.goat_search`, `dock_search` | conformer search, docking | `goat`, `dock` |
| `mint.moss.MDSettings`, `run_ase_md` | molecular dynamics | `md` |
| `mint.seed.wrap_with_solvation` | add implicit solvent | `--solvent` |

Their docstrings describe every parameter: `help(mint.grow.optimize)`.

## Constraints

```python
from mint.grow import optimize, FreezeAtoms
from mint.grow.constraints import Freeze, SetValue
```

Pass a list of these as `constraints=` to `optimize`.

## Conformer search

```python
from mint.goat import goat_search, GoatParams

ensemble = goat_search(atoms, potential, params=GoatParams(n_workers=4))
best = ensemble.lowest()
```

## Solvation

```python
from mint.seed import wrap_with_solvation

solvated = wrap_with_solvation(potential, 'water')
optimize(atoms, solvated)
```

## Matrix-free Hessians

For a solute in explicit solvent, see
[Relaxed-environment Hessian](relaxed-hessian.md).

## Older import paths

`mint.mol.*`, `mint.crystal.*`, `mint.md.*` and `mint.calculators.solvation` still
work and resolve to the current modules. See
[Compatibility policy](../architecture.md#compatibility-policy).
