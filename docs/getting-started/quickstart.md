# First calculations

Every command has the same shape: a task, a geometry file and a calculator.

```bash
mint <command> GEOMETRY -c CALCULATOR [-m MODEL] [options]
```

The geometry can be any file ASE reads: `.xyz`, `.pdb`, `.cif`, Gaussian `.com` and
so on. `mint <command> -h` prints every option, and `python -m mint` is equivalent to
`mint`.

## Water, from coordinates to free energy

Save this as `water.xyz`:

```text
3
water
O   0.000   0.000   0.117
H   0.000   0.757  -0.469
H   0.000  -0.757  -0.469
```

Compute a single-point energy and forces. MACE-OFF is a good first choice for neutral
organic molecules:

```bash
mint sp water.xyz -c mace_off -m medium
```

The first run downloads the model. Next, optimise the geometry with tight convergence
and keep both the structure and a text log:

```bash
mint opt water.xyz -c mace_off -m medium --convergence GAU_TIGHT \
         --out-xyz opt.xyz -o opt.log
```

Then compute frequencies and thermochemistry at the optimised geometry. Water has a
rotational symmetry number of 2:

```bash
mint freq opt.xyz -c mace_off -m medium -T 298.15 --symmetry-number 2
```

`mint optfreq` does both steps in one job.

!!! tip "Keep the model the same"
    Frequencies mean something only at a stationary point of the *same* potential.
    Use identical calculator, model, precision and solvent settings for both steps.

## Output files

| Option | Writes |
|---|---|
| `-o`, `--output` | plain-text run log |
| `--out-xyz` | final geometry |
| `--gaussian-log` | a `.log` that GaussView and Multiwfn can open |

## Next steps

- [Choose a calculator](../guide/calculators.md) that suits your elements and charge.
- [Write jobs as YAML files](../guide/input-files.md) to keep them with your results.
- Browse the [command reference](../reference/cli.md).
