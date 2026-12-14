# Native ElmVac source impedance cases

PowerFactory 2024 job `14a0c7a524f9490e883e09fc88a8ec99` copied the
`VeraGrid ElmLod Bench 20261110` project on VM100. The collector
[`export_native.py`](export_native.py) restored the previously active project
and study case. The three DGS files are unchanged PowerFactory 7 ASCII
exports; `manifest.json` records their hashes and native calculation codes.

The source is an active `ElmVac` at 0.97 pu and 110 kV. A 10 MW, 3 MVAr load
and a finite line connect its two-bus network. The cases vary its positive
sequence source impedance: ideal (0 + j0 ohm), reactive (0 + j9 ohm), and
resistive/reactive (1 + j9 ohm). A 50 ohm three-phase fault is applied at the
load bus from 0.1 to 0.2 s. PowerFactory RMS uses a 1 ms output step and runs
to 0.4 s. Every native load flow, initialization, simulation, and export
returned code zero.

`test_dgs_elmvac_native_trajectories.py` checks exported source settings,
VeraGrid impedance conversion, load-flow and RMS completion, and complete
load P/Q and bus-voltage traces against the native CSV files. It excludes a
5 ms window around each fault transition. It also checks `.veragrid`
save/reload for the finite source. The three-case comparison covers these
balanced RMS source settings; it does not establish unbalanced or EMT parity.

The `options/` supplement came from VM100 job
`b637342c0f4348c5b40debd5c0cb248d`, using the same isolated source
bench and [`export_options.py`](export_options.py). It varies voltage
setpoint (1.02 pu), source phase (10°), source nominal voltage (120 kV),
and zero/negative-sequence impedances. All four native calculations and
exports succeeded. The tests compare load P/Q, bus voltage, and the initial
bus angle with PowerFactory. The sequence case checks DGS import and
preservation of the additional impedances, while the balanced fault only
exercises the positive-sequence network.

The phase case exposes a load-flow limitation: with the default flat start,
the external grid's `Va` is ignored and the slack angle stays at zero. The
native-angle assertion uses `use_stored_guess=True`, which reads the imported
internal source bus's `Va0`. The balanced P/Q and voltage-magnitude traces
also pass with the default flat start, since their absolute angle reference
does not affect those channels. Local end-to-end tests also cover an
out-of-service source on a separately supplied network and the Ward equivalent
P/Q plus admittance host. These two local cases have no native trace here.
