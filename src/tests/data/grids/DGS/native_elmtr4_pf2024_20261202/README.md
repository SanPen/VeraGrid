# Native ElmTr4 RMS reference

`export_native_tr4.py` ran on VM100 with PowerFactory 2024. It copied the
`VeraGrid Native ElmTr3 20261120` project to `VeraGrid Native ElmTr4 20261202`,
replaced the three-winding transformer with one four-winding transformer and
added a 10-kV terminal and load. The project is kept on VM100 as the native
source; later runs reuse it.

| Winding | Terminal | kV | MVA | Load (MW + jMvar) |
| --- | --- | ---: | ---: | --- |
| h0 | HV Bus | 110 | 20 | external grid (slack) |
| l1 | MV Bus | 33 | 10 | 6 + j2 |
| l2 | 10kV Bus | 10 | 5 | 3 + j1 |
| l3 | LV Bus | 0.4 | 2 | 1 + j0.3 |

Pairwise short-circuit voltages are uk = 10/12/14/6/9/7 % and copper losses
40/25/12/15/8/6 kW for h0l1/h0l2/h0l3/l1l2/l1l3/l2l3. All windings are YN with
no magnetising current or iron losses. Each winding has a five-position tap
changer (-2..+2, 1 % per step); `manifest.json` records the type values read
back from PowerFactory.

The standard `VeraGrid DGS Dynamic Export 20261109` definition has no ElmTr4 or
TypTr4 monitors, so the job exports with a copy, `VeraGrid ElmTr4 DGS Export
20261202`, that adds them from
`trunk/power_factory_validation/pf_reference_bench/export_definition_vars_parser.json`.

There are five cases: `neutral`, and a fixed +1 tap on one winding each
(`tap_h0`, `tap_l1`, `tap_l2`, `tap_l3`). For each case the job exported
`<case>.dgs` and two 0.5 s RMS traces with a 1 ms step: `<case>_baseline_powerfactory.csv`
and `<case>_fault_powerfactory.csv`, the latter with a three-phase 100-ohm
inductive fault on the 33-kV bus from 0.1 to 0.3 s. The traces hold the four
terminal voltages and P/Q at each winding terminal. VM100 job
`bebb07d4b78a4bdc9a107eb3b6a3548a` returned zero for every load flow, export,
RMS initialisation and simulation.

On 2 December 2026 VeraGrid imported all five DGS files without errors and its
load flow converged, but the terminal voltages did not match: in the neutral
case MV was 0.036 pu low, 10 kV 0.040 pu high and LV 0.089 pu high, and a +1
tap on l1 moved the MV voltage the wrong way. These fixtures are the reference
for fixing the ElmTr4 conversion; no test uses them yet.
