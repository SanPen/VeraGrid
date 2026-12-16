# ➿ Continuation power flow

## Settings

Open **Settings** and select the corresponding page:

**Continuation PF**

![Continuation PF settings](figures/settings/vg-setting-continuation-pf.png)



VeraGrid can run continuation power flows (voltage collapse studies) 



Max. Iterations
    Number of iteration to perform at each voltage stability (predictor-corrector) stage.

Stop at
    Point of the curve to top at

    - Nose: Stop at the voltage collapse point
    - Full: Trace the full curve.

Use alpha target from the base situation
    The voltage collapse (stability) simulation is a "travel" from a base situation towards a "final" one.
    When this mode is selected the final situation is a linear combination of the base situation. All the
    power values are multiplied by the same number.

Use departure and target points from time series
    When this option is selected the base and the target points are given by time series points.
    This allows that the base and the final situations to have non even relationships while evolving
    from the base situation to the target situation.

---

## 0. Zero-to-Hero Guide: Continuation Power Flow (CPF)

This section takes you from the saddle-node bifurcation physics of voltage collapse to tracing complete P-V curves with predictor-corrector continuation and adaptive step control in VeraGrid.

### 0.1 Academic & Physical Foundations

#### Level 1 — Why Standard Power Flow Fails Near Voltage Collapse
As grid loading increases toward its maximum transfer limit, bus voltages drop and the power-flow Jacobian $J$ becomes increasingly ill-conditioned until it turns **singular** at the **voltage collapse point** (the "nose" of the P-V curve, $\lambda_{\max}$). Standard Newton-Raphson diverges near this nose point and cannot trace the unstable lower branch of the equilibrium curve. **Continuation Power Flow (CPF)** overcomes this singularity by treating the loading factor $\lambda$ as an additional unknown alongside $(\theta, V)$, allowing the solver to smoothly round the nose point and quantify the exact **loadability margin** to collapse.

#### Level 2 — Parameterized Power Flow & Predictor-Corrector Scheme
Starting from a solved base operating point $(S_{\text{base}}, V_{\text{base}})$ at $\lambda = 0$, bus power injections are parameterized toward a target direction $S_{\text{target}}$ (for example, $S_{\text{target}} = \alpha S_{\text{base}}$):

$$
S(\lambda) = S_{\text{base}} + \lambda \, (S_{\text{target}} - S_{\text{base}})
$$

Each continuation step alternates two stages:
1. **Predictor Step:** Computes a tangent vector using the augmented Jacobian (with step size $\sigma$) to estimate the next point along the solution manifold:

$$
\begin{bmatrix} \theta \\ V \\ \lambda \end{bmatrix}^{\text{predicted}} = \begin{bmatrix} \theta \\ V \\ \lambda \end{bmatrix}^{i} + \sigma \begin{bmatrix} J_{11} & J_{12} & P_{\text{base}} \\ J_{21} & J_{22} & Q_{\text{base}} \\ 0 & 0 & 1 \end{bmatrix}^{-1} \begin{bmatrix} \hat{0} \\ \hat{0} \\ 1 \end{bmatrix}
$$

2. **Corrector Step:** Solves the augmented power-flow equations plus a parametrization constraint (such as **Arc-Length**, `CpfParametrization.ArcLength`) so the augmented matrix remains non-singular even right at the nose point where $J$ itself is singular:

$$
\begin{bmatrix} d\theta \\ dV \\ d\lambda \end{bmatrix} = \begin{bmatrix} d\theta_0 \\ dV_0 \\ d\lambda_0 \end{bmatrix} + \sigma \begin{bmatrix} J_{11} & J_{12} & P_{\text{base}} \\ J_{21} & J_{22} & Q_{\text{base}} \\ 0 & -1 & 0 \end{bmatrix}^{-1} \begin{bmatrix} \hat{0} \\ \hat{0} \\ 1 \end{bmatrix}
$$

