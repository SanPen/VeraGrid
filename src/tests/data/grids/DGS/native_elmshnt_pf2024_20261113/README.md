# Native ElmShnt options — PowerFactory 2024

65 unchanged native DGS 7 ASCII exports from PowerFactory 24.0.2.0, collected through VM100 on 2026-11-13. Dedicated source project: `VeraGrid Native ElmShnt 20261113`, copied from the existing two-bus load bench. The shunt replaces the load; an ideal voltage source and finite line supply the network. No parser code was changed.

## Coverage

| Field | Requested values / configuration |
| --- | --- |
| `shtype` | 0, 1, 2, 3, 4 |
| `ctech` | 0, 1, 2 crossed with all five topology codes |
| `ncapa` | 0, 1, 2, 3 with `ncapx=3`, for all five topologies |
| `i_cont` | 0, 1 for all five topologies |
| `iswitch` | 0, 1 for all five topologies |
| `iIntTapCtrl` | 0, 1 for all five topologies |
| `itrmt` | 0, 1, 2, 3 with topology 1 |
| `iFit` | 0, 1, 2 with topology 1 |
| `iHyster` | 0, 1 with topology 1 |
| `iLimb` | 3, 5 with topology 1 |
| `iResFlux` | 0, 1 with topology 1 |
| `iInterPol` | 0, 1 with topology 1 |
| `iFinalSlope` | 0, 1 with topology 1 |
| `ignd` | 0, 1, 2 requested with `ctech=2`; see coercions below |
| `cgnd` | 0, 1 requested with `ctech=2` and finite grounding impedance |

Native descriptions and units are in `discovery.json` and `matrix/manifest.json`. These are numeric field sweeps; codes without verified native enum labels are not assigned guessed labels. In particular, native acceptance alone does not establish that arbitrary numeric codes correspond to distinct supported dialog choices.

## Validation and limitations

All 65 files passed native load flow, balanced RMS initialization and DGS export with zero return codes and no native calculation warnings. Downloaded SHA256 hashes match the native manifest. A separate local DGS table read checked unique column names, the active shunt row, requested selector values, and closure of common network pointers (`fold_id`, `bus1`, `typ_id`, `obj_id`).

**63 exports match every requested selector. Two are coercion controls**, retained unchanged and flagged in `index.csv` and `matrix/selector_coercions.json`:

- `shnt_062_type0.dgs`: requested `ignd=2`, exported `ignd=0`.
- `shnt_064_type0.dgs`: requested `ignd=0, cgnd=1`, exported `ignd=2`.

Thus these two files must not be counted as exact requested-option fixtures. Native grounding settings can interact during calculation; the report preserves both the requested settings and actual exported values.

This covers selected topology combinations and individual toggles, not every possible PowerFactory contract or full Cartesian combination. Saturation/hysteresis-related flags were exported with their inherited parameter values and empty tabular curves; those cases do not demonstrate nonlinear dynamic behavior. Balanced RMS initialization also does not validate EMT behavior, integrated-controller trajectories, or unbalanced grounding response. No VeraGrid import or waveform parity is claimed.

An additional phase/neutral/grounding sweep and installed-reference lookup could not start: PowerFactory returned startup error 4002 on two API jobs. Details are in `pending_jobs.json`; `pending_supplement.py` preserves the planned sweep for later continuation. No other PowerFactory session was closed.

## Reproduction

`matrix/export_native.py` is the exact submitted collector. Its exported field list is embedded in the script and recorded in the manifest. `discover_native.py` records the preceding native attribute inspection. `matrix/PROVENANCE.json` identifies export job `a0599cdf4aa3431ab759f752bc6bf7b0`. Scripts require the dedicated fixture project and existing export definition on VM100.

The collector sets native object fields, runs calculations and invokes `ComExport`; it does not rewrite DGS content. Native export warnings, including absent calculated line-result columns and empty external identifiers, remain in the manifest. `index.csv` maps filenames to requested settings and hashes; `selector_status` identifies coercions.
