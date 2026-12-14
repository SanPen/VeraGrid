# 🌘 Sigma analysis

Sigma analysis is used to estimate how close an AC power-flow solution is to
voltage collapse. It maps each bus to a point in the sigma plane and measures
the distance from that point to the sigma stability boundary. Buses with smaller
distances are closer to the voltage-stability limit, so the study helps identify
weak areas of the grid before running heavier continuation power-flow studies.

![img.png](figures/sigma_analysis.png)

Sigma analysis is a voltage-stability diagnostic based on the HELM
(Holomorphic Embedding Load-flow Method) voltage series. VeraGrid can compute
sigma values with the classical HELM formulation or with the DPR HELM
formulation used by the HELM power-flow solver.

The result is shown in the sigma plane and in a table with the bus-wise sigma
coordinates and distances to the sigma stability boundary.

---

## 0. Zero-to-Hero Guide: Sigma Analysis

This guide connects holomorphic embedding voltage-stability theory to VeraGrid's `Classical HELM` and `DPR HELM` sigma diagnostics for fast, single-point voltage-collapse screening.

### 0.1 Academic & Physical Foundations

#### Level 1 — Intuition & Why Single-Point Stability Screening Matters
Running full Continuation Power Flow (CPF) sweeps across many contingencies or operating points is computationally expensive. Planners need a **single-operating-point diagnostic** that immediately flags how close each bus is to **saddle-node voltage collapse** and identifies the weakest area of the network. Sigma analysis projects every bus onto a dimensionless complex $\sigma$-plane where proximity to a universal parabolic boundary measures local voltage-stability margin.

#### Level 2 — Core Mathematical Formulation (HELM Series & Sigma Boundary)
Under the Holomorphic Embedding Load-flow Method (HELM), bus voltages $V(s)$ and reciprocal-conjugate voltages $X(s)$ are expanded as analytic power series in a complex embedding parameter $s$ (where $s=0$ is the germ and $s=1$ is the target operating point):

$$
V(s) = \sum_{k=0}^{N} U_k s^k, \qquad X(s) = \frac{1}{V^*(s)} = \sum_{k=0}^{N} X_k s^k
$$

Forming a Padé approximant that relates $V(s)$ and $X(s)$ yields a bus-wise complex parameter $\sigma = \sigma_r + j\sigma_i$. Across any two-bus or multi-bus equivalent, saddle-node bifurcation (loss of voltage solution) occurs precisely when $\sigma$ crosses the universal **sigma stability boundary**:

$$
\sigma_i = \pm \sqrt{0.25 + \sigma_r}
$$

The Euclidean distance $d_i$ from bus $i$'s point $(\sigma_{r,i}, \sigma_{i,i})$ to this parabola quantifies its local voltage-stability margin: smaller distances indicate weaker buses closer to collapse.

#### Level 3 — VeraGrid Algorithm & Solver Mechanics (`Classical HELM` vs. `DPR HELM`)
VeraGrid implements sigma analysis via `SigmaAnalysisDriver` (and `multi_island_sigma`) with two formulations:
- **`Classical HELM` (`classical_sigma=True`)**: Computes one analytic HELM embedding from the no-load germ to the target loading condition.
- **`DPR HELM` (`classical_sigma=False`, Dynamic Power Restart)**: Replaces one long embedding with a sequence of shorter, better-conditioned local segments. Each segment chooses an initial germ (`Stored guess` or `Classical no-load`), embeds only the remaining power difference toward the target, evaluates physical candidate voltages along the segment, accepts the candidate that improves the power-flow residual, and restarts from that physical state.
- **Control-Aware Restarts**: Between fixed-model DPR solves, VeraGrid applies discrete control actions—reactive power limits (`dpr_control_q`), discrete shunts (`dpr_control_discrete_shunts`), generator QV droop (`dpr_control_qv_droop`), and distributed slack (`dpr_distributed_slack`)—restarting the DPR model whenever a control changes the algebraic equations.
- **Two-Stage DPR Sigma Trick**: Because local correction coefficients after a DPR restart are tiny (making $\sigma$ look artificially close to zero), VeraGrid (1) settles all selected controls across DPR restarts until the final fixed-control model is reached, and (2) builds **one non-restarting DPR continuation embedding** on that final model to compute physically meaningful `sigma_re`, `sigma_im`, and `distances`.

