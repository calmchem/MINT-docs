# Testing

- **Core runtime** — Python 3.10 or later, NumPy, ASE, and PyYAML. An editable
  install with `pip install -e .` exposes `mint` and `python -m mint`.
- **Model-free development** — use pytest, SciPy (also installed by ASE),
  NetworkX for GOAT topology, geomeTRIC for molecular optimization, and
  spglib for the crystal symmetry tests. The `opt` extra installs geomeTRIC
  and Sella. Include Sella, PyTorch, and JAX to exercise the model-free tests
  that use those backends. Those tests can run on CPU and skip when their
  backend is absent.
- **Optional calculation backends** — install model packages and weights,
  phonopy/seekpath, or tblite only for workflows that need them. Keep
  incompatible calculator stacks in separate environments.

The `mint` and `python -m mint` entry points use the same CLI.
`mint run job.yaml` translates the jobs to the same command handlers.
Use `mint <command> --help` to see the CLI options for a workflow. For a
workflow test, start with the spring calculator and CLI injection in
[tests/conftest.py](https://github.com/calmchem/MINT/blob/master/tests/conftest.py), the
[CLI smoke tests](https://github.com/calmchem/MINT/blob/master/tests/test_cli_end_to_end.py), or the
[periodic spring calculator](https://github.com/calmchem/MINT/blob/master/tests/test_goat_periodic.py). These exercise the
normal entry points without a checkpoint or GPU.

From the repository root, run the model-free suite with:

```bash
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 python -m pytest -ra tests
```

Pytest deselects tests marked `model_checkpoint` by default, even when their
calculator libraries are installed. Run checkpoint tests explicitly in the
appropriate backend environment. These tests may download model weights.

```bash
python -m pytest -m model_checkpoint tests/test_mace_batched.py
```

The same marker applies to AIMNet2, MatterSim, and SevenNet checkpoint tests.