#### Level 3 — VeraGrid Options, Step Adaptation & Stopping Modes
In `ContinuationPowerFlowOptions`, you control:
- **`approximation_order`**: Parametrization scheme (e.g., `CpfParametrization.ArcLength`).
- **Adaptive Step Control (`adapt_step`, `step`, `step_min`, `step_max`)**: Shrinks $\sigma$ automatically near the curved nose point for accuracy and expands it along flatter segments for speed.
- **Tolerances (`tol`, `error_tol`, `max_it`)**: Corrector convergence tolerance and per-stage iteration cap.
- **Stopping Criterion (`stop_at`)**: `CpfStopAt.Nose` stops at the voltage collapse point $\lambda_{\max}$; `CpfStopAt.Full` traces both the upper (stable) and lower (unstable) branches back down.

#### Level 4 — Interpretation & Common Pitfalls
| Pitfall / Symptom | Root Cause | Fix in VeraGrid |
| :--- | :--- | :--- |
| **CPF stops immediately at $\lambda = 0$** | Base-case `PowerFlowDriver` failed to converge | Verify the base grid solves cleanly with `PowerFlowDriver` before launching CPF. |
| **Curve stalls or skips around the nose point** | Fixed or oversized step $\sigma$ | Enable `adapt_step=True` with small `step_min` (e.g., `1e-5`) and moderate `step_max` (e.g., `0.2`). |
| **Uniform scaling doesn't match realistic growth** | `factor` scales all buses identically | Use **Use departure and target points from time series** in the GUI or build a custom `Starget` vector in `ContinuationPowerFlowInput`. |
| **Branch overloads occur before $\lambda_{\max}$** | Voltage collapse limit exceeds thermal limits | Inspect `results.loading` alongside `results.voltages` to find whichever limit binds first. |

---

### 0.2 Step-by-Step Practical Guide

#### Step 1 — Checklist of Required Grid Elements
Before running CPF, ensure your `MultiCircuit` contains:
1. **Convergent Base AC Grid**: At least one Slack bus, loads, generators, and branches with valid impedances and ratings.
2. **Initial Operating Point**: Either let `gce.continuation_power_flow(...)` run the base power flow automatically, or solve `PowerFlowDriver` first to supply `Sbase` and `Vbase`.
3. **Target Direction**: Either a scalar multiplier (`factor` / **Use alpha target from the base situation**) or two time-series points (**Use departure and target points from time series**) defining `Starget`.

#### Step 2 — Path A: Running CPF via the VeraGrid GUI
1. **Open CPF Settings**: Open the **Continuation power flow** settings page (`Settings` $\rightarrow$ `Continuation power flow`).
2. **Configure Trajectory & Stopping**:
   - Set **Max. Iterations** per predictor-corrector stage.
   - Choose **Stop at**: `Nose` (stop at collapse) or `Full` (trace the complete curve).
   - Select the target mode: **Use alpha target from the base situation** (uniform scaling) or **Use departure and target points from time series** (non-uniform stress direction).
3. **Run & Inspect**: Run **Continuation Power Flow** from the toolbar and plot the resulting P-V curves (`BusVoltageModule` vs. `BusActivePower` or $\lambda$).

#### Step 3 — Path B: Complete Python API Workflow
```python
import VeraGridEngine as gce

# 1. Load grid and solve initial power flow
grid = gce.open_file("path/to/South Island of New Zealand.veragrid")
pf_options = gce.PowerFlowOptions()
pf = gce.PowerFlowDriver(grid=grid, options=pf_options)
pf.run()

# 2. Configure ContinuationPowerFlowOptions
cpf_options = gce.ContinuationPowerFlowOptions(
    step=0.001,
    approximation_order=gce.CpfParametrization.ArcLength,
    adapt_step=True,
    step_min=1e-5,
    step_max=0.2,
    error_tol=1e-3,
    tol=1e-6,
    max_it=20,
    stop_at=gce.CpfStopAt.Full,
    verbose=False,
)

# 3. Define base and target power injections
factor = 2.0
base_power = pf.results.Sbus / grid.Sbase
cpf_inputs = gce.ContinuationPowerFlowInput(
    Sbase=base_power,
    Vbase=pf.results.voltage,
    Starget=base_power * factor,
)

# 4. Run ContinuationPowerFlowDriver
cpf = gce.ContinuationPowerFlowDriver(
    grid=grid,
    options=cpf_options,
    inputs=cpf_inputs,
    pf_options=pf_options,
)
cpf.run()

print("Max loading factor lambda_max:", cpf.results.lambdas.max())
cpf.results.mdl(gce.ResultTypes.BusVoltageModule).plot()
```

