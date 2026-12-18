# MINT architecture

MINT is one installable Python package (`mint-mlp`, import name `mint`). It is
organised by **computational purpose**: six computational modules sit on top of
a shared infrastructure layer, and a thin CLI / YAML layer drives them.

```text
            mint.cli  ·  mint.input_file  (commands, YAML jobs, orchestration)
                                   │
   ┌──────────┬──────────┬─────────┼──────────┬──────────┬──────────┐
   │  GROW    │  STEM    │  MOSS   │  GOAT    │  THYME   │  SEED    │
   │ mint.grow│ mint.stem│mint.moss│ mint.goat│mint.thyme│ mint.seed│
   └──────────┴──────────┴─────────┴──────────┴──────────┴──────────┘
                                   │
            mint.core  ·  mint.calculators  ·  mint.io   (shared infrastructure)
```

## Computational modules

| Module | Package | Full name | Responsibility |
|---|---|---|---|
| **GROW** | `mint.grow` | **G**eometry **R**elaxation and **O**ptimization **W**orkflows | Local geometry and cell optimization |
| **STEM** | `mint.stem` | **S**earch for **T**ransition states and **E**xploration of **M**inimum-energy paths | NEB, TS refinement, stationary-point verification, relaxed PES scans |
| **MOSS** | `mint.moss` | **MO**lecular **S**imulation and **S**ampling | Molecular dynamics (ASE, TorchSim, PLUMED, i-PI), query-by-committee |
| **GOAT** | `mint.goat` | **G**lobal **O**ptimization **A**lgori**t**hm | Conformer search, periodic structure search, docking |
| **THYME** | `mint.thyme` | **TH**ermod**Y**namics and vibrational **M**od**E** analysis | Harmonic analysis, Γ-point and phonopy phonons, thermochemistry |
| **SEED** | `mint.seed` | **S**olvation **E**nergy **E**valuation and **D**erivatives | Implicit solvation as an additive correction (ALPB) |

Package names are lowercase; output and documentation use the uppercase codes.

### GROW — `mint.grow`

| File | Contents |
|---|---|
| `optimizer.py` | `optimize()` — the single entry point: validates the request, dispatches molecule → `molecular`, crystal (any PBC) → `periodic` |
| `molecular.py` | geomeTRIC engine (TRIC / DLC / HDLC / Cartesian; P-RFO with `transition=True`), per-step logging, `copy_system_state` |
| `periodic.py` | ASE LBFGS, fixed or variable cell (FrechetCellFilter), external pressure, cell masks, constant volume, spglib symmetry; delegates `coord_system='dlc'` to `dlc` |
| `dlc.py` | periodic delocalized internal coordinates (Bučko, Hafner & Ángyán 2005) |
| `constraints.py` | `Freeze`, `FreezeAtoms`, `SetValue`, `ScanCoord`, geomeTRIC constraint text |
| `convergence.py` | named convergence sets and the thresholds the periodic engines derive from them |
| `results.py` | `OptimizationResult` |
| `geometric_accel.py` | numerically equivalent fast paths patched into geomeTRIC |
| `compact_lbfgs.py` | O(m) L-BFGS used by GOAT's ASE relaxations |

### STEM — `mint.stem`

`neb.py` (ASE NEB / climbing image / DyNEB and the geomeTRIC band, linear or
IDPP interpolation), `prfo.py` (`refine_ts`: Sella or geomeTRIC P-RFO, optional
MINT starting Hessian, post-hoc Hessian check), `verify.py`
(`classify_stationary_point`), `scan.py` (`run_scan`). These implementations
are **molecular**, as they were before the restructuring; living in STEM does
not make them periodic.

### MOSS — `mint.moss`

Unchanged internal layout of the former `mint.md`: `driver`, `settings`,
`common`, `ase_engine`, `torchsim_engine`, `torchsim_adapters`, `checkpoint`
(format `mint-md-torchsim-checkpoint/1`, `.npz`, no pickles), `statistics`,
`schedule`, `qbc`, `plumed`, `ipi`. Heavy backends are imported inside engine
functions.

### GOAT — `mint.goat`

