# Installation

MINT needs Python 3.10 or later. Install it from a clone of the repository:

```bash
git clone https://github.com/calmchem/MINT.git
cd MINT
pip install -e '.[opt,mace]'
mint calculators          # check that it runs
```

`pip install -e .` alone installs the core (NumPy, ASE, PyYAML). Extras add the rest:

| Extra | Adds | Needed for |
|---|---|---|
| `opt` | geomeTRIC, Sella | `opt`, `ts`, `neb`, `scan`, `goat` |
| `phonons` | phonopy, seekpath | `mint phonon` |
| `mace` | mace-torch | MACE models |
| `aimnet2` | AIMNet2, from GitHub | AIMNet2 models |
| `sevennet` | sevenn | SevenNet models |
| `so3lr` | SO3LR, from GitHub | SO3LR (own environment, see below) |

Other optional packages, installed separately:

- **tblite** for implicit solvation and the xTB calculators: `pip install tblite` or
  `conda install -c conda-forge tblite-python`.
- **spglib** for crystal symmetry.
- **TorchSim, PLUMED, i-PI** for the matching [molecular dynamics](../guide/md.md)
  features. They are imported only when requested.

## Use separate environments for conflicting models

Some potentials cannot share an environment:

| Model | Conflict |
|---|---|
| SevenNet and MACE | SevenNet needs e3nn 0.5 or later, MACE needs e3nn 0.4.4 |
| MatterSim | conflicts with a MACE environment on NumPy and e3nn versions; `mattersim` 1.2.5 has been used alongside MACE 0.3.16 in the `mint-ts` environment |
| SO3LR | needs Python 3.12 or later and `jax==0.5.3` |
| FeNNix-Bio1 | needs its own JAX environment; weights are downloaded separately |
| UBio-MolFM | needs its own Python 3.12 / torch 2.8 environment |

Install MINT into each environment you use. For SO3LR, install the pinned packages
directly rather than through the extra:

```bash
pip install "jax[cuda12]==0.5.3"
pip install git+https://github.com/general-molecular-simulations/so3lr.git
```

The exact environments used to validate molecular dynamics are listed in
[`benchmarks/md_validation/envs`](https://github.com/calmchem/MINT/tree/master/benchmarks/md_validation/envs).
