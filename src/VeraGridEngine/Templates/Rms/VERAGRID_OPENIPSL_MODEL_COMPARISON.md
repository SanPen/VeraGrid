# VeraGrid RMS and OpenIPSL electrical model inventory

Comparison of the local source trees. The counts are the pre-port baseline; the source table also includes the subsequently created target modules. These mappings identify candidate implementations, not equation-level equivalence or import-support certification. A candidate can have different equations, options or initialization; an unmatched name can have an equivalent under another name.

Scope: all `.mo` files under OpenIPSL `Electrical` except package declarations, including building blocks, partial classes, network, three-phase and control models; all Python modules under VeraGrid `Templates/Rms`, excluding package initializers. One source file may contain several models. OpenIPSL example and test models outside `Electrical` are not included.

Matching ignores case and punctuation, strips selected category prefixes from VeraGrid module names, and searches Python function/class names for digit-bearing model identifiers. OpenIPSL paths are relative to `/home/santi/Git/GitHub/OpenIPSL/OpenIPSL/Electrical`; VeraGrid paths are relative to this document. `—` means no filename candidate, not proven absence.

## Counts by OpenIPSL category

| Category | Files | Name candidates | No name candidate |
|---|---:|---:|---:|
| Banks | 7 | 0 | 7 |
| Branches | 12 | 0 | 12 |
| Buses | 5 | 0 | 5 |
| Controls | 133 | 41 | 92 |
| Essentials | 1 | 0 | 1 |
| Events | 5 | 0 | 5 |
| FACTS | 2 | 0 | 2 |
| GFCs | 50 | 0 | 50 |
| Loads | 20 | 0 | 20 |
| Machines | 21 | 7 | 14 |
| Renewables | 24 | 4 | 20 |
| Sensors | 3 | 0 | 3 |
| Solar | 20 | 0 | 20 |
| Sources | 5 | 0 | 5 |
| SystemBase.mo | 1 | 0 | 1 |
| ThreePhase | 55 | 0 | 55 |
| VSD | 2 | 0 | 2 |
| Wind | 24 | 0 | 24 |

Total: 390 OpenIPSL files; 486 VeraGrid RMS modules. Counts are files, not unique models.

## Port workflow file audit

The original 251-entry port target list has 246 of its exact target module paths
present. Of the five other entries, `PQLimsAndClamp` reuses the REGFMA1 clamp
implementation; BESS, PV and Wind use the shared partial renewable framework;
and `GFM_GFL_IBR` still needs the external EMT adapter described below. The
shared renewable framework does not yet cover every source configuration.

There are 243 of the exact test paths from that target list. The FCL and virtual
resistor variants share `tests/RMS/test_openipsl_regfma1_pq_variants.py`; the
other absent paths correspond to the removed duplicate base builder, the
reused clamp, the three partial renewable frameworks and the external adapter.
File existence is an inventory check, not evidence that the models are fully
equivalent or connected to DYR import. On 2026-12-14, the complete
`tests/RMS/test_openipsl_*.py` selection passed 993 tests; those tests do not
establish independent trajectory equivalence for every model.

## Removed duplicate implementations

| Removed implementation | Reused implementation | Reason |
|---|---|---|
| `_build_disabled_pss_block` in `synchronous_machines/plant.py` | `power_system_stabilizers/disabled_pss.py` | Both accept the same two stabilizer inputs and always return zero; the plant now composes the shared template. |
| `build_rotating_exciter_base_template` in `excitation_systems/rotating_exciter_base.py` | `excitation_systems/rotating_exciter.py` | Both generated builders instantiated the same concrete integrator. The source base permits replacing that block, which the removed implementation did not support; the shared core remains for the other exciter variants. |
| `converters/regfma1_pq_lims_and_clamp.py` | `converters/regfma1_regfma1.py` with its default clamp | Both built the same P/Q droop and clamp realization with identical inputs and output convention. The retained model also exposes the other built-in limiter selections. |

## Existing frameworks and similar components

`renewable_controls/renewable_partial_chain.py` already composes a renewable current source with electrical, plant and optional wind controls, so separate duplicate BESS, PV and Wind framework ports have not been added. `reecb1_assembly.py` separately connects a restricted local REECB1/REGCA1 configuration and can attach an embedded irradiance profile to its active-power reference. A two-bus study exercises that path after DYR import. General REECB1 and REECCU1 composition, remote plant measurements and plant-frequency response still need work.

Similar models are retained when their behavior differs. The current-source host and the frequency estimator embedded in `solar_pv_generation/pvd1_plant.py` cover subsets of ElmGenstat and StaVmea respectively; their external orientation or reference-frame options differ. The standalone ConstantPower governor follows its input continuously, whereas the power-plant default holds its initial value. The legacy and current REGFMA1 limiters also differ in initialization and, for the active limiter, lower-integrator gain.

Further reviewed near matches include ConstantExcitation (the plant default holds its initial field while the standalone component follows its input), the GGOV1 acceleration path (trial-dependent history versus a fixed-step standalone component), and the OpenIPSL VSource (additional base conversion and diagnostic ports). URST5T and ST5B arrange commutation and limiter paths differently; ESURRY and AC1A have different feedback and limiter structures. These are not listed as removed duplicates.

OpenIPSL PSAT PQ with `forcePQ=True` has the same constant-power behavior as the existing `Load` catalogue model, which remains the reusable choice for that mode. The catalogue exposes the distinct voltage-limited PQ mode: it retains constant power within its voltage limits and uses the source quadratic law outside them. Its adapter converts the source consumption sign and initializes from the assigned solved load, including starting voltages outside the limits.

OpenIPSL PSAT ExponentialRecovery and the existing CGMES `LoadGenericNonLinear` exponential-recovery mode have the same continuous equations after dividing each OpenIPSL recovery state by its time constant. The catalogue reuses the CGMES implementation with solved-load initialization and OpenIPSL-equivalent defaults. The standalone OpenIPSL builder remains because its positive consumption ports, W/var construction parameters, state scaling and initialization contract differ from the CGMES builder's generation-positive network ports and imported parameter placeholders.

## OpenIPSL companion DYR importer

