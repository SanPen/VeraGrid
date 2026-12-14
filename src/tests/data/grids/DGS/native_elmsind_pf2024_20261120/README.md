# Native ElmSind series reactor cases

PowerFactory 2024 job `de93168099cc404e94edf5bcab915bd5` copied the
`VeraGrid ElmLod Bench 20261110` project on VM100. The collector
[`export_native.py`](export_native.py) restored the previously active project
and study case. The original bench line was made inactive in the copy and an
`ElmSind` connected the same two buses. The DGS files are unchanged native
PowerFactory 7 ASCII exports; `manifest.json` records their hashes and native
calculation codes.

The 110 kV, 100 MVA reactor has three settings: `uk=5%`, `Pcu=0 kW`;
`uk=5%`, `Pcu=500 kW`; and `uk=10%`, `Pcu=1000 kW`. An active ideal voltage
source supplies a 10 MW, 3 MVAr load. A 50 ohm three-phase fault is applied
at the load bus from 0.1 to 0.2 s. PowerFactory RMS uses a 1 ms output step
and runs to 0.4 s. Every native load flow, initialization, simulation, and
export returned code zero.

The AC-options job `a5639c83592e41008a0572d29a318bf6` adds changed rated
voltage and power, an out-of-service reactor, and an open reactor cubicle
switch. The inactive cases retain the bench line as a live network path.
The impedance-entry job `c48e431806244bdbb9da1f5dc341c46d` records native
readbacks for direct R/X, equivalent L/R, absolute impedance with copper
loss, and the real part of short-circuit voltage. PowerFactory exports the
canonical and alternate impedance fields together. The R/X and L/R cases
produce identical physical impedance and identical native traces.

`test_dgs_elmsind_native_trajectories.py` checks the DGS parameters, reactor
per-unit impedance, service state of both branches, load-flow and RMS
completion, and the load P/Q and bus-voltage traces against the native CSVs.
It excludes a 5 ms window around each fault transition and checks
`.veragrid` save/reload for the lossy 5% and open-switch cases. The unchanged
PowerFactory 25 `hvdc_vsc_v3_complete_static_dynamic.dgs` separately verifies
the DC `s:Rin` resistance import. That DC check establishes static mapping,
not a native RMS trajectory comparison.

`native_options.json` is an installed PowerFactory 2024 metadata probe. It
shows that this `ElmSind` has no `typ_id`; creating `TypSind` failed. The
repository's `TypSind` class is therefore a legacy DGS parsing path, not a
native toggle of the installed model. These cases do not establish DC
R/L dynamics, AC/BI, single-phase, unbalanced, saturation, or EMT parity.
