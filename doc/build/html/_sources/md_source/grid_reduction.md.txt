# 👾 Grid Reduction

## Settings

Open **Settings** and select the corresponding page:

**Grid Reduction**

![Grid Reduction settings](figures/settings/vg-setting-grid-reduction.png)

**Branch Rating**

![Branch Rating settings](figures/settings/vg-setting-branch-rating.png)


VeraGrid has the ability to perform planning-style grid reductions.

A) From the schematic:

1. First, Select the buses that you want to reduce in the schematic.

2. The launch the grid reduction window by selecting the menu option `Model > Grid Reduction`

B) From the database:

1. Select the buses according to some rule in the database view. 
2. Right click and call the **grid reduction** action in the context menu.

![](figures/grid_reduction_1.png)


A small window  will pop up indicating the list of buses that you are going to remove.
By accepting, the grid will be reduced according to the theory developed by [1].
You can expect that the reduced grid flows behave roughly like the original grid.

Changing the injections, or further topological changes will alter the equivalent behavior.

This action cannot be undone.

---

## 0. Zero-to-Hero Guide: Grid Reduction

This section explains how to reduce large external network areas into compact electrical equivalents so you can run fast local studies while preserving boundary flows.

### 0.1 Conceptual & Mathematical Foundations

#### Level 1 — Why Planning-Style Grid Reduction Matters
When studying a local transmission or distribution area inside a massive interconnected grid (hundreds or thousands of buses), simulating the full external system slows down power flows, contingencies, and optimizations. Grid reduction eliminates the external buses you do not need to model in detail while replacing their electrical influence with equivalent boundary impedances, shunts, and power injections.

#### Level 2 — Core Partitioning & Three Reduction Formulations
Partition the buses of the network into three disjoint sets: **internal** ($I$), **boundary** ($B$, buses in the retained area directly connected to removed buses), and **external** ($E$, buses to eliminate). VeraGrid implements three complementary formulations:

- **Ward Reduction (Kron Elimination)**: Eliminates $E$ from the nodal admittance matrix $Y$ using the base-case power-flow voltage solution $(V_b, V_e)$:

$$
Y_{\text{eq}} = Y_{BE} Y_{EE}^{-1} Y_{EB}, \qquad
I_{\text{eq}} = -Y_{BE} Y_{EE}^{-1} (Y_{EB} V_b + Y_{EE} V_e), \qquad
S_{\text{eq}} = V_b \odot I_{\text{eq}}^*
$$

  Entries of $Y_{\text{eq}}$ become equivalent inter-boundary branches or boundary shunts, and $S_{\text{eq}}$ becomes equivalent boundary loads before deleting $E$.
- **Di-Shi Reduction**: Extends Ward reduction for planning studies that must retain external generators for dispatch. It computes a first Ward equivalent $Y_{\text{eq}}^{(1)}$ (keeping $I \cup B$) for inter-boundary branches, a second Ward equivalent $Y_{\text{eq}}^{(2)}$ (keeping $I \cup B \cup E_{\text{gen}}$) to relocate external generators to their shortest-admittance-path bus in $I \cup B$, and finally relocates loads via an **inverse linear power flow** using the original voltage angles.
- **PTDF Reduction**: Preserves linear sensitivity flows $P_{f_0} = \text{PTDF}_0 \, P_{\text{bus}, 0}$. After moving external injections to the boundary and deleting $E$, it recomputes $\text{PTDF}_2$ and solves a least-squares problem $\text{LSQ}(\text{PTDF}_2, P_{f_0}[I])$ to add compensating boundary loads where $|dP_{\text{bus}}|$ exceeds a threshold.

#### Level 3 — VeraGrid Implementation & Accuracy Trade-Offs
VeraGrid exposes `ward_standard_reduction`, `di_shi_reduction`, and `ptdf_reduction` in `VeraGridEngine` (and `GridReductionMethod.Ward`, `GridReductionMethod.DiShi`, `GridReductionMethod.PTDF`). On IEEE 118 benchmarks:
- **Di-Shi** achieves the lowest non-linear AC flow error (`0.24 +/- 0.45 MW`) while keeping generators dispatchable.
- **PTDF** achieves `3.23 +/- 5.23 MW` (non-linear) and `4.10 +/- 7.21 MW` (linear).
- **Ward** achieves `5.06 +/- 8.99 MW` (non-linear) and `5.45 +/- 9.34 MW` (linear).

