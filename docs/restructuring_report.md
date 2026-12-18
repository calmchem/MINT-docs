# MINT module restructuring report

Branch `restructure-modules`, from `master` at `8afe4d0`. The work is split
into one commit per phase and has not been pushed or merged.

| Commit | Phase |
|---|---|
| `0f9d82e` | 1 — MOSS: `mint.md` → `mint.moss` |
| `fd9ccdb` | 2 — GOAT: `mint.mol.goat` → `mint.goat` |
| `3ba1d9d` | 3 — GROW: molecular + periodic optimization → `mint.grow` |
| `9dabc5b` | 4 — THYME: vibrations, phonons, thermochemistry → `mint.thyme` |
| `9f71ec8` | 5 — STEM: NEB, TS, verification, scans → `mint.stem` |
| `2556ab4` | 6 — SEED (`mint.seed`) and shared runtime (`mint.core.runtime`) |
| `42cff92` | 7 — `mint/cli.py` → `mint/cli/` package; module banners; docs; tests |
| `c13e38d` | 8 — `python -m mint.cli` restored; lighter compat hook |
| (last commit) | 8 — this report |

---

## A. Executive summary

**What was implemented.** MINT is now organised by computational purpose
instead of by system type. There are six computational packages: GROW
(`mint.grow`), STEM (`mint.stem`), MOSS (`mint.moss`), GOAT (`mint.goat`),
THYME (`mint.thyme`) and SEED (`mint.seed`). They sit on the shared
infrastructure `mint.core`, `mint.calculators` and `mint.io`. The 2,500-line
`mint/cli.py` is now a `mint/cli/` package with one handler module per
computational module. The CLI announces each stage with a module banner on
human-readable output only. Every old import path still works and resolves to
the same module object.

**Science unchanged.** The scientific code was moved, not rewritten.
* An AST comparison (ignoring docstrings and import statements) shows that 39
  of the 46 moved files are code-identical.
* Five of the other seven were split into several files: the CLI, the
  molecular optimizer, the periodic optimizer, the frequency module and the MD
  checkpoint module (which lost `model_fingerprint`). The remaining two,
  `thyme/gamma.py` and `moss/settings.py`, differ only by one error message
  each (§E.5).
* Across the whole package, the only runtime string constants that changed are
  those three error messages. The ALPB label is now built from the model name
  but produces the same text.
* A scripted API harness compares 139 result arrays from the old and new trees
  (energies, positions, forces, Hessians, frequencies, thermochemistry,
  trajectories, evaluation counts). 138 are bitwise identical. The one that
  differs also differs between two runs of the old tree (pre-existing
  nondeterminism; see D.4).
* 19 CLI cases give the same exit codes and byte-identical Gaussian logs, XYZ
  files and MD logs (§D.5).

**Why the architecture is better.**
* *One place per method.* Molecular and periodic optimization now share one
  dispatcher (`mint.grow.optimize`), and molecular and Γ-point vibrations share
  one result type and one set of entropy formulas (`mint.thyme`). Before, the
  periodic code reached *into* the molecular modules for these.
* *Clean layers.* Infrastructure no longer imports workflows: the calculator
  layer used to import the MD checkpoint module, and GOAT used to import
  private helpers of the solvation module. A test now enforces the dependency
  direction (`tests/test_architecture.py`).
* *Solvation is a composable layer.* SEED is composed at the
  calculator-assembly boundary and has a model registry. A new solvation model
  needs no change to GROW, STEM, MOSS, GOAT or THYME.
* *A navigable CLI.* Command handlers are grouped by computational module, with
  shared helpers in `mint.cli.common`.

**Important deviations from the proposed structure** (rationale in §C and §E):
1. `mint/thyme/vibrations.py` and `mint/thyme/thermo.py` replace the proposed
   `frequencies.py` / `thermochemistry.py`. A submodule named like the function
   its package exports gets shadowed by that function, so
   `import mint.thyme.frequencies as m` would bind the function.