#### Level 4 — Interpretation & Common Pitfalls
- **Control Discontinuities**: Reactive limits, discrete shunts, QV droop, and distributed slack are model discontinuities applied *between* fixed-model DPR solves, so reported `distances` reflect the final controlled operating point.
- **Unconverged Underlying Solve**: Always check `results.converged` before interpreting `results.distances`; if `converged` is `False`, the Padé approximant is invalid.
- **Screening vs. Exact Margin**: Sigma distances provide a fast relative ranking of weak buses; follow up critical buses with continuation power flow for exact MW loadability limits.
- **Multi-Island Networks**: Use `multi_island_sigma(multi_circuit=grid, options=options, logger=logger, ...)` when the circuit contains multiple islands and you want island-aware sigma results directly.

### 0.2 Step-by-Step Practical Guide

#### Step 1 — Checklist of Required Grid Elements
Before running Sigma Analysis, ensure your `MultiCircuit` has:
1. **A Solvable AC Network**: Connected islands with at least one slack bus, valid branch impedances, and realistic load/generation targets.
2. **Configured `PowerFlowOptions`**: Tight tolerance (e.g., `tolerance=1e-8`, `max_iter=40`) and, if using `Stored guess`, a prior converged voltage state stored on the buses (`use_stored_guess=True`).
3. **Control Parameters (for `DPR HELM`)**: Generator reactive limits (`Qmin`/`Qmax`), discrete shunts, or droop parameters if enabling control-aware DPR solves.

#### Step 2 — Path A: Running via the VeraGrid GUI
1. **Load Your Grid**: Open a `.veragrid` case in VeraGrid.
2. **Run Sigma Analysis**: Trigger **Sigma analysis** to open the interactive $\sigma$-plane plot (showing bus points against the stability boundary $\sigma_i = \pm\sqrt{0.25 + \sigma_r}$) and the bus-wise distance table.
3. **Tune Options in the Compact Rerun Panel** (without closing the plot window):
   - **Method**: Choose `DPR HELM` (control-aware Dynamic Power Restart path) or `Classical HELM` (original single-embedding HELM sigma method).
   - **DPR start**: Select `Stored guess` (warm-start from voltages stored in buses) or `Classical no-load` (HELM no-load germ).
   - **Q limits**: Enable reactive power limit controls for voltage-controlled buses (restarts DPR if a generator hits a limit).
   - **Discrete shunts**: Enable discrete shunt controls (treated as fixed-model changes that trigger a DPR restart).
   - **QV droop**: Enable generator QV droop controls during the DPR solve.
   - **Distributed slack**: Enable distributed slack active-power redistribution during the DPR solve.
4. **Re-run**: Click **Re-run** to recompute with the selected options and refresh the $\sigma$-plane plot and bus distance table in place.

#### Step 3 — Path B: End-to-End Python API Workflow
```python
from VeraGridEngine.IO.file_open import FileOpen
from VeraGridEngine.Simulations.PowerFlow.power_flow_options import PowerFlowOptions
from VeraGridEngine.Simulations.SigmaAnalysis.sigma_analysis_driver import SigmaAnalysisDriver

# 1. Load circuit and configure control-aware PowerFlowOptions
grid = FileOpen("case.veragrid").open()
options = PowerFlowOptions(
    tolerance=1e-8,
    max_iter=40,
    control_q=True,
    distributed_slack=False,
    use_stored_guess=True,
)

# 2. Run DPR HELM Sigma Analysis with controls enabled
driver = SigmaAnalysisDriver(
    grid=grid,
    options=options,
    classical_sigma=False,
    dpr_use_stored_guess=True,
    dpr_control_q=True,
    dpr_control_discrete_shunts=True,
    dpr_control_qv_droop=True,
    dpr_distributed_slack=False,
)
driver.run()

# 3. Inspect convergence and weakest buses
results = driver.results
print("Converged:", results.converged)
print("Minimum sigma distance:", results.distances.min())
print("Sigma real/imag:", results.sigma_re, results.sigma_im)
```

