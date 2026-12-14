# Vectorized unbalanced AC/DC power flow proposal

## Goal and scope

Extend three-phase power flow to solve unbalanced AC networks coupled to DC networks through VSC and line-commutated converter (LCC) stations. Solve AC and DC voltages, converter operating points and controls in one coupled system. Preserve the existing balanced AC/DC solver as a reference and retain the current three-phase behavior for AC-only networks.

The first implementation models balanced positive-sequence converter operation in an otherwise unbalanced network. VSC and LCC currents are positive-sequence currents, so their phase powers can differ when terminal voltages are unbalanced. Negative-sequence controls and detailed unbalanced commutation require explicit physical models and parameters and are a later extension. Do not silently interpret unsupported settings as balanced operation.

## Balanced equivalence requirement

For balanced AC network data, balanced devices and equivalent converter controls, the coupled three-phase solution must reproduce the existing positive-sequence AC/DC solution within numerical solver tolerances. Compare positive-sequence bus voltages as complex phasors after aligning any island reference angles, DC bus voltages, branch and converter terminal currents, total three-phase active and reactive powers, losses, loading, control states and convergence. Apply the established system and phase bases and sign conventions; per-phase powers sum to the positive-sequence total. Phase voltages and converter currents must form the corresponding balanced positive-sequence sets. Small numerical differences are acceptable when justified by solver tolerances; systematic differences require investigation rather than relaxed tolerances.

This requirement covers VSC, LCC, bipolar and return-conductor configurations, both directions of transfer, limits and mixed networks. Use the existing balanced solver as a regression reference and also verify independent AC/DC KCL and energy balances, so shared implementation errors are not mistaken for correctness. Compare solutions only where both formulations implement the same physical model and control state.

## Vectorization requirement

All device equations, controls, residuals, derivatives, limits and result reconstruction must be vectorized across devices and phases, consistent with the existing numerical implementations. Compile topology and device/control index arrays once per island and reuse preallocated NumPy arrays and fixed sparse CSC structures throughout Newton iterations. Use array masks and indexed gathers/scatters for distinct station types, controls and active limits; accumulate shared-bus injections correctly when indices repeat. No Python loop over buses, phases, converters or branches in the iteration path. Sparse pattern construction may occur at setup or when a control change requires a structural rebuild; numerical updates should reuse the pattern. Where vectorization cannot express sparse assembly efficiently, use the project's established compiled numerical kernels rather than per-device Python loops, and document and benchmark the choice.

## Mathematical formulation

Use the existing three-phase AC voltage representation and nodal current balances, including existing neutral, grounding and common-mode handling. DC buses have real voltage variables and DC branches contribute their resistive current stamps. Preserve explicitly modeled positive, negative and return conductors and apply a physically justified DC voltage reference for each independent DC subgrid.

Collect the unknowns in a single vector containing independent AC voltage coordinates, DC voltages and converter/control variables. Its residual consists of AC nodal balances, DC nodal current balances, converter power and loss equations, and converter control and physical equations. For example, with current injections defined consistently at each terminal:

```text
F(x) = [ AC phase current balances
         DC nodal current balances
         VSC power balance, losses and control equations
         LCC bridge, reactive-power and control equations ] = 0
```

Each active control must replace an appropriate equation or variable so the system remains square. Detect missing references, incompatible or duplicate controls, disconnected terminals, invalid parameters and unsupported modes before solving; report the affected devices and islands. Use existing conventions for power signs, base quantities, DC pole polarity, losses and converter limits rather than introducing a second convention.

For each converter, obtain positive-sequence voltage from the three AC terminal phasors with the existing symmetrical-component convention. Transform its positive-sequence current back to phases and scatter those currents into the AC nodal balances. Keep the transformation and its derivatives vectorized. Handle low positive-sequence voltage explicitly according to a documented model: avoid unchecked divisions and report or apply the supported control transition rather than fabricating a current.

## Converter models

**VSC:** reuse the balanced solver's active and reactive power, DC terminal, loss and control semantics. Support the existing valid combinations of AC P/Q or voltage, DC voltage, and droop controls, including current or power limits and control transitions. Compute total three-phase AC power from the phase terminal voltages and currents, and enforce energy conservation with the DC terminals and losses. Explicitly define behavior at zero or low DC voltage and when limits conflict with controls.