2. `mint/cli/entry.py` replaces `main.py` for the same reason (`mint.cli.main`
   is the console-script entry point). `mint/cli/outputs.py` was added for the
   output-path validation.
3. GROW is split only where code was shared: the dispatcher (`optimizer.py`),
   engines (`molecular.py`, `periodic.py`, `dlc.py`), and shared `constraints`,
   `convergence` and `results`. No further sub-packages (e.g. `grow/molecular/`)
   were created.
4. STEM's NEB, TS and scan implementations remain **molecular-only**, exactly as
   before. Moving them did not make them periodic, and the docs say so.
5. Three error messages that named the old module paths now name the new ones
   (§E.5).

---

## B. Before/after architecture

### B.1 Original package tree (`8afe4d0`)

```text
mint/
├── __init__.py  __main__.py  cli.py (2,511 lines)  input_file.py
├── core/         hessian, hessian_ops, relaxed_hessian, linear_solvers,
│                 symmetry, units, validation, logging, _telemetry
├── calculators/  registry, mace, aimnet2, sevennet, mattersim, xtb, so3lr,
│                 fennix, ubio_molfm, hvp, offline, solvation (ALPB + runtime helpers)
├── io/           gaussian
├── mol/
│   ├── freq.py   (harmonic analysis + thermochemistry + entropy formulas + result)
│   ├── neb.py  scan.py
│   ├── opt/      optimizer (constraints, convergence sets, result, geomeTRIC
│   │             engine, periodic dispatch), geometric_accel, compact_lbfgs
│   ├── ts/       prfo, verify
│   └── goat/     19 modules
├── crystal/      relax, dlc, cell, gamma, phonons
└── md/           13 modules
```

### B.2 Final package tree

```text
mint/
├── __init__.py  __main__.py  input_file.py  _compat.py (legacy aliases)
├── cli/          __init__ (re-exports + forwarding), __main__, entry, parser,
│                 common, outputs, sp, grow, stem, thyme, moss, goat, workflows
├── grow/         optimizer (dispatcher), molecular, periodic, dlc, constraints,
│                 convergence, results, geometric_accel, compact_lbfgs
├── stem/         neb, prfo, verify, scan
├── moss/         driver, settings, common, ase_engine, torchsim_engine,
│                 torchsim_adapters, checkpoint, statistics, schedule, qbc, plumed, ipi
├── goat/         19 modules (unchanged internal layout)
├── thyme/        vibrations, thermo, gamma, phonons, results
├── seed/         potential, models/{__init__ (registry), alpb}
├── core/         … + cell (from crystal/), runtime (from calculators/solvation)
├── calculators/  … + fingerprint (from md/checkpoint); solvation = re-export shim
├── io/           gaussian
├── mol/          __init__ only: legacy namespace
└── crystal/      __init__ only: legacy namespace (re-exports)
```

The package grew from 33,906 to 34,966 lines of Python (+3%). The increase is
compatibility code, the CLI package scaffolding, banners and docstrings; no
implementation is duplicated.

### B.3 Module responsibilities

| Module | Responsibility | CLI |
|---|---|---|
| GROW | local geometry and cell optimization, molecular (geomeTRIC) and periodic (ASE LBFGS / FrechetCellFilter, periodic DLC) | `opt`, `optfreq` (opt stage) |
| STEM | NEB (ASE, geomeTRIC), TS refinement (Sella, geomeTRIC P-RFO), stationary-point verification, relaxed scans | `ts`, `neb`, `scan` |
| MOSS | MD (ASE, TorchSim), PLUMED, i-PI client, query-by-committee, schedules, statistics, restart | `md`, `ipi-client` |
| GOAT | global optimization: conformer and periodic search, docking, parallel/batched/CUDA walkers, free-energy reweighting | `goat`, `dock` |
| THYME | harmonic analysis, Γ-point phonons, phonopy, RRHO / quasi-RRHO / Truhlar thermochemistry | `freq`, `phonon`, `optfreq` (freq stage) |
| SEED | implicit solvation correction (GFN2-xTB ALPB, solv − gas) composed onto any potential | `--solvent` |