#### Step 4 — Result Interpretation & Diagnostics
| Observation | Meaning | Action |
| :--- | :--- | :--- |
| **`distances` near `0` on specific buses** | Buses lie close to $\sigma_i = \pm\sqrt{0.25 + \sigma_r}$ (low voltage-stability margin) | Prioritize those buses for reactive compensation or CPF verification |
| **`Classical HELM` fails to converge** | Single no-load embedding struggles on heavily loaded or control-limited grid | Switch to `DPR HELM` (`classical_sigma=False`) with `Stored guess` |
| **Different margins with `Q limits` enabled** | Generators hit `Qmax`/`Qmin`, switching PV buses to PQ and shrinking stability margin | Inspect generator reactive reserves at the weakest buses |
| **`results.converged == False`** | Underlying HELM/DPR solve did not converge | Verify base-case solvability, tighten/adjust `max_iter`, or toggle `dpr_use_stored_guess` |

#### Key Output Fields (`SigmaAnalysisResults`)
| Property | Type | Meaning |
| :--- | :--- | :--- |
| `sigma_re` | `Vec` | Real component $\sigma_r$ of each bus in the sigma plane |
| `sigma_im` | `Vec` | Imaginary component $\sigma_i$ of each bus in the sigma plane |
| `distances` | `Vec` | Euclidean distance from each bus sigma point to $\sigma_i = \pm\sqrt{0.25 + \sigma_r}$ |
| `Sbus` | `CxVec` | Complex bus power injection used by the analysis |
| `converged` | `bool` | `True` when the underlying sigma solve converged |

---

## Options

The Sigma analysis window includes a compact rerun panel. It lets you recompute
the result without closing the plot window.

- **Method**:
  Selects the sigma formulation.
  `DPR HELM` uses the DPR formulation and the control-aware DPR power-flow
  path. `Classical HELM` uses the original single-embedding HELM sigma method.

- **DPR start**:
  Selects the initial germ for the DPR power-flow part of the sigma analysis.
  `Stored guess` uses the voltage stored in the buses as the first DPR state.
  `Classical no-load` uses the HELM no-load germ.

- **Q limits**:
  Enables reactive power limit controls for voltage-controlled buses during the
  DPR solve. If a generator reaches its reactive limit, the bus type can change
  and the DPR model is restarted.

- **Discrete shunts**:
  Enables discrete shunt controls during the DPR solve. Shunt admittance
  changes are treated as fixed-model changes, so the DPR solve restarts after
  the control action.

- **QV droop**:
  Enables generator QV droop controls during the DPR solve. Droop changes the
  specified reactive injection and therefore changes the fixed algebraic model.

- **Distributed slack**:
  Enables distributed slack redistribution during the DPR solve. This modifies
  the active-power target and requires another fixed-model DPR solve.

- **Re-run**:
  Runs sigma analysis again with the selected options and refreshes the plot and
  table in place.


## Theory

### Classical sigma

Classical sigma analysis uses one HELM embedding from the no-load solution to
the target loading condition.

The HELM voltage and inverse-voltage series are:

$$
V(s) = \sum_{k=0}^{N} U_k s^k
$$

$$
X(s) = \frac{1}{V^*(s)} = \sum_{k=0}^{N} X_k s^k
$$

The sigma value is obtained from the Padé relationship between the voltage
series and the reciprocal-conjugate voltage series. The resulting complex value

$$
\sigma = \sigma_r + j \sigma_i
$$

is plotted against the sigma stability boundary:

$$
\sigma_i = \pm \sqrt{0.25 + \sigma_r}
$$

The reported distance is the distance from the bus sigma point to that boundary.
Smaller distances indicate lower voltage-stability margin.

### DPR sigma

DPR means **Dynamic Power Restart**. In VeraGrid it refers to the DPRHEM
variant of HELM, where one long embedding is replaced by a sequence of shorter
embeddings.

Classical HELM builds one analytic path from the no-load germ to the final
loading condition. DPRHEM instead starts from a physical voltage state, embeds
towards the target powers, accepts the best physical point found on that local
segment, and restarts the embedding from that new point. The process is:

1. Choose an initial germ.

2. Solve a local HELM segment from the germ towards the target powers.

3. Evaluate physical candidate voltages on that segment.

4. Accept the candidate that improves the power-flow residual.

5. Restart the embedding from the accepted physical voltage.

The restart is called "dynamic power" because every segment recomputes the
initial physical power injection at the current germ and embeds only the
remaining power difference towards the target. This is different from simply
continuing the same polynomial series.

