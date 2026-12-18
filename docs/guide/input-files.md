# YAML input files

A YAML file holds a whole job, so you can archive it next to its output. Run it with:

```bash
mint run job.yaml        # or just: mint job.yaml
```

```yaml
run: optfreq

calculator:
  name: aimnet2
  solvent: water

geometry:
  file: molecule.xyz
  charge: 0
  mult: 1

opt:
  convergence: GAU_TIGHT

freq:
  thermo_method: qrrho

output:
  log: run.log
  gaussian_log: job.log
```

## How keys map to options

The file is translated into ordinary command-line options, so both share the same
meanings and defaults. A key is the long option name with underscores:
`thermo_method: qrrho` is `--thermo-method qrrho`. A key the job does not accept is an
error, which catches typos.

| Section | Contents |
|---|---|
| `run` | the command: `sp`, `opt`, `optfreq`, `freq`, `ts`, `scan`, `phonon`, `goat`, `md` or `ipi-client` |
| `calculator` | `name`, `model`, `device`, `dtype`, `solvent`, `args`, … |
| `geometry` | `file` (or inline `xyz: \|`), `charge`, `mult`, `index` |
| `output` | `log`, `gaussian_log`, `title` |
| `constraints` | `freeze`, `set`, `freeze_atoms` |
| `opt`, `freq`, `ts`, `scan`, `phonon`, `goat`, `md`, `ipi` | options of that command; `optfreq` reads both `opt` and `freq` |

`mint neb` needs two geometries and `mint dock` has no YAML form; run both from the
command line.

## Constraints

```yaml
constraints:
  freeze:
    - {type: dihedral, atoms: [1, 2, 3, 4]}
  set:
    - {atoms: [1, 2, 3, 4], value: 60.0}
  freeze_atoms: "1-150,160"
```

## Chaining jobs

Use a `jobs:` list instead of `run:`. Sections outside the list are shared by every
step. A step without its own geometry starts from the structure the previous `opt`,
`optfreq`, `ts`, `scan` or `md` step produced.

```yaml
calculator: {name: mace_off, model: medium}
geometry:   {file: mol.xyz}
jobs:
  - run: opt
    opt: {convergence: GAU_TIGHT}
  - run: freq                        # uses the optimised geometry
    freq: {thermo_method: qrrho}
```

## Examples

The repository has runnable files to copy from:

- [`goat_conformer_search.yaml`](https://github.com/calmchem/MINT/blob/master/examples/goat_conformer_search.yaml)
- [`optfreq_aimnet2_solvent_truhlar.yaml`](https://github.com/calmchem/MINT/blob/master/examples/optfreq_aimnet2_solvent_truhlar.yaml)
- [`all_options_reference.yaml`](https://github.com/calmchem/MINT/blob/master/examples/all_options_reference.yaml),
  an annotated list of keys. The [command reference](../reference/cli.md) is the
  authoritative one.
