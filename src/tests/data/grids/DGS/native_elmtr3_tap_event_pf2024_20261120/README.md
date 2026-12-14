# Native ElmTr3 tap-event probe

PowerFactory 2024 job `8c69b872c0634a2393453cc233fdf2e1` generated two cases from an isolated copy of `VeraGrid Native ElmTr3 20261120`. Each DGS starts at neutral HV and MV taps with a ±3 position range. The native event list sets `n3tap_h` or `n3tap_m` to +1 at 0.1 s and back to 0 at 0.3 s. `export_native.py` contains the procedure.

Load flow, DGS export, RMS initialization, and simulation returned code 0. PowerFactory logged the corresponding `c:n3tap_h` or `c:n3tap_m` parameter events. The nine terminal voltage and P/Q series did not exhibit a physical response to those events in this setup. The CSVs and full event messages are retained as diagnostic evidence; they must not be used as proof that PowerFactory's three-winding RMS model changes impedance or ratio after a parameter event.
