# Native Genstat exports — 10 November 2026

Complete native graphical export: adds BlkDiv/BlkSwt, power meters, PLLs, source impedance, and solved Genstat P/Q. Both cases pass complete parsing-to-RMS-startup validation.

PowerFactory 24.0.2.0, ASCII DGS 7.0. API job `a83f199c04cc4731ab787419874a53be`.
Raw DGS bytes and the original manifest are retained unchanged. The manifest
contains native load-flow/initialization results, export warnings, and SHA-256 hashes.

The exporter is `trunk/power_factory_validation/dgs_contract_variants/export_native_complete_genstat.py`.
Its current definition includes the full graphical export. Validation covers startup;
PowerFactory disturbance-trajectory equivalence has not been established.