Unchanged internal layout of the former `mint.mol.goat` (driver, worker,
uphill, ensemble, topology, molecular and periodic coordinate spaces, docking,
parallel / batched / CUDA walkers, re-scoring, free-energy reweighting).
Workers receive evaluation and relaxation callables, not calculator families.

### THYME — `mint.thyme`

| File | Contents |
|---|---|
| `vibrations.py` | `frequencies()` — molecular harmonic analysis; a periodic input is handed to `gamma` |
| `thermo.py` | ideal-gas RRHO `thermochemistry()`; quasi-RRHO and Truhlar low-frequency entropy formulas (shared with `gamma`) |
| `gamma.py` | `gamma_phonons()`, `crystal_thermochemistry()` (translations projected, no ideal-gas terms) |
| `phonons.py` | `compute_phonons()` with phonopy (lazy import): force constants, DOS, q-mesh thermodynamics, bands |
| `results.py` | `FrequencyResult` and its report |

The module holding `frequencies()` is `vibrations`, not `frequencies`, so
`mint.thyme.frequencies` is unambiguously the function (a same-named submodule
would be shadowed by it, and `import mint.thyme.frequencies as m` would bind the
function). `thermo` is named for the same reason.

### SEED — `mint.seed`

| File | Contents |
|---|---|
| `potential.py` | `wrap_with_solvation()`, `SolvatedPotential` — model-independent composition |
| `models/__init__.py` | `MODELS` registry: each model supplies `require()` and `build(base_calc, solvent, **options)` |
| `models/alpb.py` | `ALPBSolvationCalculator`: GFN2-xTB ALPB (solv − gas) via tblite; analytical-gradient forces; numerical, optionally process-parallel Hessian; non-periodic only |

## Shared infrastructure

| Package | Contents |
|---|---|
| `mint.core` | `hessian` (Cartesian Hessians, projection, normal modes), `hessian_ops` (matrix-free operators), `relaxed_hessian`, `linear_solvers`, `symmetry`, `units`, `validation`, `logging` (MINTLogger, module banners), `_telemetry`, `cell` (periodic cell utilities), `runtime` (OpenMP preload, allocated CPU count, worker thread pinning) |
| `mint.calculators` | calculator registry and adapters (MACE, AIMNet2, SevenNet, MatterSim, xTB, …), HVP adapters, offline loading, `fingerprint` (model weight hash) |
| `mint.io` | Gaussian-format log writer |

## Dependency direction

```text
CLI / YAML  ──>  computational modules  ──>  shared infrastructure

STEM ──> GROW, THYME          GOAT ──> GROW, THYME
GROW, STEM, MOSS, GOAT, THYME, SEED ──> core
```

* GROW and THYME never import STEM; nothing in `core`, `calculators` or `io`
  imports a computational module.
* SEED is composed with the base potential at the calculator-assembly boundary
  (`mint.cli.common._load_potential`, or your own script). GROW, STEM, MOSS,
  GOAT and THYME consume the resulting potential like any other and contain no
  solvation branches.
* `tests/test_architecture.py` enforces these rules on the import graph.

Back-references removed by the restructuring: the periodic optimizer imported
`OptimizationResult` / `FreezeAtoms` from the molecular optimizer (now shared
`grow.results` / `grow.constraints`); the Γ-point code imported the molecular
frequency module (now shared `thyme.results` / `thyme.thermo`); GOAT imported
private helpers of the solvation module (now `core.runtime`); the calculator
layer imported the MD checkpoint module for the weight hash (now
`calculators.fingerprint`).

## Canonical imports

```python
from mint.grow import optimize, relax_periodic, FreezeAtoms, OptimizationResult
from mint.stem import run_neb, refine_ts, run_scan, classify_stationary_point
from mint.moss import MDSettings, run_ase_md
from mint.goat import goat_search, dock_search, GoatParams
from mint.thyme import frequencies, thermochemistry, gamma_phonons, compute_phonons
from mint.seed import wrap_with_solvation, SolvatedPotential
from mint.calculators.registry import load_calculator
```

## Calculator integration

