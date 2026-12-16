# Use a phase-domain ULM line in an EMT study

ULM is a separate frequency-dependent line type alongside [J. Martí](jmarti_line.md). It uses matrix-valued propagation and characteristic admittance directly in phase coordinates. The circuit stores the physical line and a symbolic terminal template; the EMT study supplies the numerical fit, and the EMT problem owns the mutable history.

## Set up the study

1. Prepare and independently validate the continuous coefficients. `UlmModelData` takes phase labels, undelayed characteristic-admittance groups, a real characteristic feedthrough in siemens, and strictly proper propagation groups. Each `UlmPoleResidueGroup` contains poles in inverse seconds, one square phase matrix per pole, and a group delay in seconds. Real poles require real residues; complex pole/residue pairs must be conjugates.
2. Attach the block from `get_ulm_line_emt_template(grid.var_factory, ...)` to the physical line using `set_emt_model`. Select the same phases as the fit; the phase labels define the ordering of its matrices.
3. Pass `ulm_models={line.idtag: fit}` to `EmtSimulationDriver` or `build_emt_problem`. Include one fit per line using the ULM template. The problem rejects missing and unused entries; it does not write the fit back to the circuit.

The template builder lives in `VeraGridEngine.Templates.Emt.line.ulm_line_emt_template`; the coefficient types live in `VeraGridEngine.Simulations.EMT.ULM_Sim.ulm_model_data`. This workflow requires externally prepared coefficients; it does not invoke a fitter or offer automatic model selection in the editor.

## Initialization and boundaries

| Topic | Current behavior |
| --- | --- |
| Problem and solver | Use either native EMT problem type and any of the four native EMT solvers. |
| Initialization | Select `EmtInitializationMethod.Explicit` without Fourier collocation. The companion seeds its discrete fundamental history from available terminal voltage phasors; without a power-flow source it uses zero history. This does not certify a whole-network periodic operating point. |
| Time grid | Use a fixed effective step. Forced events must fall on that grid; a subdivision off the grid is not supported. |
| Runtime ownership | Use the problem's boundary updater. Trial evaluation does not advance history; only an accepted step contributes a new sample. The internal `Ih_*` values are not event controls. |
| Units | Both terminal currents point into the line. The problem converts the SI companion to per unit separately at each terminal. |

## Validation

The recurrence integrates the delayed, piecewise-linear history on both sides of the fractional-delay knot. The Norton realization averages the forward transfer and its transpose to preserve reciprocity. Realness and stable poles are input checks, **not** a certificate of terminal passivity. Check model accuracy against an independent physical reference and validate stability and passivity separately for the fit and simulation step you use.

The EMT integration tests compare initial and subsequent terminal waveforms against an independent discrete network calculation and exercise restart, aligned events, and a rejected Newton step. They do not establish Fourier initialization or general accuracy for other geometries and coefficient sets.
