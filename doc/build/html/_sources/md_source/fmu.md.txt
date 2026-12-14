# 🔌 Functional Mock-up Units (FMUs)

VeraGrid can export symbolic dynamic models as [Functional Mock-up Units
(FMUs)](https://fmi-standard.org/), inspect existing FMUs, execute them through
FMPy, and attach them to RMS or EMT devices.

The package supports FMI 1.0, FMI 2.0, and FMI 3.0:

- **Co-Simulation**: the FMU owns its integration step and VeraGrid exchanges
  values at communication points.
- **Model Exchange**: VeraGrid owns the solver and evaluates states,
  derivatives, and events.

FMPy is an explicit dependency for FMI parsing, archive validation, native
library loading, and execution checks. FMU binaries are compiled through
VeraGrid's shared `Compiler` class.

## 0. Zero-to-Hero Guide: Functional Mock-up Units (FMUs)

This guide covers the Functional Mock-up Interface (FMI) architecture in VeraGrid and walks through exporting symbolic `Block` models as `.fmu` archives, validating them with FMPy, and attaching them to RMS or EMT devices.

### 0.1 Conceptual & Technical Foundations

#### Level 1 — Why FMUs? (Cross-Tool Portability & Encapsulation)
Power system studies often combine models authored in different environments. The [Functional Mock-up Interface (FMI)](https://fmi-standard.org/) standard packages a dynamic model's equations, metadata, and native compiled binaries into a single portable `.fmu` archive. With FMUs, you can export VeraGrid symbolic models for external tools or import third-party FMUs directly into VeraGrid RMS and EMT simulations.

#### Level 2 — Core Architecture: Co-Simulation vs. Model Exchange
VeraGrid supports FMI 1.0, FMI 2.0, and FMI 3.0 (selected via `FmiVersion`) across two execution interfaces (selected via `InterfaceType`):

- **Co-Simulation (`InterfaceType.CO_SIMULATION`)**: The FMU embeds its own numerical integrator and advances between host communication points separated by `fixed_step`.
- **Model Exchange (`InterfaceType.MODEL_EXCHANGE`)**: The FMU exposes continuous states, derivatives, and events, while VeraGrid's solver owns numerical integration and event coordination.

#### Level 3 — VeraGrid FMU Execution & Lifecycle
VeraGrid's FMU pipeline spans three stages:
1. **Export & Compilation**: Symbolic `Block` hierarchies (`Var`, `Const`) are translated into FMI C code and XML, compiled through VeraGrid's shared `Compiler`, and packaged into a `.fmu` archive by `export_model_as_fmu()`.
2. **Inspection & Standalone Validation**: `read_fmu_model_description()` parses and validates the archive's XML metadata without executing native code, `select_declared_fmu_interface()` picks the declared `FmuInterfaceMode`, and FMPy (`validate_fmu()`, `simulate_fmu()`) provides independent standards-level verification.
3. **Device Attachment**: `attach_fmu_to_device()` binds an FMU to an existing RMS or EMT device in a `MultiCircuit` (`grid`) using `FmuDeviceAttachmentRequest`, typed `FmuRefBinding` signal mappings (e.g., `VarPowerFlowReferenceType.Vm`, `VarPowerFlowReferenceType.P`), and `FmuReferenceValue` defaults.

#### Level 4 — Pitfalls & Best Practices
- **Use typed enums, not raw strings**: Always select FMI versions with `FmiVersion` and interfaces with `InterfaceType`. Remember that `ExportConfig` defaults to `InterfaceType.CO_SIMULATION`, so Model Exchange must be specified explicitly.
- **Inspect variable names before binding**: Call `read_fmu_model_description()` and check `metadata.get_variable_names()` before constructing `FmuRefBinding` mappings.
- **Compiler & FMI 3 rules**: Omit the `compiler` argument unless caller-owned `Compiler` selection is required (there is no FMU-specific compiler wrapper). FMI 3 worker-based configurations additionally require explicit worker limits and typed configuration values.
- **Avoid removed legacy paths**: Do not use the removed `runtime/`, `fmi1/`, `fmi2/`, or CLI paths.

---

### 0.2 Step-by-Step Practical Guide

#### Prerequisites Checklist
1. **Dependencies**: VeraGridEngine with FMPy installed (`fmpy.validation.validate_fmu`, `fmpy.simulate_fmu`) and a working C compiler for `Compiler`.
2. **Model or Archive**: Either a symbolic `Block` model to export, or an existing `.fmu` file.
3. **Target Network (for attachment)**: A `MultiCircuit` (`grid`) containing the target `device` (`FmuDeviceDomain.RMS` or EMT).

#### Path A: Inspect & Validate an Existing FMU (Standalone Workflow)
Before attaching any `.fmu` to a grid device, verify its declared interface, variable names, and standalone behavior:

1. **Inspect metadata**: Call `read_fmu_model_description(fmu_path)` to read `metadata.fmi_version`, `metadata.model_name`, and `metadata.get_variable_names()` without loading native binaries.
2. **Select interface**: Call `select_declared_fmu_interface(fmu_path, preferred_interface=FmuInterfaceMode.CO_SIMULATION)` when an archive declares more than one interface.
3. **Validate & smoke-test**: Run `validate_fmu(str(fmu_path))` (raises/returns issues if non-compliant) and `simulate_fmu(...)` to verify standalone trajectories.

#### Path B: Full Python API Workflow (Export, Validate, Attach)
```python
from pathlib import Path
from fmpy import simulate_fmu
from fmpy.validation import validate_fmu

from VeraGridEngine.IO.fmu.bindings import FmuRefBinding
from VeraGridEngine.IO.fmu.config import ExportConfig
from VeraGridEngine.IO.fmu.fmu_device_integration import (
    FmuDeviceAttachmentRequest,
    FmuReferenceValue,
    attach_fmu_to_device,
)
from VeraGridEngine.IO.fmu.interface import export_model_as_fmu
from VeraGridEngine.IO.fmu.model_description import read_fmu_model_description
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Var
from VeraGridEngine.enumerations import (
    FmiVersion,
    FmuDeviceDomain,
    FmuInterfaceMode,
    InterfaceType,
    VarPowerFlowReferenceType,
)

# 1. Define a symbolic Block model
state = Var("x")
derivative = Var("dx", base_var=state)
model = Block(
    state_vars=[state],
    state_eqs=[Const(1.0)],
    diff_vars=[derivative],
    init_values={state: Const(0.0)},
    out_vars=[state],
    name="FirstOrder",
)

# 2. Export as an FMI 2.0 Co-Simulation FMU
cfg = ExportConfig(
    model_name="FirstOrderCS",
    output_path=Path("build/FirstOrderCS.fmu"),
    interface_type=InterfaceType.CO_SIMULATION,
    fmi_version=FmiVersion.FMI_2_0,
    fixed_step=1.0e-3,
)
fmu_path = export_model_as_fmu(model=model, cfg=cfg)

# 3. Inspect metadata, validate, and run a standalone FMPy check
metadata = read_fmu_model_description(fmu_path)
print("Variables:", metadata.get_variable_names())
issues = validate_fmu(str(fmu_path))
assert not issues, f"FMU validation failed: {issues}"
sim_res = simulate_fmu(str(fmu_path), start_time=0.0, stop_time=0.01, step_size=1.0e-3, output=("x",))

# 4. Attach the FMU to an existing RMS device in a MultiCircuit (`grid`)
request = FmuDeviceAttachmentRequest(
    fmu_path=fmu_path,
    domain=FmuDeviceDomain.RMS,
    mode=FmuInterfaceMode.CO_SIMULATION,
    input_bindings=(FmuRefBinding(reference=VarPowerFlowReferenceType.Vm, fmu_variable_name="u"),),
    output_bindings=(FmuRefBinding(reference=VarPowerFlowReferenceType.P, fmu_variable_name="x"),),
    output_defaults=(FmuReferenceValue(reference=VarPowerFlowReferenceType.P, value=0.0),),
)
attached_block = attach_fmu_to_device(device=device, grid=grid, request=request)
```

#### Verification & Next Steps
- Confirm `validate_fmu(str(fmu_path))` returns an empty list of issues and `sim_res["x"]` matches expected dynamics.
- Verify every `fmu_variable_name` in `FmuRefBinding` appears in `metadata.get_variable_names()`.
- To let VeraGrid own integration instead of the FMU, export with `InterfaceType.MODEL_EXCHANGE` and attach with `FmuInterfaceMode.MODEL_EXCHANGE`.

---

## Export a Co-Simulation FMU

The high-level export operation is `export_model_as_fmu()`. It accepts a
symbolic `Block` hierarchy, generates FMI C code and XML, compiles the native
library, and packages the result as a `.fmu` archive.

```python
from pathlib import Path

from VeraGridEngine.IO.fmu.config import ExportConfig
from VeraGridEngine.IO.fmu.interface import export_model_as_fmu
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Var
from VeraGridEngine.enumerations import FmiVersion, InterfaceType


state: Var = Var("x")
derivative: Var = Var("dx", base_var=state)
model: Block = Block(
    state_vars=[state],
    state_eqs=[Const(1.0)],
    diff_vars=[derivative],
    init_values={state: Const(0.0)},
    out_vars=[state],
    name="FirstOrder",
)

config: ExportConfig = ExportConfig(
    model_name="FirstOrderCS",
    output_path=Path("build/FirstOrderCS.fmu"),
    interface_type=InterfaceType.CO_SIMULATION,
    fmi_version=FmiVersion.FMI_2_0,
    fixed_step=1.0e-3,
)

fmu_path: Path = export_model_as_fmu(model=model, cfg=config)
print(fmu_path)
```

`fixed_step` is the generated Co-Simulation communication step.

## Export a Model Exchange FMU

Model Exchange must be selected explicitly because `ExportConfig` defaults to
Co-Simulation.

```python
config: ExportConfig = ExportConfig(
    model_name="FirstOrderME",
    output_path=Path("build/FirstOrderME.fmu"),
    interface_type=InterfaceType.MODEL_EXCHANGE,
    fmi_version=FmiVersion.FMI_2_0,
)

fmu_path: Path = export_model_as_fmu(model=model, cfg=config)
```

For Model Exchange, VeraGrid performs numerical integration and event
coordination when the FMU is executed.

## Reuse the shared compiler

Most callers should omit the compiler argument. When caller-owned compiler
selection is required, pass `Compiler` directly. There is no FMU-specific
compiler session or lifecycle wrapper.

```python
from VeraGridEngine.Utils.Compiler.interface import Compiler


compiler: Compiler = Compiler()
fmu_path = export_model_as_fmu(model=model, cfg=config, compiler=compiler)
```

## Inspect an FMU

`read_fmu_model_description()` validates the archive and returns normalized
metadata without executing native code.

```python
from pathlib import Path

from VeraGridEngine.IO.fmu.model_description import (
    read_fmu_model_description,
    select_declared_fmu_interface,
)
from VeraGridEngine.enumerations import FmuInterfaceMode


fmu_path: Path = Path("build/FirstOrderCS.fmu")
metadata = read_fmu_model_description(fmu_path)
print(metadata.fmi_version)
print(metadata.model_name)
print(metadata.get_variable_names())

interface: FmuInterfaceMode = select_declared_fmu_interface(fmu_path)
print(interface)
```

Request a preferred interface explicitly when the archive may declare more than
one:

```python
interface = select_declared_fmu_interface(
    fmu_path,
    preferred_interface=FmuInterfaceMode.CO_SIMULATION,
)
```

## Validate and simulate with FMPy

Use FMPy for an independent standards-level check and standalone execution:

```python
from fmpy import simulate_fmu
from fmpy.validation import validate_fmu


validation_issues = validate_fmu("build/FirstOrderCS.fmu")
if validation_issues:
    raise RuntimeError(validation_issues)

result = simulate_fmu(
    filename="build/FirstOrderCS.fmu",
    start_time=0.0,
    stop_time=0.01,
    step_size=1.0e-3,
    output=("x",),
)
print(result["x"])
```

Use VeraGrid's execution and device APIs when the FMU participates in an RMS
or EMT simulation.

## Attach an FMU to a VeraGrid device

The script-facing device operation is `attach_fmu_to_device()`. Bindings use
the typed `FmuRefBinding` class rather than unstructured names.

```python
from pathlib import Path

from VeraGridEngine.IO.fmu.bindings import FmuRefBinding
from VeraGridEngine.IO.fmu.fmu_device_integration import (
    FmuDeviceAttachmentRequest,
    FmuReferenceValue,
    attach_fmu_to_device,
)
from VeraGridEngine.IO.fmu.model_description import FmuInterfaceMode
from VeraGridEngine.enumerations import FmuDeviceDomain, VarPowerFlowReferenceType


request: FmuDeviceAttachmentRequest = FmuDeviceAttachmentRequest(
    fmu_path=Path("build/FirstOrderCS.fmu"),
    domain=FmuDeviceDomain.RMS,
    mode=FmuInterfaceMode.CO_SIMULATION,
    input_bindings=(
        FmuRefBinding(
            reference=VarPowerFlowReferenceType.Vm,
            fmu_variable_name="u",
        ),
    ),
    output_bindings=(
        FmuRefBinding(
            reference=VarPowerFlowReferenceType.P,
            fmu_variable_name="x",
        ),
    ),
    output_defaults=(
        FmuReferenceValue(
            reference=VarPowerFlowReferenceType.P,
            value=0.0,
        ),
    ),
)

# `device` is an existing device and `grid` is its MultiCircuit.
attached_block = attach_fmu_to_device(device=device, grid=grid, request=request)
```

For Model Exchange, use a Model Exchange FMU and set:

```python
request.mode = FmuInterfaceMode.MODEL_EXCHANGE
```

FMI 3 worker-based configurations additionally require explicit worker limits
and typed configuration values.

## Configuration rules

- Select versions with `FmiVersion`, not ad-hoc strings.
- Select interfaces with `InterfaceType`.
- Verify FMU variable names with `read_fmu_model_description()` before binding.
- Use `FmuRefBinding` for device signals.
- Pass a `Compiler` only when caller-owned compiler selection is needed.
- Do not use the removed `runtime/`, `fmi1/`, `fmi2/`, or CLI paths.

## High-level operations

| Operation | Purpose |
| --- | --- |
| `export_model_as_fmu()` | Generate and package a VeraGrid model as an FMU. |
| `read_fmu_model_description()` | Inspect and validate FMU metadata. |
| `select_declared_fmu_interface()` | Select a declared FMI interface. |
| `attach_fmu_to_device()` | Attach an FMU to an RMS or EMT device. |
| `Compiler` | Compile generated native FMU code. |
| FMPy `validate_fmu()` / `simulate_fmu()` | Independently validate and execute FMUs. |