This structure is useful for difficult power flows because each local segment is
shorter and better conditioned. It also gives VeraGrid a natural place to apply
controls. Reactive limits, discrete shunts, QV droop and distributed slack are
model changes, so they are applied between fixed-model DPR solves, not inside a
coefficient recurrence.

For sigma analysis there is an important consequence: the coefficients of an
accepted DPR restart segment are **local correction coefficients**. After one or
more restarts, the current germ may already be close to the solved voltage, so
the remaining correction coefficients can be very small. Feeding those small
local coefficients directly into the classical sigma Padé system would make the
sigma point look artificially close to zero and would not represent the
stability margin of the complete solved case.

For that reason, VeraGrid's DPR sigma proceeds in two stages:

1. Run the DPR power-flow path with the selected controls until the final
   fixed-control model is settled.

2. Build one non-restarting DPR continuation embedding for that final model and
   compute sigma from those continuation coefficients.

This keeps the main advantage of DPR, namely robust convergence and control
handling, while ensuring that sigma is computed from coefficients that represent
a full continuation path instead of a small post-restart correction.

Control actions are treated as model discontinuities. They are not analytic
continuation segments. Sigma is therefore computed for the final controlled
model.


## API

### Classical sigma

```python
import VeraGridEngine as vg
from VeraGridEngine.IO.file_open import FileOpen
from VeraGridEngine.Simulations.PowerFlow.power_flow_options import PowerFlowOptions
from VeraGridEngine.Simulations.SigmaAnalysis.sigma_analysis_driver import SigmaAnalysisDriver

grid = FileOpen("case.veragrid").open()
options = PowerFlowOptions(tolerance=1e-8, max_iter=40)

driver = SigmaAnalysisDriver(grid=grid,
                             options=options,
                             classical_sigma=True)
driver.run()

results = driver.results
print("Converged:", results.converged)
print("Minimum sigma distance:", results.distances.min())
```


### DPR sigma with controls

```python
from VeraGridEngine.IO.file_open import FileOpen
from VeraGridEngine.Simulations.PowerFlow.power_flow_options import PowerFlowOptions
from VeraGridEngine.Simulations.SigmaAnalysis.sigma_analysis_driver import SigmaAnalysisDriver

grid = FileOpen("case.veragrid").open()

options = PowerFlowOptions(tolerance=1e-8,
                           max_iter=40,
                           control_q=True,
                           distributed_slack=False,
                           use_stored_guess=True)

driver = SigmaAnalysisDriver(grid=grid,
                             options=options,
                             classical_sigma=False,
                             dpr_use_stored_guess=True,
                             dpr_control_q=True,
                             dpr_control_discrete_shunts=True,
                             dpr_control_qv_droop=True,
                             dpr_distributed_slack=False)
driver.run()

results = driver.results
print("Converged:", results.converged)
print("Minimum sigma distance:", results.distances.min())
```


### Direct multi-island call

```python
from VeraGridEngine.IO.file_open import FileOpen
from VeraGridEngine.Simulations.PowerFlow.power_flow_options import PowerFlowOptions
from VeraGridEngine.Simulations.SigmaAnalysis.sigma_analysis_driver import multi_island_sigma
from VeraGridEngine.basic_structures import Logger

grid = FileOpen("case.veragrid").open()
options = PowerFlowOptions(tolerance=1e-8, max_iter=40)
logger = Logger()

results = multi_island_sigma(multi_circuit=grid,
                             options=options,
                             logger=logger,
                             classical_sigma=False,
                             dpr_use_stored_guess=True,
                             dpr_control_q=options.control_Q,
                             dpr_control_discrete_shunts=True,
                             dpr_control_qv_droop=True,
                             dpr_distributed_slack=options.distributed_slack)

print(results.sigma_re)
print(results.sigma_im)
print(results.distances)
```


## Results

The sigma analysis result stores bus-indexed arrays:

| Property | Type | Description |
|----------|------|-------------|
| `sigma_re` | `Vec` | Real component of the sigma-plane value. |
| `sigma_im` | `Vec` | Imaginary component of the sigma-plane value. |
| `distances` | `Vec` | Distance from each sigma point to the stability boundary. |
| `Sbus` | `CxVec` | Complex bus power injection used by the analysis. |
| `converged` | `bool` | True when the underlying sigma solve converged. |