### B.4 Dependency graph (enforced by `tests/test_architecture.py`)

```text
              cli, input_file
                    │
 ┌──────┬──────┬────┴─┬──────┬───────┬──────┐
 STEM   GOAT   GROW   MOSS   THYME   SEED
  │ \   / │     │      │      │       │
  │  GROW │     │      │      │       │
  │ THYME─┘     │      │      │       │
  └─────────────┴──────┴──────┴───────┘
                    │
          core, calculators, io
```

Permitted cross-module edges: STEM → GROW, THYME and GOAT → GROW, THYME.
GROW, THYME, MOSS and SEED import no other computational module.
Infrastructure imports none. No computational module other than SEED imports
SEED. Lazy, function-level imports are checked too. A mutation check confirmed
the test catches a forbidden edge and an infrastructure → workflow edge.

Back-edges removed:

| Before | After |
|---|---|
| `crystal.relax` imported `OptimizationResult`, `FreezeAtoms` from `mol.opt.optimizer` | both in `grow.results` / `grow.constraints` |
| `crystal.gamma` imported the result type and entropy helpers from `mol.freq` | `thyme.results`, `thyme.thermo` |
| `mol.goat.{batched,parallel}` imported private helpers of `calculators.solvation` | `core.runtime` |
| `calculators.offline` imported `md.checkpoint` (weight hash) | `calculators.fingerprint` |
| `mol.opt.optimizer` and `crystal.relax` imported each other (lazily) | one-way: `grow.optimizer` → `grow.periodic` → `grow.convergence` |

---

## C. File migration inventory

"Alias" means the old dotted path resolves, through `mint/_compat.py`, to the
*same* module object as the new one.

| Old path | New path | Reason | Compatibility |
|---|---|---|---|
| `mint/md/*` (13 files) | `mint/moss/*` | MOSS | alias `mint.md` (package and submodules) |
| `mint/mol/goat/*` (19 files) | `mint/goat/*` | GOAT is top-level | alias `mint.mol.goat` |
| `mint/mol/opt/optimizer.py` | `mint/grow/optimizer.py` (dispatcher `optimize`), `molecular.py` (geomeTRIC engine), `constraints.py`, `convergence.py`, `results.py` | GROW; the shared types no longer live inside the molecular engine | alias `mint.mol.opt.optimizer` → `mint.grow.optimizer`, which re-exports every moved name |
| `mint/mol/opt/__init__.py` | `mint/grow/__init__.py` | GROW | alias `mint.mol.opt` |
| `mint/mol/opt/geometric_accel.py`, `compact_lbfgs.py` | `mint/grow/` | GROW | alias |
| `mint/crystal/relax.py` | `mint/grow/periodic.py` | periodic optimization is GROW | alias `mint.crystal.relax`; convergence names re-exported |
| `mint/crystal/dlc.py` | `mint/grow/dlc.py` | GROW | alias |
| `mint/crystal/cell.py` | `mint/core/cell.py` | generic cell utilities (used by GROW and GOAT) | alias |
| `mint/mol/freq.py` | `mint/thyme/vibrations.py` (`frequencies`), `thermo.py` (thermochemistry, entropy formulas, constants), `results.py` (`FrequencyResult`) | THYME; Γ-point code shares thermo/results | alias `mint.mol.freq` → `mint.thyme.vibrations`, which re-exports the moved names |
| `mint/crystal/gamma.py`, `phonons.py` | `mint/thyme/` | THYME | alias |
| `mint/mol/ts/{prfo,verify}.py`, `mint/mol/ts/__init__.py` | `mint/stem/` | STEM | alias `mint.mol.ts` → `mint.stem` |
| `mint/mol/neb.py`, `scan.py` | `mint/stem/` | STEM | alias |
| `mint/calculators/solvation.py` (ALPB) | `mint/seed/models/alpb.py` (calculator + parallel Hessian workers), `mint/seed/potential.py` (`wrap_with_solvation`, `SolvatedPotential`), `mint/seed/models/__init__.py` (registry) | SEED | re-export shim at the old path |
| `calculators/solvation.py` (OpenMP preload, CPU count, worker threads) | `mint/core/runtime.py` | runtime helpers used by SEED and GOAT | shim re-exports under the old private names |
| `md/checkpoint.py::model_fingerprint` | `calculators/fingerprint.py` | infrastructure must not import MOSS | re-exported from `moss.checkpoint` |
| `mint/cli.py` | `mint/cli/` (13 modules) | readability; handlers grouped by module | `mint.cli` re-exports every name, forwards assignments to the owner; `mint/cli/__main__.py` keeps `python -m mint.cli` |
| `mint/mol/__init__.py`, `mint/crystal/__init__.py` | kept | legacy namespaces | `mint.crystal` re-exports `relax_periodic`, `gamma_phonons`, `compute_phonons` |
| — | `mint/_compat.py` | alias finder | — |
| — | `mint/core/logging.py` (+`MINT_MODULES`, `module_banner`, `workflow_plan`) | module identification | additive |
| — | `docs/architecture.md`, this report | documentation | — |
| `tests/*`, `benchmarks/*`, README | imports and paths updated to canonical names | — | the legacy-path suite in `tests/test_compat_imports.py` keeps the old names covered |