The OpenIPSL library tree itself does not contain a DYR parser. The companion [BabelGrid transformer](https://github.com/ALSETLab/NYPAModelTransformation) contains an [ANDES-derived DYR reader](https://github.com/ALSETLab/NYPAModelTransformation/blob/master/ModelTransf-Tool/Prototype/src/andes_dyr/psse_dyr.py) and a [RAW/DYR-to-OpenIPSL translator](https://github.com/ALSETLab/NYPAModelTransformation/blob/master/ModelTransf-Tool/Prototype/src/psse2mo.py). The reader groups slash-terminated records by model name; the translator chooses from explicit machine and controller lists and writes corresponding Modelica assemblies. Its code includes WT4G1/WT4E1 handling but no WT3G1/WT3E1/WT3T1/WT3P1 handling, so it does not settle the ACTIVS WT3 initialization or aggregation questions. STBSVC occurs in its model-name list alone and should not be assumed to have a complete SVC attachment. Its example cases and recorded trajectories are useful independent test inputs; a listed model name is not proof of complete conversion.

A parse audit of the companion's 37 SMIB DYR examples found five invalid records. Two direct REGCAU1 records and one each of REECBU1 and REECCU1 contain malformed numeric tokens with a second decimal point; the parser preserves and rejects those tokens. The IEEEG1 example omits the two secondary-machine selector fields required by the independently reviewed ANDES layout and is rejected as incomplete. Direct REGCAU1, REECBU1 and REECCU1 field layouts are now recognized under revisions 33–36; the independent samples are version-33-style, so later-release matching is inherited-format coverage rather than separate source verification. REECBU1 and REECCU1 parsing does not imply a runnable converted assembly, and REGCAU1 conversion remains limited to the reviewed version-33 path. The original source examples are not redistributed here.

A further parser-only check used all nine non-SMIB companion DYR files with their revision-33 RAW headers: Ren, Brazilian 7-bus, IEEE14, 23-bus, two Icelandic variants, Nordic44, and both basic verification files. All 1,166 records parsed as valid, with none rejected. Two local ANDES examples with revision-33 RAW files, `andes/cases/nordic44/N44_BC.dyr` and `docs/source/gallery/cases/wecc179/wecc179.dyr`, likewise yielded 293 and 29 valid records respectively. These counts establish parsing only; they do not establish native conversion or numerical behavior. Other local ANDES cases use revision-32 RAW headers and are outside the requested revision-33-and-later scope.

VeraGrid imported BabelGrid's [IEEE 14-bus RAW and DYR example](https://github.com/ALSETLab/NYPAModelTransformation/tree/master/ModelTransf-Tool/Prototype/examples/bus-14): all five generators received dynamic models and all 14 DYR records converted. The [reproducible benchmark](../../../../benchmarks/babelgrid_ieee14/) also runs a two-second RMS load-step study using the copied source inputs. It does not compare the trajectory against BabelGrid.

The separate [BabelGrid single-machine TGOV1 benchmark](../../../../benchmarks/babelgrid_smib_tgov1/) compares a two-second trajectory against the independent source results. Its maximum speed difference is `8.1013e-5` pu and maximum bus-voltage difference is `2.7406e-4` pu; the benchmark README records the inputs and method.

The separately checked local ANDES `andes/io/psse-dyr.yaml` maps REGCA1, REECA1 and the newer WTDTA1/WTARA1/WTPTA1/WTTQA1 family, but has no WT3 or WT4 records. It maps GGOV1 to a TGOV1 substitute using droop alone, so that path cannot validate the full GGOV1 or its acceleration override. ANDES retains the sixteen REECA1 voltage/current points; repeated zero voltages lead to undefined slopes in its current-limit table and do not establish that the table should be bypassed. ANDES also maps REECB1, but its voltage PI input, PI anti-windup and direct-Q voltage measurement differ from VeraGrid's OpenIPSL-based REECB1 port. Version-33 local fixed-Q, power-factor and restricted voltage modes have connected tests; simultaneous voltage and outer reactive integrals use WECC-style hard-clamped states with linked antiwindup for both priorities. Connected backward-Euler tests cover fixed and moving current bounds, saturation and release; other solver/backend combinations and source-specific antiwindup trajectories need further validation. See `VERAGRID_RMS_ANDES_AUDIT.md` for the wider equation-level comparison.

REECB1's OpenIPSL ramp convention clips `Pref - Pord` before dividing by `Tpord`, so its maximum state ramp is `dPmax/Tpord`. The DYR binding now selects a separate WECC convention, which limits the power-order derivative in pu/s and enforces nonwindup power bounds; a connected reference-step test checks the rate. ANDES adds a separate rate-limited reference filter, so source-specific trajectory comparison remains needed. A restricted local REPCAU1 Q-control neighbor imports with frequency response disabled and has a connected reactive-reference step test; broader plant configurations remain rejected.

ANDES also maps ST2CUT's two measurement selectors. VeraGrid imports revisions 33–36 through its dual-input IEE2ST realization, with voltage cutoffs measured relative to initialized terminal voltage as shown in the [NEPLAN model diagram](https://www.neplan.ch/wp-content/uploads/2015/08/Nep_PSSs.pdf#page=40). Disabled, local speed, electromagnetic torque, accelerating power and local or remote voltage measurements are supported; unreviewed selector modes are rejected. The existing single-input ST2CUT benchmark template is not used as a substitute for the two-input source model.

For ST2CUT selector 4, VeraGrid uses shaft accelerating power `(Tm - Te) * omega` on machine base. The local ANDES implementation uses mechanical torque relative to its initial value instead. A connected load-step test exercises VeraGrid's signal, but this difference requires an independent reference trajectory before the selector can be considered cross-tool verified.

## Reviewed high-priority gaps

| Model | Finding |
|---|---|
| GFM_GFL_IBR | OpenIPSL's model is a three-phase EMT bridge and R-L-C filter controlled by a separately licensed sampled external library. It is not a native RMS model. VeraGrid has EMT FMU hosting, but no direct host for this adapter or verified FMU packaging and coupling for this model; see the external-host requirements below. |
| GGOV1 | VeraGrid has a governor template and DYR binding, including the acceleration limiter. Connected load-rejection tests exercise it with backward Euler and both adaptive BDF solvers; an independent source trajectory comparison remains needed. OpenIPSL has a separate acceleration limiter. |
| WEHGOV | The governor and turbine source components use different inverse power-flow lookup rules above the turbine's sixth power point. The turbine falls back to its second segment there, while the governor continues through its later points; the resulting initial flow and gate can disagree. |
| WT3G1, WT3E1, WT3T1, WT3P1 | Version-33 records convert as one assembly with VARFLG=1 and VLTFLG=0 or 1, positive turbine count and individual turbine rating, and initial active power at or below PSET. Rated or above-rated wind and zero or negative minimum pitch are supported when the computed initial angle is within the pitch limits; positive minimum pitch and below-rated wind remain unresolved. At rated wind with negative minimum, initial blade pitch is zero and the aerodynamic reference is the negative minimum. Above rated wind, both use the positive wind-derived angle. The corrected VLTFLG=0 bypass initializes the generator voltage command directly; conversion uses the voltage-integrator branch. A remote AC-bus regulator measurement is supported with XC=0, while remote branch measurements remain unresolved. Unequal machine and system bases also require XC=0. Connected disturbance tests cover rated and above-rated wind, negative minimum pitch, unequal bases, both VLTFLG choices and scalar/vectorized remote-voltage measurement. DYR initialization uses solved bus voltage and per-generator P/Q; PV and fixed-Q cases run on both backends, including solved PV Q different from RAW QG. Original ACTIVSg70k bus 891 records with negative minimum pitch import; this is not a full-network simulation. |
| REECA1 | VeraGrid has native controls and imports supported source records; all-zero current-limit curves lack distinct interpolation points and remain unresolved. |
| EXAC2 | VeraGrid has a template and import, including the source fit for positive nonmonotone saturation samples. The converter reports that the resulting curve does not interpolate those samples. |
| EXST1 | Existing builder in `synchronous_machines/genrou_exc_gov_rms_template.py` and DYR binding; the module filename alone does not reveal it. |
| ESST4B | Existing builder in `excitation_systems/exc_st4b.py` and DYR binding. Its limiter behavior needs equation-level comparison, as discussed in the ANDES audit. |
| GGOV1DU | Existing DYR binding uses the GGOV1 template with deadband settings and acceleration path. A separate connected comparison for this variant remains needed. |
| STBSVC | Version-33 CSVGN1 also imports standalone with zero supplementary input. CSVGN1/STBSVC records can form an SVC assembly when the first input selects a converted remote machine's system-base accelerating power or directed branch active power and the second selects no signal, local or remote AC-bus voltage, or local system-base reactive power. Scalar and vectorized power-balance RMS runs pass a connected load-rejection test; Branch power resolves against the assigned branch model when the RMS problem factory builds the problem; a missing terminal-power output is rejected. Remote bus frequency and the current selector remain unsupported. CSVGN1's thyristor and zero-lead regulator reversal resets occur at accepted steps without substep event localization. |
| Legacy REGFMA1 limiter and droop components | Standalone and composite limiter templates preserve the legacy source's operating-point-dependent integrator initialization. The active limiter also retains its unit-gain lower integrator. The legacy composites refer to base classes absent from the source tree, so their ports use the surviving current base; complete REGFMA1 variants remain to be implemented. |
| WT4G1, WT4E1 | Version-33 two-record assemblies support unequal machine/system bases and local or remote AC-bus voltage regulation. Connected fixed-Q and PV tests verify 50 and 100 MVA machines on a 100 MVA system initialize from their individual solved P/Q allocations and retain the expected power/current base conversion during a disturbance. The imported assembly now seeds terminal voltage from the solved network. The tested PV reactive allocation differs from RAW QG. Additional neighboring records are rejected, and unequal-base behavior needs an independent transient trajectory. Conversion selects the OpenIPSL test configuration that holds the WindVar KIV path; the KIV value is retained. |
| ElmGenstat | The existing `renewable_controls/current_source_host.py` implements the voltage-aligned current-source case with the opposite reactive-current sign convention. `solar_pv_generation/pvd1_plant.py` also embeds the voltage-aligned equations with a voltage floor. The standalone port additionally exposes the source's external sine/cosine orientation; it has been checked in a connected polar RMS network. |
| StaVmea | The existing `solar_pv_generation/pvd1_plant.py` embeds a voltage-based frequency estimator. The standalone port also exposes the reference-machine frame, so the two are not complete substitutes in every configuration. |
| EMTPTransformer, EMTPTransformerZeroSeq | The native composite models replace the single-phase unit's second-order voltage filter with an ideal transformer relation. Their `f_cut` parameter therefore does not affect the equations; reproducing the source filter requires handling the resulting higher-index network equations. |
| SCRX9 | The native template uses a continuous realization; the source component uses sampled fixed-step integration and a zero-order hold. Short time constants and responses between sample instants therefore differ. |
| PSAT AVRTypeII, PSSTypeI, PSSTypeIII, STATCOM, TCSC | With windup guard disabled, the native models reset wound-up lag memory on reversal at accepted step boundaries. The source reset is an event; reversal is not yet localized within a step. |
| Generic ULTC | The native timer now pauses in the deadband and retains its elapsed delay; tap-step limits follow the source's pre-step conditions, including its possible final step below the nominal minimum. Deadband crossings are interpolated between accepted samples rather than solved as continuous Modelica events; independent switching sequences remain to be compared. |
| IrradianceToPower | Solar radiation and array temperature can be supplied as external inputs or embedded time/value tables. Supplied tables use linear interpolation and last-two-point extrapolation, with zero output before time zero; single-row tables are constant. Repeated time points represent jumps, and every table knot requests a solver boundary. Symbolic, vectorized runtime and boundary-dispatch tests cover the tables; a connected PV trajectory has not been compared with OpenIPSL. |

## OpenIPSL files and VeraGrid candidate modules

| OpenIPSL path | Declaration | VeraGrid candidate modules |
|---|---|---|
| `Banks/PSSE/CSVGN1.mo` | model | `voltage_compensators/csvgn1.py` |
| `Banks/PSSE/SVC.mo` | model | `voltage_compensators/svc.py` |
| `Banks/PSSE/Shunt.mo` | model | `voltage_compensators/shunt.py` |
| `Banks/PwCapacitorBank.mo` | model | `voltage_compensators/pw_capacitor_bank.py` |
| `Banks/PwCapacitorBankWithModification.mo` | model | `voltage_compensators/pw_capacitor_bank_with_modification.py` |
| `Banks/PwShunt.mo` | model | `voltage_compensators/pw_shunt.py` |
| `Banks/Simulink/Shunt.mo` | model | `voltage_compensators/simulink_shunt.py` |
| `Branches/Generic/ULTC.mo` | model | `transformers/ultc.py` |
| `Branches/PSAT/PhaseShiftingTransformer.mo` | model | `transformers/phase_shifting_transformer.py` |
| `Branches/PSAT/ThreeWindingTransformer.mo` | model | `transformers/three_winding_transformer.py` |
| `Branches/PSAT/TwoWindingTransformer.mo` | model | `transformers/two_winding_transformer.py` |
| `Branches/PSAT/ULTC_VoltageControl.mo` | model | `transformers/ultc_voltage_control.py` |
| `Branches/PSSE/TwoWindingTransformer.mo` | model | `transformers/openipsl_psse_two_winding_transformer.py` |
| `Branches/PwLine.mo` | model | `line/pw_line.py` |
| `Branches/Simulink/LTC/LTC.mo` | model | `transformers/ltc.py` |
| `Branches/Simulink/LTC/LTC_deadband.mo` | model | `transformers/ltc_deadband.py` |
| `Branches/Simulink/LTC/LTC_lookup.mo` | model | `transformers/ltc_lookup.py` |
| `Branches/Simulink/LTC/LTC_quantizer.mo` | model | `transformers/ltc_quantizer.py` |
| `Branches/Simulink/LTC/LTC_switch.mo` | model | `transformers/ltc_switch.py` |
| `Buses/Bus.mo` | model | `buses/bus.py` |
| `Buses/BusExt.mo` | model | `buses/bus_ext.py` |
| `Buses/InfiniteBus.mo` | model | `buses/infinite_bus.py` |
| `Buses/InternalBus.mo` | model | `buses/internal_bus.py` |
| `Buses/PVBus.mo` | model | `buses/pv_bus.py` |
| `Controls/CGMES/ES/ExcSEXS.mo` | model | `excitation_systems/exc_sexs.py` |
| `Controls/CGMES/TG/GovHydroIEEE0.mo` | model | `governors/gov_hydro_ieee0.py` |
| `Controls/IEEE_CIGRE/GFM/Components/EMTPGrid.mo` | model | `converters/cigre_gfm_emtp_grid.py` |
| `Controls/IEEE_CIGRE/GFM/Components/EMTPTransformer.mo` | model | `converters/cigre_gfm_emtp_transformer.py` |
| `Controls/IEEE_CIGRE/GFM/Components/EMTPTransformerZeroSeq.mo` | model | `converters/cigre_gfm_emtp_transformer_zero_seq.py` |
| `Controls/IEEE_CIGRE/GFM/Components/GridFrequencyStep.mo` | model | `converters/cigre_gfm_grid_frequency_step.py` |
| `Controls/IEEE_CIGRE/GFM/Components/GridWithFault.mo` | model | `converters/cigre_gfm_grid_with_fault.py` |
| `Controls/IEEE_CIGRE/GFM/Components/Line_R.mo` | model | `converters/cigre_gfm_line_r.py` |
| `Controls/IEEE_CIGRE/GFM/Components/NonIdealTransformer.mo` | model | `converters/cigre_gfm_non_ideal_transformer.py` |
| `Controls/IEEE_CIGRE/GFM/Components/ShortFault.mo` | model | `converters/cigre_gfm_short_fault.py` |
| `Controls/IEEE_CIGRE/GFM/Components/SmoothShortFault.mo` | model | `converters/cigre_gfm_smooth_short_fault.py` |
| `Controls/IEEE_CIGRE/GFM/Components/SmoothSwitch.mo` | model | `converters/cigre_gfm_smooth_switch.py` |
| `Controls/IEEE_CIGRE/GFM/Components/TransformerSubcircuitZeroZsec.mo` | model | `converters/cigre_gfm_transformer_subcircuit_zero_zsec.py` |
| `Controls/IEEE_CIGRE/GFM/Components/VoltageCurrentSensor.mo` | model | `converters/cigre_gfm_voltage_current_sensor.py` |
| `Controls/IEEE_CIGRE/GFM/Components/ZeroCrossingDetector.mo` | model | `converters/cigre_gfm_zero_crossing_detector.py` |
| `Controls/IEEE_CIGRE/GFM/Functions/count.mo` | function | — |
| `Controls/IEEE_CIGRE/GFM/Functions/sampleTime.mo` | function | — |
| `Controls/IEEE_CIGRE/GFM/Functions/step.mo` | other | — |
| `Controls/IEEE_CIGRE/GFM/GFM_GFL_IBR.mo` | model | — |
| `Controls/IEEE_CIGRE/GFM/Instance.mo` | function | — |
| `Controls/IEEE_CIGRE/GFM/Records/PSCAD.mo` | record | — |
| `Controls/IEEE_CIGRE/GFM/Records/ParameterSet.mo` | record | — |
| `Controls/IEEE_CIGRE/Provenance.mo` | other | — |
| `Controls/IEEE_CIGRE/README.mo` | model | — |
| `Controls/IEEE_CIGRE/SCRX9/Functions/count.mo` | function | — |
| `Controls/IEEE_CIGRE/SCRX9/Functions/sampleTime.mo` | function | — |
| `Controls/IEEE_CIGRE/SCRX9/Functions/step.mo` | other | — |
| `Controls/IEEE_CIGRE/SCRX9/Instance.mo` | function | — |
| `Controls/IEEE_CIGRE/SCRX9/SCRX9.mo` | model | `excitation_systems/scrx9.py` |
| `Controls/PSAT/AVR/AVRTypeI.mo` | model | `excitation_systems/avr_type_i.py` |
| `Controls/PSAT/AVR/AVRTypeII.mo` | model | `excitation_systems/avr_type_ii.py` |
| `Controls/PSAT/AVR/AVRtypeIII.mo` | model | `excitation_systems/avr_type_iii.py` |
| `Controls/PSAT/OEL/FieldCurrent.mo` | model | `excitation_limiters/psat_field_current.py` |
| `Controls/PSAT/OEL/OEL.mo` | model | `excitation_limiters/psat_oel.py` |
| `Controls/PSAT/PSS/PSSTypeI.mo` | model | `power_system_stabilizers/pss_type_i.py` |
| `Controls/PSAT/PSS/PSSTypeII.mo` | model | `power_system_stabilizers/pss_type_ii.py` |
| `Controls/PSAT/PSS/PSSTypeIII.mo` | model | `power_system_stabilizers/pss_type_iii.py` |
| `Controls/PSAT/TG/TGTypeI.mo` | model | `governors/tg_type_i.py` |
| `Controls/PSAT/TG/TGTypeII.mo` | model | `governors/tg_type_ii.py` |
| `Controls/PSAT/TG/TGTypeIII.mo` | model | `governors/tg_type_iii.py` |
| `Controls/PSAT/TG/TGTypeIV.mo` | model | `governors/tg_type_iv.py` |
| `Controls/PSAT/TG/TGTypeV.mo` | model | `governors/tg_type_v.py` |
| `Controls/PSAT/TG/TGTypeVI.mo` | model | `governors/tg_type_vi.py` |
| `Controls/PSSE/COMP/IEEEVC.mo` | model | `voltage_compensators/ieeevc.py` |
| `Controls/PSSE/ES/AC7B.mo` | model | `excitation_systems/ac7b.py`, `excitation_systems/exc_ieee_ac7b.py` |
| `Controls/PSSE/ES/AC8B.mo` | model | `excitation_systems/ac8b.py`, `excitation_systems/exc_ac8b.py`, `excitation_systems/esac8b.py`, `excitation_systems/exc_ieee_ac8b.py` |
| `Controls/PSSE/ES/BaseClasses/BaseExciter.mo` | partial model | — |
| `Controls/PSSE/ES/BaseClasses/RectifierCommutationVoltageDrop.mo` | model | `excitation_systems/rectifier_commutation_voltage_drop.py` |
| `Controls/PSSE/ES/BaseClasses/RotatingExciter.mo` | model | `excitation_systems/rotating_exciter.py` |
| `Controls/PSSE/ES/BaseClasses/RotatingExciterBase.mo` | model | `excitation_systems/rotating_exciter_base.py` |
| `Controls/PSSE/ES/BaseClasses/RotatingExciterLimited.mo` | model | `excitation_systems/rotating_exciter_limited.py` |
| `Controls/PSSE/ES/BaseClasses/RotatingExciterWithDemagnetization.mo` | model | `excitation_systems/rotating_exciter_with_demagnetization.py` |
| `Controls/PSSE/ES/BaseClasses/RotatingExciterWithDemagnetizationLimited.mo` | model | `excitation_systems/rotating_exciter_with_demagnetization_limited.py` |
| `Controls/PSSE/ES/BaseClasses/RotatingExciterWithDemagnetizationVarLim.mo` | model | `excitation_systems/rotating_exciter_with_demagnetization_var_lim.py` |
| `Controls/PSSE/ES/BaseClasses/SelectLogic.mo` | model | `excitation_systems/select_logic.py` |
| `Controls/PSSE/ES/BaseClasses/calculate_dc_exciter_params.mo` | function | — |
| `Controls/PSSE/ES/BaseClasses/invFEX.mo` | function | — |
| `Controls/PSSE/ES/ConstantExcitation.mo` | model | `excitation_systems/constant_excitation.py` |
| `Controls/PSSE/ES/DC4B.mo` | model | `excitation_systems/dc4b.py`, `excitation_systems/exc_ieee_dc4b.py` |
| `Controls/PSSE/ES/ESAC1A.mo` | model | `excitation_systems/esac1a.py` |
| `Controls/PSSE/ES/ESAC2A.mo` | model | `excitation_systems/esac2a.py` |
| `Controls/PSSE/ES/ESDC1A.mo` | model | `excitation_systems/esdc1a.py` |
| `Controls/PSSE/ES/ESDC2A.mo` | model | `excitation_systems/esdc2a.py`, `excitation_systems/esdc2a_exciter_rms_template.py` |
| `Controls/PSSE/ES/ESST1A.mo` | model | `excitation_systems/esst1a.py` |
| `Controls/PSSE/ES/ESST2A.mo` | model | `excitation_systems/esst2a.py` |
| `Controls/PSSE/ES/ESST4B.mo` | model | `excitation_systems/exc_st4b.py` |
| `Controls/PSSE/ES/ESURRY.mo` | model | `excitation_systems/esurry.py` |
| `Controls/PSSE/ES/EXAC1.mo` | model | `excitation_systems/exac1.py`, `excitation_systems/exac1a.py` |
| `Controls/PSSE/ES/EXAC2.mo` | model | `excitation_systems/exac2.py` |
| `Controls/PSSE/ES/EXBAS.mo` | model | `excitation_systems/exbas.py` |
| `Controls/PSSE/ES/EXNI.mo` | model | `excitation_systems/exni.py` |
| `Controls/PSSE/ES/EXST1.mo` | model | `synchronous_machines/genrou_exc_gov_rms_template.py` |
| `Controls/PSSE/ES/IEEET1.mo` | model | `excitation_systems/ieeet1.py` |
| `Controls/PSSE/ES/IEEET2.mo` | model | `excitation_systems/ieeet2.py` |
| `Controls/PSSE/ES/IEEEX1.mo` | model | `excitation_systems/ieeex1.py`, `excitation_systems/ieeex1_ieeest_rms_template.py` |
| `Controls/PSSE/ES/SCRX.mo` | model | `excitation_systems/exc_scrx.py`, `excitation_systems/scrx.py` |
| `Controls/PSSE/ES/SEXS.mo` | model | `excitation_systems/exc_sexs.py`, `excitation_systems/sexs.py` |
| `Controls/PSSE/ES/ST5B.mo` | model | `excitation_systems/st5b.py`, `excitation_systems/exc_ieee_st5b.py` |
| `Controls/PSSE/ES/URST5T.mo` | model | `excitation_systems/urst5t.py` |
| `Controls/PSSE/OEL/IF_comparisor.mo` | model | `excitation_limiters/psse_if_comparisor.py` |
| `Controls/PSSE/OEL/OEL.mo` | model | `excitation_limiters/psse_oel.py` |
| `Controls/PSSE/PSS/BaseClasses/BasePSS.mo` | partial model | — |
| `Controls/PSSE/PSS/DisabledPSS.mo` | model | `power_system_stabilizers/disabled_pss.py` |
| `Controls/PSSE/PSS/IEE2ST.mo` | model | `power_system_stabilizers/iee2st.py` |
| `Controls/PSSE/PSS/IEEEST.mo` | model | `power_system_stabilizers/ieeest.py` |
| `Controls/PSSE/PSS/PSS2A.mo` | model | `power_system_stabilizers/pss2a.py` |
| `Controls/PSSE/PSS/PSS2B.mo` | model | `power_system_stabilizers/pss2_b.py`, `power_system_stabilizers/pss2b.py` |
| `Controls/PSSE/PSS/STAB2A.mo` | model | `power_system_stabilizers/pss_stab2a.py`, `power_system_stabilizers/stab2a.py` |
| `Controls/PSSE/PSS/STAB3.mo` | model | `power_system_stabilizers/stab3.py` |
| `Controls/PSSE/PSS/STABNI.mo` | model | `power_system_stabilizers/stabni.py` |
| `Controls/PSSE/PSS/STBSVC.mo` | model | `power_system_stabilizers/stbsvc.py` |
| `Controls/PSSE/Relays/BaseClasses/BusFrequency.mo` | model | `protection_relays/bus_frequency.py` |
| `Controls/PSSE/Relays/BaseClasses/FRQTPATStage.mo` | block | `protection_relays/frqtpat_stage.py` |
| `Controls/PSSE/Relays/BaseClasses/StepDetector.mo` | block | `protection_relays/step_detector.py` |
| `Controls/PSSE/Relays/BaseClasses/VTGTPATStage.mo` | block | `protection_relays/vtgtpat_stage.py` |
| `Controls/PSSE/Relays/BaseClasses/VoltageMagnitude.mo` | model | `protection_relays/voltage_magnitude.py` |
| `Controls/PSSE/Relays/BaseClasses/ZeroDelayTrip.mo` | type | — |
| `Controls/PSSE/Relays/FRQTPAT.mo` | model | `protection_relays/frqtpat.py` |
| `Controls/PSSE/Relays/VTGTPAT.mo` | model | `protection_relays/vtgtpat.py` |
| `Controls/PSSE/TG/BaseClasses/BaseGovernor.mo` | partial model | — |
| `Controls/PSSE/TG/BaseClasses/GGOV1/AccelerationLimiter.mo` | model | `governors/acceleration_limiter.py` |
| `Controls/PSSE/TG/BaseClasses/GGOV1/Dm_select.mo` | block | `governors/dm_select.py` |
| `Controls/PSSE/TG/BaseClasses/GGOV1/Flag.mo` | block | `governors/flag.py` |
| `Controls/PSSE/TG/BaseClasses/GGOV1/LoadLimiter.mo` | model | `governors/load_limiter.py` |
| `Controls/PSSE/TG/BaseClasses/GGOV1/LoadLimiterDU.mo` | model | `governors/load_limiter_du.py` |
| `Controls/PSSE/TG/BaseClasses/GGOV1/Min_select.mo` | block | `governors/min_select.py` |
| `Controls/PSSE/TG/BaseClasses/GGOV1/PIDGovernor.mo` | model | `governors/pid_governor.py` |
| `Controls/PSSE/TG/BaseClasses/GGOV1/PIDGovernorDU.mo` | model | `governors/pid_governor_du.py` |
| `Controls/PSSE/TG/BaseClasses/GGOV1/R_select.mo` | block | `governors/r_select.py` |
| `Controls/PSSE/TG/BaseClasses/GGOV1/Turbine.mo` | model | `governors/turbine.py` |
| `Controls/PSSE/TG/BaseClasses/WEHGOV/Governor.mo` | model | `governors/governor.py` |
| `Controls/PSSE/TG/BaseClasses/WEHGOV/Turbine.mo` | model | `governors/wehgov_turbine.py` |
| `Controls/PSSE/TG/ConstantPower.mo` | model | `governors/constant_power.py` |
| `Controls/PSSE/TG/DEGOV.mo` | model | `governors/degov.py` |
| `Controls/PSSE/TG/GAST.mo` | model | `governors/gast.py`, `governors/gov_gast.py` |
| `Controls/PSSE/TG/GGOV1.mo` | model | `governors/ggov1.py`, `governors/ggov1d.py` |
| `Controls/PSSE/TG/GGOV1DU.mo` | model | `governors/ggov1.py` (GGOV1DU configuration) |
| `Controls/PSSE/TG/HYGOV.mo` | model | `governors/hygov.py` |
| `Controls/PSSE/TG/IEEEG1.mo` | model | `governors/ieeeg1.py`, `governors/ieeeg1_governor_rms_template.py`, `governors/ieeeg1d.py` |
| `Controls/PSSE/TG/IEEEG2.mo` | model | `governors/ieeeg2.py` |
| `Controls/PSSE/TG/IEESGO.mo` | model | `governors/ieesgo.py` |
| `Controls/PSSE/TG/TGOV1.mo` | model | `governors/tgov1.py`, `common/auxiliary_functions.py`, `governors/tgov1d.py`, `synchronous_machines/gencls_rms_template.py`, `synchronous_machines/genrou_exc_gov_rms_template.py` |
| `Controls/PSSE/TG/WEHGOV.mo` | model | `governors/wehgov.py` |
| `Controls/PSSE/TG/WPIDHY.mo` | model | `governors/wpidhy.py` |
| `Controls/PSSE/TG/WSIEG1.mo` | model | `governors/wsieg1.py` |
| `Controls/PSSE/UEL/MNLEX2.mo` | model | `excitation_limiters/mnlex2.py` |
| `Controls/Simulink/ES/ExcitationSystem.mo` | model | `excitation_systems/simulink_excitation_system.py` |
| `Controls/Simulink/ES/ExcitationSystemKp0.mo` | model | `excitation_systems/simulink_excitation_system_kp0.py` |
| `Controls/Simulink/OEL/OEL.mo` | model | `excitation_limiters/simulink_oel.py` |
| `Controls/Simulink/PSS/PSS.mo` | model | `power_system_stabilizers/simulink_pss.py` |
| `Controls/Simulink/TG/Governor.mo` | model | `governors/simulink_governor.py` |
| `Controls/Simulink/TG/TurbinePm.mo` | model | `governors/simulink_turbine_pm.py` |
| `Controls/Simulink/TG/TurbineTm.mo` | model | `governors/simulink_turbine_tm.py` |
| `Essentials/pfComponent.mo` | partial model | — |
| `Events/Breaker.mo` | model | `buses/breaker.py` |
| `Events/GeneratorBreaker.mo` | model | `buses/generator_breaker.py` |
| `Events/PwFault.mo` | model | `buses/pw_fault.py` |
| `Events/PwFaultPQ.mo` | model | `buses/pw_fault_pq.py` |
| `Events/PwFaultSmooth.mo` | model | `buses/pw_fault_smooth.py` |
| `FACTS/PSAT/STATCOM.mo` | model | `voltage_compensators/statcom.py` |
| `FACTS/PSAT/TCSC.mo` | model | `voltage_compensators/tcsc.py` |
| `GFCs/GFMs/REGFMA1/Components/BasicComponentsAndCntrlSchemes/Base/PFdrpCntrlSchemeBase.mo` | partial model | — |
| `GFCs/GFMs/REGFMA1/Components/BasicComponentsAndCntrlSchemes/Base/QVdrpCntrlSchemeBase.mo` | partial model | — |
| `GFCs/GFMs/REGFMA1/Components/BasicComponentsAndCntrlSchemes/LPFilter.mo` | model | `converters/regfma1_lp_filter.py` |
| `GFCs/GFMs/REGFMA1/Components/BasicComponentsAndCntrlSchemes/PFdrp.mo` | model | `converters/regfma1_p_fdrp.py` |
| `GFCs/GFMs/REGFMA1/Components/BasicComponentsAndCntrlSchemes/PFdrpScheme.mo` | model | `converters/regfma1_p_fdrp_scheme.py` |
| `GFCs/GFMs/REGFMA1/Components/BasicComponentsAndCntrlSchemes/QVdrp.mo` | model | `converters/regfma1_q_vdrp.py` |
| `GFCs/GFMs/REGFMA1/Components/BasicComponentsAndCntrlSchemes/QVdrpCntrlScheme.mo` | model | `converters/regfma1_q_vdrp_cntrl_scheme.py` |
| `GFCs/GFMs/REGFMA1/Components/CurrentLimiters/Base/PartialCurrentLimiter.mo` | partial model | — |
| `GFCs/GFMs/REGFMA1/Components/CurrentLimiters/Base/PartialLimitedVoltage.mo` | partial model | — |
| `GFCs/GFMs/REGFMA1/Components/CurrentLimiters/Clamp.mo` | model | `converters/regfma1_clamp.py` |
| `GFCs/GFMs/REGFMA1/Components/CurrentLimiters/ClampOrVirtualResistor.mo` | model | `converters/regfma1_clamp_or_virtual_resistor.py` |
| `GFCs/GFMs/REGFMA1/Components/CurrentLimiters/NoLimit.mo` | model | `converters/regfma1_no_limit.py` |
| `GFCs/GFMs/REGFMA1/Components/CurrentLimiters/Submodels/ClampLimitedVoltage.mo` | model | `converters/regfma1_clamp_limited_voltage.py` |
| `GFCs/GFMs/REGFMA1/Components/CurrentLimiters/Submodels/CurrentLimitValue.mo` | model | `converters/regfma1_current_limit_value.py` |
| `GFCs/GFMs/REGFMA1/Components/CurrentLimiters/Submodels/VRe.mo` | model | `converters/regfma1_v_re.py` |
| `GFCs/GFMs/REGFMA1/Components/CurrentLimiters/Submodels/VirtualResistorLimitedVoltage.mo` | model | `converters/regfma1_virtual_resistor_limited_voltage.py` |
| `GFCs/GFMs/REGFMA1/Components/CurrentLimiters/VirtualResistor.mo` | model | `converters/regfma1_virtual_resistor.py` |
| `GFCs/GFMs/REGFMA1/Components/PQLimitersAndCntrlSchemes/PfdrpControlSchemePLim.mo` | model | `converters/regfma1_pfdrp_control_scheme_p_lim.py` |
| `GFCs/GFMs/REGFMA1/Components/PQLimitersAndCntrlSchemes/Plimiter.mo` | model | `converters/regfma1_plimiter.py` |
| `GFCs/GFMs/REGFMA1/Components/PQLimitersAndCntrlSchemes/QVdrpCntrlSchemeQLim.mo` | model | `converters/regfma1_q_vdrp_cntrl_scheme_q_lim.py` |
| `GFCs/GFMs/REGFMA1/Components/PQLimitersAndCntrlSchemes/Qlimiter.mo` | model | `converters/regfma1_qlimiter.py` |
| `GFCs/GFMs/REGFMA1/LimitersAndCntrlSchemes/PfdrpControlSchemePLim.mo` | model | `converters/regfma1_legacy_pfdrp_control_scheme_p_lim.py` |
| `GFCs/GFMs/REGFMA1/LimitersAndCntrlSchemes/Plimiter.mo` | model | `converters/regfma1_legacy_plimiter.py` |
| `GFCs/GFMs/REGFMA1/LimitersAndCntrlSchemes/QVdrpCntrlSchemeQLim.mo` | model | `converters/regfma1_legacy_q_vdrp_cntrl_scheme_q_lim.py` |
| `GFCs/GFMs/REGFMA1/LimitersAndCntrlSchemes/Qlimiter.mo` | model | `converters/regfma1_legacy_qlimiter.py` |
| `GFCs/GFMs/REGFMA1/Variants/Light.mo` | model | `converters/regfma1_light.py` |
| `GFCs/GFMs/REGFMA1/Variants/ModelVariants.mo` | other | — |
| `GFCs/GFMs/REGFMA1/Variants/PQLims.mo` | model | `converters/regfma1_pq_lims.py` |
| `GFCs/GFMs/REGFMA1/Variants/PQLimsAndClamp.mo` | model | `converters/regfma1_regfma1.py` (default clamp) |
| `GFCs/GFMs/REGFMA1/Variants/PQLimsAndFCL.mo` | model | `converters/regfma1_pq_lims_and_fcl.py` |
| `GFCs/GFMs/REGFMA1/Variants/PQLimsAndVR.mo` | model | `converters/regfma1_pq_lims_and_vr.py` |
| `GFCs/GFMs/REGFMA1/Variants/REGFMA1.mo` | model | `converters/regfma1_regfma1.py` (built-in limiters) |
| `GFCs/GFMs/TestComponents/BasicComponents/LPFilt.mo` | model | — |
| `GFCs/GFMs/TestComponents/BasicComponents/P_f_droop_scheme.mo` | model | — |
| `GFCs/GFMs/TestComponents/BasicComponents/Pfbasic.mo` | model | — |
| `GFCs/GFMs/TestComponents/BasicComponents/qv_droop_scheme_qvflag_0_vflag_0.mo` | model | — |
| `GFCs/GFMs/TestComponents/BasicComponents/qv_droop_scheme_qvflag_0_vflag_1.mo` | model | — |
| `GFCs/GFMs/TestComponents/BasicComponents/qv_droop_scheme_qvflag_1_vflag_0.mo` | model | — |
| `GFCs/GFMs/TestComponents/BasicComponents/qv_droop_scheme_qvflag_1_vflag_1.mo` | model | — |
| `GFCs/GFMs/TestComponents/Limiters/Plimiter.mo` | model | — |
| `GFCs/GFMs/TestComponents/Limiters/Qlimiter.mo` | model | — |
| `GFCs/GFMs/TestComponents/REGFM_A1_with_Limiters/Components_unpackaged_system_test.mo` | model | — |
| `GFCs/GFMs/TestComponents/REGFM_A1_with_Limiters/Packaged_system_test.mo` | model | — |
| `GFCs/GFMs/TestComponents/REGF_Basic/Components_unpackaged_system_test.mo` | model | — |
| `GFCs/GFMs/TestComponents/REGF_Basic/Packaged_system_test.mo` | model | — |
| `GFCs/GFMs/TestComponents/REGM_A1_with_Limiters/Plimiter.mo` | model | — |
| `GFCs/GFMs/TestComponents/REGM_A1_with_Limiters/Qlimiter.mo` | model | — |
| `GFCs/GFMs/VoltageSources/VSIOforGFM.mo` | model | `converters/vsi_ofor_gfm.py` |
| `GFCs/GFMs/VoltageSources/VSIOforGFMwFCL.mo` | model | `converters/vsi_ofor_gf_mw_fcl.py` |
| `GFCs/GFMs/VoltageSources/VSIOwVReInput.mo` | model | `converters/vsi_ow_v_re_input.py` |
| `Loads/NoiseInjections/BaseClass.mo` | partial model | — |
| `Loads/NoiseInjections/SineNoiseInjection.mo` | model | `load_characteristics/sine_noise_injection.py` |
| `Loads/NoiseInjections/WhiteNoiseInjection.mo` | model | `load_characteristics/white_noise_injection.py` |
| `Loads/NoiseInjections/WienerProcessInjection.mo` | model | `load_characteristics/wiener_process_injection.py` |
| `Loads/PSAT/BaseClasses/baseLoad.mo` | partial model | — |
| `Loads/PSAT/ExponentialRecovery.mo` | model | `load_characteristics/exponential_recovery.py` |
| `Loads/PSAT/FrequencyDependent.mo` | model | `load_characteristics/frequency_dependent.py` |
| `Loads/PSAT/Mixed.mo` | model | `load_characteristics/mixed.py` |
| `Loads/PSAT/PQ.mo` | model | `load_characteristics/pq.py` |
| `Loads/PSAT/PQvar.mo` | model | `load_characteristics/p_qvar.py` |
| `Loads/PSAT/ThermostaticallyControlled.mo` | model | `load_characteristics/thermostatically_controlled.py` |
| `Loads/PSAT/VoltageDependent.mo` | model | `load_characteristics/voltage_dependent.py` |
| `Loads/PSAT/ZIP.mo` | model | `load_characteristics/zip.py` |
| `Loads/PSAT/ZIP_ExtInput.mo` | model | `load_characteristics/zip_ext_input.py` |
| `Loads/PSAT/ZIP_Jimma.mo` | model | `load_characteristics/zip_jimma.py` |
| `Loads/PSSE/BaseClasses/baseLoad.mo` | partial model | — |
| `Loads/PSSE/Load.mo` | model | `load_characteristics/load.py` |
| `Loads/PSSE/Load_ExtInput.mo` | model | `load_characteristics/load_ext_input.py` |
| `Loads/PSSE/Load_switch.mo` | model | `load_characteristics/load_switch.py` |
| `Loads/PSSE/Load_variation.mo` | model | `load_characteristics/load_variation.py` |
| `Machines/PSAT/BaseClasses/baseMachine.mo` | partial model | — |
| `Machines/PSAT/MotorTypeI.mo` | model | `induction_machines/motor_type_i.py` |
| `Machines/PSAT/MotorTypeIII.mo` | model | `induction_machines/motor_type_iii.py` |
| `Machines/PSAT/MotorTypeV.mo` | model | `induction_machines/motor_type_v.py` |
| `Machines/PSAT/Order2.mo` | model | `synchronous_machines/order2.py` |
| `Machines/PSAT/Order3.mo` | model | `synchronous_machines/order3.py` |
| `Machines/PSAT/Order4.mo` | model | `synchronous_machines/order4.py` |
| `Machines/PSAT/Order5_Type1.mo` | model | `synchronous_machines/order5_type1.py` |
| `Machines/PSAT/Order5_Type2.mo` | model | `synchronous_machines/order5_type2.py` |
| `Machines/PSAT/Order6.mo` | model | `synchronous_machines/order6.py` |
| `Machines/PSSE/BaseClasses/baseMachine.mo` | partial model | — |
| `Machines/PSSE/BaseClasses/baseMotor.mo` | partial model | — |
| `Machines/PSSE/CIM5.mo` | model | `induction_machines/cim5.py`, `induction_machines/psse_cim_motor.py` |
| `Machines/PSSE/CIM6.mo` | model | `induction_machines/cim6.py`, `induction_machines/psse_cim_motor.py` |
| `Machines/PSSE/GENCLS.mo` | model | `synchronous_machines/gencls_rms_template.py` |
| `Machines/PSSE/GENROE.mo` | model | `synchronous_machines/genroe.py` |
| `Machines/PSSE/GENROU.mo` | model | `synchronous_machines/genrou.py` |
| `Machines/PSSE/GENSAE.mo` | model | `synchronous_machines/gensae.py` |
| `Machines/PSSE/GENSAL.mo` | model | `synchronous_machines/gensal.py` |
| `Machines/PSSE/GENTPJ.mo` | model | `synchronous_machines/gentpj.py` |
| `Machines/PSSE/Plant.mo` | model | `synchronous_machines/plant.py` |
| `Renewables/PSSE/AddOnBlocks/IrradianceToPower.mo` | model | `renewable_controls/irradiance_to_power.py` |
| `Renewables/PSSE/BESS.mo` | model | `renewable_controls/renewable_partial_chain.py` (partial framework) |
| `Renewables/PSSE/ElectricalController/BaseClasses/BaseREECA.mo` | partial model | — |
| `Renewables/PSSE/ElectricalController/BaseClasses/BaseREECB.mo` | partial model | — |
| `Renewables/PSSE/ElectricalController/BaseClasses/BaseREECC.mo` | partial model | — |
| `Renewables/PSSE/ElectricalController/BaseClasses/CurrentLimitLogicREECA.mo` | model | `renewable_controls/current_limit_logic_reeca.py` |
| `Renewables/PSSE/ElectricalController/BaseClasses/CurrentLimitLogicREECB.mo` | model | `renewable_controls/current_limit_logic_reecb.py` |
| `Renewables/PSSE/ElectricalController/BaseClasses/CurrentLimitLogicREECC.mo` | model | `renewable_controls/current_limit_logic_reecc.py` |
| `Renewables/PSSE/ElectricalController/BaseClasses/PIwithNoVariableLimiter.mo` | model | `renewable_controls/p_iwith_no_variable_limiter.py` |
| `Renewables/PSSE/ElectricalController/BaseClasses/PIwithVariableLimiter.mo` | model | `renewable_controls/p_iwith_variable_limiter.py` |
| `Renewables/PSSE/ElectricalController/BaseClasses/StateOfChargeLogic.mo` | model | `renewable_controls/state_of_charge_logic.py` |
| `Renewables/PSSE/ElectricalController/REECA1.mo` | model | `renewable_controls/reeca1_active_power.py`, `renewable_controls/reeca1_constant_pf.py`, `renewable_controls/reeca1_constant_q.py`, `renewable_controls/reeca1_coordinated_qv.py`, `renewable_controls/reeca1_current_limit.py`, `renewable_controls/reeca1_local_voltage.py`, `renewable_controls/reeca1_voltage_support.py` |
| `Renewables/PSSE/ElectricalController/REECB1.mo` | model | `renewable_controls/reecb1.py` |
| `Renewables/PSSE/ElectricalController/REECCU1.mo` | model | `renewable_controls/reeccu1.py` |
| `Renewables/PSSE/InverterInterface/BaseClasses/BaseREGC.mo` | partial model | — |
| `Renewables/PSSE/InverterInterface/BaseClasses/LVACM.mo` | model | `renewable_controls/lvacm.py` |
| `Renewables/PSSE/InverterInterface/BaseClasses/LVPL.mo` | model | `renewable_controls/lvpl.py` |
| `Renewables/PSSE/InverterInterface/REGCA1.mo` | model | `renewable_controls/regca1_low_voltage.py` |
| `Renewables/PSSE/PV.mo` | model | `renewable_controls/renewable_partial_chain.py` (partial framework) |
| `Renewables/PSSE/PlantController/BaseClasses/BaseREPC.mo` | partial model | — |
| `Renewables/PSSE/PlantController/REPCA1.mo` | model | `renewable_controls/repca1_active_plant.py`, `renewable_controls/repca1_reactive_plant.py` |
| `Renewables/PSSE/Wind.mo` | model | `renewable_controls/renewable_partial_chain.py` (partial framework) |
| `Renewables/PSSE/WindDriveTrain/BaseClasses/BaseWTDT.mo` | partial model | — |
| `Renewables/PSSE/WindDriveTrain/WTDTA1.mo` | model | `renewable_controls/wtdta1_drive_train.py` |
| `Sensors/PwCurrent.mo` | model | `buses/pw_current.py` |
| `Sensors/PwVoltage.mo` | other | — |
| `Sensors/SoftPMU.mo` | model | `buses/soft_pmu.py` |
| `Solar/PSAT/ConstantPQPV/PQ1.mo` | model | `solar_pv_generation/psat_pq1.py` |
| `Solar/PSAT/ConstantPQPV/PV1.mo` | model | `solar_pv_generation/psat_pv1.py` |
| `Solar/PowerFactory/DIgSILENT/Auxiliary/ActivePowerController.mo` | model | `solar_pv_generation/digsilent_active_power_controller.py` |
| `Solar/PowerFactory/DIgSILENT/Auxiliary/ReactivePowerSupport.mo` | model | `solar_pv_generation/digsilent_reactive_power_support.py` |
| `Solar/PowerFactory/DIgSILENT/Auxiliary/SLDWindV.mo` | model | `solar_pv_generation/digsilent_sld_wind_v.py` |
| `Solar/PowerFactory/DIgSILENT/Controller.mo` | model | `solar_pv_generation/digsilent_controller.py` |
| `Solar/PowerFactory/DIgSILENT/CurrentLimiter.mo` | model | `solar_pv_generation/digsilent_current_limiter.py` |
| `Solar/PowerFactory/DIgSILENT/DCBusBar.mo` | model | `solar_pv_generation/digsilent_dc_bus_bar.py` |
| `Solar/PowerFactory/DIgSILENT/PVArray.mo` | model | `solar_pv_generation/digsilent_pv_array.py` |
| `Solar/PowerFactory/DIgSILENT/PVModule.mo` | model | `solar_pv_generation/digsilent_pv_module.py` |
| `Solar/PowerFactory/DIgSILENT/PV_Plant.mo` | model | `solar_pv_generation/digsilent_pv_plant.py` |
| `Solar/PowerFactory/General/ElmGenstat.mo` | model | `solar_pv_generation/elm_genstat.py` |
| `Solar/PowerFactory/General/ElmPhi_pll.mo` | model | `solar_pv_generation/elm_phi_pll.py` |
| `Solar/PowerFactory/General/ElmVac.mo` | model | `solar_pv_generation/elm_vac.py` |
| `Solar/PowerFactory/General/Picdro.mo` | model | `solar_pv_generation/picdro.py` |
| `Solar/PowerFactory/General/StaVmea.mo` | model | `solar_pv_generation/sta_vmea.py` |
| `Solar/PowerFactory/WECC/PVD1/Controller.mo` | model | `solar_pv_generation/pvd1_controller.py` |
| `Solar/PowerFactory/WECC/PVD1/GenerationTripping.mo` | model | `solar_pv_generation/pvd1_generation_tripping.py` |
| `Solar/PowerFactory/WECC/PVD1/PQPriority.mo` | model | `solar_pv_generation/pvd1_pq_priority.py` |
| `Solar/PowerFactory/WECC/PVD1/PlantPVD1.mo` | model | `solar_pv_generation/pvd1_plant.py` |
| `Sources/CurrentSourceReImInput.mo` | model | `common/current_source_re_im_input.py` |
| `Sources/SourceBehindImpedance/BaseClasses/baseVoltageSource.mo` | partial model | — |
| `Sources/SourceBehindImpedance/VoltageSources/VSource.mo` | model | `common/v_source.py` |
| `Sources/SourceBehindImpedance/VoltageSources/VSourceIO.mo` | model | `common/v_source_io.py` |
| `Sources/VoltageSourceReImInput.mo` | model | `common/voltage_source_re_im_input.py` |
| `SystemBase.mo` | record | — |
| `ThreePhase/Banks/CapacitorBank_1Ph.mo` | model | `three_phase/capacitor_bank_1ph.py` |
| `ThreePhase/Banks/CapacitorBank_3Ph.mo` | model | `three_phase/capacitor_bank_3ph.py` |
| `ThreePhase/Branches/BaseClasses/baseLine.mo` | partial model | — |
| `ThreePhase/Branches/Lines/Line_1Ph.mo` | model | `three_phase/line_1ph.py` |
| `ThreePhase/Branches/Lines/Line_2Ph.mo` | model | `three_phase/line_2ph.py` |
| `ThreePhase/Branches/Lines/Line_3Ph.mo` | model | `three_phase/line_3ph.py` |
| `ThreePhase/Branches/MonoTri/LineFcn/MT_FiniteImpedance.mo` | function | — |
| `ThreePhase/Branches/MonoTri/LineFcn/MT_InfiniteImpedances.mo` | function | — |
| `ThreePhase/Branches/MonoTri/Line_MT.mo` | model | `three_phase/line_mt.py` |
| `ThreePhase/Branches/MonoTri/MonoTriFcn/Inverse.mo` | function | — |
| `ThreePhase/Branches/MonoTri/MonoTriFcn/NegZerFilter.mo` | function | — |
| `ThreePhase/Branches/MonoTri/MonoTriFcn/PositiveFilter.mo` | function | — |
| `ThreePhase/Branches/MonoTri/TransformerFcn/D_D.mo` | function | — |
| `ThreePhase/Branches/MonoTri/TransformerFcn/D_D_FinImp.mo` | function | — |
| `ThreePhase/Branches/MonoTri/TransformerFcn/D_Y.mo` | function | — |
| `ThreePhase/Branches/MonoTri/TransformerFcn/D_Yg.mo` | function | — |
| `ThreePhase/Branches/MonoTri/TransformerFcn/Y_D.mo` | function | — |
| `ThreePhase/Branches/MonoTri/TransformerFcn/Y_Y.mo` | function | — |
| `ThreePhase/Branches/MonoTri/TransformerFcn/Y_Y_FinImp.mo` | function | — |
| `ThreePhase/Branches/MonoTri/TransformerFcn/Y_Yg.mo` | function | — |
| `ThreePhase/Branches/MonoTri/TransformerFcn/Y_Yg_FinImp.mo` | function | — |
| `ThreePhase/Branches/MonoTri/TransformerFcn/Yg_D.mo` | function | — |
| `ThreePhase/Branches/MonoTri/TransformerFcn/Yg_Y.mo` | function | — |
| `ThreePhase/Branches/MonoTri/TransformerFcn/Yg_Y_FinImp.mo` | function | — |
| `ThreePhase/Branches/MonoTri/TransformerFcn/Yg_Yg.mo` | function | — |
| `ThreePhase/Branches/MonoTri/TransformerFcn/Yg_Yg_FinImp.mo` | function | — |
| `ThreePhase/Branches/MonoTri/Transformer_MT.mo` | model | `three_phase/transformer_mt.py` |
| `ThreePhase/Branches/Transformer/TransfConnection/D_D.mo` | function | — |
| `ThreePhase/Branches/Transformer/TransfConnection/D_Y.mo` | function | — |
| `ThreePhase/Branches/Transformer/TransfConnection/D_Yg.mo` | function | — |
| `ThreePhase/Branches/Transformer/TransfConnection/Y_D.mo` | function | — |
| `ThreePhase/Branches/Transformer/TransfConnection/Y_Y.mo` | function | — |
| `ThreePhase/Branches/Transformer/TransfConnection/Y_Yg.mo` | function | — |
| `ThreePhase/Branches/Transformer/TransfConnection/Yg_D.mo` | function | — |
| `ThreePhase/Branches/Transformer/TransfConnection/Yg_Y.mo` | function | — |
| `ThreePhase/Branches/Transformer/TransfConnection/Yg_Yg.mo` | function | — |
| `ThreePhase/Branches/Transformer/Transformer_3Ph.mo` | model | `three_phase/transformer_3ph.py` |
| `ThreePhase/Buses/Bus_1Ph.mo` | model | `three_phase/bus_1ph.py` |
| `ThreePhase/Buses/Bus_2Ph.mo` | model | `three_phase/bus_2ph.py` |
| `ThreePhase/Buses/Bus_3Ph.mo` | model | `three_phase/bus_3ph.py` |
| `ThreePhase/Buses/InfiniteBus.mo` | model | `three_phase/infinite_bus.py` |
| `ThreePhase/Buses/MeasurementBus.mo` | model | `three_phase/measurement_bus.py` |
| `ThreePhase/Loads/DeltaDynLoad_3Ph.mo` | model | `three_phase/delta_dyn_load_3ph.py` |
| `ThreePhase/Loads/DeltaLoad_2Ph.mo` | model | `three_phase/delta_load_2ph.py` |
| `ThreePhase/Loads/DeltaLoad_3Ph.mo` | model | `three_phase/delta_load_3ph.py` |
| `ThreePhase/Loads/Dyn_wye_1Ph.mo` | model | `three_phase/dyn_wye_1ph.py` |
| `ThreePhase/Loads/Dyn_wye_2Ph_balanced.mo` | model | `three_phase/dyn_wye_2ph_balanced.py` |
| `ThreePhase/Loads/Dyn_wye_2Ph_unbalanced.mo` | model | `three_phase/dyn_wye_2ph_unbalanced.py` |
| `ThreePhase/Loads/Dyn_wye_3Ph_balanced.mo` | model | `three_phase/dyn_wye_3ph_balanced.py` |
| `ThreePhase/Loads/Dyn_wye_3Ph_unbalanced.mo` | model | `three_phase/dyn_wye_3ph_unbalanced.py` |
| `ThreePhase/Loads/WyeDynLoad_3Ph.mo` | model | `three_phase/wye_dyn_load_3ph.py` |
| `ThreePhase/Loads/WyeLoad_1Ph.mo` | model | `three_phase/wye_load_1ph.py` |
| `ThreePhase/Loads/WyeLoad_2Ph.mo` | model | `three_phase/wye_load_2ph.py` |
| `ThreePhase/Loads/WyeLoad_3Ph.mo` | model | `three_phase/wye_load_3ph.py` |
| `ThreePhase/ThreePhaseComponent.mo` | partial model | — |
| `VSD/Generic/ControllerLogic/VoltsHertzController.mo` | model | `converters/volts_hertz_controller.py` |
| `VSD/Generic/PowerElectronics/AC2DCandDC2AC.mo` | model | `converters/ac2dc_and_dc2ac.py` |
| `Wind/GE/Type_3/Electrical_Control/Electrical_Control.mo` | model | `wind_generation/ge_type3_electrical_control.py` |
| `Wind/GE/Type_3/Electrical_Control/lim_exc_s1.mo` | model | `wind_generation/ge_type3_lim_exc_s1.py` |
| `Wind/GE/Type_3/GE_WT.mo` | model | `wind_generation/ge_type3_wind_turbine.py` |
| `Wind/GE/Type_3/Generator/Generator.mo` | model | `wind_generation/ge_type3_generator.py` |
| `Wind/GE/Type_3/Turbine/Cp_function.mo` | model | `wind_generation/ge_type3_cp_function.py` |
| `Wind/GE/Type_3/Turbine/Multi_Powers.mo` | block | `wind_generation/ge_type3_multi_powers.py` |
| `Wind/GE/Type_3/Turbine/Rotor_Model.mo` | model | `wind_generation/ge_type3_rotor_model.py` |
| `Wind/GE/Type_3/Turbine/Turbine_Model.mo` | model | `wind_generation/ge_type3_turbine_model.py` |
| `Wind/GE/Type_3/Turbine/Wind_Power_Model.mo` | model | `wind_generation/ge_type3_wind_power_model.py` |
| `Wind/PSAT/PSAT_Type_3/ElecBlk.mo` | model | `wind_generation/psat_type3_elec_blk.py` |
| `Wind/PSAT/PSAT_Type_3/ElecDynBlk.mo` | model | `wind_generation/psat_type3_elec_dyn_blk.py` |
| `Wind/PSAT/PSAT_Type_3/MechaBlk.mo` | model | `wind_generation/psat_type3_mecha_blk.py` |
| `Wind/PSAT/PSAT_Type_3/PSAT_WT.mo` | model | `wind_generation/psat_type3_wind_turbine.py` |
| `Wind/PSAT/PSAT_Type_3/PitchControl.mo` | model | `wind_generation/psat_type3_pitch_control.py` |
| `Wind/PSAT/PSAT_Type_3/WindBlk.mo` | model | `wind_generation/psat_type3_wind_blk.py` |
| `Wind/PSSE/Submodels/CCL.mo` | model | `wind_generation/wt4_ccl.py` |
| `Wind/PSSE/Submodels/HVRCL.mo` | model | `wind_generation/wt4_hvrcl.py` |
| `Wind/PSSE/Submodels/LVACL.mo` | model | `wind_generation/wt4_lvacl.py` |
| `Wind/PSSE/Submodels/LVPL.mo` | model | `wind_generation/wt4_lvpl.py` |
| `Wind/PSSE/WT3G/WT3E1.mo` | model | `wind_generation/wt3e1.py` |
| `Wind/PSSE/WT3G/WT3G1.mo` | model | `wind_generation/wt3g1.py` |
| `Wind/PSSE/WT4G/WT4E1.mo` | model | `wind_generation/wt4e1.py` |
| `Wind/PSSE/WT4G/WT4G1.mo` | model | `wind_generation/wt4g1.py` |
| `Wind/WindGenerator.mo` | model | `wind_generation/wind_generator.py` |

## Pre-port VeraGrid modules with no filename candidate

These modules may still be equivalent to an OpenIPSL model under another name.

- `auxiliary_signals/cpaaut.py`
- `battery_energy_storage/besscbcurrentsourcenoplantcontrol.py`
- `battery_energy_storage/esd1_rms_template.py`
- `buses/bus_complex_rms_template.py`
- `buses/bus_phasor_rms_template.py`
- `buses/bus_rms_template.py`
- `buses/rms_bus_fault_template.py`
- `buses/rms_meter_templates.py`
- `buses/shunt_template.py`
- `common/basic_devices.py`
- `common/brushless_exciter.py`
- `common/brushless_field_limits.py`
- `common/brushless_limiters.py`
- `common/control_realization.py`
- `common/empty_rms_template.py`
- `common/mech_load1.py`
- `common/rational_controller.py`
- `common/speed_deadband.py`
- `common/voltage_source_template.py`
- `converters/hvdc_vsc_gfl_rms_template.py`
- `converters/hvdc_vsc_gfl_rms_template_v2.py`
- `converters/vsc_ac2ac.py`
- `converters/vsc_gfl.py`
- `converters/vsc_gfl_dclinked.py`
- `converters/vsc_gfl_new.py`
- `converters/vsc_gfm.py`
- `converters/vsc_template.py`
- `dc_line/dc_line_rms_template_v2.py`
- `dc_line/dc_valve_rms_template.py`
- `dc_line/dc_voltage_source.py`
- `dc_line/rte_average_vsc_hvdc_rms_template.py`
- `excitation_limiters/disc_exc_cont_ieee_dec1_a.py`
- `excitation_limiters/disc_exc_cont_ieee_dec2_a.py`
- `excitation_limiters/disc_exc_cont_ieee_dec3_a.py`
- `excitation_limiters/ieel.py`
- `excitation_limiters/maxex2.py`
- `excitation_limiters/mnlex1.py`
- `excitation_limiters/mnlex3.py`
- `excitation_limiters/oel2c.py`
- `excitation_limiters/oel3c.py`
- `excitation_limiters/oel4c.py`
- `excitation_limiters/oel5c.py`
- `excitation_limiters/overexc_lim2.py`
- `excitation_limiters/overexc_lim_ieee.py`
- `excitation_limiters/overexc_lim_x1.py`
- `excitation_limiters/overexc_lim_x2.py`
- `excitation_limiters/scl1c.py`
- `excitation_limiters/scl2c.py`
- `excitation_limiters/uel1.py`
- `excitation_limiters/uel2c.py`
- `excitation_limiters/underexc_lim2_simplified.py`
- `excitation_limiters/underexc_lim_ieee1.py`
- `excitation_limiters/underexc_lim_ieee2.py`
- `excitation_limiters/underexc_lim_x1.py`
- `excitation_limiters/underexc_lim_x2.py`
- `excitation_systems/ac11c.py`
- `excitation_systems/ac1a.py`
- `excitation_systems/ac1c.py`
- `excitation_systems/ac2c.py`
- `excitation_systems/ac3c.py`
- `excitation_systems/ac4c.py`
- `excitation_systems/ac5c.py`
- `excitation_systems/ac6a.py`
- `excitation_systems/ac6c.py`
- `excitation_systems/ac6c2.py`
- `excitation_systems/ac7c.py`
- `excitation_systems/ac8c.py`
- `excitation_systems/ac9c.py`
- `excitation_systems/ac9c_current_regulator.py`
- `excitation_systems/ac9c_field_feedback.py`
- `excitation_systems/ac9c_freewheel_voltage.py`
- `excitation_systems/ac9c_pid.py`
- `excitation_systems/ac9c_potential_source.py`
- `excitation_systems/ac9c_power_exciter.py`
- `excitation_systems/ac9c_power_stage.py`
- `excitation_systems/ac9c_rectifier_bridge.py`
- `excitation_systems/ac9c_rectifier_sources.py`
- `excitation_systems/ac9c_rectifier_supply.py`
- `excitation_systems/ac9c_rotating_exciter.py`
- `excitation_systems/ac9c_voltage_transducer.py`
- `excitation_systems/ac_rotating_exciter.py`
- `excitation_systems/alternator_rectifier.py`
- `excitation_systems/bbsex1.py`
- `excitation_systems/budczt.py`
- `excitation_systems/cascaded_brushless_circuit.py`
- `excitation_systems/compound_excitation_supply.py`
- `excitation_systems/dc1a.py`
- `excitation_systems/dc1c.py`
- `excitation_systems/dc2c.py`
- `excitation_systems/dc3a.py`
- `excitation_systems/dc4c.py`
- `excitation_systems/dc_exciter.py`
- `excitation_systems/electromechanical_exciter.py`
- `excitation_systems/esac3a.py`
- `excitation_systems/esac4a.py`
- `excitation_systems/esac5a.py`
- `excitation_systems/esac6a.py`
- `excitation_systems/exac3.py`
- `excitation_systems/exac4.py`
- `excitation_systems/exc_ac1a.py`
- `excitation_systems/exc_ac2a.py`
- `excitation_systems/exc_ac3a.py`
- `excitation_systems/exc_ac4a.py`
- `excitation_systems/exc_ac5a.py`
- `excitation_systems/exc_ac6a.py`
- `excitation_systems/exc_ans.py`
- `excitation_systems/exc_avr1.py`
- `excitation_systems/exc_avr2.py`
- `excitation_systems/exc_avr3.py`
- `excitation_systems/exc_avr4.py`
- `excitation_systems/exc_avr5.py`
- `excitation_systems/exc_avr7.py`
- `excitation_systems/exc_bbc.py`
- `excitation_systems/exc_cz.py`
- `excitation_systems/exc_dc1a.py`
- `excitation_systems/exc_dc2a.py`
- `excitation_systems/exc_dc3a.py`
- `excitation_systems/exc_dc3a1.py`
- `excitation_systems/exc_elin1.py`
- `excitation_systems/exc_elin2.py`
- `excitation_systems/exc_hu.py`
- `excitation_systems/exc_ieee_ac1a.py`
- `excitation_systems/exc_ieee_ac2a.py`
- `excitation_systems/exc_ieee_ac3a.py`
- `excitation_systems/exc_ieee_ac4a.py`
- `excitation_systems/exc_ieee_ac5a.py`
- `excitation_systems/exc_ieee_ac6a.py`
- `excitation_systems/exc_ieee_dc1a.py`
- `excitation_systems/exc_ieee_dc2a.py`
- `excitation_systems/exc_ieee_dc3a.py`
- `excitation_systems/exc_ieee_st1a.py`
- `excitation_systems/exc_ieee_st2a.py`
- `excitation_systems/exc_ieee_st3a.py`
- `excitation_systems/exc_ieee_st4b.py`
- `excitation_systems/exc_ieee_st6b.py`
- `excitation_systems/exc_ieee_st7b.py`
- `excitation_systems/exc_ni.py`
- `excitation_systems/exc_oex3_t.py`
- `excitation_systems/exc_pic.py`
- `excitation_systems/exc_rexs.py`
- `excitation_systems/exc_rqb.py`
- `excitation_systems/exc_sk.py`
- `excitation_systems/exc_st1a.py`
- `excitation_systems/exc_st2a.py`
- `excitation_systems/exc_st3a.py`
- `excitation_systems/exc_st4b.py`
- `excitation_systems/exc_st6b.py`
- `excitation_systems/exc_st7b.py`
- `excitation_systems/exdc2.py`
- `excitation_systems/expic1.py`
- `excitation_systems/exst2.py`
- `excitation_systems/exst2a.py`
- `excitation_systems/ieeet3.py`
- `excitation_systems/ieeet4.py`
- `excitation_systems/ieeet5.py`
- `excitation_systems/ieeevc_1981.py`
- `excitation_systems/ieeex2.py`
- `excitation_systems/ieeex3.py`
- `excitation_systems/ieeex4.py`
- `excitation_systems/ieet1a.py`
- `excitation_systems/ieet1b.py`
- `excitation_systems/ieet5a.py`
- `excitation_systems/ieex2a.py`
- `excitation_systems/pid_rotating_exciter.py`
- `excitation_systems/self_feedback_exciter.py`
- `excitation_systems/st10c.py`
- `excitation_systems/st1a.py`
- `excitation_systems/st1c.py`
- `excitation_systems/st4b.py`
- `excitation_systems/st4c.py`
- `excitation_systems/st5c.py`
- `excitation_systems/st6b.py`
- `excitation_systems/st6c.py`
- `excitation_systems/st7b.py`
- `excitation_systems/st7c.py`
- `excitation_systems/st8c.py`
- `excitation_systems/st9c.py`
- `excitation_systems/thevenin_exciter.py`
- `excitation_systems/vrkundur.py`
- `governors/bbgov1.py`
- `governors/degov1.py`
- `governors/degov1d.py`
- `governors/gast2a.py`
- `governors/gastd.py`
- `governors/gov_c_t1.py`
- `governors/gov_c_t2.py`
- `governors/gov_gast1.py`
- `governors/gov_gast2.py`
- `governors/gov_gast3.py`
- `governors/gov_gast4.py`
- `governors/gov_gast_wd.py`
- `governors/gov_hydro1.py`
- `governors/gov_hydro2.py`
- `governors/gov_hydro3.py`
- `governors/gov_hydro4.py`
- `governors/gov_hydro_d_d.py`
- `governors/gov_hydro_francis.py`
- `governors/gov_hydro_ieee2.py`
- `governors/gov_hydro_pelton.py`
- `governors/gov_hydro_pid.py`
- `governors/gov_hydro_pid2.py`
- `governors/gov_hydro_r.py`
- `governors/gov_hydro_w_pid.py`
- `governors/gov_hydro_weh.py`
- `governors/gov_steam0.py`
- `governors/gov_steam1.py`
- `governors/gov_steam2.py`
- `governors/gov_steam_bb.py`
- `governors/gov_steam_cc.py`
- `governors/gov_steam_e_u.py`
- `governors/gov_steam_fv2.py`
- `governors/gov_steam_fv3.py`
- `governors/gov_steam_fv4.py`
- `governors/gov_steam_ieee1.py`
- `governors/gov_steam_sgo.py`
- `governors/govhydro4.py`
- `governors/govsteam1.py`
- `governors/govsteameu.py`
- `governors/hygov2.py`
- `governors/hygov2d.py`
- `governors/hygovd.py`
- `governors/hygovr1.py`
- `governors/ieeeg3.py`
- `governors/ieeeg3d.py`
- `governors/ieesgod.py`
- `governors/ivogo.py`
- `governors/lcfb1.py`
- `governors/pidgov.py`
- `governors/pidgovd.py`
- `governors/tgov2.py`
- `governors/tgov3.py`
- `governors/tgov3_fast_valving.py`
- `governors/tgov4.py`
- `governors/turb_lcfb1.py`
- `governors/wesgov.py`
- `hvdc/hvdc_rms_template.py`
- `induction_machines/asynchronous_machine_time_constant_reactance.py`
- `induction_machines/cimtr1.py`
- `induction_machines/cimtr2.py`
- `induction_machines/cimtr3.py`
- `induction_machines/cimtr4.py`
- `induction_machines/cimtr_operating_point.py`
- `induction_machines/cimw.py`
- `induction_machines/load_motor.py`
- `induction_machines/single_cage_induction_motor_rms_template.py`
- `induction_machines/wecc_rotor_flux_induction_motor_rms_template.py`
- `induction_machines/wt2g1_electrical_core.py`
- `international_models.py`
- `line/line_complex_rms_template.py`
- `line/line_phasor_rms_template.py`
- `line/line_rms_ml_template.py`
- `line/line_rms_template.py`
- `line/pi_equivalent_line_rms_template.py`
- `load_characteristics/acmt_characteristic.py`
- `load_characteristics/acmt_measurement_filters.py`
- `load_characteristics/acmt_thermal.py`
- `load_characteristics/cmld_static.py`
- `load_characteristics/load1_rms_template.py`
- `load_characteristics/load2_rms_template.py`
- `load_characteristics/load_composite.py`
- `load_characteristics/load_dynamic_tap_template.py`
- `load_characteristics/load_exponential_template.py`
- `load_characteristics/load_frequency_dependent.py`
- `load_characteristics/load_generic_non_linear.py`
- `load_characteristics/load_motor_template.py`
- `load_characteristics/load_phasor_current_rms_template.py`
- `load_characteristics/load_phasor_rms_template.py`
- `load_characteristics/load_rms_template.py`
- `load_characteristics/load_static.py`
- `load_characteristics/load_zip_template.py`
- `load_characteristics/pv_load_template.py`
- `power_system_stabilizers/bepsst.py`
- `power_system_stabilizers/ivost.py`
- `power_system_stabilizers/ostb2t.py`
- `power_system_stabilizers/ostb5t.py`
- `power_system_stabilizers/pss1.py`
- `power_system_stabilizers/pss1_a.py`
- `power_system_stabilizers/pss1a.py`
- `power_system_stabilizers/pss1aomega.py`
- `power_system_stabilizers/pss1apgen.py`
- `power_system_stabilizers/pss2_s_t.py`
- `power_system_stabilizers/pss2c.py`
- `power_system_stabilizers/pss3b.py`
- `power_system_stabilizers/pss3c.py`
- `power_system_stabilizers/pss4b.py`
- `power_system_stabilizers/pss5.py`
- `power_system_stabilizers/pss6c.py`
- `power_system_stabilizers/pss7c.py`
- `power_system_stabilizers/pss_elin2.py`
- `power_system_stabilizers/pss_ieee1a.py`
- `power_system_stabilizers/pss_ieee2b.py`
- `power_system_stabilizers/pss_ieee3b.py`
- `power_system_stabilizers/pss_ieee4b.py`
- `power_system_stabilizers/pss_pti_tap_selection.py`
- `power_system_stabilizers/pss_ptist1.py`
- `power_system_stabilizers/pss_ptist3.py`
- `power_system_stabilizers/pss_rqb.py`
- `power_system_stabilizers/pss_sb4.py`
- `power_system_stabilizers/pss_sh.py`
- `power_system_stabilizers/pss_sk.py`
- `power_system_stabilizers/pss_wecc.py`
- `power_system_stabilizers/psskundur.py`
- `power_system_stabilizers/ramp_tracking_stabilizer.py`
- `power_system_stabilizers/st2cut_stabilizer_rms_template.py`
- `power_system_stabilizers/stab1.py`
- `power_system_stabilizers/stab4.py`
- `protection_relays/frqtpa.py`
- `protection_relays/sfrm_ufls_rms_template.py`
- `protection_relays/vtgtpa.py`
- `renewable_controls/colib_gfm_rms_templates.py`
- `renewable_controls/current_source_host.py`
- `renewable_controls/dera1_active_power.py`
- `renewable_controls/dera1_controller.py`
- `renewable_controls/dera1_current_limit.py`
- `renewable_controls/dera1_generator.py`
- `renewable_controls/dera1_inner_current_loop.py`
- `renewable_controls/dera1_protection.py`
- `renewable_controls/dera1_reactive_current.py`
- `renewable_controls/dera1_voltage_measurement.py`
- `renewable_controls/l2ep_rms_gfl_template.py`
- `renewable_controls/reecb.py`
- `renewable_controls/reecc.py`
- `renewable_controls/reecc1_battery.py`
- `renewable_controls/regcbcs.py`
- `renewable_controls/renewable_partial_chain.py`
- `renewable_controls/repca.py`
- `renewable_controls/upc_full_phasor_gfl_rms_template.py`
- `renewable_controls/upc_phasor_gfl_rms_templates.py`
- `renewable_controls/wt12_mechanical_chain.py`
- `renewable_controls/wt12a1_pseudo_governor.py`
- `renewable_controls/wt12a1u_b_active_stall.py`
- `renewable_controls/wt12t1.py`
- `renewable_controls/wt12t1_drive_train.py`
- `renewable_controls/wt2_active_stall_chain.py`
- `renewable_controls/wt2_control_chain.py`
- `renewable_controls/wt2_current_balance_host.py`
- `renewable_controls/wt2_unsaturated_chain.py`
- `renewable_controls/wt2e1_rotor_resistance.py`
- `renewable_controls/wtara1_aerodynamic.py`
- `renewable_controls/wtpta1_pitch.py`
- `renewable_controls/wttqa1_torque.py`
- `solar_pv_generation/pvcurrentsourcebnoplantcontrol.py`
- `solar_pv_generation/pvd1_rms_template.py`
- `solar_pv_generation/pvd1_rms_template_procedural.py`
- `solar_pv_generation/pvvoltagesourceanoplantcontrol.py`
- `solar_pv_generation/pvvoltagesourcebnoplantcontrol.py`
- `synchronous_machines/flywheel_rms_template.py`
- `synchronous_machines/genqec_exc_gov_sat_template.py`
- `synchronous_machines/genqec_exc_gov_sat_template_references.py`
- `synchronous_machines/genqec_exc_gov_sat_template_v2.py`
- `synchronous_machines/genqec_phasor_rms_template.py`
- `synchronous_machines/genrow1_rms_template.py`
- `synchronous_machines/genrow2_rms_template.py`
- `synchronous_machines/genrow3_rms_template.py`
- `synchronous_machines/genrow4_rms_template.py`
- `synchronous_machines/genrow_rms_template.py`
- `synchronous_machines/gentpf.py`
- `synchronous_machines/gentra.py`
- `synchronous_machines/synchronous_machine_simplified.py`
- `synchronous_machines/synchronous_machine_time_constant_reactance.py`
- `transformers/cantilever_transformer_rms_template.py`
- `transformers/transformer_rms_template.py`
- `transformers/transformer_rms_template_legacy.py`
- `voltage_compensators/ccomp4a.py`
- `voltage_compensators/comp.py`
- `voltage_compensators/compcc.py`
- `voltage_compensators/p_f_v_ar_type1_ieee_p_f_controller.py`
- `voltage_compensators/p_f_v_ar_type1_ieee_v_ar_controller.py`
- `voltage_compensators/p_f_v_ar_type2_common1.py`
- `voltage_compensators/p_f_v_ar_type2_ieee_p_f_controller.py`
- `voltage_compensators/p_f_v_ar_type2_ieee_v_ar_controller.py`
- `voltage_compensators/remcmp.py`
- `voltage_compensators/static_compensator_rms_template.py`
- `voltage_compensators/v_adj_ieee.py`
- `voltage_compensators/v_comp_ieee_type1.py`
- `voltage_compensators/v_comp_ieee_type2.py`
- `wind_generation/generation_tensygrid_ml.py`
- `wind_generation/iec_type3_wind_turbine_rms_template.py`
- `wind_generation/wind_aero_linear_iec.py`
- `wind_generation/wind_aero_one_dim_iec.py`
- `wind_generation/wind_aero_two_dim_iec.py`
- `wind_generation/wind_cont_curr_lim_iec.py`
- `wind_generation/wind_cont_p_type3_iec.py`
- `wind_generation/wind_cont_p_type4a_iec.py`
- `wind_generation/wind_cont_p_type4b_iec.py`
- `wind_generation/wind_cont_pitch_angle_iec.py`
- `wind_generation/wind_cont_q_iec.py`
- `wind_generation/wind_cont_q_p_q_u_lim_iec.py`
- `wind_generation/wind_cont_rotor_r_iec.py`
- `wind_generation/wind_gen_type3a_iec.py`
- `wind_generation/wind_gen_type3b_iec.py`
- `wind_generation/wind_gen_type4_iec.py`
- `wind_generation/wind_mech_iec.py`
- `wind_generation/wind_pitch_cont_emul_iec.py`
- `wind_generation/wind_pitch_cont_power_iec.py`
- `wind_generation/wind_plant_freq_pcontrol_iec.py`
- `wind_generation/wind_plant_reactive_control_iec.py`
- `wind_generation/wind_protection_iec.py`
- `wind_generation/wind_ref_frame_rot_iec.py`
- `wind_generation/wpp4bcurrentsource2020.py`
- `wind_generation/wt4acurrentsource.py`
- `wind_generation/wt4acurrentsource2020.py`
- `wind_generation/wt4bcurrentsource.py`
- `wind_generation/wt4bcurrentsource2020.py`
- `wind_generation/wt4injector.py`
- `wind_generation/wtg4acurrentsource.py`
- `wind_generation/wtg4bcurrentsource.py`

## Generated port workflow status

The 251-target workflow reported 199 successes and 52 failures; 30 target files and 32 named test files were absent at the initial check. Five target paths remain absent: three renewable frameworks with overlapping native implementations described above, the GFM/GFL external controller, and the clamp variant represented by the shared REGFMA1 model. The catalogue registers 125 additional OpenIPSL components. Passing generated tests does not by itself establish full source equivalence, DYR conversion, or connected simulations; some components require a network host and are not catalogue devices.

The CIGRE GFM/GFL example depends on a separately licensed sampled-controller library and no corresponding VeraGrid execution host has been identified. The one-phase transformer component has source-equation tests; its constrained DAE has not been verified in a connected EMT simulation. REGFMA1's selectable implementation covers the built-in current limiters, not arbitrary source-language redeclarations; startup current limits are checked against the supplied operating point and need revalidation after a different solved power flow.

### GFM_GFL_IBR external-host requirements

The OpenIPSL wrapper instantiates a user-provided controller library, checks for 41 parameters and 12 inputs and outputs, and samples it at the library's declared 10 µs base interval. Inputs include instantaneous three-phase terminal voltages, terminal and bridge currents, and active-power, reactive-power and voltage references. Outputs include three bridge voltage commands. The wrapper connects those commands to an average-value three-phase bridge and a per-phase R-L-C filter. Its controller is separately licensed; a VeraGrid integration must use a lawfully obtained library and must not redistribute that controller without the applicable permission.

VeraGrid already has EMT FMI co-simulation and model-exchange attachment paths, including a three-phase current-injection shell. These host an FMU, not the OpenIPSL adapter DLL directly. A practical route would package the user-supplied controller and the complete bridge/filter model as an EMT FMU with explicit phase-voltage inputs and terminal-current outputs. This still requires a reproducible packaging path, parameter and signal units and signs, initialization from a solved operating point, verification that every controller sample is executed once at the correct time, and connected EMT tests including fault and startup trajectories against an independent reference. The existing FMI boundary updater advances at accepted communication boundaries; this model's internal 10 µs samples and network interaction have not been verified through that path. An RMS phasor approximation or a controller-only FMU would not reproduce the source wrapper.

Entries originally marked failed by the workflow (most target files have since been added; consult the source table for current paths):

- `Controls/IEEE_CIGRE/GFM/Components/Line_R.mo`
- `Controls/IEEE_CIGRE/GFM/Components/NonIdealTransformer.mo`
- `Controls/IEEE_CIGRE/GFM/Components/ShortFault.mo`
- `Controls/IEEE_CIGRE/GFM/Components/SmoothShortFault.mo`
- `Controls/IEEE_CIGRE/GFM/Components/SmoothSwitch.mo`
- `Controls/IEEE_CIGRE/GFM/Components/TransformerSubcircuitZeroZsec.mo`
- `Controls/IEEE_CIGRE/GFM/Components/VoltageCurrentSensor.mo`
- `Controls/IEEE_CIGRE/GFM/Components/ZeroCrossingDetector.mo`
- `Controls/IEEE_CIGRE/GFM/GFM_GFL_IBR.mo`
- `Controls/PSSE/TG/BaseClasses/WEHGOV/Turbine.mo`
- `Controls/PSSE/TG/ConstantPower.mo`
- `Controls/PSSE/TG/WEHGOV.mo`
- `Controls/PSSE/TG/WPIDHY.mo`
- `Controls/PSSE/TG/WSIEG1.mo`
- `GFCs/GFMs/REGFMA1/Components/CurrentLimiters/VirtualResistor.mo`
- `GFCs/GFMs/REGFMA1/Components/PQLimitersAndCntrlSchemes/PfdrpControlSchemePLim.mo`
- `GFCs/GFMs/REGFMA1/Components/PQLimitersAndCntrlSchemes/Plimiter.mo`
- `GFCs/GFMs/REGFMA1/Components/PQLimitersAndCntrlSchemes/QVdrpCntrlSchemeQLim.mo`
- `GFCs/GFMs/REGFMA1/Components/PQLimitersAndCntrlSchemes/Qlimiter.mo`
- `GFCs/GFMs/REGFMA1/LimitersAndCntrlSchemes/PfdrpControlSchemePLim.mo`
- `GFCs/GFMs/REGFMA1/LimitersAndCntrlSchemes/Plimiter.mo`
- `GFCs/GFMs/REGFMA1/LimitersAndCntrlSchemes/QVdrpCntrlSchemeQLim.mo`
- `GFCs/GFMs/REGFMA1/LimitersAndCntrlSchemes/Qlimiter.mo`
- `GFCs/GFMs/REGFMA1/Variants/Light.mo`
- `GFCs/GFMs/REGFMA1/Variants/PQLims.mo`
- `GFCs/GFMs/REGFMA1/Variants/PQLimsAndClamp.mo`
- `GFCs/GFMs/REGFMA1/Variants/PQLimsAndFCL.mo`
- `GFCs/GFMs/REGFMA1/Variants/PQLimsAndVR.mo`
- `GFCs/GFMs/REGFMA1/Variants/REGFMA1.mo`
- `GFCs/GFMs/VoltageSources/VSIOforGFM.mo`
- `GFCs/GFMs/VoltageSources/VSIOforGFMwFCL.mo`
- `GFCs/GFMs/VoltageSources/VSIOwVReInput.mo`
- `Renewables/PSSE/BESS.mo`
- `Renewables/PSSE/PV.mo`
- `Renewables/PSSE/Wind.mo`
- `Solar/PowerFactory/DIgSILENT/Controller.mo`
- `Solar/PowerFactory/DIgSILENT/CurrentLimiter.mo`
- `Solar/PowerFactory/DIgSILENT/DCBusBar.mo`
- `Solar/PowerFactory/DIgSILENT/PVArray.mo`
- `Solar/PowerFactory/DIgSILENT/PVModule.mo`
- `Solar/PowerFactory/DIgSILENT/PV_Plant.mo`
- `Solar/PowerFactory/General/ElmGenstat.mo`
- `Solar/PowerFactory/General/ElmPhi_pll.mo`
- `Solar/PowerFactory/General/ElmVac.mo`
- `Solar/PowerFactory/General/Picdro.mo`
- `Solar/PowerFactory/General/StaVmea.mo`
- `Solar/PowerFactory/WECC/PVD1/PlantPVD1.mo`
- `Wind/GE/Type_3/GE_WT.mo`
- `Wind/GE/Type_3/Turbine/Turbine_Model.mo`
- `Wind/GE/Type_3/Turbine/Wind_Power_Model.mo`
- `Wind/PSSE/WT4G/WT4E1.mo`
- `Wind/PSSE/WT4G/WT4G1.mo`
