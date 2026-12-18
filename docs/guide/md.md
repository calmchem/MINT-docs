# Molecular dynamics

MINT does not implement an MD engine. `mint md` drives ASE's integrators, or
TorchSim for validated model families, plus PLUMED through ASE's `Plumed`
calculator. `mint ipi-client` serves a MINT calculator to an external i-PI.
Units: time in fs, temperature in K, pressure in GPa, friction in ps⁻¹, energies
in eV and forces in eV/Å. They are converted to the backend's units in one place
(`MDSettings.ase_parameters`).

```bash
mint md mol.xyz -c mace_off --ensemble nve --timestep 0.5 --steps 2000 \
        --init-temperature 300 --seed 7 --md-log md.dat --md-traj md.traj
mint md mol.xyz -c mace_off --ensemble nvt --thermostat bussi --temperature 300 \
        --tau-t 100 --timestep 0.5 --steps 20000 --restart-out run.traj
mint md run.traj --restart -c mace_off --ensemble nvt --thermostat bussi \
        --temperature 300 --tau-t 100 --timestep 0.5 --steps 20000    # continue
mint md cell.cif -c mace_mp --ensemble npt --barostat mtk_iso --temperature 300 \
        --tau-t 100 --pressure 0.0001 --tau-p 1000 --timestep 1 --steps 10000
mint md mol.xyz -c mace_off --engine torchsim --replicas 32 --max-batch 8 \
        --ensemble nvt --thermostat bussi --temperature 300 --tau-t 100 \
        --timestep 0.5 --steps 10000 --seed 1 --md-traj rep.traj   # rep.r000.traj …
mint md mol.xyz -c mace_off --ensemble nvt --thermostat langevin --friction 1 \
        --temperature 300 --timestep 0.5 --steps 5000 --plumed plumed.dat
mint ipi-client water.xyz -c mace_off --unix h2o    # i-PI: <ffsocket mode="unix">
```

YAML: `run: md` with an `md:` section, or `run: ipi-client` with an `ipi:`
section. Keys are the long option names (`thermostat: bussi`, `tau_t: 100`,
`md_traj: x.traj`, `mass: [H=2.014]`).

## Ensembles

* `nve`: VelocityVerlet.
* `nvt`: `langevin` (needs `--friction`), `bussi` or `nhc` (both need `--tau-t`).
* `npt`: `mtk_iso` (any cell shape, isotropic scaling) with MTK's own
    Nosé–Hoover chain (needs full PBC and a genuine stress). `mtk_full`
    (ASE `MTKNPT`) is implemented but refused: in MINT's ensemble tests it gave
    the correct ⟨P⟩ and T but volume fluctuations 1.3× kTVκ_T.

A parameter the chosen method does not use is an error, never ignored.

## Degrees of freedom

The COM is removed by default (`--keep-com` keeps
it). ASE's NHC and MTK thermostat 3N DOF, so with the COM removed the kinetic
temperature reads T·3N/(3N−3). MINT refuses biases above 2% (small
molecules: use `bussi`/`langevin` or `--keep-com`) and never adjusts the
target temperature.

## Initialization

`--init-velocities auto` uses momenta from the input
(e.g. a `.traj`) if present, otherwise a Maxwell–Boltzmann draw at
`--init-temperature`. `--seed` makes the run reproducible. Replica r gets
independent streams `SeedSequence(seed, spawn_key=(r,))`. `--mass H=2.014` or
`--mass 1-3=13.003` sets isotopic masses.

## Restart

`--restart-out X.traj` writes positions, momenta, masses and cell,
plus `X.traj.json`. The JSON holds the step, the physics signature, the
thermostat RNG state and Bussi's transferred energy. `--restart` refuses
changed physics and new seeds or masses. Continuation is bitwise identical
for NVE, Langevin and Bussi. NHC/MTK resume from a fresh thermostat state
(ASE does not expose it), which is a valid continuation but not a bitwise one.

## TorchSim

*Scope:* `--engine torchsim`; `auto` falls back to ASE and logs why.

* Supported: the [adapter families](md-advanced.md#torchsim-adapters), with NVE or
    Bussi NVT. No constraints, PLUMED, solvation, D3, NPT or committee-driven
    dynamics; [query-by-committee](md-advanced.md#query-by-committee) is passive
    monitoring only. Exact restart via `.npz`.
* TorchSim 0.6's CSVR always removes 3 COM DOF itself, so MINT zeroes the
    COM momentum instead of adding `FixCom` (which would thermostat 3N−6 DOF)
    and refuses `--keep-com` with Bussi; the COM momentum is monitored.
* The loaded model is reused, not copied, and checked against ASE on the
    start structure.
* TorchSim batches replicas `--max-batch` at a time, and each batch's
    thermostat noise comes from one seed derived from (seed, replica range).
    Changing `--max-batch` therefore changes NVT trajectories but not NVE, and
    replicas never share state.
* On WSL a batch larger than VRAM silently spills into shared host memory and
    runs about 10× slower (64×136 atoms ≈ 6.8 GB on a 6 GB card). MINT warns
    after the fact, so keep `--max-batch` small.

## PLUMED

*Scope:* fixed cell only.

* ASE's unit setup applies: kJ/mol, nm and ps inside the PLUMED input.
* kT comes from `--temperature`.
* PLUMED step = MD step, and the bias is updated once per step.
* On restart, the repeated step is evaluated without an update, so hills are
    never deposited twice.
* The log shows the unbiased Epot and Ebias separately.

## i-PI

i-PI owns the dynamics; ASE's `SocketClient` handles the protocol
and units. MINT checks the first configuration against GEOM: atom order, and
the cell in i-PI's upper-triangular orientation. For crystals the virial
is −Vσ from the model's genuine stress. A non-periodic model sends a zero
virial, which the log says, so don't use i-PI pressure outputs then.

## Environments

No new mandatory dependency. TorchSim, PLUMED and i-PI are
imported only when requested. The `mint-ts` environment has all three (see
`benchmarks/md_backend_feasibility/README.md`).
