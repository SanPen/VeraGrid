# Native ElmDcibi option matrix

PowerFactory 2024 job `595e4ff207b042c4975f0713d271a975` copied the
isolated `VeraGrid Native HVDC_Offshore_Wind 20261` project and connected one
two-terminal `ElmDcibi` between `T_DC_Onshore_pos` and `T_DC_Onshore_neg`.
The eight DGS 7 exports are unchanged; `manifest.json` records their hashes,
source settings, native return codes, and terminal `m:u` readings. The
collector is `export_native.py`.

| Case | `isetp` | `Gi` (S) | `Ci` (µF) | Out of service | `iBlock` |
| --- | ---: | ---: | ---: | ---: | ---: |
| zero | 0 | 0 | 0 | no | 1 |
| ten_ampere | 0.1 | 0 | 0 | no | 1 |
| negative_ten_ampere | -0.1 | 0 | 0 | no | 1 |
| conductance | 0.1 | 0.00001 | 0 | no | 1 |
| capacitance | 0.1 | 0 | 1 | no | 1 |
| conductance_capacitance | 0.1 | 0.00001 | 1 | no | 1 |
| out_of_service | 0.1 | 0 | 0 | yes | 1 |
| block_disabled | 0.1 | 0 | 0 | no | 0 |

`Inom` is 100 A in every case. Native load flow, balanced RMS initialization,
and DGS export returned zero for all eight. The native current-source reference
specifies `Idc = isetp * Inom / 1000 + Gi * (Ubus1 - Ubus2)` in load flow.
Its RMS equation adds `Ci * d(Ubus1 - Ubus2)/dt`, with the documented unit
conversion. The negative setpoint, parallel conductance, and parallel
capacitance are separate physical options; the out-of-service case is a
service-state control.

The VeraGrid test checks native DGS hashes and fields. For the five ideal
cases it checks opposite signed terminal currents and the `.veragrid`
save/reload workflow. For the three nonideal cases it verifies an explicit
unsupported-model error: VeraGrid does not yet represent the parallel
two-terminal conductance or dynamic capacitance. Native `Ci` leaves the
load-flow terminal readings unchanged, whereas `Gi` changes them.

The PowerFactory reference also documents an `i0dc` dynamic input and a
"Block if part of isolated area" RMS/EMT setting. Both values of the latter
are exported and parsed, but this connected network does not exercise an
island transition. The `i0dc` composite-model input is not wired in these
cases. Continuous parameter ranges are sampled at representative values.

The export includes both native two-pole `ElmVsc` rows. For the five ideal
source cases, VeraGrid imports both converters and converges. The onshore
pole-to-pole voltage agrees with PowerFactory to within `1e-6` p.u. in every
case; the recorded maximum error is about `8.81e-8` p.u. Individual pole
voltages differ by a common offset, so their absolute values are not used for
this comparison. See `powerfactory_vs_veragrid_ideal_voltage.png` and its CSV.
The imported `ElmAsm` generators in this network use native PQ bus control;
the importer preserves their fixed P/Q setpoints rather than invoking the AS
slip-based reactive-power law.

Run `test_dgs_elmdcibi_native.py` with the repository Python environment.