---

## D. Validation report

Environment: WSL2 (Linux 6.6), 8 logical CPUs, 6 GB RAM, NVIDIA RTX 4050
Laptop GPU. Python 3.12 micromamba envs: `mint-ts` (primary: MACE, AIMNet2,
MatterSim, xTB/tblite, TorchSim, PLUMED, i-PI, geomeTRIC, Sella, phonopy,
e3nn 0.4.4), `mint-ts-7net` (SevenNet, e3nn 0.6), `mint-ts-polar`
(PolarMACE), `mace`.

### D.1 Baseline (`8afe4d0`, run from a `git archive` copy)

| Suite | Command | Result |
|---|---|---|
| default (model-free) | `pytest tests` (deselects `model_checkpoint`) | **921 passed, 1 skipped**, 115 deselected, 455 s |
| model checkpoints | `pytest -m model_checkpoint tests` | **74 passed, 41 skipped**, 0 failed, 2,839 s |

Skips: 1 + 16 SevenNet cases (sevenn needs e3nn ≥ 0.5; environment
`mint-ts-7net`) and 24 PolarMACE cases (`graph_longrange` missing; environment
`mint-ts-polar`). Both environments were then run separately (D.2).

### D.2 Final (restructured tree)

| Suite | Result |
|---|---|
| default (model-free), after phase 7 (before the new tests) | **921 passed, 1 skipped**, 517 s (the one skip is the same SevenNet case) |
| default, final tree incl. new tests | **1074 passed, 1 skipped**, 329 s (921 original + 153 new; same single SevenNet skip) |
| model checkpoints (`mint-ts`) | **74 passed, 41 skipped**, 0 failed, 2,759 s; skip list identical to baseline |
| SevenNet (`mint-ts-7net`, `-m model_checkpoint -k sevenn`) | **17 passed** in both trees (baseline 17 passed) — the 17 cases skipped in `mint-ts` |
| PolarMACE (`mint-ts-polar`, `-m model_checkpoint -k polar`) | baseline **24 passed** (74 min). New tree: **not completed** — stopped at the user's request after 3 of 24 had passed (≈75 min on this machine). See D.8 |

Per-phase targeted runs (all passed): MOSS + offline 141 passed / 1 skipped;
GOAT 243; GROW 465; THYME 202; STEM 105; SEED / runtime / GOAT parallel /
batched / validation 66; CLI after the split 183. No test failed at any point
in the baseline or after any phase, so there are **no pre-existing failures to
report**.

### D.3 Newly added tests