#### Level 4 — Pitfalls & Edge Cases
- **In-Place Mutation & Irreversibility**: Reduction modifies the grid object in place and **cannot be undone** in the GUI. In Python, always pass `grid.copy()` so your original model stays intact.
- **Injection & Topology Drift**: Equivalents are calibrated around the base operating point (`V0` or base PTDF). Significant dispatch or topological changes after reduction will degrade accuracy.
- **0-Based Indexing in Python**: `reduction_bus_indices` expects **0-based** bus indices (e.g., subtract `1` from 1-based MATPOWER bus numbers).

---

### 0.2 Step-by-Step Practical Guide

#### Prerequisites Checklist
1. A valid base-case `MultiCircuit` that solves a power flow cleanly (needed for `V0 = pf_res.voltage` in Ward and Di-Shi).
2. A clear list of external buses $E$ to remove—save a backup copy of your `.veragrid` file before reducing in the GUI.

#### Path A — GUI Workflow
1. **From the Schematic**:
   - Select the external buses you want to reduce directly on the schematic.
   - Open `Model > Grid Reduction`.
2. **From the Database View**:
   - Select the target buses in the database table (using filters or rules).
   - Right-click and choose **grid reduction** from the context menu.
3. **Confirm**: Review the list of buses to be removed in the pop-up confirmation window and accept to apply the reduction (note: this action cannot be undone).

#### Path B — Python API Workflow
Compare Ward, Di-Shi, and PTDF reductions on `case118.m` while preserving the original `grid`:

```python
import numpy as np
import VeraGridEngine as vg

# 1. Load grid and solve base-case power flow
grid = vg.open_file("case118.m")
pf_res = vg.power_flow(grid=grid)

# 2. Define 0-based indices of external buses E to eliminate
reduction_bus_indices = np.array([
    1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20
]) - 1

# 3. Ward reduction (always pass grid.copy())
grid_ward = vg.ward_standard_reduction(
    grid=grid.copy(),
    reduction_bus_indices=reduction_bus_indices,
    V0=pf_res.voltage,
    logger=vg.Logger(),
)

# 4. Di-Shi reduction (retains relocated generators)
grid_di_shi, logger_ds = vg.di_shi_reduction(
    grid=grid.copy(),
    reduction_bus_indices=reduction_bus_indices,
    V0=pf_res.voltage,
)

# 5. PTDF reduction
nc = vg.compile_numerical_circuit_at(circuit=grid, t_idx=None)
lin = vg.LinearAnalysis(nc=nc)
lin_ts = vg.LinearAnalysisTs(grid=grid) if grid.has_time_series else None
grid_ptdf, logger_ptdf = vg.ptdf_reduction(
    grid=grid.copy(),
    reduction_bus_indices=reduction_bus_indices,
    PTDF=lin.PTDF,
    lin_ts=lin_ts,
)

# 6. Verify reduced network power flow
pf_ds = vg.power_flow(grid=grid_di_shi)
print("Di-Shi converged:", pf_ds.converged, "| Buses remaining:", len(grid_di_shi.buses))
```

#### Interpreting Results
| Metric / Check | Expected Behavior | If Something Looks Off |
| :--- | :--- | :--- |
| **Pre- vs. post-reduction `Pf` on retained branches** | Closely matches base-case flows (especially with Di-Shi) | Check that `V0` came from a converged base-case power flow and `reduction_bus_indices` are 0-based. |
| **New loads / shunts at boundary buses** | Represent $S_{\text{eq}}$ or inverse-power-flow / LSQ compensations | Normal artifact of network reduction; do not delete them. |
| **Logger messages (`logger_ds`, `logger_ptdf`)** | Reports relocated generators, added equivalent branches, and tolerances | Inspect warnings if any external bus was disconnected from $B$. |

---

## API

Grid reduction examples:

```python
import numpy as np
import VeraGridEngine as vg

grid = vg.open_file('case118.m')

pf_res = vg.power_flow(grid=grid)

# define the buses to remove
reduction_bus_indices = np.array([
    1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19,
    20, 21, 22, 23, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 38, 113, 114, 115, 117
]) - 1  # minus 1 for zero based indexing

# Ward reduction
grid_ward = vg.ward_standard_reduction(
    grid=grid.copy(),
    reduction_bus_indices=reduction_bus_indices,
    V0=pf_res.voltage,
    logger=vg.Logger()
)

# PTDF reduction
nc = vg.compile_numerical_circuit_at(circuit=grid, t_idx=None)
lin = vg.LinearAnalysis(nc=nc)

if grid.has_time_series:
    lin_ts = vg.LinearAnalysisTs(grid=grid)
else:
    lin_ts = None

grid_ptdf, logger_ptdf = vg.ptdf_reduction(
    grid=grid.copy(),
    reduction_bus_indices=reduction_bus_indices,
    PTDF=lin.PTDF,
    lin_ts=lin_ts
)

# Di-Shi reduction
grid_di_shi, logger_ds = vg.di_shi_reduction(
    grid=grid.copy(),
    reduction_bus_indices=reduction_bus_indices,
    V0=pf_res.voltage
)

```

