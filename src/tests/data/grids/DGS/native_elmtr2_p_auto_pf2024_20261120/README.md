# Native ElmTr2 automatic P tap control

PowerFactory 2024 generated these cases on VM100 from isolated copies of `VeraGrid DGS Fixtures nine_bus 20261109`. Job `9ac103ffbbeb41a2bbea0b035ae212db` targeted manual tap +1; job `b692aaaf912a46439de96b9878123875` targeted manual tap -1. The export procedures and their complete reports are stored here. Both load flow, RMS initialization, simulation, and DGS export returned code 0.

In both cases the controlled load flow retained tap 0. In the 1.2-second RMS traces, however, active power jumps at approximately 0.0505 s: from 25.067 MW to 16.795 MW in `tap_p_auto_baseline.csv`, and from 25.067 MW to 33.333 MW in `tap_p_auto_down_baseline.csv`. The manual sweep in the reports gives 17.295 MW at tap +1 and 32.841 MW at tap -1. This is native evidence of automatic P-control action in RMS; the tap step is inferred from active-power jumps because these CSVs record P, Q, and bus voltage, not the discrete tap position itself.

`previous_probe.dgs` and `previous_probe.json` preserve the earlier load-flow-only investigation. The new `tap_p_auto*.dgs` and time series supersede that investigation for RMS timing validation. These are reference data; no VeraGrid implementation change is included here.

Jobs `f13e2cc02b3e4ce29e3aa502a16c1d45` and `10ce5b16a60148d7bdf7ccbf1f60fad7` repeated the two RMS cases while recording PowerFactory's `c:nntap` signal directly. The corresponding `*_with_tap_signal_baseline.csv` files confirm tap 0 → +1 and tap 0 → −1 at 0.050000000745 s. Their DGS files, export scripts, and reports are stored alongside the original traces.
