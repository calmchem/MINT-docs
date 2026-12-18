# Conformer search and docking

`mint goat` searches for the global minimum and the low-energy conformers around it.
It climbs out of each minimum along a random direction, relaxes to the next one, and
keeps an energy-sorted ensemble without duplicates. It implements the GOAT algorithm
of B. de Souza, *Angew. Chem. Int. Ed.* **2025**, 64, e202500393.

```bash
mint goat mol.xyz -c mace_off --seed 42 \
          --out-ensemble conformers.xyz --out-xyz best.xyz
```

The log lists relative energies and Boltzmann populations.

## Control the search

| Option | Effect |
|---|---|
| `--walkers` | independent walks per global cycle (default 4) |
| `--min-cycles`, `--max-cycles` | global cycles (default 3 and 10) |
| `--macro-patience` | cycles in a row without progress before stopping (default 1) |
| `--ewin` | energy window in kcal/mol (default 3) |
| `--rmsd-thresh` | heavy-atom RMSD in Å below which two conformers are the same (default 0.125) |
| `--seed` | random seed |

A search is stochastic. For results you will publish, repeat it with different seeds
and raise `--max-cycles` and `--macro-patience` until the low-energy ensemble stops
changing. `--entropy` keeps sampling until the conformational entropy converges.

For speed, see [GOAT performance](goat-performance.md).

## Rank by free energy

```bash
mint goat mol.xyz -c mace_off --free-energy --free-energy-window 6
```

This runs one frequency calculation per conformer within the window and ranks by Gibbs
free energy, with the qRRHO treatment by default. Each conformer gets its own
[symmetry number](../reference/conventions.md#goat-free-energy-reweighting).

## Macrocycles and cis/trans bonds

Rings of 8 or more atoms are sampled with crankshaft moves. Lower
`--ring-pucker-min-size` to 5 to sample smaller rings such as proline too.

To study one isomer at a time, hold its amide bonds:

```bash
mint goat peptide.xyz -c mace_off --freeze-amide-bonds --freeze-amide-scope xpro
```

| Option | Holds |
|---|---|
| `--freeze-amide-bonds` | every amide C–N bond at its input value |
| `--freeze-amide-scope xpro` | only amides whose nitrogen is in a five-membered ring |
| `--freeze-dihedral I J K L` | one dihedral |

!!! warning "`--freeze-dihedral` counts from 0"
    Constraints elsewhere in MINT use 1-based indices.

## Reactions and clusters

`--explore` lets bonds break and form freely, `--react` looks for reaction products
(write them with `--out-products`), and `--cluster` handles atomic clusters. The first
two need a method that can break bonds, such as `gfn2xtb`.

## Periodic search

A periodic input switches on crystal mode automatically. Add `--variable-cell` to let
the cell change, and `--external-pressure` (GPa) to search at pressure:

```bash
mint goat crystal.cif -c mace_mp --variable-cell --external-pressure 1.0
```

Periodic searches run their walkers one at a time.

## Docking

`mint dock` moves a flexible ligand inside a frozen receptor. Both must be in one
geometry file, with the ligand selected by 1-based indices:

```bash
mint dock complex.pdb -c mace_off --ligand 2500-2560 --pocket-radius 8 \
          --out-ensemble poses.xyz --out-xyz best.xyz
```

`--pocket-radius` restrains the ligand centre to a sphere, around its starting
position unless you give `--pocket-center X Y Z`. Poses are merged by ligand
heavy-atom RMSD (`--dock-rmsd`, default 1 Å).
