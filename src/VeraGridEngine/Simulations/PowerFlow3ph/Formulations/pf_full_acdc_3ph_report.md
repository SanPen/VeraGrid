# Unbalanced three-phase AC/DC power flow: implementation status

This report records the state of `pf_full_acdc_3ph.py` and its driver integration as of 7 December 2026. The implementation is in progress; the complete plan is in `docs/unbalanced_acdc_power_flow_proposal.md` at the repository root.

## Working functionality

- The public three-phase driver can route supported VSC and LCC cases through coupled AC phase, DC current-balance and converter equations. It uses sparse Newton iterations with backtracking and analytical Jacobian blocks.
- Converter AC currents use a balanced positive-sequence model evaluated against the actual three-phase terminal voltages. Converter terminal powers are reported per phase. The DC results include signed bus voltages, branch currents and powers, and positive and return-pole converter powers.
- Implemented VSC controls include fixed AC reactive power, AC-voltage control, reactive-power/voltage droop, fixed AC or DC active power, DC-voltage control, DC-power/voltage droop, and explicit current control for supported control pairs. Optional VSC current limiting can replace a supported control when its rating is exceeded. AC generator reactive-limit switching is also supported.
- LCC bridge voltage, overlap and reactive-power equations are coupled to AC/DC balance. Independent local DC-voltage, DC-current, DC-power, firing-angle and extinction-angle controls are implemented, along with LCC grouped controls, DC undervoltage power-order switching, transformer tap and firing/extinction angle limit switching, rectifier order redistribution, and meshed/shared-bus margin transfer. Explicit return buses and positive and negative DC poles are represented.
- Supported DC ZIP and exponential load components, AC three-phase exponential loads (grounded-star, neutral-star, and delta), explicit voltage guesses, and aggregate bus-power overrides are passed to the formulation.
- Positive-sequence FACTS models for STATCOM, SVC (fixed, voltage-regulating, and Q-V droop), synchronous compensators, UPFC (PowerFlow and SeriesVoltage modes with shunt Q limits), TCSC/SSSC (active-power control and reactance limits), and IPFC (PowerFlow and SeriesVoltage modes) are integrated into `PfFullAcDc3Ph` and `power_flow_worker_3ph.py`.

## Remaining work

- Implement LCC DC-power angle droop (`DcPowerAngleDroop`).
- Complete the remaining VSC control combinations, including grid-forming AC-angle control and coordinated controls at shared buses. Extend and validate limit switching across all supported control combinations and reversal cases.
- Complete multiple-island and floating DC-reference handling, remote converter controls, distributed slack, and legacy HVDC links. The current path explicitly rejects several of these rather than silently changing the requested model.
- Complete result and device mapping for all network topologies, including eliminated/reduced buses, disconnected or inactive equipment, phase and neutral quantities, and time-series/profile workflows. Verify that every physical AC and DC KCL equation remains satisfied when a reference row is replaced.
- Expand end-to-end testing to mixed VSC/LCC and multi-terminal networks, bipolar and explicit-return configurations, converter control and limit transitions, disconnected islands, unbalanced loads, and EMT initialization. Compare equivalent balanced cases with the existing positive-sequence AC/DC solver for voltage, current, power, losses and control state. Check the full sparse Jacobian against numerical derivatives and profile large cases for vectorization and sparse-pattern reuse.
- Negative-sequence VSC controls and unbalanced LCC commutation are not modeled by the initial positive-sequence station approximation. They require a separate physical model and data contract if needed.

## Validation recorded so far

Focused tests have checked balanced VSC and two-station LCC cases against the existing positive-sequence solver; unbalanced AC loading; converter and DC residuals; analytical Jacobians against finite differences; current and reactive droop controls; explicit VSC current control; and a VSC transition from DC-power control to current limiting. A run of the focused three-phase tests plus the existing internal-reduction tests reported 68 passed before the latest control additions. The three original EMT valve and VSC/DC-line cases also passed. The most recent targeted current-limit transition test passed.

These results do not prove the remaining items or the entire test suite. GSLV was disabled in the test environment because no valid license was detected.
