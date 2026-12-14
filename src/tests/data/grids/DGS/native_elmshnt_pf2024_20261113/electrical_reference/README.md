# Native ElmShnt electrical references

30 unchanged PowerFactory 24.0.2.0 DGS 7 ASCII exports, generated on 13 November 2026. This is a purpose-built public test network, not the private BESS project. The native collector copies the existing VeraGrid shunt bench and restores the previously active project/study case.

The matrix crosses five electrical topologies (RLC, reactor, capacitor, damped RLC, C-type filter), delta/star connections, and zero/one/three connected units. All final native load flows and exports returned zero. Native tolerance was set to 1e-8. Each manifest entry records native consumed P/Q, voltage, exact electrical fields and source SHA256.

`export_native.py` is the submitted native collector. `PROVENANCE.json` identifies API job `84ddead5f45d4bba8be6063a3ad1e2cb`. Input DGS bytes are unchanged. The parent directory retains the earlier broader menu-option corpus; it does not have measured native trajectory references.

## Implemented conversion

The importer retains optional `rrea`, `xrea`, `ccap`, `c1`, `c2`, and `gparac`. Resistances/reactances are in ohms, capacitances in microfarads, and capacitor conductance in microsiemens. It reduces the exported circuit to per-step admittance in siemens, applies the delta-to-star factor of three where necessary, and converts to nominal-bus MW/MVAr using voltage squared. Layout data take precedence over inferred design ratings. Legacy files without layout columns still use the rating-based conversion.

Native `qtotn` and layout parameters are per step. Connected steps must multiply the per-step admittance, not reduce it. OFF remains a zero step while preserving later step increments. Continuous and discrete banks share the same electrical reduction, preserving reactor sign and damping losses; their native selector chooses the corresponding power-flow control mode when switchable. The separate RMS voltage-controller implementation now adds timed step changes; see `../controller_reference/README.md`.

A duplicated step-model reconstruction was removed. The shared converter allocates fixed-size step arrays and initializes G/B from their selected step. The conversion also accounts for nominal bus versus rated shunt voltage.

## Validation

Command from the worktree root (using the existing main-checkout environment):

```bash
/home/pablo/Desktop/eroots/VeraGrid/.venv/bin/python -m pytest -q src/tests/FileFormats/PowerFactory/test_dgs_elmshnt_native_workflow.py src/tests/FileFormats/PowerFactory/test_dgs_additional_runtime.py src/tests/FileFormats/PowerFactory/test_parse_dgs.py -k 'native_shunt_power_flow or discrete_native_shunt or shunt' --tb=short
```

Result: **35 passed, 196 deselected**. The 30 native comparisons check parsed source hashes, full circuit import, converged power flow, terminal voltage, consumed P/Q and connected-step index. Five topology cases also run explicit RMS initialization and 0.1 s baseline integration, checking mapped P/Q against the native operating point. Existing bank-step and parser tests also pass.

The voltage envelope is 1e-7 pu; consumed P and Q envelopes are 20 W and 50 VAr. Native float32 setpoints and finite-precision ASCII component exports prevent bit-exact parity; the C-type delta case amplifies capacitance rounding to about 22 VAr. These bounds are substantially below the original step-count and topology errors.

The electrical suite establishes the fundamental-frequency network and RMS operating point. The separate controller suite now validates automatic voltage-control step trajectories. Nonlinear EMT saturation/hysteresis, harmonic behavior, and unbalanced grounding response remain outside this change.

## Documentation clarification: controller versus saturation

The PowerFactory 2024 Filter/Shunt technical reference, sections 2, 4 and 5 (printed pages 29, 39 and 40), separates these features:

- The integrated controller supports voltage, reactive-power and power-factor control in load flow; it is also available in RMS for 3PH-D, 3PH-Y and 3PH-YN. It is not available in EMT.
- Inductor saturation is described for EMT. Its characteristic follows the two-winding-transformer formulation, with the shunt unsaturated inductance used as the reference and its linear reactance equal to 1 pu.
- The transformer reference section 6.2.1.1 / Table 6.1 defines two-slope and polynomial characteristics using knee flux, unsaturated reactance, saturated reactance, and the polynomial exponent. No measured table is required for these analytic modes. Sections 6.2.1.2 onward offer measured tables as alternatives.

Consequently, an empty saturation table is not by itself evidence of an incomplete model. The selected mode and required scalar parameters must determine completeness. Nonlinear shunt saturation must not be added to the RMS path merely because these EMT fields exist in DGS. The RMS voltage controller is now implemented and compared with native switching traces in the sibling controller reference directory. EMT saturation is a separate implementation.

Verified installed sources:
`trunk/File_formats_docs/PF_TechRef2024/TechRef/TechRef_Shunt.pdf`
`trunk/File_formats_docs/PF_TechRef2024/TechRef/TechRef_2-W-Transformer_3Phase.pdf`
