# Native ElmAsm exports — 13 November 2026

Exported through the VM100 compute API from the isolated project
`VeraGrid Native ElmAsm 20261113`, using PowerFactory 2024.

| File | Native configuration |
|---|---|
| elmasm_generator.dgs | One asynchronous generator, electrical-power input |
| elmasm_motor.dgs | One asynchronous motor, electrical-power input |
| elmasm_parallel_generator.dgs | Two parallel generators, electrical-power input |
| elmasm_mechanical_power.dgs | One generator, mechanical-power input |

Every file has native load-flow, RMS-initialization and export return code zero.
The native initialization logs contain no error records. The manifest retains
native settings, descriptions, units, logs and SHA-256 hashes. Original DGS
bytes are unmodified. The corrected native type has 20,000 kW mechanical rating;
its derived apparent rating is recorded in the manifest.

These are export and native initialization fixtures. No VeraGrid runtime or
native disturbance-trajectory parity is claimed. No parser changes were made
while collecting them. `export_native_asm.py` and `schema.json` retain the
collector and exported attribute selection; credentials are not included.