#### Step 4 — Interpreting `ContinuationPowerFlowResults`
- **`lambdas`**: Sequence of loading parameters $\lambda$ along the continuation path; `lambdas.max()` gives the critical loadability margin to voltage collapse.
- **`voltages` & `Sbus`**: Complex bus voltages and power injections at every continuation step—plotting $|V|$ against $P$ or $\lambda$ produces the classic P-V nose curve.
- **`loading`, `Sf`, `St`, `losses`**: Branch thermal loading and losses along the stress trajectory, revealing whether thermal limits are hit before voltage collapse.
- **`converged` & `error`**: Per-step convergence flags and residuals verifying numerical accuracy around the nose point.

---

<!-- BEGIN RESULTS REGISTERED PROPERTIES -->

## Registered Result Properties

### `ContinuationPowerFlowResults` registered properties

The continuation power flow result stores the solved continuation path and branch quantities at each continuation step.

| Property | Type | Description |
|----------|------|-------------|
| `bus_names` | `StrVec` | Names aligned with bus-indexed result arrays. |
| `branch_names` | `StrVec` | Names aligned with branch-indexed result arrays. |
| `bus_types` | `IntVec` | Bus type code used by the solved numerical model. |
| `voltages` | `CxMat` | Complex bus voltage solutions along the continuation path. |
| `lambdas` | `Vec` | Continuation loading parameter values. |
| `error` | `Vec` | Solver error or residual value. |
| `converged` | `BoolVec` | Convergence flag for the solved case or time step. |
| `Sf` | `CxMat` | Complex branch power flow at the from side. |
| `St` | `CxMat` | Complex branch power flow at the to side. |
| `loading` | `CxMat` | Branch loading result. |
| `losses` | `CxMat` | Complex branch losses. |
| `Sbus` | `CxMat` | Complex bus power injection. |

### `SigmaAnalysisResults` registered properties

The sigma analysis result stores the sigma-plane values and distances used by the voltage-stability assessment.

| Property | Type | Description |
|----------|------|-------------|
| `lambda_value` | `float` | Loading parameter used by the sigma analysis. |
| `bus_names` | `StrVec` | Names aligned with bus-indexed result arrays. |
| `Sbus` | `CxVec` | Complex bus power injection. |
| `distances` | `Vec` | Distance of each bus point to the sigma stability boundary. |
| `sigma_re` | `Vec` | Real component of the sigma-plane value. |
| `sigma_im` | `Vec` | Imaginary component of the sigma-plane value. |
<!-- END RESULTS REGISTERED PROPERTIES -->

## API

### Snapshot continuation power flow

```python
import os
from matplotlib import pyplot as plt
import VeraGridEngine as gce

plt.style.use('fivethirtyeight')

folder = os.path.join('..', 'Grids_and_profiles', 'grids')
fname = os.path.join(folder, 'South Island of New Zealand.veragrid')

# open the grid file
main_circuit = gce.open_file(fname)

# Run the continuation power flow with the default options
# Since we do not provide any power flow results, it will run one for us
results = gce.continuation_power_flow(grid=main_circuit,
                                      factor=2.0,
                                      stop_at=gce.CpfStopAt.Full)

# plot the results
fig = plt.figure(figsize=(18, 6))

ax1 = fig.add_subplot(121)
res = results.mdl(gce.ResultTypes.BusActivePower)
res.plot(ax=ax1)

ax2 = fig.add_subplot(122)
res = results.mdl(gce.ResultTypes.BusVoltageModule)
res.plot(ax=ax2)

plt.tight_layout()

plt.show()
```