**LCC:** reuse the existing bridge voltage, overlap, reactive consumption, firing/extinction angle and control equations, using positive-sequence AC voltage as the initial unbalanced-network approximation. Carry over current and power orders, angle limits, pole and return-bus conventions, control margins and switching behavior. Do not claim to model unbalanced commutation or negative-sequence effects with this approximation.

**DC network:** use the compiled active DC branches and converter terminals to form connected subgrids, KCL and result mappings. Account for explicit return buses and separate poles without merging independent conductors. Inactive devices and disconnected islands must not contribute. Identify floating or contradictory DC configurations rather than adding an implicit ground.

## Solver and integration

Build a dedicated vectorized formulation alongside the existing three-phase and balanced AC/DC formulations, reusing existing compiled data, solver interfaces and converter kernels where their contracts match. Keep numerical data in typed arrays, with precomputed converter-to-bus mappings and index arrays for control categories. Reuse shared converter equations instead of copying their physical logic; extend or factor kernels where needed so balanced and unbalanced solvers stay consistent.

Assemble the complete sparse Jacobian, including derivatives through the positive-sequence transform, AC current injections, DC network, losses and controls. Keep the sparse structure and value updates consistent with the project's solver infrastructure. Control switching must update masks, equation ownership and any affected Jacobian structure atomically; implement explicit convergence and oscillation safeguards. Verify analytic derivatives numerically, including repeated bus indices and near-limit cases.

Use a balanced AC/DC solution as an optional starting point, expanding balanced AC phasors to three phases and mapping DC and converter values by stable device indices. A flat start must also be supported where the existing solver contract requires it. Initialization is only a starting point: the final result comes from the coupled unbalanced equations. Retain the existing AC-only route when appropriate and remove the active-converter rejection only when its supported cases are implemented and validated.

Return phase-resolved AC voltage, current and power; DC voltages and branch and converter terminal currents; total converter power, losses, loading, control state and convergence diagnostics. Preserve original device ordering across island slicing and report inactive devices consistently. Integrate with three-phase result tables, time-series/profile selection and EMT initialization, including the converter validation and valve tests that currently fall back to balanced results.

## Delivery stages

1. Specify sign, per-unit, grounding, control and result contracts against the current balanced and three-phase implementations. Identify reusable vectorized kernels and unsupported combinations.
2. Add the vectorized coupled AC/DC network and ideal VSC with fixed power and DC-voltage controls; verify balanced equivalence and unbalanced KCL.
3. Add existing VSC control modes, losses, droop, limits and control transitions, with complete Jacobian blocks.
4. Add LCC bridge equations, limits, controls, margin exchange, bipolar and return-bus handling, and mixed VSC/LCC networks.
5. Integrate results, profiles, island mapping and EMT seeding; restore three-phase seeding in converter-based EMT tests when supported.
6. Separately design and implement negative-sequence controls or unbalanced LCC commutation only when their physical data and desired behavior are specified.

Each stage must keep unsupported configurations explicit and preserve AC-only and balanced solver behavior. Measure iteration-path performance on representative large networks and confirm that device count does not introduce Python-level per-device work.

## Acceptance and verification

- Compare balanced three-phase solutions with the balanced AC/DC solver for VSC, LCC, bipolar, explicit-return and hybrid grids, including terminal powers, DC voltages, losses and controls.
- Exercise unbalanced loads and impedances with VSC and LCC stations; independently verify phase AC KCL, DC KCL and station energy balance, including shared converter buses.
- Check the complete analytic sparse Jacobian against numerical directional derivatives at ordinary operating points and on each smooth side of control and limit transitions.
- Test control limits, droop, margin exchange, low voltage, invalid or conflicting controls, inactive devices, islanding, missing references and isolated DC subgrids. Require clear diagnostics for unsupported or unsolvable cases.
- Verify original-index mapping, phase results, time profiles and EMT initialization end to end. Preserve existing AC-only three-phase regressions.
- Benchmark large multi-converter cases, sparse structure reuse and control switching; profile the Newton iteration to verify vectorized or compiled kernels and absence of per-device Python loops.