Workflows take a *potential*: an object with a `.calculator` (an ASE
calculator) or a bare ASE calculator. A new MLP family is added in
`mint.calculators` (a loader module plus a registry entry); optional
capabilities — analytical Hessian (`get_hessian`), HVP (`get_hvp`), batched
evaluation, stress — are discovered by the code that uses them. No
computational module needs to change.

## Solvation integration

A new implicit-solvation model is a module under `mint/seed/models/` plus one
`MODELS` entry. Its `build()` returns an ASE calculator computing base +
correction (energy, forces, and `get_hessian(atoms)` if it can). It must not
advertise properties it does not provide (stress, analytical Hessian, HVP,
batched evaluation). `wrap_with_solvation(base, solvent, model=...)` then works
in every workflow and from `--solvent` without touching GROW, STEM, MOSS, GOAT
or THYME. (The CLI currently exposes ALPB only.)

## Module identification in output

`MINTLogger.module_banner(code)` prints a spaced-letter banner once per stage;
`MINTLogger.workflow_plan(stages)` lists the modules of a composite or solvated
job. Only the CLI calls them, at stage boundaries — never library code, so
there is no banner per calculator evaluation or inner optimization. They go to
stdout and the `-o` text log, never to the Gaussian-format log; `--quiet`
suppresses them.

## Compatibility policy

Every pre-restructuring import path keeps working, with no deprecation warning:

| Legacy path | Canonical module | Mechanism |
|---|---|---|
| `mint.md`, `mint.md.*` | `mint.moss`, `mint.moss.*` | alias |
| `mint.mol.goat`, `.*` | `mint.goat`, `.*` | alias |
| `mint.mol.opt`, `mint.mol.opt.{optimizer,geometric_accel,compact_lbfgs}` | `mint.grow`, `mint.grow.*` | alias |
| `mint.mol.ts`, `mint.mol.ts.{prfo,verify}` | `mint.stem`, `mint.stem.*` | alias |
| `mint.mol.neb`, `mint.mol.scan` | `mint.stem.neb`, `mint.stem.scan` | alias |
| `mint.mol.freq` | `mint.thyme.vibrations` | alias |
| `mint.crystal.relax`, `.dlc` | `mint.grow.periodic`, `mint.grow.dlc` | alias |
| `mint.crystal.cell` | `mint.core.cell` | alias |
| `mint.crystal.gamma`, `.phonons` | `mint.thyme.gamma`, `mint.thyme.phonons` | alias |
| `mint.mol`, `mint.crystal` | — | namespace packages (re-exports) |
| `mint.calculators.solvation` | `mint.seed.*`, `mint.core.runtime` | re-export shim |
| `mint.cli` (module) | `mint.cli` (package) | re-exports + assignment forwarding |

**Aliases** (`mint/_compat.py`) are a lazy `sys.meta_path` hook: the legacy
name is bound to the *same module object* as the canonical one. Monkeypatching,
module globals, pickling (classes keep their canonical `__module__`; a pickle
naming a legacy path still resolves) and spawn workers therefore behave exactly
as for the canonical path. Names that moved out of a module during the split
(e.g. `Freeze` from the optimizer, `FrequencyResult` from the frequency module)
are re-exported by that module.

**The solvation shim** is a separate module (its contents went to two places),
so rebinding a name *on it* does not reach the code — patch the canonical
module. **`mint.cli`** forwards assignments of its historical helper names to
the owning submodule, so `monkeypatch.setattr(mint.cli, '_load_potential', f)`
still takes effect.

Compatibility layers contain no scientific code and are not to be removed
without a deprecation cycle.

## Extending MINT

* **New method in an existing module** — add a file to that package and export
  it from the package `__init__`; depend only on lower layers (and, for STEM /
  GOAT, on GROW / THYME).
* **New CLI command** — a `_cmd_*` function in the matching `mint/cli/<module>.py`
  (call shared helpers as `common.<name>`), its arguments in
  `mint/cli/parser.py`, and a `run:` mapping in `mint/input_file.py`. Announce
  stages with `common._announce` and `log.module_banner`.
* **New calculator** — see *Calculator integration*.
* **New solvation model** — see *Solvation integration*.
