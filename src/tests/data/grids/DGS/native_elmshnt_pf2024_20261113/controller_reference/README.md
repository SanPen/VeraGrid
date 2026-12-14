# Native ElmShnt RMS voltage-control references

Nine unchanged native DGS exports and eighteen native time traces from PowerFactory 24.0.2.0, collected through VM100 on 13 November 2026. These use our dedicated two-bus shunt fixture. No private BESS model is included.

## Coverage and native observations

Each configuration has a baseline and disturbed run, with a nominal native step of 1 ms and stop time 1.2 s. Native event/refinement timestamps are retained. All eighteen native load flows, RMS initializations and time simulations returned zero.

| Configuration | Native behavior |
| --- | --- |
| `voltage_discrete` | One capacitor step changes to two and three after the delay; returns to one after recovery |
| `voltage_disabled` | RMS controller disabled; step count remains one |
| `voltage_locked` | RMS control enabled while load-flow Switchable is off; RMS steps still change |
| `voltage_continuous` | Continuous load-flow representation; native RMS changes whole steps |
| `voltage_reactor` | Low voltage disconnects the initial reactor step, reaching zero |
| `voltage_remote` | Senses the upstream voltage; the local fault does not trigger a step change |
| `voltage_reset` | A 20 ms violation cancels before the 50 ms timer expires; a later sustained violation triggers changes |
| `voltage_fast` | Changing Tctrl from 50 ms to 20 ms changes the step interval accordingly |
| `voltage_sensitivity` | Changing load-flow Kctrl from 0.1 to 0.5 leaves the measured RMS switching times unchanged in this fixture |

The disturbance is a three-phase 200-ohm inductive fault at the shunt terminal, with times recorded per case in `manifest.json`. Capacitor cases use one MVAr per step. Voltage limits are 0.969–0.971 pu. The controller has three available units and starts with one connected unit.

## Implementation

`iIntTapCtrl` enables the integrated RMS controller. Its role is independent of the load-flow `iswitch` field. `Tctrl` is the sustained violation delay between changes. Each completed interval changes one whole step, within zero and `ncapx`. Returning inside the band cancels the pending change; reversing the request restarts its timer. Reactor direction is reversed relative to capacitors.

The physical shunt block owns its held step parameter and a `DelayedStepControlLogic` declaration. That declaration updates only through the accepted-boundary callback. Trial Newton evaluations cannot consume the timer or change the retained step. Expiry requests an exact solver boundary. G and B scale together with the retained number of physical units.

The sustained-condition timer is shared with the existing Genstat voltage-source protection path. Genstat keeps its existing distinction between condition-sample time and expiry-evaluation time. Its blocking/reconnection tests pass after the reuse.

Local and remote voltage measurements bind to the canonical bus-voltage symbol. The mode output uses a stable symbolic UID, including template cloning and file persistence. Complete `.veragrid` save/reopen simulations verify both local and remote cases.

## Scope

Implemented: the three-phase RMS voltage-control mode with local voltage limits and local or remote voltage measurement. This models bank-unit connection changes in the RMS network.

Reactive-power and power-factor controller modes, bus-target-derived voltage bands, and non-three-phase technologies are explicitly diagnosed as unsupported when requested. This does not add EMT saturation, contact/arcing transients, or semiconductor switching.

## Validation and provenance

Native compute job: `e6c2dcef63a047d1a58f08154484957d`. `export_native.py` is the exact submitted collector; it uses dedicated project copies and restores the formerly active project and study case. `manifest.json` retains settings, return codes, traces, messages and input SHA256 hashes.

`src/tests/FileFormats/PowerFactory/test_dgs_shunt_controller.py` exercises twenty-two complete workflows: eighteen native baseline/disturbance comparisons, local and remote save/reopen comparisons, and two finer-timestep comparisons. Tests check initialization, completion, finite results, actual step sequences, switching times, voltage and reactive power. The switching-time gate is the larger of 1 ms and two local timesteps. The local network records a controller output change in the following interval; fixed-step event sampling contributes to the remaining difference. Refinement from 1 ms to 0.5 ms and 0.25 ms is checked explicitly. Waveform errors exclude a 3 ms interval around faults and native step discontinuities to avoid comparing opposite sides of an event.

The accompanying electrical and Genstat protection suites bring that command to **71 passing tests**. The five existing shunt import/step regressions also pass. Full commands and plots are under `trunk/power_factory_validation/elmshnt_controller_20261113/`.