| File | Tests | Covers |
|---|---|---|
| `tests/test_compat_imports.py` | 37 | every alias resolves to the same module object with the canonical `__spec__`; `import legacy.path as m` binds a module; moved names re-exported; solvation shim; canonical API; monkeypatch through a legacy path reaches the dispatcher; pickles keep canonical names and legacy-named pickles load; legacy paths resolve in spawn workers; `mint.cli` assignment forwarding; console-script entry point; `python -m mint` and `python -m mint.cli`; model fingerprint and one molecular optimization pinned to values computed from the pre-restructuring tree |
| `tests/test_architecture.py` | 108 | dependency direction per module (module-level and lazy imports), no workflow imports SEED, no module-level import cycles, importing every package loads no optional backend (torch, jax, phonopy, sella, geomeTRIC, tblite, MLP packages), CPU-affinity snapshot precedes all imports in `mint/__init__.py` |
| `tests/test_module_banners.py` | 8 | banner and plan format, `verbose=False` suppression, CLI banners reach stdout but never the Gaussian log (opt, optfreq, freq, sp), `--quiet`, one banner per stage (a 5-point scan prints STEM once) |

### D.4 Scientific equivalence (API level)

`equiv_api.py` runs each workflow through its **legacy** import path with fixed
inputs and seeds, in the old and the new tree, and compares 139 arrays with
`np.array_equal`. Runs: after phases 3, 4, 5, 6 and on the final tree.

| Area | Cases | Result |
|---|---|---|
| single point | EMT, GFN2-xTB | bitwise |
| molecular opt | plain, constrained; positions, energies, step and evaluation counts | bitwise |
| periodic opt | fixed cell, variable cell, external pressure, constant volume; DLC fixed and variable cell | bitwise |
| frequencies | harmonic, quasi-RRHO, Truhlar; frequencies, modes, thermochemistry | bitwise |
| phonons | Γ-point, phonopy (force constants, DOS, thermal properties) | bitwise |
| NEB | ASE and geomeTRIC backends | bitwise |
| TS | geomeTRIC P-RFO, Sella | bitwise |
| scan | relaxed distance scan | bitwise |
| MD | NVE, Langevin, Bussi (positions, velocities, energies) | bitwise |
| GOAT | xTB butane, seed 11 (ensemble energies, geometries, evaluation count) | bitwise |
| ALPB | serial energy/forces/Hessian, 2-worker Hessian, no-relax | bitwise **except** `alpb.workers2.hessian` |

`alpb.workers2.hessian` differs by up to 3×10⁻³ eV/Å² between trees. It also
differs between two runs of the *old* tree (`base_api` vs `base_api2`) by a
similar amount (≈5×10⁻³). The cause is pre-existing nondeterminism in the
process-parallel ALPB Hessian: work goes to workers through `imap_unordered`,
and each worker's tblite SCF warm-starts from whatever geometry it last
computed. The serial Hessian is bitwise identical. See F.

### D.5 CLI equivalence

19 command lines (`calculators`, `sp`, `opt`, `opt --freeze-atoms`, `optfreq`,
`freq`, `ts`, `neb` on NH₃ inversion, `scan`, `goat`, `md`, `opt --solvent water`,
`run` YAML, `run` YAML short form, `--help`, and the error paths: bad YAML, no
calculator, missing file, non-converging NEB) were run with the old and new
trees, in the `mint-ts` env with GFN2-xTB / EMT. The comparison normalises only
timestamps and wall times. Two runs of the old tree were compared first, to
find run-to-run noise.

* Exit codes: identical (0 ×15, 1 ×3, 2 ×1).
* Gaussian-format logs, XYZ outputs, trajectories, MD logs: **byte-identical**.
* stdout and `-o` text logs: the **only** differences are added banner and
  plan lines.

`-c mace_off -m small --solvent water opt` was run in the `mace` env (torch +
tblite OpenMP stack) twice per tree. All four final geometries agree exactly
(max |Δx| = 0). The logs differ only in the sign of zero (`-0.000000` vs
`0.000000`), which also varies between two runs of the old tree. The OpenMP
preload ordering is intact.

### D.6 Performance

**Import time** (both trees on the same Linux filesystem, `.pyc` precompiled,
median of 15 runs, two rounds):

