# Native ElmAsm selectable contracts — PowerFactory 2024

Collected through VM100 on 2026-11-13, PowerFactory 24.0.2.0. Contains **92 unchanged native DGS exports** in `matrix/` and `supplement/`. The four earlier baseline exports remain in the parent folder.

## Covered selectors

| Object | Selector | Exported values |
| --- | --- | --- |
| ElmAsm | `i_mot` generator/motor | 0, 1 |
| ElmAsm | `idfig` machine type | 0, 1, 2 |
| ElmAsm | `pmode` electrical power / mechanical power / torque | 0, 1, 2 |
| ElmAsm | `bustp` | AS, PQ |
| ElmAsm | `ngnum` parallel machines | 1, 2, 3 |
| ElmAsm | `iAstabint` A-stable integration | 0, 1 |
| ElmAsm | `iconfed` static converter-fed drive | 0, 1 |
| ElmAsm | `iopt_slip` slip settings | 0, 1 |
| TypAsmo | `i_mode` input representation | 0, 1, 2 |
| TypAsmo | `i_cage` rotor representation | 0, 1, 2, 3 |
| TypAsmo | `i_sat` none / quadratic / exponential / tabular | 0, 1, 2, 3 |
| TypAsmo | `nslty` D / Y / YN | 0, 1, 2 |
| TypAsmo | `nphase` | 1, 3 |
| TypAsmo | `i_cdisp` current displacement | 0, 1 |
| TypAsmo | `i_trans` transient parameter | 0, 1 |
| TypAsmo | `i_freqVar` frequency variation with `idfig=1` | 0, 1 |
| TypAsmo | `i_1pModel` split-phase / capacitor-start / capacitor-start and run | 0, 1, 2 |

`index.csv` maps every filename to its requested selectors, native return codes and SHA256. Numeric codes without a verified label are deliberately retained as numeric codes. Native selector descriptions and the broader discovered attribute inventory are preserved in each manifest.

The main matrix crosses motor/generator with four rotor codes and three power input modes, and motor/generator with four rotor codes and four saturation modes. Other selectors are individual sweeps; this is **not the full Cartesian product of all switches**, nor an exhaustive inventory of every PowerFactory menu. Optimisation, harmonic, short-circuit, bookkeeping and display selectors were not systematically swept. Parameter-unit/rating representations and continuous parameter ranges are also not exhausted.

## Validation

All 92 saved files passed native load flow, balanced RMS initialization and DGS export, each returning zero, with no native initialization error records. Their downloaded SHA256 hashes match the native manifests. An independent local read of DGS tables verified every requested selector against the ElmAsm row and its referenced TypAsmo row. All eight tabular-saturation exports contain five voltage and current points in the DGS payload.

The first matrix job could not export eight tabular cases because the collector assumed a non-null unit string for `satIm`. This collector failure is preserved in `matrix/manifest.json`; all eight were successfully retried in `supplement/`. PowerFactory reports `satV` in p.u. and no unit metadata for `satIm`; the exact supplied arrays are recorded. These curves are synthetic fixtures, not measured equipment data.

Native acceptance does not establish that every selector changes the equations in this operating point or in balanced RMS. Single-phase startup variants still need appropriate unbalanced/startup trajectories; converter-fed and doubly fed cases need controlled disturbances. No trajectory parity, native reimport round trip, or VeraGrid parsing/initialization success is claimed here.

Exports retain native warnings in the manifests, including unavailable calculated line-result columns and empty external identifiers. The line type and impedance fields are present. No DGS text was patched to remove warnings or force a successful result.

## Reproduction and provenance

Each subfolder contains the exact submitted `export_native.py`, input `schema.json`, native `manifest.json`, and `PROVENANCE.json` identifying the API job. The scripts extend the schema with the discovered selector fields before exporting. They use dedicated VeraGrid fixture projects and restore the formerly active project and study case. They require the existing fixture projects and export definitions on VM100; they are not standalone PowerFactory installers.

This collection adds data only. It does not modify the VeraGrid parser.
