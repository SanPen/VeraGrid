# 🪲 Model debugging

![](figures/model-debug.png)

---

## 0. Zero-to-Hero Guide: Model Debugging

This section shows how to audit a `MultiCircuit` before running iterative solvers so you can catch active/reactive power imbalances and overly tight limits immediately.

### 0.1 Conceptual & Mathematical Foundations

#### Level 1 — Why Pre-Solve Input Auditing Matters
When a power flow or optimal power flow (OPF) diverges—or converges to unrealistic voltages and branch overloads—the root cause is frequently in the static input data rather than the numerical solver. Common culprits include an area whose total load exceeds its available generation capacity, inverted active/reactive limits (`Pmin > Pmax` or `Qmin > Qmax`), or missing slack capacity. Auditing aggregated inputs first saves hours of blind solver tuning.

#### Level 2 — Core Balance & Aggregation Model
Partition the network into logical groupings such as areas $a \in \mathcal{A}$. For each area $a$, summing all attached injections yields the static active and reactive power balance and capability envelope:

$$
P_{\text{net}, a} = P_{\text{gen}, a} - P_{\text{load}, a} + P_{\text{batt}, a} + P_{\text{stagen}, a}, \qquad
\sum_{g \in a} P_{\min, g} \le P_{\text{gen}, a} \le \sum_{g \in a} P_{\max, g}
$$

and analogously for reactive power $Q_a \in [Q_{\min, a}, Q_{\max, a}]$. Comparing $P_{\text{net}, a}$ against inter-area transfer capability—and verifying that $Q_a$ lies well inside $[Q_{\min, a}, Q_{\max, a}]$—reveals feasibility bottlenecks before forming $Y_{\text{bus}}$ or running Newton-Raphson.

#### Level 3 — VeraGrid Implementation: `InputsAnalysisDriver`
VeraGrid provides `InputsAnalysisDriver` in `VeraGridEngine` to compute this static audit directly from a `MultiCircuit` without running a power flow:
- Instantiating and running `gce.InputsAnalysisDriver(grid=main_circuit)` aggregates per-area injections and limits into `drv.results`.
- Requesting `drv.results.mdl(gce.ResultTypes.AreaAnalysis)` returns a structured result model with columns `P`, `Pgen`, `Pload`, `Pbatt`, `Pstagen`, `Pmin`, `Pmax`, `Q`, `Qmin`, and `Qmax`.
- Calling `.to_df()` converts the result model into a `pandas.DataFrame` indexed by area name for rapid filtering and automated assertions.

#### Level 4 — Pitfalls & Edge Cases
- **Static Snapshot Only**: `InputsAnalysisDriver` evaluates the active snapshot of the `MultiCircuit`; if your model relies on time-series profiles, inspect problematic time steps or verify snapshot values first.
- **Unassigned Areas**: Devices or buses without an assigned `Area` will not appear under named regional rows—ensure buses are grouped into areas when auditing multi-area grids (such as `IEEE 118 Bus - ntc_areas.veragrid`).
- **Aggregate Feasibility vs. Local Bottlenecks**: A healthy area-level sum ($P_{\min, a} \le P_{\text{gen}, a} \le P_{\max, a}$) does not guarantee local bus-level feasibility if a single radial branch is congested; use `AreaAnalysis` as a first-pass sanity check before running `power_flow`.

---

### 0.2 Step-by-Step Practical Guide

#### Prerequisites Checklist
1. A loaded `MultiCircuit` (for example, `IEEE 118 Bus - ntc_areas.veragrid`).
2. Buses assigned to `Area` objects so `ResultTypes.AreaAnalysis` groups injections meaningfully.

#### Path A — GUI Workflow
In the VeraGrid GUI, run **Inputs Analysis** from the simulation/analysis tools (or inspect the **Inputs Analysis** result table under **Results** $\rightarrow$ **AreaAnalysis**) to view the per-area `P`, `Pgen`, `Pload`, `Pmin`/`Pmax`, and `Qmin`/`Qmax` summary before launching a power flow or OPF.

#### Path B — Python API Workflow
Audit per-area active/reactive balances and capability limits on `IEEE 118 Bus - ntc_areas.veragrid`:

```python
import os
import VeraGridEngine as gce

# 1. Load the grid
folder = os.path.join("..", "Grids_and_profiles", "grids")
fname = os.path.join(folder, "IEEE 118 Bus - ntc_areas.veragrid")
main_circuit = gce.open_file(fname)

# 2. Run the inputs analysis driver (no solver required)
drv = gce.InputsAnalysisDriver(grid=main_circuit)

# 3. Extract the AreaAnalysis table as a pandas DataFrame
mdl = drv.results.mdl(gce.ResultTypes.AreaAnalysis)
df = mdl.to_df()
print(df)

# 4. Flag any area where reactive or active limits are tight or inverted
bad_p = df[df["Pmin"] > df["Pmax"]]
bad_q = df[df["Qmin"] > df["Qmax"]]
if not bad_p.empty or not bad_q.empty:
    print("WARNING: Inverted limits detected!")
```

#### Interpreting Results
| Column(s) | Meaning | Diagnostic Check |
| :--- | :--- | :--- |
| `P`, `Pgen`, `Pload`, `Pbatt`, `Pstagen` | Net active balance (`P`) and component totals per area (MW) | Large negative `P` means the area is a net importer; verify tie-line capacity can supply it. |
| `Pmin`, `Pmax` | Sum of active power limits across generators in the area (MW) | Ensure `Pmin <= Pmax` and total `Pmax` covers `Pload` plus losses if the area must be self-sufficient. |
| `Q`, `Qmin`, `Qmax` | Net reactive power (`Q`) and aggregate reactive capability bounds (MVAr) | If `Q` approaches `Qmin` or `Qmax`, expect voltage violations or reactive-limit divergence in AC power flow. |

---

## API

### Inputs analysis

VeraGrid can perform a summary of the inputs with the `InputsAnalysisDriver`:

```python
import os
import VeraGridEngine as gce

folder = os.path.join('..', 'Grids_and_profiles', 'grids')
fname = os.path.join(folder, 'IEEE 118 Bus - ntc_areas.veragrid')

main_circuit = gce.open_file(fname)

drv = gce.InputsAnalysisDriver(grid=main_circuit)
mdl = drv.results.mdl(gce.ResultTypes.AreaAnalysis)
df = mdl.to_df()

print(df)
```

The results per area:

```text
               P    Pgen   Pload  Pbatt  Pstagen      Pmin      Pmax      Q    Qmin    Qmax
IEEE118-3  -57.0   906.0   963.0    0.0      0.0 -150000.0  150000.0 -345.0 -2595.0  3071.0
IEEE118-2 -117.0  1369.0  1486.0    0.0      0.0 -140000.0  140000.0 -477.0 -1431.0  2196.0
IEEE118-1  174.0  1967.0  1793.0    0.0      0.0 -250000.0  250000.0 -616.0 -3319.0  6510.0
```
