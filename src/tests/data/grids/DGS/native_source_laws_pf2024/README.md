# Native source-law operating-point validation

Five unedited PowerFactory 2024 / DGS7 exports from dedicated project
`VeraGrid DGS Source Laws 20261110`. Native load flow and initialization return
zero in every case. Metadata, hashes, native logs and warnings are in
`manifest.json`; API job `34d4e8165a6240b3bbdc9699bc3a9582`.

The cases vary only the selected source law at a new operating point: 40 MVA,
12 MW / -3 Mvar, grid voltage 0.97 pu, uk=15%, Pcu=50 kW, umin=0.15 pu,
uonthr=0.25 pu, Tondelay=0.02 s. They cover automatic, current, voltage,
impedance and power source selections without a plant controller.

All five pass native reading, model assignment, load flow, finite RMS
initialization, algebraic projection, steady-state residual checks and a 1 ms
first-step smoke test. This does not establish disturbance trajectory parity.

Tests: `src/tests/FileFormats/PowerFactory/test_dgs_additional_runtime.py`.
Exporter: `trunk/power_factory_validation/dgs_contract_variants/export_native_source_laws.py`.
Full results: `trunk/power_factory_validation/dgs_contract_variants/native_startup_audit_20261110.json`.
