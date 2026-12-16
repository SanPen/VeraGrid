# 📏 Linear analysis

## Settings

Open **Settings** and select the corresponding page:

**Linear / PTDF**

![Linear / PTDF settings](figures/settings/vg-setting-linear-ptdf.png)


Linear analysis in VeraGrid provides a fast approximation of the power flow and 
power transfer impacts using sensitivity factors instead of solving the full 
non-linear power flow every time. It is especially useful for screening studies, 
contingency analysis, time-series approximations, and transfer sensitivity calculations.

The most important outputs are:

- **PTDF**: Power Transfer Distribution Factors for branches HvdcLine and VSC.
- **LODF**: Line Outage Distribution Factors for branches HvdcLine and VSC.
- **Pf**: Lossless Power flows through the branches.
- **Pbus**: Modified injections to match the PTDF formation.
(i.e. with distributed slack, the SLACK and PV nodes get modified)

These factors describe how injections or outages propagate through branch flows.

It is not intended to replace the non-linear power flow in all situations. 
Its main value is speed and interpretability.

---

## 0. Zero-to-Hero Guide: Linear Analysis

This section takes you from the physical assumptions of the lossless DC network model to computing Power Transfer Distribution Factors (**PTDF**), Line Outage Distribution Factors (**LODF**), and fast linear time-series screenings in VeraGrid.

### 0.1 Academic & Physical Foundations

#### Level 1 — Why Linear Sensitivity Factors Replace Repeated AC Solves
Solving full non-linear AC power flow for thousands of hourly snapshots or $N-1$ branch contingencies can be computationally expensive. Linear analysis replaces the non-linear AC equations with constant sensitivity matrices (**PTDF** and **LODF**) derived once per topology. Branch active-power flows and post-outage flow redistributions then reduce to fast matrix-vector products, making linear analysis ideal for transfer sensitivity studies, contingency screening, and multi-year time-series trend evaluation.

