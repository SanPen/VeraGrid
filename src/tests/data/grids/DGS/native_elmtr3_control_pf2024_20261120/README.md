# Native ElmTr3 control options and RMS references

PowerFactory 2024 generated four 1.2-second MV-fault cases on VM100 from an isolated copy of `VeraGrid Native ElmTr3 20261120`. The enriched export is job `a35025f50bac45beb00b552d699984a0`. Its DGS files include `ntrcn`, `ictrlside`, `usetp`, voltage bounds, `iIntTapCtrl`, and `Tctrl`; `export_native.py` records the procedure. All four cases returned code 0 for DGS export, load flow, RMS initialization, and simulation.

The variants select HV, MV, or LV control and set voltage targets outside the initial operating point. The HV-low case's controlled load flow reported `c:n3tap_h=-3` while the stored tap remained 0. The RMS fault traces record three bus voltages and P/Q at all three winding terminals. They have not established a moving RMS tap: the stored tap remained 0 and the post-fault voltages returned to their pre-fault values. Treat these files as control-configuration and trajectory evidence, not as proof of RMS tap movement.
