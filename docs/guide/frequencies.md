# Frequencies and phonons

## Molecules

```bash
mint freq opt.xyz -c mace_off -T 298.15
```

This gives harmonic frequencies and ideal-gas thermochemistry. Start from a geometry
optimised with the same calculator settings, ideally to `GAU_TIGHT`.

| Option | Use |
|---|---|
| `-T`, `--pressure` | temperature in K, pressure in Pa (default 298.15 K, 101325 Pa) |
| `--symmetry-number` | rotational symmetry number (default 1) |
| `--mult`, `--spin` | electronic entropy; `--spin` is S, not 2S+1, and defaults to (mult − 1)/2 |
| `--hessian-method` | `auto` uses the analytical Hessian when the model has one |
| `--invert-imag` | treat imaginary modes below this many cm⁻¹ as real; changes ZPE, U and H too |

### Low-frequency modes

The harmonic entropy diverges as a frequency approaches zero, so soft torsions can
dominate a free energy. `--thermo-method` selects the treatment:

| Method | Treatment |
|---|---|
| `harmonic` (default) | plain rigid rotor, harmonic oscillator |
| `qrrho` | Grimme's interpolation towards a free-rotor entropy |
| `truhlar` | raises low modes to the cutoff |

Both corrections change only the entropy, and the free energy through it. The cutoff
is `--freq-cutoff` (default 100 cm⁻¹). Use the same method for every species you
compare.

## Crystals

```bash
mint freq   crystal.cif -c mace_mp -m small          # Γ-point phonons + crystal thermo
mint phonon crystal.cif -c mace_mp -m small --band   # supercell phonons, DOS, dispersion
```

`mint freq` on a periodic input runs a **Γ-point (q = 0)** phonon analysis
instead of the molecular one: the Cartesian Hessian of the cell already sums the
periodic images, so diagonalizing it — with the three acoustic *translations*
projected out, and no rotations, which are not lattice symmetries — gives the
3N−3 Γ-point modes. The thermochemistry that follows is the phonon part alone,
per unit cell (a crystal has no ideal-gas translational/rotational partition
function); `-T`, `--pressure`, `--thermo-method` and `--invert-imag` work as they
do for molecules, while `--symmetry-number`/`--spin` have no crystal analogue and
are ignored. `optfreq` chains the periodic relaxation into it.

Γ-only samples a single q-point, so the acoustic branches (zero *at* Γ) do not
contribute and S/G are a lattice-dynamics estimate. Use `mint phonon` (phonopy,
supercell + q-mesh) for converged crystal thermodynamics, the DOS and the band
structure.


## Supercell phonons

Relax the crystal first (see [Crystals](crystals.md)), then:

```bash
mint phonon crystal.cif -c mace_mp -m small --supercell 2 2 2 --mesh 20 20 20 --band
```

This needs the `phonons` extra. It writes `<prefix>_dos.dat`, `<prefix>_thermal.dat`
and, with `--band`, `<prefix>_band.yaml`. The supercell must be large enough for the
force constants to decay to about zero at its boundary, so increase `--supercell`
until the results stop changing. A machine-learned potential cannot supply Born
charges; pass a phonopy `BORN` file with `--born` if you need LO–TO splitting.

## Batched finite differences

!!! warning "Experimental"
    Off by default.

With
`--hessian-method numerical`, `--fd-batch-size B` (an even number, at least 2)
evaluates the 6N displaced geometries B at a time through the model's batch
hook instead of one ASE call each. In Python the equivalent is
`numerical_hessian(..., batch_size=B)`. In YAML it is `fd_batch_size: B`. The
default stays the scalar path, bit for bit.

Only plain MACE models computing in float64 are eligible, for example MACE-OFF
or `--dtype float64` MACE-MP. They are also excluded when the structure carries
charge, spin or per-atom charge inputs. Everything else logs a warning and runs
scalar. On eligible models the result agrees with the scalar path to its own
run-to-run noise (about 1e-10 cm⁻¹). Validation used minima, transition states,
10 cm⁻¹ soft modes and a periodic cell.

The speedup is 2–5× for small molecules but only 1.2–1.4× for large float64
systems. MACE also has an analytical Hessian, which `--hessian-method auto`
already uses, so there the flag has no effect.

GPU memory grows about linearly with B, roughly 210 MiB per structure for a
136-atom float64 peptide. On WSL, exceeding device memory does not raise an
error: the driver spills to host memory and the run becomes several times
slower than scalar. Size B to the GPU. The opt-in counters
`numerical_hessian_batch_structures` and `numerical_hessian_batch_seconds` in
`mint.core._telemetry.collect()` show where the time goes.