#### Level 2 — Lossless DC Network Equations & Single-Reference PTDF
Assuming flat voltage magnitudes ($|V_i| \approx 1\text{ p.u.}$), lossless branches ($R \ll X$), and small angle differences ($\sin \theta_{ij} \approx \theta_{ij}$), each connected island is described by its branch-bus incidence matrix $A \in \mathbb{R}^{m \times n}$ and branch susceptance weights $b \in \mathbb{R}^m$ (including transformer tap effects in VeraGrid's numerical matrices):

$$
P_f = B_f \theta, \qquad P = A^\top P_f = B_{\text{bus}} \theta, \qquad B_f = \operatorname{diag}(b) A, \qquad B_{\text{bus}} = A^\top \operatorname{diag}(b) A
$$

Because $B_{\text{bus}}$ is singular for a connected lossless island, one reference bus $s$ is fixed and the non-reference set $\mathcal{N}$ is inverted to form the single-reference PTDF $H^{(0)} \in \mathbb{R}^{m \times n}$:

$$
H^{(0)}_{:, \mathcal{N}} = B_{f, :, \mathcal{N}} B_{\mathrm{bus}, \mathcal{N}\mathcal{N}}^{-1}, \qquad H^{(0)}_{:, s} = 0, \qquad P_f = H^{(0)} P
$$

Entry $H_{k,j}^{(0)}$ gives the fraction of a unit active-power injection at bus $j$ (withdrawn at reference bus $s$) that flows through branch $k$.

#### Level 3 — Distributed Slack & Line Outage Distribution Factors (LODF)
In real grids, an active-power mismatch $\Delta P = \mathbf{1}^\top P$ (or loss difference from an AC base case) is not absorbed by a single bus. When `distribute_slack=True` in `LinearAnalysisOptions`, VeraGrid distributes balancing power uniformly across the regulating **PV** (`bus_type == 2`) and **Slack** (`bus_type == 3`) buses $\mathcal{G}$ (never PQ buses, and never across disconnected islands) via the transaction matrix $D$:

$$
w_i = \begin{cases} \dfrac{1}{|\mathcal{G}|}, & i \in \mathcal{G} \\ 0, & i \notin \mathcal{G} \end{cases}, \qquad D = I - w \mathbf{1}^\top, \qquad H = H^{(0)} D, \qquad P_f = H P = H^{(0)} P^{\mathrm{eff}}
$$

From the branch-to-branch PTDFs, VeraGrid computes the **LODF** matrix, which gives the fraction of an outaged branch $\ell$'s pre-contingency flow that redistributes onto each remaining branch $k$:

$$
\Delta P_{f, k} = \text{LODF}_{k, \ell} \, P_{f, \ell}^{\text{pre}}, \qquad P_{f, k}^{\text{post}} = P_{f, k}^{\text{pre}} + \text{LODF}_{k, \ell} \, P_{f, \ell}^{\text{pre}}
$$

Using `PTDF` and `LODF` together, VeraGrid can evaluate thousands of time steps (`LinearAnalysisTimeSeriesDriver`) and $N-1$ contingencies without factorizing $B_{\text{bus}}$ at every step.

#### Level 4 — Nodal Balance Check & Sparsification Options
`LinearAnalysisOptions` exposes `distribute_slack`, `correct_values` (internal out-of-range corrections), `ptdf_threshold`, and `lodf_threshold` (zeroing small sensitivities for sparse storage and speed). When verifying Kirchhoff balance on the solved flows, compare branch-flow divergence $\operatorname{div}(P_f) = A^\top P_f$ against the slack-adjusted effective injection $P^{\text{eff}}$:

$$
A^\top P_f - P^{\text{eff}} \approx 0, \qquad P^{\text{eff}} = \begin{cases} D P, & \text{if } \texttt{distribute\_slack=True} \\ P - w^{\text{slack}}(\mathbf{1}^\top P), & \text{if } \texttt{distribute\_slack=False} \end{cases}
$$

#### Level 5 — Interpretation & Common Pitfalls

| Pitfall / Symptom | Root Cause | Fix in VeraGrid |
| :--- | :--- | :--- |
| **Kirchhoff check $A^\top P_f - P \ne 0$** | Raw $P$ has non-zero sum (e.g., AC losses) | Compare $A^\top P_f$ against $P^{\text{eff}} = D P$ (or $P - w^{\text{slack}}\mathbf{1}^\top P$), not raw $P$. |
| **Linear overloads miss AC voltage/reactive limits** | Lossless DC model ignores $Q$, $|V|$, and $I^2 R$ | Use linear analysis for ranking/screening, then verify critical snapshots with `PowerFlowDriver`. |
| **Zero or missing small PTDF/LODF entries** | `ptdf_threshold` / `lodf_threshold` pruned them | Lower the threshold options if exact small-sensitivity tails are needed. |
| **Islanding / singular outage in LODF** | Outaging a radial branch splits the island | Check `LODF` diagonal/off-diagonal values; radial outages cannot redistribute flow across a cutset. |

---

### 0.2 Step-by-Step Practical Guide

#### Step 1 — Checklist of Required Grid Elements
Before running linear analysis, ensure your `MultiCircuit` contains:
1. **Connected Island(s) with Reference**: At least one **Slack** bus (and **PV** buses if using `distribute_slack=True`) per connected island.
2. **Active Power Injections ($P$)**: Loads and generators with active-power schedules ($P$); reactive power $Q$ is ignored.
3. **Branch Impedances & Ratings**: Series reactances ($X$) so $b_k \ne 0$, plus branch thermal ratings for `loading` calculations.
4. **Time Profile (for Time-Series)**: A `time_profile` on the `MultiCircuit` when running `LinearAnalysisTimeSeriesDriver`.

#### Step 2 — Path A: Running Linear Analysis via the VeraGrid GUI
1. **Configure Settings**: Open the **Linear analysis** / **Power flow** settings page to set `distribute_slack`, `correct_values`, `ptdf_threshold`, and `lodf_threshold`.
2. **Run Simulation**: Launch **Linear analysis** (snapshot) or **Linear analysis time series** from the main toolbar.
3. **Inspect Results**: View branch active flows (`Pf`), branch `loading`, modified bus injections (`Pbus`), and the **PTDF** / **LODF** sensitivity tables in the results panel.

#### Step 3 — Path B: Complete Python API Workflow
```python
import VeraGridEngine as gce

# 1. Load grid
grid = gce.open_file("path/to/IEEE 5 Bus.xlsx")

# 2. Quick one-liner for snapshot linear power flow
quick_res = gce.linear_power_flow(grid=grid)

# 3. Explicit snapshot run with LinearAnalysisOptions + LinearAnalysisDriver
options = gce.LinearAnalysisOptions(distribute_slack=False, correct_values=True)
drv = gce.LinearAnalysisDriver(grid=grid, options=options)
drv.run()

print("Branch flows & loading:\n", drv.results.get_branch_df())
print("PTDF matrix:\n", drv.results.mdl(gce.ResultTypes.PTDF).to_df())
print("LODF matrix:\n", drv.results.mdl(gce.ResultTypes.LODF).to_df())

# 4. Fast time-series linear screening (if grid has time_profile)
if grid.time_profile is not None:
    ts_drv = gce.LinearAnalysisTimeSeriesDriver(grid=grid)
    ts_drv.run()
    print("Time-series branch flows shape:", ts_drv.results.Sf.shape)
    print("Time-series loading shape:", ts_drv.results.loading.shape)
```

#### Step 4 — Interpreting Linear Analysis Results
- **PTDF (`ResultTypes.PTDF`)**: Values close to $\pm 1.0$ mean nearly 100% of a bus-to-slack transfer flows through that branch; values near $0$ indicate negligible sensitivity.
- **LODF (`ResultTypes.LODF`)**: Entry $(k, \ell)$ shows the share of branch $\ell$'s pre-outage flow that shifts to branch $k$ if branch $\ell$ trips. Large positive/negative LODFs identify critical $N-1$ parallel corridors.
- **`Pf` & `loading`**: Lossless active-power branch flows and per-unit loading against thermal limits. Remember that `Pbus` reflects the slack-balanced effective injections $P^{\text{eff}}$ when `distribute_slack=True`.

---

## Interpretation Notes

- Large PTDF absolute values indicate strong sensitivity of a branch to injections at a bus.
- Large LODF absolute values indicate strong flow redistribution after the outage of another branch.
- Linear branch loadings are very useful for screening, but not all overloads found linearly will match the exact
  non-linear AC solution.
- Time-series linear analysis is often good for ranking and trend analysis, even when exact MW values differ somewhat
  from Newton-Raphson.





## Options



The linear analysis options are:

- `distribute_slack`:
  whether the active-power mismatch is distributed across PV and slack buses instead of concentrated at one reference
- `correct_values`:
  whether the analysis should apply internal corrections for out-of-range values
- `ptdf_threshold`:
  PTDF sparsification threshold
- `lodf_threshold`:
  LODF sparsification threshold

For most workflows, `distribute_slack` and `correct_values` are the most relevant settings.


## Theory

Linear analysis uses a lossless active-power approximation to produce two main sensitivity matrices:

- **PTDF**, the Power Transfer Distribution Factor matrix, which maps bus active-power injections to branch active-power flows.
- **LODF**, the Line Outage Distribution Factor matrix, which maps the pre-contingency flow of an outaged branch to the flow changes on the remaining branches.

The formulas below are applied independently to each connected island. A slack correction must never transfer active-power mismatch between electrically disconnected islands.

### Network Matrices

For one island, let:

- $n$ be the number of buses in the island.
- $m$ be the number of passive branches with impedance in the island.
- $P \in \mathbb{R}^{n}$ be the bus active-power injection vector.
- $P_f \in \mathbb{R}^{m}$ be the branch active-power flow vector, oriented from the branch `from` bus to the branch `to` bus.
- $\theta \in \mathbb{R}^{n}$ be the bus voltage-angle vector.

Define the branch-bus incidence matrix $A \in \mathbb{R}^{m \times n}$ as:

$$
A_{k i} =
\begin{cases}
1, & i = F_k \\
-1, & i = T_k \\
0, & \text{otherwise}
\end{cases}
$$

where $F_k$ and $T_k$ are the `from` and `to` buses of branch $k$.

With this orientation, the linear branch flow model is:

$$
P_f = B_f \theta
$$

and the nodal active-power balance is:

$$
P = A^{\mathsf{T}} P_f = B_{\mathrm{bus}} \theta
$$

where:

$$
B_f = \operatorname{diag}(b) A
$$

and:

$$
B_{\mathrm{bus}} = A^{\mathsf{T}} \operatorname{diag}(b) A
$$

Here $b_k$ is the active-power sensitivity of branch $k$ with respect to its angle difference. In the simplest DC model,
$b_k = 1 / x_k$. In the actual numerical implementation, transformer tap effects and other branch parameters are
included in the produced $B_f$ and $B_{\mathrm{bus}}$ matrices.

### Single-Reference PTDF

Because $B_{\mathrm{bus}}$ is singular for a connected lossless island, one bus angle is used as the reference. Let $s$ be
the selected reference bus and let $\mathcal{N}$ be the set of non-reference buses.

The reduced nodal equation is:

$$
P_{\mathcal{N}} = B_{\mathrm{bus}, \mathcal{N}\mathcal{N}} \theta_{\mathcal{N}}
$$

so:

$$
\theta_{\mathcal{N}} = B_{\mathrm{bus}, \mathcal{N}\mathcal{N}}^{-1} P_{\mathcal{N}}
$$

The single-reference PTDF matrix $H^{(0)} \in \mathbb{R}^{m \times n}$ is then built as:

$$
H^{(0)}_{:, \mathcal{N}} = B_{f, :, \mathcal{N}} B_{\mathrm{bus}, \mathcal{N}\mathcal{N}}^{-1}
$$

and:

$$
H^{(0)}_{:, s} = 0
$$

Thus, for a raw injection vector $P$:

$$
P_f = H^{(0)} P
$$

In single-slack mode, this flow is balanced by assigning the island active-power mismatch to the reference slack bus.
For nodal-balance checks, define:

$$
\Delta P = \mathbf{1}^{\mathsf{T}} P
$$

and:

$$
w_i^{\mathrm{slack}} =
\begin{cases}
1, & i = s \\
0, & i \ne s
\end{cases}
$$

The effective injection vector is:

$$
P^{\mathrm{eff}} = P - w^{\mathrm{slack}} \Delta P
$$

or, component-wise:

$$
P_i^{\mathrm{eff}} = P_i \quad \text{for } i \ne s
$$

$$
P_s^{\mathrm{eff}} = P_s - \sum_{i=1}^{n} P_i = - \sum_{i \ne s} P_i
$$

Therefore, when `distribute_slack = False`, the PTDF production matrix is not modified:

$$
D_{\mathrm{PTDF}} = I
$$

$$
H = H^{(0)}
$$

but the Kirchhoff balance check must compare branch-flow divergence against $P^{\mathrm{eff}}$, not necessarily against
the raw injection vector $P$.

### Distributed-Slack PTDF

When `distribute_slack = True`, the PTDF is modified so that the balancing injection is distributed only over buses that
can regulate active power in the linear model.

The numerical bus type convention is:

| Code | Bus type |
|------|----------|
| `1` | PQ |
| `2` | PV |
| `3` | Slack |

The latest distributed-slack convention uses PV and Slack buses only. Define the participating set:

$$
\mathcal{G} = \left\{ i \;\middle|\; \operatorname{bus\_type}_i = 2 \;\lor\; \operatorname{bus\_type}_i = 3 \right\}
$$

The participation vector $w \in \mathbb{R}^{n}$ is:

$$
w_i =
\begin{cases}
\dfrac{1}{|\mathcal{G}|}, & i \in \mathcal{G} \\
0, & i \notin \mathcal{G}
\end{cases}
$$

so that:

$$
\mathbf{1}^{\mathsf{T}} w = 1
$$

The distributed-slack transaction matrix is:

$$
D = I - w \mathbf{1}^{\mathsf{T}}
$$

or, entry-wise:

$$
D_{ij} = \delta_{ij} - w_i
$$

where $\delta_{ij}$ is the Kronecker delta. Only the rows of PV and Slack buses are modified, because only those buses
have nonzero participation weights.

The effective injection vector is:

$$
P^{\mathrm{eff}} = D P
$$

therefore:

$$
P^{\mathrm{eff}} = P - w \left( \mathbf{1}^{\mathsf{T}} P \right)
$$

and:

$$
\sum_{i=1}^{n} P_i^{\mathrm{eff}} = 0
$$

The distributed-slack PTDF is produced by right-multiplying the single-reference PTDF by $D$:

$$
H = H^{(0)} D
$$

The branch flows are then computed from the raw injection vector as:

$$
P_f = H P = H^{(0)} D P = H^{(0)} P^{\mathrm{eff}}
$$

Each PTDF column is therefore a balanced transaction. For a unit injection at bus $j$:

$$
D e_j = e_j - w
$$

so column $j$ of the distributed-slack PTDF represents an injection at bus $j$ balanced by withdrawals over the PV and
Slack buses according to $w$.

This replaces the older all-bus convention:

$$
D_{ij}^{\mathrm{old}} =
\begin{cases}
1, & i = j \\
-\dfrac{1}{n - 1}, & i \ne j
\end{cases}
$$

The older convention assigned the balancing power to all other buses, including PQ buses, and excluded the injection bus
itself from the balancing set. The new convention uses a fixed participation vector based on `bus_types`, so PQ buses do
not absorb active-power mismatch.

### PTDF Production Summary

For each island, the PTDF production can be summarized as:

$$
H^{(0)}_{:, \mathcal{N}} = B_{f, :, \mathcal{N}} B_{\mathrm{bus}, \mathcal{N}\mathcal{N}}^{-1}
$$

$$
H^{(0)}_{:, s} = 0
$$

If `distribute_slack = False`:

$$
H = H^{(0)}
$$

If `distribute_slack = True`:

$$
D = I - w \mathbf{1}^{\mathsf{T}}
$$

$$
H = H^{(0)} D
$$

The resulting PTDF maps bus injections to branch flows:

$$
P_f = H P
$$

For distributed slack, this is equivalent to:

$$
P_f = H^{(0)} P^{\mathrm{eff}}
$$

with:

$$
P^{\mathrm{eff}} = D P
$$

### Nodal-Balance Check

With the branch-flow orientation defined by $A$, branch-flow divergence is:

$$
\operatorname{div}(P_f) = A^{\mathsf{T}} P_f
$$

The linear Kirchhoff balance check is:

$$
A^{\mathsf{T}} P_f - P^{\mathrm{eff}} \approx 0
$$

For `distribute_slack = True`:

$$
P^{\mathrm{eff}} = D P
$$

For `distribute_slack = False` with one reference slack bus $s$:

$$
P^{\mathrm{eff}} = P - w^{\mathrm{slack}} \left( \mathbf{1}^{\mathsf{T}} P \right)
$$

This distinction is important: the vector used to compute flows and the vector used to check nodal balance are not always
the same raw vector. If the original $P$ comes from an AC operating point, it may contain active losses or mismatch that
must be absorbed by the slack convention in the lossless linear model.

### LODF Production

The LODF matrix is produced from branch-to-branch PTDFs.

For branch $k$, define the endpoint transaction vector:

$$
a_k = e_{F_k} - e_{T_k}
$$

where $e_{F_k}$ and $e_{T_k}$ are unit vectors at the `from` and `to` buses of branch $k$. Collecting all endpoint
transaction vectors gives:

$$
A^{\mathsf{T}} = \begin{bmatrix} a_1 & a_2 & \cdots & a_m \end{bmatrix}
$$

The branch-to-branch PTDF matrix is:

$$
K = H A^{\mathsf{T}}
$$

so:

$$
K_{\ell k} = H_{\ell, :} \left( e_{F_k} - e_{T_k} \right)
$$

$K_{\ell k}$ is the sensitivity of branch $\ell$ to a unit transaction from the `from` bus of branch $k$ to the `to` bus
of branch $k$.

For the outage of branch $k$, the LODF denominator is:

$$
d_k = 1 - K_{kk}
$$

For non-islanding outages, the LODF entries are:

$$
\operatorname{LODF}_{\ell k} = \frac{K_{\ell k}}{1 - K_{kk}} \quad \text{for } \ell \ne k
$$

and the diagonal is set to:

$$
\operatorname{LODF}_{kk} = -1
$$

The post-contingency flow approximation for outage $k$ is then:

$$
P_{f, \ell}^{\mathrm{post}(k)} = P_{f, \ell}^{\mathrm{pre}} + \operatorname{LODF}_{\ell k} P_{f, k}^{\mathrm{pre}}
$$

for $\ell \ne k$, and:

$$
P_{f, k}^{\mathrm{post}(k)} = 0
$$

If:

$$
1 - K_{kk} \approx 0
$$

then the outaged branch is island-forming or numerically close to island-forming. In that case, the standard LODF value is
not finite, because removing the branch changes network connectivity. Production code should mark or correct those values
according to the selected correction policy.

The branch endpoint transaction $a_k$ is balanced because:

$$
\mathbf{1}^{\mathsf{T}} a_k = 0
$$

Therefore, for the corrected distributed-slack matrix:

$$
D a_k = a_k
$$

This means the LODF calculation is independent of the distributed-slack participation vector, provided the PTDF uses the
consistent formulation:

$$
H = H^{(0)} D
$$

The slack convention matters for mapping arbitrary bus injections $P$ to flows, but endpoint-to-endpoint branch outage
transactions are already balanced.

### Avoiding Double Correction

There are two valid usage patterns.

If the PTDF already includes the slack-distribution matrix:

$$
H = H^{(0)} D
$$

then compute flows from the raw injection vector:

$$
P_f = H P
$$

and check nodal balance with:

$$
P^{\mathrm{eff}} = D P
$$

Alternatively, if using the single-reference PTDF externally:

$$
H = H^{(0)}
$$

then first correct the injection vector:

$$
P^{\mathrm{eff}} = D P
$$

and then compute:

$$
P_f = H^{(0)} P^{\mathrm{eff}}
$$

Do not apply the slack matrix to both the PTDF and the input vector, because that applies the same slack correction twice.


### SRAP: Automatic Power Reduction System

The Automatic Power Reduction System, or **SRAP**, is a linear sensitivity-based mechanism used in contingency analysis
to determine whether an overload can be dismissed by corrective generation re-dispatch.

![Contingencies settings](figures/settings/vg-setting-contingencies.png)

![](figures/SRAP.png)

The idea is simple:

- a contingency produces an overload on a monitored branch
- a set of generators has known sensitivities with respect to that overload
- available upward or downward redispatch is combined with those sensitivities
- if the overload can be removed within the allowed corrective margin, the contingency can be dismissed

Example:

Imagine that a line overloads by 5 MW after a contingency. Three plants are identified as significant for relieving
that overload:

- plant 1: generating 80 MW, with PTDF sensitivity `0.11`
- plant 2: generating 30 MW, with PTDF sensitivity `0.09`
- plant 3: generating 50 MW, with PTDF sensitivity `0.07`

Assume the SRAP limit is 90 MW of redispatch.

We build arrays ordered by sensitivity:

- `sensitivity = [0.11, 0.09, 0.07]`
- `p_available = [80, 30, 30]`

Then we compute the contribution `f = sensitivity * p_available`.

If the resulting corrective capability is larger than the overload, the contingency can be considered solvable by SRAP
and may be dismissed from the critical set.

A contingency study with SRAP activated can be run as follows:

```python
con_options = ContingencyAnalysisOptions()
con_options.use_srap = True
con_options.engine = ContingencyEngine.Linear

con_drv = ContingencyAnalysisDriver(
    grid=grid,
    options=con_options,
    engine=EngineType.VeraGrid
)

con_drv.run()
```



## API

### Snapshot Linear Analysis

This is the standard single-state linear study.

Using the simplified API:

```python
import os
import VeraGridEngine as gce

folder = os.path.join('..', 'Grids_and_profiles', 'grids')
fname = os.path.join(folder, 'IEEE 5 Bus.xlsx')

main_circuit = gce.open_file(fname)

results = gce.linear_power_flow(grid=main_circuit)

print("Bus results:\n", results.get_bus_df())
print("Branch results:\n", results.get_branch_df())
print("PTDF:\n", results.mdl(gce.ResultTypes.PTDF).to_df())
print("LODF:\n", results.mdl(gce.ResultTypes.LODF).to_df())
```

Using the driver directly:

```python
import os
import VeraGridEngine as gce

folder = os.path.join('..', 'Grids_and_profiles', 'grids')
fname = os.path.join(folder, 'IEEE 5 Bus.xlsx')

main_circuit = gce.open_file(fname)

options_ = gce.LinearAnalysisOptions(distribute_slack=False, correct_values=True)

drv = gce.LinearAnalysisDriver(grid=main_circuit, options=options_)
drv.run()

print("Bus results:\n", drv.results.get_bus_df())
print("Branch results:\n", drv.results.get_branch_df())
print("PTDF:\n", drv.results.mdl(gce.ResultTypes.PTDF).to_df())
print("LODF:\n", drv.results.mdl(gce.ResultTypes.LODF).to_df())
```

Output:

```text
Bus results:
        Vm   Va       P    Q
Bus 0  1.0  0.0  2.1000  0.0
Bus 1  1.0  0.0 -3.0000  0.0
Bus 2  1.0  0.0  0.2349  0.0
Bus 3  1.0  0.0 -0.9999  0.0
Bus 4  1.0  0.0  4.6651  0.0

Branch results:
                  Pf   loading
Branch 0-1  2.497192  0.624298
Branch 0-3  1.867892  0.832394
Branch 0-4 -2.265084 -0.828791
Branch 1-2 -0.502808 -0.391900
Branch 2-3 -0.267908 -0.774300
Branch 3-4 -2.400016 -1.000006

PTDF:
               Bus 0     Bus 1     Bus 2  Bus 3     Bus 4
Branch 0-1  0.193917 -0.475895 -0.348989    0.0  0.159538
Branch 0-3  0.437588  0.258343  0.189451    0.0  0.360010
Branch 0-4  0.368495  0.217552  0.159538    0.0 -0.519548
Branch 1-2  0.193917  0.524105 -0.348989    0.0  0.159538
Branch 2-3  0.193917  0.524105  0.651011    0.0  0.159538
Branch 3-4 -0.368495 -0.217552 -0.159538    0.0 -0.480452

LODF:
            Branch 0-1  Branch 0-3  Branch 0-4  Branch 1-2  Branch 2-3  Branch 3-4
Branch 0-1   -1.000000    0.344795    0.307071   -1.000000   -1.000000   -0.307071
Branch 0-3    0.542857   -1.000000    0.692929    0.542857    0.542857   -0.692929
Branch 0-4    0.457143    0.655205   -1.000000    0.457143    0.457143    1.000000
Branch 1-2   -1.000000    0.344795    0.307071   -1.000000   -1.000000   -0.307071
Branch 2-3   -1.000000    0.344795    0.307071   -1.000000   -1.000000   -0.307071
Branch 3-4   -0.457143   -0.655205    1.000000   -0.457143   -0.457143   -1.000000
```

### Time-Series Linear Analysis

The time-series driver uses the same linear sensitivity idea to approximate branch flows over many time steps.

This is useful when:

- the grid topology does not change significantly
- you want a fast approximation of flow evolution over time
- you want to compare linear and non-linear flow tracking

The time-series driver is `LinearAnalysisTimeSeriesDriver`.

```python
import VeraGridEngine as gce

grid = gce.open_file("IEEE39_1W.veragrid")

drv = gce.LinearAnalysisTimeSeriesDriver(grid=grid)
drv.run()

print(drv.results.Sf)
print(drv.results.loading)
```



## Benchmark

### Linear Algebra Frameworks Benchmark

#### IEEE 39 1-year time series

The experiment measures the time taken by the time-series simulation using different linear algebra solvers.

The power flow tolerance is set to `1e-4`.

The time in seconds taken using each solver is:

|         | KLU   | LAPACK | ILU   | SuperLU | Pardiso |
|---------|-------|--------|-------|---------|---------|
| Test 1  | 82.03 | 82.10  | 81.79 | 82.88   | 93.23   |
| Test 2  | 80.22 | 80.84  | 81.71 | 81.37   | 95.29   |
| Test 3  | 79.53 | 82.32  | 82.75 | 80.98   | 92.62   |
| Test 4  | 80.06 | 82.66  | 82.14 | 80.17   | 97.60   |
| Test 5  | 80.07 | 80.51  | 81.94 | 80.03   | 93.39   |
| Average | 80.38 | 81.68  | 82.07 | 81.09   | 94.42   |

#### 2869 Pegase 1-week time series

The experiment measures the time taken by the time-series simulation using different linear algebra solvers.

The power flow tolerance is set to `1e-4`.

The time in seconds taken using each solver is:

|         | KLU   | LAPACK | ILU   | SuperLU | Pardiso |
|---------|-------|--------|-------|---------|---------|
| Test 1  | 2.46  | 2.50   | 2.52  | 2.48    | 2.54    |
| Test 2  | 2.35  | 2.31   | 2.36  | 2.32    | 2.59    |
| Test 3  | 2.40  | 2.42   | 2.46  | 2.46    | 2.46    |
| Test 4  | 2.33  | 2.31   | 2.34  | 2.33    | 2.42    |
| Test 5  | 2.31  | 2.32   | 2.45  | 2.33    | 2.51    |
| Average | 2.37  | 2.37   | 2.43  | 2.39    | 2.51    |

From these tests, the solvers are roughly equivalent for this type of simulation, except Pardiso, which performs
worse than the others in these specific benchmarks.


### Linear vs Non-Linear Comparison

One of the most common uses of the linear model is to compare it against a Newton-Raphson time-series power flow.

```python
import os
from matplotlib import pyplot as plt
import VeraGridEngine as gce

plt.style.use('fivethirtyeight')

folder = os.path.join('..', 'Grids_and_profiles', 'grids')
fname = os.path.join(folder, 'IEEE39_1W.veragrid')
main_circuit = gce.open_file(fname)

ptdf_driver = gce.LinearAnalysisTimeSeriesDriver(grid=main_circuit)
ptdf_driver.run()

pf_options_ = gce.PowerFlowOptions(solver_type=gce.SolverType.NR)
ts_driver = gce.PowerFlowTimeSeriesDriver(grid=main_circuit, options=pf_options_)
ts_driver.run()

fig = plt.figure(figsize=(30, 6))
ax1 = fig.add_subplot(131)
ax1.set_title('Newton-Raphson based flow')
ax1.plot(ts_driver.results.Sf.real)
ax1.set_ylabel('MW')
ax1.set_xlabel('Time')

ax2 = fig.add_subplot(132)
ax2.set_title('PTDF based flow')
ax2.plot(ptdf_driver.results.Sf.real)
ax2.set_ylabel('MW')
ax2.set_xlabel('Time')

ax3 = fig.add_subplot(133)
ax3.set_title('Difference')
diff = ts_driver.results.Sf.real - ptdf_driver.results.Sf.real
ax3.plot(diff)
ax3.set_ylabel('MW')
ax3.set_xlabel('Time')

fig.set_tight_layout(tight=True)

plt.show()
```

![PTDF flows comparison.png](figures/PTDF_flows_comparison.png)

This comparison is important because it shows where the linear model is accurate enough for screening and where the
full non-linear power flow is still necessary.



## Registered Result Properties

### `LinearAnalysisResults` registered properties

The snapshot linear analysis result stores sensitivity matrices and the base linearized operating point.

| Property | Type | Description |
|----------|------|-------------|
| `branch_names` | `StrVec` | Names aligned with branch-indexed result arrays. |
| `bus_names` | `StrVec` | Names aligned with bus-indexed result arrays. |
| `bus_types` | `IntVec` | Bus type code used by the solved numerical model. |
| `PTDF` | `Mat` | Power transfer distribution factor matrix. |
| `LODF` | `Mat` | Line outage distribution factor matrix. |
| `HvdcDF` | `Mat` | HVDC power-transfer sensitivity matrix. |
| `HvdcODF` | `Mat` | HVDC outage distribution factor matrix. |
| `VscDF` | `Mat` | VSC power-transfer sensitivity matrix. |
| `VscODF` | `Mat` | VSC outage distribution factor matrix. |
| `Sf` | `Vec` | Complex branch power flow at the from side. |
| `Sbus` | `Vec` | Complex bus power injection. |
| `voltage` | `CxVec` | Complex bus voltage solution. |
| `loading` | `Vec` | Branch loading result. |

The result model also exposes tabular views through `mdl()` for:

- `ResultTypes.PTDF`
- `ResultTypes.LODF`
- `ResultTypes.HvdcPTDF`
- `ResultTypes.HvdcODF`
- `ResultTypes.VscPTDF`
- `ResultTypes.VscODF`
- `ResultTypes.BranchActivePowerFrom`
- `ResultTypes.BranchLoading`
- - `ResultTypes.BranchActivePower`

### `LinearAnalysisTimeSeriesResults` registered properties

The time-series linear analysis result stores linearized voltages, injections, flows, losses, and loading over time.

| Property | Type | Description |
|----------|------|-------------|
| `branch_names` | `StrVec` | Names aligned with branch-indexed result arrays. |
| `bus_names` | `StrVec` | Names aligned with bus-indexed result arrays. |
| `bus_types` | `IntVec` | Bus type code used by the solved numerical model. |
| `voltage` | `CxMat` | Complex bus voltage solution. |
| `Sf` | `CxMat` | Complex branch power flow at the from side. |
| `S` | `CxMat` | Complex bus power result matrix. |
| `losses` | `CxMat` | Complex branch losses. |
| `loading` | `CxMat` | Branch loading result. |




<!-- END RESULTS REGISTERED PROPERTIES -->