A more elaborated way to run the simulation, controlling all the steps:

```python
import os
from matplotlib import pyplot as plt
import VeraGridEngine as gce

plt.style.use('fivethirtyeight')

folder = os.path.join('..', 'Grids_and_profiles', 'grids')
fname = os.path.join(folder, 'South Island of New Zealand.veragrid')

# open the grid file
main_circuit = gce.FileOpen(fname).open()

# we need to initialize with a power flow solution
pf_options = gce.PowerFlowOptions()
power_flow = gce.PowerFlowDriver(grid=main_circuit, options=pf_options)
power_flow.run()

# declare the CPF options
vc_options = gce.ContinuationPowerFlowOptions(step=0.001,
                                              approximation_order=gce.CpfParametrization.ArcLength,
                                              adapt_step=True,
                                              step_min=0.00001,
                                              step_max=0.2,
                                              error_tol=1e-3,
                                              tol=1e-6,
                                              max_it=20,
                                              stop_at=gce.CpfStopAt.Full,
                                              verbose=False)

# We compose the target direction
factor = 2.0
base_power = power_flow.results.Sbus / main_circuit.Sbase
vc_inputs = gce.ContinuationPowerFlowInput(Sbase=base_power,
                                           Vbase=power_flow.results.voltage,
                                           Starget=base_power * factor)

# declare the CPF driver and run
vc = gce.ContinuationPowerFlowDriver(grid=main_circuit,
                                     options=vc_options,
                                     inputs=vc_inputs,
                                     pf_options=pf_options)
vc.run()

# plot the results
fig = plt.figure(figsize=(18, 6))

ax1 = fig.add_subplot(121)
res = vc.results.mdl(gce.ResultTypes.BusActivePower)
res.plot(ax=ax1)

ax2 = fig.add_subplot(122)
res = vc.results.mdl(gce.ResultTypes.BusVoltageModule)
res.plot(ax=ax2)

plt.tight_layout()

plt.show()
```

![cpf_south_island_new_zealand.png](figures/cpf_south_island_new_zealand.png)


## Theory

The continuation power flow is a technique that traces a trajectory from a 
base situation given to a combination of power $S_0$ and voltage $V_0$, 
to another situation determined by another combination of power $S'$. 
When the final power situation is undefined, then the algorithm continues 
until the Jacobian is singular, tracing the voltage collapse curve.

The method uses a predictor-corrector technique to trace this trajectory.

### Predictor step

$$

    \begin{bmatrix}
        \theta \\
        V \\
        \lambda \\
    \end{bmatrix}^{predicted}
    =
    \begin{bmatrix}
            \theta \\
            V \\
            \lambda \\
        \end{bmatrix}^{i}
    +
    \sigma \cdot
    \begin{bmatrix}
        J11  &  J12  & P_{base} \\
        J21  &  J22  & Q_{base} \\
        0    & 0    & 1 \\
    \end{bmatrix}^{-1}
    \times
    \begin{bmatrix}
        \hat{0} \\
        \hat{0} \\
        1\\
    \end{bmatrix}
$$

### Corrector step

$$

    \begin{bmatrix}
        d\theta \\
        dV \\
        d\lambda \\
    \end{bmatrix}
    =
    \begin{bmatrix}
            d\theta_0\\
            dV_0 \\
            d\lambda_0 \\
        \end{bmatrix}
    +
    \sigma \cdot
    \begin{bmatrix}
        J11  &  J12  & P_{base} \\
        J21  &  J22  & Q_{base} \\
        0    & -1    & 0 \\
    \end{bmatrix}^{-1}
    \times
    \begin{bmatrix}
        \hat{0} \\
        \hat{0} \\
        1\\
    \end{bmatrix}

$$
