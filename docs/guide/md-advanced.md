# Advanced molecular dynamics

Exact TorchSim restarts, model adapters, query-by-committee, temperature schedules
and path-integral MD. Read [Molecular dynamics](md.md) first.

## Examples

```bash
# TorchSim checkpoints: exact restart, periodic atomic rewrites
mint md mol.xyz -c mace_off --engine torchsim --replicas 16 --max-batch 8 \
        --ensemble nvt --thermostat bussi --temperature 300 --tau-t 100 \
        --timestep 0.5 --steps 100000 --restart-out run.npz --restart-interval 5000
mint md run.npz --restart -c mace_off --engine torchsim --replicas 16 --max-batch 8 \
        --ensemble nvt --thermostat bussi --temperature 300 --tau-t 100 \
        --timestep 0.5 --steps 100000                # continues to step 200000
# query-by-committee, monitored: dynamics on one model, committee every 10 steps
mint md mol.xyz -c mace_custom --model-path a.model --ensemble nvt --thermostat bussi \
        --temperature 600 --tau-t 50 --timestep 0.5 --steps 200000 \
        --qbc-model-paths "a.model,b.model,c.model" --qbc-stride 10 \
        --qbc-save-threshold 0.15 --qbc-stop-threshold 0.5 \
        --qbc-out select.extxyz --qbc-log qbc.dat
# committee-driven dynamics (mean forces) with free monitoring
mint md mol.xyz -c mace_custom --model-paths "a.model,b.model,c.model" \
        --ensemble nve --temperature 300 --timestep 0.5 --steps 20000 --qbc-stride 20
# PolarMACE anion on TorchSim (mint-ts-polar), 32 replicas
mint md acetate.xyz -c mace_custom --model-path polar.model --charge -1 --mult 1 \
        --engine torchsim --replicas 32 --ensemble nvt --thermostat bussi \
        --temperature 300 --tau-t 100 --timestep 0.5 --steps 20000 --offline
# passive committee monitoring on TorchSim (no stop threshold there)
mint md mol.xyz -c mace_off --engine torchsim --replicas 32 --ensemble nvt \
        --thermostat bussi --temperature 600 --tau-t 50 --timestep 0.5 --steps 200000 \
        --qbc-model-paths "a.model,b.model,c.model" --qbc-stride 100 \
        --qbc-save-threshold 0.15 --qbc-out select.extxyz --qbc-log qbc.dat
# heat 300 -> 600 K over 20 ps, hold 20 ps
mint md mol.xyz -c mace_off --ensemble nvt --thermostat bussi --tau-t 100 \
        --timestep 0.5 --steps 80000 --temperature-schedule 0:300 20000:600 40000:600
```

YAML uses the same names, e.g. `temperature_schedule: ["0:300", "20000:600"]`,
`qbc_model_paths: "a.model,b.model"`, `qbc_stride: 10`, `restart_interval: 5000`.

## TorchSim restart

`--restart-out X.npz` (TorchSim needs `.npz`) stores
positions, momenta, masses, cell/PBC, step, replica identities, every batch's
thermostat generator (`torch.Generator.get_state`, public API), the batch
grouping, the model fingerprint (SHA-256 of all parameters and buffers), the
compute dtype, the TorchSim version, the physics signature and the electronic
state. Writes are atomic (temporary file, fsync, rename).
`--restart-interval N` rewrites it every N steps. `--steps` is added to the
checkpoint's end step. Replicas of an interrupted run catch up from their own
last step. Trajectories and tables are truncated to the checkpoint step, so no
frame appears twice.

* The restart is exact: split runs equal uninterrupted ones to 2–4e-15 Å
    (CUDA float64; two uninterrupted runs differ by the same amount).
* A restart refuses a changed temperature, tau, schedule, ensemble, replica
    count, model (fingerprint), dtype or TorchSim minor version. It also
    refuses a changed electronic state (charge/multiplicity), model head,
    model class or family, non-tensor model configuration (a SHA-256 of every
    submodule's plain settings: cutoffs, PolarMACE's electrostatics method,
    ...), or version of a package that defines the potential (mace-torch,
    e3nn, graph_longrange, mattersim, sevenn, aimnet). A torch change is
    reported, not refused.
* A missing, truncated or corrupted checkpoint (zip CRC included) is refused
    with a clear error; arrays whose shapes do not match the run are refused.
    A writer killed before its rename leaves the previous checkpoint intact,
    and the next successful write removes stale temporaries.
* Bussi refuses a changed `--max-batch`, because noise streams belong to
    batches. NVE may regroup when all replicas are at the same step.
* Momenta and RNG are never re-initialised on restart.

## TorchSim adapters

*Scope:* `mint.moss.torchsim_adapters`.

These are upstream
adapters around the model MINT loaded:

| family | adapter | weights | precision | scope |
|---|---|---|---|---|
| MACE / ScaleShiftMACE | `mace_torchsim` | shared | model dtype | molecules, crystals |
| MatterSim | `mattersim.torchsim.TorchSimWrapper` | shared | **float64 only** | fully periodic |
| SevenNet (`mint-ts-7net`) | `sevenn.torchsim.SevenNetModel` | independent copy (3.2 MiB for 7net-0) | float32 | single-fidelity, no D3 |
| AIMNet2 (`api="aimnet"`) | `aimnet2torchsim.AIMNet2TorchSim` | shared | float32 | molecules, charge/multiplicity |
| PolarMACE (`mint-ts-polar`) | `mace_torchsim` | shared | model dtype (float64) | molecules, charge/multiplicity |