Observe how we feed a copy of the original grid to the 
reduction functions. This is because those functions alter
the input grid.

## Theory


### Ward reduction

Performs the standard ward reduction.

Define the bus sets $E$ (external buses to remove), 
$I$ (internal buses that are not boundary) and 
$B$ (boundary buses)

- Run a power flow of the base grid and slice $V_b = V[B]$ and $V_e = V[E]$
- Slice $Y_{BE} = Y[B, E]$, $Y_{EB} = Y[E, B]$ and $Y_{EE} = Y[E, E]$
- Compute the equivalent boundary admittances as:
$
Y_{eq} = Y_{BE} \times Y_{EE}^{-1} \times Y_{EB}
$
- Compute the equivalent boundary injection currents as: 
$
I_{eq} = - Y_{BE} \times Y_{EE}^{-1} \times (Y_{EB} \times V_b + Y_{EE} \times V_e)
$

- Compute the boundary power injections as:
$
S_{eq} = V_b \cdot (I_{eq})^*
$
- Create a new load with the value of $S_{eq}[b]$ for every bus $b$ of $B$.
- For every entry in the lower triangle of $Y_{eq}$, create a shunt or series reactance 
at the boundary or between the boundary buses.
- Finally, remove all buses in $E$ from the grid.


### Di-Shi grid equivalent

The PhD dissertation of Di-Shi presented in [1] [2], expands on the traditional ward equivalent reduction method.
The proposed method allows the generators to be *just moved* to the boundary buses. Later, 
the injections are calibrated to compensate for that. It is a very friendly method for 
planning engineers that want to reduce the grid, and still need to keep the generators as previously 
defined for dispatching.

**Step 0 – Define bus sets**

- I: set of internal buses.
- E: set of external buses: those that we want to remove.
- B: set of boundary buses between E and I.

**Step 1 – First Ward reduction**

This first reduction is to obtain the equivalent admittance matrix $Y_eq^{(1}$ that serves
to create the inter-boundary branches that represent the grid that we are going to remove.
For this the buses to keep are the internal (I) + boundary (B).

**Step 2 – Second Ward reduction: Extending to the external generation buses**

The second reduction is to generate another equivalent admittance matrix $Y_eq^{(2}$
that we use as adjacency matrix to search the closest bus to move each generator that is external.
For this the buses to keep are the internal (I) + boundary (B) + the generation buses of E.

**Step 3 – Relocate generators**

Using the matrix $Y_eq^{(2}$, we calculate the shortest paths from every 
external generation bus, to all the other buses in I + B. The end of each 
path will be the relocation bus of every external generator.

**Step 4 – Relocate loads with inverse power flow**

Let's not forget about the loads! in order to move the external loads such that
the reduced flows resemble the original flows (even after brutally moving the generators!),
we need to perform an *inverse power flow*.

First, we need to run a linear power flow in the original system. 
That will get us the original voltage angles.

Second, we need to form the admittance matrix of the reduced grid 
(including the inter-boundary branches), and multiply this admittance
matrix by the original voltage angles for the reduced set of buses.
This gets us the "final" power injections in the reduced system.

From those, we need to subtract the reduced grid injections. 
This will provide us with a vector of new loads that we need to add at 
the corresponding reduced grid buses in order to have a final equivalent.


[1]: [Power System Network Reduction for Engineering and Economic 
Analysis by Di Shi, 
2012 Arizona State University](https://core.ac.uk/download/pdf/79564835.pdf).

[2]: [Optimal Generation Investment Planning: Pt 1: Network Equivalents](https://ieeexplore.ieee.org/document/6336375)


### PTDF reduction

Performs a analogous method as the Di-Shi reduction but using the PTDF

Along with the bus sets $E$ (external buses to remove), 
$I$ (internal buses that are not boundary) and 
$B$ (boundary buses), we add a set of branches that 
join an external bus to a boundary bus and call if $BE$.

The theory behind is as follows:

1) Compute the PTDF ($PTDF_0$)
2) Compute the Flows $P_{f_0} = PTDF_0 \times Pbus_0$
3) Move the injections to the boundary (all of them, load and generation)
4) Delete the buses from the External set.
5) Compute the PTDF again ($PTDF_2$)
6) Compute the current injections vector ($Pbus_2$)
7) Compute the ideal injections that fullfill the base flows using least-squares: $Pbus_3 = LSQ(PTDF_2, P_{f_0}[I])$
8) Compute the difference between the ideal and the actual injections $dPbus = Pbus_2 - Pbus_3$
9) For every entry in $dPbus$ greater than a threshold, add a load compensating the difference

