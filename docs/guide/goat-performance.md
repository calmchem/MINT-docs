# GOAT performance

GOAT has four execution modes. Periodic searches use serial walkers.

| Mode | Calculator ownership and execution |
|---|---|
| Serial | Walkers run one at a time against the parent calculator and add minima directly to the shared ensemble. For a molecular search, use `--parallel-walkers 1 --no-batch-walkers --population 0` to select this path explicitly. |
| Process pool (`--parallel-walkers N`, with `N > 1`) | Each spawned process loads one calculator and reuses it across cycles. The parent merges local ensembles after each cycle. Python callers supply a picklable `potential_factory`. |
| Batched walkers | Spawned walker processes request evaluations through pipes. The parent owns the calculator, batches the requests, and merges local ensembles after each cycle. |
| Population (`--population K`, with `K > 1`) | The parent batches several proposals from the same current minimum within a walker. This changes the proposal sequence relative to the serial one-proposal walk. |

For molecular searches, an enabled process pool takes precedence. Otherwise
GOAT tries a requested population mode, then eligible batched walkers, then
serial walkers.

## Search precision

*Option:* `--search-precision`, default `auto`.

A consumer GPU
runs FP64 at 1/64 of FP32, so a model that would load in float64 on CUDA is
used in float32 for the *search* and the finished ensemble is re-scored with
one float64 single point per conformer. This is not an approximation of the
geometries: a structure relaxed to `fmax = 0.0023` in float32 is already
converged in float64 (measured on three minima of a 136-atom cyclic peptide, a subsequent float64
L-BFGS takes **zero** steps and the energy moves 0.0000 kcal/mol), and the
float32 error in *relative* energies, 0.06-0.09 kcal/mol, is GOAT's own dedup
tolerance. One relaxation of a 136-atom peptide with MACE-OFF23 medium:
**144 s in float64 vs 24 s in float32 (6.1x)**, identical 281 steps, same
minimum. An explicit `--dtype` overrides it and CPU runs are left alone.
`--rescore-window KCAL` limits the re-scoring to the thermally relevant head
of the ensemble.

## Batched walkers

*Option:* `--batch-walkers`, on by default for MACE, AIMNet2, SevenNet and MatterSim.

The walkers of a global cycle run in their own
lightweight processes and the parent evaluates their geometries in one batched
model call per step. Walkers keep local ensembles merged at the end of each
cycle, so the run is not bitwise reproducible; `--no-batch-walkers` disables
this execution mode. **Batching is only worth anything in float32** — in FP64 the GPU
is compute-bound and gains nothing. Measured end-to-end on that peptide (136 atoms,
MACE-OFF23 small, 4 walkers):

| search | batched walkers | wall |
|---|---|---|
| float64 | no  | 394 s |
| float64 | yes | 390 s |
| float32 | no  | 256 s |
| float32 | yes | **85 s** (4.6x) |

Per-structure model cost on that system: MACE 44 ms at B=1 down to 14 ms at
B=8-16 (3.2x); MatterSim 7.2x; SevenNet only 1.36x, and it thrashes past B=8
on a 6 GB card, so keep `--walkers` at or below 8 there.

## Population mode

*Option:* `--population K`.

Takes K uphill kicks per micro-cycle
and runs *both* halves of the micro-cycle in lockstep — the K climbs share one
batched model call per climb step, and all K are then relaxed in one
GPU-resident batched L-BFGS (`mint/goat/cuda.py`). This fills the model
batch *exactly* instead of the ~3.2 that opportunistic gathering reaches with
4 walkers.

End to end this is worth **1.57x**, which is a good deal less than the
relaxation *in isolation* suggests (that is 2.34x on its own -- 247.6 s to
105.7 s for 8 structures of the peptide). A clean A/B on the same peptide, with
`--search-optimizer lbfgs` pinned on every arm so the `auto` chooser cannot
quietly compare geomeTRIC against L-BFGS:

| arm | wall | evaluations |
|---|---|---|
| serial, one kick -> one relax | 256 s | 4693 |
| `--population 8`, relaxation batched only | 220 s | 5782 |
| `--population 8`, climbs + relaxation batched | **163 s** | 5757 |

Throughput nearly doubles (19.0 -> 37.1 evaluations/s), but the search spends
~23% *more* gradients to reach the same conformers: the K kicks all start from
one minimum, so they are correlated and partly redundant. Cheaper gradients,
more of them. Batching the climbs is a small part of that (220 -> 211 s before
the optimizer fix) -- profiling puts the climbs at only ~5% of a run, so they
are batched for symmetry with the relaxation more than for speed.

If the compact-form L-BFGS direction ever falls back to the two-loop
recursion — a zero-curvature history pair, or a failed triangular solve — the
results are unaffected (both compute the same H·g) but the step gets several
times more expensive, so the fallback is reported rather than silent: it warns
once per relaxation, and a search that kept taking it prints a tally with the
reasons after `GOAT finished`.

All three arms find the same conformers and the same global minimum; the
batched optimizer reproduces `ase.optimize.LBFGS` step for step and the
batched climb is bit-identical to the serial climb (same stop reason, same
step count, same geometry).
Note this is a *parallel-proposal* chain rather than the serial Metropolis
walk — the collected ensemble is equivalent, but a run is not reproducible
against the serial search, so it is opt-in. Needs a batch-capable calculator
and `--held-restraint-k > 0` when dihedrals are held.

## Relaxation backend

*Option:* `--search-optimizer auto`, the default.

Times
L-BFGS and geomeTRIC on the first relaxations and keeps the faster one.
L-BFGS needs ~8x more gradients but no coordinate work, so it wins with a
cheap serial GPU gradient; geomeTRIC wins with an expensive gradient (CPU,
large models, `--solvent`) and in batched mode.

## Ring puckering

*Option:* `--ring-pucker-window N`, default 3.

Macrocycle kicks
twist a window of N adjacent ring bonds (a crankshaft move) and close the
ring at least strain.
