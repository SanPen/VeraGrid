# Additional native controller study cases

Six unedited PowerFactory 2024 / DGS7 exports from dedicated fixture projects,
API job `c9a7ba19b9b24dd5813025476a567cf1`. `manifest.json` retains exact study-case
names, source hashes, native load-flow/initialization codes, messages and export
warnings. Tests verify table integrity and closure of all exported pointers.

Mag-A, SCPT, load-flow-only and the two Genstat controller cases pass native
load flow and initialization. The excitation-comparison case has no active grid
and fails load flow in PowerFactory: it is an explicit negative source-validity
control, not a VeraGrid parser defect.

VeraGrid currently initializes Mag-A and both Genstat cases with recorded model
gaps. SCPT has an undeclared child-macro Ki1 reference and the load-flow-only
frame lacks an exact excitation producer; both fail algebraic projection. Tests
preserve the diagnostics and prevent a fallback from being counted as complete.

Full report: `trunk/power_factory_validation/dgs_contract_variants/native_startup_validation_20261110.md`.
Exporter: `trunk/power_factory_validation/dgs_contract_variants/export_additional_native_cases.py`.