The PTDF flows pre and post reduction are guaranteed to be the same, 
as much as the least-squares problem is able to find a solution.

## Benchmarks

On the IEEE 118, we obtain the following reduction results:

| Comparison                  | Di-Shi           | PTDF          | Ward          |
|-----------------------------|------------------|---------------|---------------|
| With non-linear power flows | 0.24 +/- 0.45 MW | 3.23 +/- 5.23 | 5.06 +/- 8.99 |
| With linear power flows     | 6.79 +/- 6.61 MW | 4.10 +/- 7.21 | 5.45 +/- 9.34 |

These are the mean +/- standard deviation statistics of the 
active flow diference at the bus "from" between a power flow 
before and after the reduction. These measure the "error" of the reduction.

Observe that the PTDF-reduction flows are not exact even for the linear power flow. 
This is because the  PTDF is a simplification with regard the linear power flow
and does not account for transformer taps, shunts and other modifications.

Code to reproduce the benchmarks:

```python
import os
import numpy as np
import pandas as pd
import VeraGridEngine as vg
from VeraGridEngine.Topology.GridReduction.di_shi_grid_reduction import di_shi_reduction
from VeraGridEngine.Topology.GridReduction.ptdf_grid_reduction import ptdf_reduction
from VeraGridEngine.Topology.GridReduction.ward_equivalents import ward_standard_reduction

fname = os.path.join('..', '..', 'tests', 'data', 'grids', 'Matpower', 'case118.m')

grid = vg.open_file(fname)

reduction_bus_indices = np.array([
    1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19,
    20, 21, 22, 23, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 38, 113, 114, 115, 117
]) - 1  # minus 1 for zero based indexing

for pf_method in [vg.SolverType.NR, vg.SolverType.Linear]:
    pf_opt = vg.PowerFlowOptions(solver_type=pf_method)
    pf_res = vg.power_flow(grid=grid, options=pf_opt)

    # build a dictionary with the from flows
    flow_d = {
        br.idtag: pf_res.Sf[k]
        for k, br in enumerate(grid.get_branches_iter())
    }

    for method in [vg.GridReductionMethod.DiShi,
                   vg.GridReductionMethod.PTDF,
                   vg.GridReductionMethod.Ward]:

        if method == vg.GridReductionMethod.DiShi:

            grid2, logger = di_shi_reduction(
                grid=grid.copy(),
                reduction_bus_indices=reduction_bus_indices,
                V0=pf_res.voltage
            )

        elif method == vg.GridReductionMethod.PTDF:

            grid2, logger = ptdf_reduction(
                grid=grid.copy(),
                reduction_bus_indices=reduction_bus_indices
            )

        elif method == vg.GridReductionMethod.Ward:

            grid2 = ward_standard_reduction(
                grid=grid.copy(),
                reduction_bus_indices=reduction_bus_indices,
                V0=pf_res.voltage,
                logger=vg.Logger()
            )
        else:
            raise Exception("Method not found :(")

        # run a power flow after
        pf_res2 = vg.power_flow(grid=grid2, options=pf_opt)

        # build the flows comparison dictionary
        flow_d2 = dict()

        for k, br in enumerate(grid2.get_branches_iter()):
            Sf_pre = flow_d.get(br.idtag, None)

            if Sf_pre is not None:
                flow_d2[br.idtag] = {
                    "name": br.name,
                    "Pf pre": Sf_pre.real,
                    "Pf post": pf_res2.Sf[k].real,
                    "Pf err": abs(Sf_pre.real - pf_res2.Sf[k].real),
                    "Pf err %": abs(Sf_pre.real - pf_res2.Sf[k].real) / Sf_pre.real,
                    "Qf pre": Sf_pre.imag,
                    "Qf post": pf_res2.Sf[k].imag,
                    "Qf err": abs(Sf_pre.imag - pf_res2.Sf[k].imag),
                }

        df_flow_comp = pd.DataFrame(data=flow_d2).transpose()

        print()
        print(pf_method.value, method.value)
        print("Mean error:", df_flow_comp["Pf err"].mean(), '+-', df_flow_comp["Pf err"].std())
        print("Mean error %:", df_flow_comp["Pf err %"].mean(), '+-', df_flow_comp["Pf err %"].std())
```