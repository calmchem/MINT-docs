# Choosing a calculator

Select a potential with `-c`. `mint calculators` lists what is registered:

| Name | Model | Suited to |
|---|---|---|
| `mace_off` | MACE-OFF | neutral organic molecules (H C N O P S F Cl Br I) |
| `mace_mp` | MACE-MP | crystals and materials, 89 elements |
| `mace_omol` | MACE-OMol25 | organic molecules |
| `mace_mdp` | MACE-MDP | dipoles and polarisabilities |
| `mace_custom` | your own MACE checkpoint | fine-tuned models, PolarMACE |
| `mace_committee` | several MACE checkpoints | uncertainty estimates |
| `aimnet2` | AIMNet2 | organic molecules, including charged ones |
| `sevennet` | SevenNet | crystals and materials (stress, PBC) |
| `mattersim` | MatterSim | bulk materials across temperature and pressure |
| `so3lr` | SO3LR | (bio)molecules with long-range interactions |
| `fennix_bio1` | FeNNix-Bio1 | reactive (bio)molecular systems |
| `ubio_molfm` | UBio-MolFM V1.5 | large biomolecules, charge-aware |
| `gfn2xtb`, `gfn1xtb` | GFN-xTB through tblite | semi-empirical reference, charge-aware |

!!! warning "Charged and open-shell systems"
    Set `--charge` and `--mult` (multiplicity 2S+1), and use a charge-aware
    calculator such as `aimnet2`, PolarMACE or `gfn2xtb`. MINT refuses a non-neutral
    or open-shell run on a charge-blind MACE model.

## Selection options

| Flag | Meaning |
|------|---------|
| `-c, --calc` | Registry name (`mace_mp`, `mace_off`, `aimnet2`, `sevennet`, …) |
| `-m, --model` | Foundation model tag (`medium`, `large`, `medium-mpa-0`) |
| `--model-path` | Single custom `.model` checkpoint |
| `--model-paths` | Glob / comma list of checkpoints → committee ensemble |
| `--device` | `cpu`, `cuda`, `cuda:0`, … (default: auto) |
| `--dtype` | `float32` or `float64` |
| `--dispersion` | Add D3 dispersion (MACE) |
| `--offline` | Local checkpoints only; any model download is refused (= `MINT_OFFLINE=1`) |
| `--calc-arg KEY=VALUE` | Pass any extra loader keyword (repeatable) |

## Model loading and offline use

A model argument written as a path (a checkpoint suffix, or
starting with `/`, `~`, `./`, `../`) must exist in every mode; MINT never lets
a mistyped path be reinterpreted as a registry name. With `--offline`, outbound
connections are refused while a model loads (loopback/Unix sockets allowed), so
a checkpoint missing from the local cache fails with a clear error instead of
being fetched; documented foundation-model downloads work as before without it.
Every loaded potential records `checkpoint_identity` (source, file SHA-256 and
size when the file is known, SHA-256 of the loaded parameters) and logs it.
Note that `aimnet2` names different checkpoints in the two AIMNet2 packagings
(legacy `aimnet2_wb97m_0.jpt` vs AIMNetCentral's `aimnet2_wb97m_d3_0.pt`); the
loader logs which one a name resolved to.

## PolarMACE

Load a PolarMACE checkpoint with `-c mace_custom --model-path polar.model`. It needs
mace-torch 0.3.17 or later and graph_longrange.

PolarMACE reads `--charge` and `--mult` (multiplicity 2S+1). They reach every evaluation
path (energy/forces, analytical Hessian, descriptors, batched GOAT/Hessian
evaluation); a structure carrying a different `info['charge']`/`info['spin']`
is refused. Other MACE models stay charge-blind, and a non-neutral or
open-shell run on them is refused as before.
