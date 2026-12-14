# Native offshore network with two ElmTr3 units

PowerFactory 2024 job `6306e9c054e24bd2a8c09cecd9671e20` exported `offshore_base.dgs` from a temporary copy of `VeraGrid Native HVDC_Offshore_Wind 20261`. The export and load flow returned code 0. The project contains two ElmTr3 units (`A1B1`, `A2B2`), 15 ElmTr2 units, and two ElmVsc units. `initial_attempt.json` records the native terminal measurements and an unavailable VSC measurement that stopped the first RMS trace script.

A second full RMS trace attempt was stopped after it held the PowerFactory session without producing a result. This folder therefore contains a native DGS and a successful load-flow return code, but no validated RMS trajectory. `export_native.py` is the corrected transformer-only export procedure used for the second attempt. No VeraGrid implementation change is included here.