| Command | before (ms) | after (ms) |
|---|---|---|
| `import mint` | 32–34 | 33–34 |
| `import mint.cli` | 41–43 | 42–43 |
| `import mint.mol.opt.optimizer` (via alias) | 133–137 | 140–141 |
| `import mint.mol.goat` (via alias) | 143–146 | 147 |
| `import mint.md.driver` (via alias) | 48–49 | 47–49 |

The alias hook adds a few ms when a legacy path is used, and nothing
measurable otherwise. (Running from the Windows-mounted checkout is about 5×
slower for both trees: a 9p filesystem cost, not MINT's.)

**Workflow time** (`equiv_api.py` sections, both trees on the same filesystem,
idle machine, min of 2 runs, seconds):

| Workflow | before | after | ratio |
|---|---|---|---|
| single point | 0.019 | 0.018 | 0.95 |
| molecular opt | 0.378 | 0.376 | 0.99 |
| periodic opt | 0.968 | 0.918 | 0.95 |
| periodic DLC | 0.391 | 0.370 | 0.95 |
| frequencies | 0.061 | 0.062 | 1.02 |
| phonons | 0.298 | 0.294 | 0.99 |
| NEB | 4.210 | 4.260 | 1.01 |
| TS | 2.589 | 2.581 | 1.00 |
| scan | 0.269 | 0.159 | 0.59 |
| MD | 0.317 | 0.321 | 1.01 |
| GOAT | 2.158 | 2.137 | 0.99 |
| ALPB | 0.649 | 0.628 | 0.97 |
| **total** | **12.31** | **12.13** | **0.99** |

Every workflow lies within ±5%, which is timing noise, except `scan`: a
0.2-second run whose results and evaluation counts are bitwise identical, so
the gap reflects warm-up order, not the code. No performance regression.

No algorithmic change was made, and evaluation counts are identical (D.4), so
runtime differences can only come from import and dispatch overhead.

### D.7 Packaging

A wheel built from HEAD (`pip wheel --no-build-isolation`) contains every new
package (`mint/{grow,stem,moss,goat,thyme,seed,seed/models,cli}`) and no
`mint/cli.py`. Imported from the extracted wheel (not the editable checkout),
legacy aliases resolve to the canonical modules and `mint.cli.main(['calculators'])`
returns 0. The console-script target `mint.cli:main` is unchanged.

### D.8 Unavailable or unvalidated

| Area | Status | How to validate |
|---|---|---|
| Model checkpoints that download weights not cached here | covered only as far as the test suite exercises them | `pytest -m model_checkpoint tests` per backend env |
| FeNNix, SO3LR, UBio-MolFM calculators | no environment with these backends was used; their loader files are unchanged by the restructuring | run `mint sp mol.xyz -c <name>` in that backend's environment |
| Multi-GPU GOAT (`--gpu-devices` with >1 GPU) | one GPU available | `mint goat … --goat-parallel --gpu-devices 0,1` on a multi-GPU node |
| Eagle/SLURM cluster runs | not run (no cluster access in this session) | run the existing cluster job scripts on the branch |
| PolarMACE checkpoint tests on the new tree | stopped after 3/24 passed (time constraint); baseline passed 24/24. The MOSS code these exercise is code-identical to the original (AST check, §A), and the same adapters pass under MACE/AIMNet2/MatterSim/SevenNet | `cd MINT && micromamba run -n mint-ts-polar python -m pytest tests -m model_checkpoint -k polar` (~75 min on an RTX 4050 laptop) |
| i-PI with a live server, PLUMED-driven production MD | covered by the test suite's client and PLUMED tests only | an i-PI server session against `mint ipi-client` |

---

## E. Compatibility report

### E.1 Preserved public interfaces

All public functions and classes keep their names, signatures and defaults:
`optimize`, `relax_periodic`, `relax_dlc`, `frequencies`, `thermochemistry`,
`gamma_phonons`, `crystal_thermochemistry`, `compute_phonons`, `run_neb`,
`refine_ts`, `run_scan`, `classify_stationary_point`, the MD settings and
engines, `goat_search`, `dock_search`, `wrap_with_solvation`,
`SolvatedPotential`, `ALPBSolvationCalculator`, `MINTLogger`, calculator
loading, and all result types. The only signature change is additive:
`wrap_with_solvation(..., model='alpb')` and `SolvatedPotential(..., model='alpb')`
gained an optional keyword whose default reproduces the old behaviour.

### E.2 Legacy import support

Every pre-restructuring module path imports (table in
`docs/architecture.md`). Alias paths are the same module object, so the
following behave exactly as for the canonical path:
* module globals and `monkeypatch.setattr` on either name;
* `isinstance` and identity checks;
* pickles, both written and read: classes report their canonical `__module__`,
  and a pickle naming a legacy path still loads;
* `spawn` workers;
* `importlib.reload`, because the canonical `__spec__` is restored.

Names that moved to a sibling module during a split are re-exported. There
are no deprecation warnings.

Limits:
* `mint.calculators.solvation` is a re-export module, not an alias, because
  its contents went to two places. Reading from it works; *rebinding* a name on
  it does not affect the code (patch `mint.seed.models.alpb` or
  `mint.core.runtime`).
* `mint.cli` forwards assignments to the historical helper and handler names.
  Other new module attributes must be patched on their submodule.

### E.3 CLI and YAML compatibility

* Commands, aliases, flags, defaults, exit codes and output paths are
  unchanged. The command list is asserted in a test.
* The CLI is still flat (`mint opt`, never `mint grow opt`).
* `mint run job.yaml` maps jobs to the same handlers.
* Gaussian-format output is byte-identical (D.5).
* Human-readable output gains one module banner per stage, plus a workflow
  plan for composite or solvated jobs. `--quiet` suppresses both.
* `python -m mint` and `python -m mint.cli` both work.

### E.4 Checkpoint compatibility

* The MD checkpoint (`mint-md-torchsim-checkpoint/1`) is a `.npz` holding
  arrays plus JSON metadata, with no pickles and no module paths. Its format
  string is unchanged. A checkpoint written by the old tree loads in the new
  one.
* The model fingerprint used to validate offline and committee models is
  pinned to its pre-restructuring value by a test.
* No other MINT output embeds module paths.

### E.5 Unavoidable or deliberate incompatibilities

| Change | Impact |
|---|---|
| Three error messages now name canonical paths: `gamma_phonons` on a molecule (`use mint.thyme.frequencies`), `thermochemistry` on a Γ-point result (`mint.thyme.gamma.crystal_thermochemistry`), a temperature schedule with an unsupported thermostat (`see mint.moss.schedule`) | message text only; old paths still work |
| `logging.getLogger` names follow the modules (e.g. `mint.seed.models.alpb`, `mint.core.runtime`, `mint.grow.molecular`) | a user filtering by an old logger name must update it |
| `mint.cli` is a package: `mint/cli.py` no longer exists as a file | `python path/to/mint/cli.py` no longer works; `python -m mint.cli` and `mint` do |
| `core.runtime` (OpenMP preload) is imported where `calculators.solvation` used to be | lighter (no numpy/ase); preload still precedes torch (verified in the `mace` env, D.5) |

---

## F. Remaining technical debt

Effort: S < 1 day, M 1–3 days, L > 3 days.

| # | Issue | Arch. importance | Scientific risk | Effort | Priority |
|---|---|---|---|---|---|
| F1 | **INTERFRAG_TIGHT gradient-max mismatch** *(pre-existing)*: `grow/convergence.py` gives gmax 1.0×10⁻⁵ Hartree/Bohr for the periodic engines, while geomeTRIC and the `io/gaussian.py` threshold table use 1.5×10⁻⁵. The table's comment says it was copied from geomeTRIC, so 1.0×10⁻⁵ looks like a transcription slip (it is the gRMS value). Periodic `--convergence INTERFRAG_TIGHT` is therefore ~1.5× stricter than the molecular path and than the Gaussian-log threshold table. Not changed here (science freeze). | low | **medium** (inconsistent convergence between paths; the logged threshold disagrees with the one applied) | S | **high** |
| F2 | **Parallel ALPB Hessian nondeterminism** *(pre-existing)*: run-to-run differences of ~10⁻³ eV/Å² from `imap_unordered` plus tblite warm starts. Could be fixed by deterministic chunking and a cold start per displacement, or a sorted reduction. | low | medium (irreproducible low frequencies at the 0.1 cm⁻¹ level) | S–M | high |
| F3 | **240 `.pyc` files tracked in git** under `tests/__pycache__` *(pre-existing)*. They dirty every test run, and the working tree also has `.gitignore` deleted (left untouched: unrelated user change). | medium | none | S | medium |
| F4 | `mint/goat/` keeps its 19-module flat layout (driver, walkers, coordinate spaces, docking, parallel back-ends together). A sub-package split (search / coordinates / execution) would make it easier to navigate; not done, to keep GOAT a pure move. | low | none | M | low |
| F5 | STEM is molecular-only (NEB, TS, scan). Periodic NEB and TS would be a scientific extension, not a refactor. | medium | — | L | low (feature) |
| F6 | `mint.cli.common` holds ~20 helpers. Some (`_load_potential`, `_validate_system`) are effectively a public "job assembly" API that scripts re-implement. Candidate: promote to `mint.core.job` or similar with a stable name. | medium | none | M | low |
| F7 | The compat layers (`_compat`, `mol/`, `crystal/`, solvation shim, `mint.cli` forwarding) need a deprecation policy before any removal: warn for one release, then drop. | low | none | S | low |
| F8 | `mint/core/hessian.py` docstring title underline is longer than the title *(pre-existing, cosmetic)*. | none | none | S | low |
| F9 | Line endings are mixed: `core/logging.py` and `core/units.py` are CRLF, everything else LF. Preserved as-is here; a `.gitattributes` would stop accidental normalisation. | low | none | S | low |

---

## G. Future SEED integration (MLSolv)

**What exists now.** SEED contains exactly one model: GFN2-xTB ALPB (solv − gas)
via tblite. No other solvation method was implemented, and there is no
placeholder model.

**Integration boundary.** A model is a module under `mint/seed/models/` plus
one entry in `mint/seed/models/__init__.py`:

```python
SolvationModel(
    name='mlsolv',
    require=lambda: ...,      # raise ImportError with an install hint if the backend is missing
    build=lambda base_calc, solvent, **options: ...,   # -> ASE calculator: base + correction
)
```

`wrap_with_solvation(potential, solvent, model='mlsolv', **options)` then
returns a `SolvatedPotential`. Its calculator family becomes `<base>+mlsolv` and
its label `<base> + <method>/MLSOLV(<solvent>)`. It is consumed by GROW, STEM,
MOSS, GOAT and THYME like any potential, with no edit to any of them.

**Contract the MLSolv calculator must meet:**
* `get_potential_energy` / `get_forces` return base + correction in eV and eV/Å.
* `get_hessian(atoms)` only if a Hessian (analytical or numerical) is provided.
  THYME and STEM use it when present and fall back to finite differences
  otherwise.
* It must not advertise properties it lacks (stress, HVP, batched evaluation),
  so periodic cell relaxation, matrix-free Hessians and GOAT batching are
  refused rather than silently wrong. Non-periodic only unless the model
  supports cells.
* Charge and spin come from `atoms.info` as for the base calculator.
* Process-parallel work should use `mint.core.runtime.worker_thread_environment`
  for thread pinning.

**Remaining CLI work (not done here).** `--solvent` currently implies ALPB.
Exposing MLSolv needs a `--solvation-model {alpb,mlsolv}` flag in
`mint/cli/parser.py`, passed through `common._load_potential`, plus a YAML key
in `mint/input_file.py`. The `_announce` plan line already prints the model
name.

**What to validate on integration.**
* Energy and force agreement with MLSolv's reference implementation.
* A finite-difference check of the forces and Hessian.
* That `optfreq --solvent` with the new model leaves GROW and THYME code
  untouched (the architecture test enforces that no workflow imports SEED).
