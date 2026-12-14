# Native Genstat exports — 10 November 2026

Intermediate native export: includes meters and PLLs, but omits BlkDiv/BlkSwt. Blank cable endpoints in this export do not prove native disconnection. Retained to document and reproduce the export-definition gap.

PowerFactory 24.0.2.0, ASCII DGS 7.0. API job `fe2cd1bd64f841a481a9f6a818493f84`.
Raw DGS bytes and the original manifest are retained unchanged. The manifest
contains native load-flow/initialization results, export warnings, and SHA-256 hashes.

The exporter is `trunk/power_factory_validation/dgs_contract_variants/export_native_complete_genstat.py`.
Its current definition includes the full graphical export. Validation covers startup;
PowerFactory disturbance-trajectory equivalence has not been established.
