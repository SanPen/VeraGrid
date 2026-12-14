# ElmTr2 automatic P load-flow probe

PowerFactory 2024 job `3e48b42b6f8549419d56b2f44f7cbe07` ran `probe_native.py` on a temporary copy of `VeraGrid DGS Fixtures nine_bus 20261109`. The script restored the previous project and study case and deleted its temporary project and export profile. `manifest.json` records the four cases and their native load-flow results; each case has a DGS export.

The cases vary magnitude tap, phase tap, and local versus remote P measurement. For each case, the script first swept manual positions -2 through +2, then set an automatic P target from the +1 result and ran load flow with `ntrcn=1` and `imldc="P"`.

All load flows and DGS exports returned zero. None of the four automatic runs moved the solved tap from zero, even where the manual sweep changed active power and the target differed from the initial flow. These files document an unresolved PowerFactory control configuration; they are not a reference showing successful automatic P tap control. No RMS simulation was run in this probe.