* Every run checks parity against an ASE calculator on the start structure.
* MatterSim float64 is checked against upstream's direct-graph ASE path. MINT's
    default ASE MatterSim path rounds positions to float32 inside its graph
    converter (about 7e-6 eV/Å), which is not a TorchSim error.
* AIMNet2's charge and multiplicity travel as TorchSim system extras. A plain
    state attribute is silently dropped by the adapter's dtype/device
    conversion, which made an anion neutral; the parity check caught it.
* MatterSim float32 is refused on TorchSim: upstream's float32 direct graph
    builder returns NaN forces on an ordinary Si216 configuration (NaN within
    0–7 NVE steps); MINT's ASE path is finite there.
* PolarMACE: charge and multiplicity travel as system extras `charge`/`spin`;
    a state without them would silently be a neutral singlet, so MINT always
    attaches them. Periodic PolarMACE is refused: the available checkpoints
    are molecular fine-tunes and no periodic PolarMACE checkpoint was available
    to validate the k-space electrostatics.
* Refused: periodic PolarMACE, MACE-OMol and MDP, committees, D3, solvation,
    compiled models, multi-fidelity SevenNet, periodic AIMNet2 and non-periodic
    MatterSim.

## Query-by-committee

*Scope:* `mint.moss.qbc`; full on the ASE engine, passive monitoring on TorchSim.

This is a selection signal, not a calibrated error.

* Metrics use population statistics (ddof = 0, the convention of MACE's
    `*_var`). The per-atom force disagreement is d_i = sqrt(mean_m |F_i^m − ⟨F_i⟩|²).
    Reported: max_i d_i and RMS_i d_i (eV/Å); the energy std (eV, and per atom;
    extensive, and only meaningful for members with shared E0s); and the stress
    std (Frobenius, GPa). Selection uses max d_i, inclusive (≥).
* *Monitored* mode (`--qbc-model-paths`) evaluates the committee on a
    constraint-free copy every `--qbc-stride` global steps. Trajectories with
    monitoring on and off are bitwise identical, with the same number of force
    calls.
* *Committee-driven* mode (`--model-paths` committee) reads the per-member
    arrays the propagating force call already produced.
* `--qbc-stop-threshold` ends the run after the step that crossed it.
    Restart, final and trajectory files then refer to that step.
* `--qbc-max-saved` caps the export, across restarts.
* TorchSim: *monitored* mode only, without `--qbc-stop-threshold` (stopping
    one replica inside a running batch is not implemented, and is refused, as is
    committee-driven dynamics). Every `--qbc-stride` steps the replicas'
    positions and momenta are copied to the host (48 bytes/atom/replica) and
    the separate ASE committee is evaluated on each; the TorchSim state and its
    thermostat generators are read only. With monitoring on vs off, CPU runs
    are bitwise identical and CUDA runs agree to the run-to-run repeatability
    (~1e-15 A); the generator states are identical. The log gains a replica
    column; exports carry the replica and absolute step; a restart removes rows
    and exports written after the checkpoint. The run log reports the
    monitoring time and the bytes copied.
* Export (`--qbc-out`, extended XYZ, unlabelled) carries positions, species,
    cell, PBC, masses, charge/mult, replica, step, time, T, P, the propagating
    model, committee paths and fingerprints, and the metrics. Predictions go
    under `pred_*` names. `energy`/`forces`/`stress`/`REF_*` are never written.

## Temperature schedules

*Scope:* `mint.moss.schedule`.

Points are (absolute time
in fs, K), starting at t = 0. Interpolation is `linear` (default) or `step`,
and the last value holds.

* The step n→n+1 uses T(n·dt), so restarts continue at the absolute step.
* Supported: nvt with ASE Langevin (`set_temperature`), ASE Bussi (target
    attributes) and TorchSim Bussi (kT on every call). The integrator is never
    recreated, and a constant schedule is bitwise identical to no schedule.
* Refused: NHC and MTK, whose thermostat/barostat masses scale with kT inside
    private ASE state; pressure ramps; and NVE.
* A ramp is driven sampling, not an equilibrium ensemble; analyse plateaus.

## PIMD through i-PI

*Scope:* `benchmarks/md_validation/ipi_pimd.py`.

i-PI owns the
ring polymer; MINT serves one bead per request. Validated on harmonic wells
against exact finite-P results, and on molecules (MACE-OFF H₂O/D₂O,
AIMNet2 anion).

* For external potentials set `<fixcom>False</fixcom>`: i-PI's default
    freezes the COM coordinate (⟨V⟩ = (3N−3)/3N of canonical, observed).
* Batched i-PI (`<ffsocket>` `batch_size` > 1) is refused before positions
    are read. For parallel beads, run several `mint ipi-client` processes on
    one socket. Each loads its own model, so GPU memory scales with the client
    count.
* ⟨x²⟩ follows exact finite-P values for P = 1–32 and reaches the quantum
    limit at P = 32. The centroid-virial K agrees within 1.5σ at dt ≤ 0.5 fs.
    i-PI's primitive estimator (`kinetic_td`) carries a P-dependent timestep
    bias (−22σ at 1 fs, −1.2σ at 0.25 fs for P = 32), so prefer `kinetic_cv`.
* i-PI prints eV with an 8-digit constant (9.6e-8 relative to ASE's Hartree).
* Equilibrium NQE only (structure, quantum kinetic energy). PIMD is not
    real-time quantum dynamics, and MINT makes no rate or KIE claim.
