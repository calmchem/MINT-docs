# MINT: MLP Integration Toolkit

MINT runs everyday computational-chemistry jobs with machine-learned interatomic
potentials: geometry optimisation, transition states, reaction paths, conformer
search, molecular dynamics, frequencies and phonons. One command line and one Python
API work with every supported potential (MACE, AIMNet2, SevenNet, MatterSim, xTB and
others).

```bash
mint opt  mol.xyz -c mace_off --out-xyz opt.xyz   # optimise
mint freq opt.xyz -c mace_off                     # frequencies
```

[Install MINT](getting-started/installation.md){ .md-button .md-button--primary }
[Run a first calculation](getting-started/quickstart.md){ .md-button }

## What do you want to do?

| Task | Command | Guide |
|---|---|---|
| Energy and forces of a structure | `mint sp` | [First calculations](getting-started/quickstart.md) |
| Optimise a molecule | `mint opt` | [Geometry optimisation](guide/optimization.md) |
| Relax a crystal, with or without its cell | `mint opt` | [Crystals](guide/crystals.md) |
| Frequencies and free energies | `mint freq`, `mint optfreq` | [Frequencies and phonons](guide/frequencies.md) |
| Phonon DOS and band structure | `mint phonon` | [Frequencies and phonons](guide/frequencies.md#supercell-phonons) |
| Find a transition state | `mint ts`, `mint neb` | [Transition states and paths](guide/transition-states.md) |
| Scan a bond, angle or dihedral | `mint scan` | [Transition states and paths](guide/transition-states.md#relaxed-scans) |
| Find conformers, dock a ligand | `mint goat`, `mint dock` | [Conformer search and docking](guide/conformers.md) |
| Molecular dynamics | `mint md`, `mint ipi-client` | [Molecular dynamics](guide/md.md) |
| Add an implicit solvent | `--solvent NAME` | [Implicit solvation](guide/solvation.md) |
| Write a job as a file | `mint run job.yaml` | [YAML input files](guide/input-files.md) |

## Modules

The run log names the module behind each stage. You never need these names on the
command line; they are the Python package names.

| Module | Package | Purpose |
|---|---|---|
| **GROW**: **G**eometry **R**elaxation and **O**ptimization **W**orkflows | `mint.grow` | local geometry and cell optimisation |
| **STEM**: **S**earch for **T**ransition states and **E**xploration of **M**inimum-energy paths | `mint.stem` | NEB, TS refinement, verification, relaxed scans |
| **MOSS**: **MO**lecular **S**imulation and **S**ampling | `mint.moss` | molecular dynamics, i-PI client, query-by-committee |
| **GOAT**: **G**lobal **O**ptimization **A**lgori**t**hm | `mint.goat` | conformer and structure search, docking |
| **THYME**: **TH**ermod**Y**namics and vibrational **M**od**E** analysis | `mint.thyme` | frequencies, phonons, thermochemistry |
| **SEED**: **S**olvation **E**nergy **E**valuation and **D**erivatives | `mint.seed` | implicit solvation |

See [Architecture](architecture.md) for how they fit together.
