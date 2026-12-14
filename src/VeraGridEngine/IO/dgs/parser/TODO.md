# DGS native dynamic-model TODO

## Current ElmAsm scope

Support is limited to balanced, three-phase, unsaturated single-cage machines without current displacement, using AS electrical-power inputs. Native ElmComp mechanical commands (`pt`, `xmdm`), speed feedback and rotor-resistance (`rradd`) connections are imported.

Fixed-slip variable resistance (`idfig=2`, `iopt_slip=0`, exported `slipset`) is supported only in RMS initialization and dynamics. The ordinary asynchronous PF provides initial P/Q/V; the RMS block reconstructs the prescribed initial speed and extra resistance. Speed remains a differential state during simulation. No separate variable-resistance PF, ABC, short-circuit or Gslv model is added.

Keep Generator properties, numerical data structures and the core circuit compiler unchanged. Outside IO, retain only the existing asynchronous fixes in `Simulations/PowerFlow/NumericalMethods/common_functions.py` and `power_flow_worker.py`.

## Remaining implementation

- Add explicit PF injection laws for multiple cages and current displacement before enabling their RMS equations.
- Implement consistent main-flux saturation in PF and RMS, including analytic and tabular curves.
- Extend variable-resistance support to other rotor topologies and slip settings.
- Implement and compare DFIG, PQ compensation and mechanical-power/torque input modes.
- Validate single-phase and motor-starting models, remaining electrical controller ports, controlled parallel machines and unequal voltage bases.
- Design standalone variable-resistance PF, unbalanced, short-circuit and external-engine representations separately.

## Validation requirements

- Use actual native DGS exports and controller wiring; check parsing, PF, RMS initialization and disturbed trajectories.
- Compare physical outputs and initialized states, not only solver convergence.
- Refine both engines when fast transients or coarse native sampling obscure comparison.
- Keep unsupported selections explicit; do not attach synchronous fallback dynamics.
- `i_cage` and `i_cdisp` are separate boolean selectors. Earlier cage probes 2/3 are not extra physical contracts.
- Keep private BESS models and data under `trunk`.

Synthetic native references, current RMS-only validation and historical broader experiments are retained under `trunk/power_factory_validation/elmasm_physics_20261113/`. Historical multi-cage/saturation successes do not establish support in the current implementation.
