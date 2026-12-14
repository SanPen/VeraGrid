# Native ElmTr2 P/Q reference

These files come from PowerFactory 2024 jobs on VM100, using a copy of `VeraGrid DGS Fixtures nine_bus 20261109`. The source project and study case were restored after each job.

`tap_q.dgs` and `tap_q_baseline.csv` are the controlled reactive-power load-flow solution and the following 1.2 s RMS simulation. PowerFactory solved `c:nntap=1` while storing `nntap=0`; the HV-side reactive-power target was -28.30647 MVAr. `export_native_q.py` contains the native generation procedure. The result is described in `manifest.json`.

`tap_q_offtarget.dgs` and `tap_q_offtarget.csv` start RMS with native tap 0 and the same -28.30647 MVAr target. Automatic tap control was disabled only for the initial load flow, leaving the RMS controller enabled. PowerFactory then made six tap moves during 1.2 s. The DGS was exported before RMS so `c:nntap=0` is the actual initial tap. `export_native_q_step.py` is the exact native generation script; `tap_q_offtarget_manifest.json` records job `5213e178e9f94bcca26c44b20c0ed171` and the native return codes.

`tap_p_manual.dgs` and `phase_manual_reference.json` document a phase-shifting ElmTr2 inserted into a meshed branch. PowerFactory's active flow changed from 25.06743 MW at tap 0 to 17.29465 MW at tap +1. This is a physical tap sweep, not an automatic P-controller reference: the available native automatic P runs did not move to the requested target. Tests must not treat it as proof of P-control behavior.

The native Q load flow, baseline RMS trajectory, and six RMS tap steps match VeraGrid. The previous RMS mismatch was caused by the generic branch-input initialization using the from-bus seed for both connected transformer terminals. The procedural tap timer interpolates smooth deadband crossings and starts the next timer at the tap boundary when a step immediately reverses the violation. The comparison in `test_dgs_transformer_pq.py` checks each terminal's seed, tap-step directions and timing, saved-grid replay, and P, Q, and voltage traces.
