# 🏭 Nodal hosting capacity

## Settings

Open **Settings** and select the corresponding page:

**Nodal Hosting Capacity**

![Nodal Hosting Capacity settings](figures/settings/vg-setting-nodal-hosting-capacity.png)


The hosting capacity on VeraGrid is just a modification that lives in the respective
linear and non-linear optimal power flow routines.

![OPF general settings](figures/settings/vg-setting-opf-general.png)


---

## 0. Zero-to-Hero Guide: Nodal Hosting Capacity

This guide explains how VeraGrid embeds nodal hosting capacity optimization directly inside its linear and non-linear Optimal Power Flow (OPF) routines to quantify maximum grid connection headroom.

### 0.1 Academic & Physical Foundations

#### Level 1 — Intuition & Why Optimization Beats Trial-and-Error Sweeps
Grid planners and connection engineers frequently need to know how much additional generation (e.g., renewables) or load (e.g., data centers, EV hubs) can connect at a set of candidate buses without overloading branches or violating bus voltage limits. Running repeated power-flow sweeps across combinations of buses is slow and misses optimal redispatch of existing generators. **Nodal hosting capacity** formulates this directly as an Optimal Power Flow problem that maximizes additional nodal capacity subject to all network physics and security limits.

#### Level 2 — Core Mathematical Formulation (OPF with Nodal Capacity Variables)
Given a subset of candidate bus indices $\mathcal{K}$ (`capacity_nodes_idx`) and a directional sign $s$ (`nodal_capacity_sign`, where $s > 0$ maximizes **generation** hosting and $s < 0$ maximizes **load** hosting), VeraGrid introduces a nodal capacity variable $P_{\text{hc}, i}$ at each bus $i \in \mathcal{K}$ inside the nodal active-power balance and maximizes the aggregate hosted power:

$$
\max_{x,\, P_{\text{hc}}} \sum_{i \in \mathcal{K}} s \cdot P_{\text{hc}, i} \quad \text{s.t.} \quad \mathbf{g}(x, P_{\text{hc}}) = \mathbf{0}, \qquad \underline{h} \le \mathbf{h}(x) \le \overline{h}
$$

Here $x$ collects the network state and dispatch variables (voltages, angles, generator outputs), $\mathbf{g}(x, P_{\text{hc}}) = \mathbf{0}$ enforces nodal power balance and power-flow equations, and $\underline{h} \le \mathbf{h}(x) \le \overline{h}$ enforces branch thermal ratings, generator limits, and (in AC-OPF) bus voltage magnitude bounds.

In the **linear DC-OPF** formulation, $\mathbf{g}$ and $\mathbf{h}$ reduce to linear DC power-flow equations and thermal branch limits, yielding a fast Linear Program (LP). In the **non-linear AC-OPF** (`AcOpfMode.ACOPFstd`), full AC power-flow equations, reactive power limits, losses, and bus voltage magnitude bounds are enforced simultaneously via an interior-point solver (`SolverType.NONLINEAR_OPF`).

#### Level 3 — VeraGrid Algorithm & Solver Mechanics (Linear vs. Non-Linear OPF)
In VeraGrid, nodal hosting capacity is a mode of the OPF engines rather than a separate solver:
- **Linear OPF (`run_linear_opf_ts`)**: Activated by setting `dispatch_mode=gce.OpfDispatchMode.NodalCapacity` alongside `nodal_capacity_sign` and `capacity_nodes_idx`. Solves a fast linear DC-OPF over `time_indices` (or all time steps when `time_indices=None`) and returns capacity in `res.nodal_capacity_vars.P` (in p.u.).
- **Non-Linear AC-OPF (`run_nonlinear_opf`)**: Activated by passing `optimize_nodal_capacity=True`, `nodal_capacity_sign`, and `capacity_nodes_idx` with `OptimalPowerFlowOptions(solver=vg.SolverType.NONLINEAR_OPF, ips_tolerance=1e-8, ips_iterations=50, acopf_mode=vg.AcOpfMode.ACOPFstd)`. Captures voltage magnitude limits, reactive power, and losses, returning `res.nodal_capacity` (and `NodalCapacityTimeSeriesResults` with registered properties `capacity_nodes_idx` and `nodal_capacity`).

#### Level 4 — Interpretation & Common Pitfalls
- **Sign Convention (`nodal_capacity_sign`)**: Use a positive sign (`> 0`) for **generation** hosting capacity and a negative sign (`< 0`) for **load** hosting capacity; reversing the sign flips the physical study.
- **Linear vs. Non-Linear Divergence**: Linear DC-OPF ignores voltage limits and reactive power, so it can slightly over- or under-estimate AC hosting capacity when voltage constraints bind (e.g., on IEEE 14-bus, linear yields `[4.857, 1.527]` p.u. vs. non-linear `[5.011, 1.693]` p.u.).
- **Shared Network Headroom**: When `capacity_nodes_idx` contains multiple buses, they compete for shared transmission corridors—joint optimization reflects simultaneous headroom rather than independent per-bus limits.
- **Time-Series Headroom**: Passing `time_indices=None` to `run_linear_opf_ts` evaluates hosting capacity across the time-series horizon rather than a single snapshot.

### 0.2 Step-by-Step Practical Guide

#### Step 1 — Checklist of Required Inputs
Before running a nodal hosting capacity study, verify:
1. **Valid OPF-Ready Grid**: A `MultiCircuit` with branch thermal ratings, generator cost/limit data, and a converged base power flow (`PowerFlowOptions(solver_type=vg.SolverType.NR)`).
2. **Candidate Buses (`capacity_nodes_idx`)**: Array of target bus indices where new generation or load is to be hosted.
3. **Optimization Sense (`nodal_capacity_sign`)**: `> 0` for generation hosting or `< 0` for load hosting.
4. **Solver Options (`OptimalPowerFlowOptions`)**: For AC-OPF, configure `solver=vg.SolverType.NONLINEAR_OPF`, `ips_tolerance`, `ips_iterations`, and `acopf_mode=vg.AcOpfMode.ACOPFstd`.

#### Step 2 — Path A: Running via the VeraGrid GUI
1. **Load Your Grid**: Open a `.veragrid` model with branch ratings and generator/load limits configured.
2. **Configure OPF Settings (**Settings → Optimal Power Flow**)**: Select the linear or non-linear OPF formulation (`ACOPFstd` for full AC constraints) and solver tolerances.
3. **Configure Nodal Hosting Capacity Settings (**Settings → Nodal Hosting Capacity**)**: Enable `optimize_nodal_capacity`, select the candidate buses (`capacity_nodes_idx`), and choose the hosting direction (`nodal_capacity_sign > 0` for generation, `< 0` for load).
4. **Run OPF & Inspect Results**: Execute the OPF study and inspect `NodalCapacityTimeSeriesResults` (`capacity_nodes_idx` and `nodal_capacity`).

#### Step 3 — Path B: End-to-End Python API Workflow
```python
import os
import numpy as np
import VeraGridEngine as vg

fname = os.path.join("data", "grids", "IEEE 14 zip costs.veragrid")
grid = vg.FileOpen(fname).open()

# Option 1: Fast Linear OPF hosting capacity (load hosting with sign=-1.0)
res_lin, model = vg.run_linear_opf_ts(
    grid=grid,
    dispatch_mode=vg.OpfDispatchMode.NodalCapacity,
    time_indices=None,
    nodal_capacity_sign=-1.0,
    capacity_nodes_idx=np.array([10, 11]),
)
print("Linear nodal capacity (p.u.):", res_lin.nodal_capacity_vars.P)

# Option 2: Non-linear AC-OPF hosting capacity
pf_options = vg.PowerFlowOptions(solver_type=vg.SolverType.NR)
opf_options = vg.OptimalPowerFlowOptions(
    solver=vg.SolverType.NONLINEAR_OPF,
    ips_tolerance=1e-8,
    ips_iterations=50,
    verbose=0,
    acopf_mode=vg.AcOpfMode.ACOPFstd,
)
res_nl = vg.run_nonlinear_opf(
    grid=grid,
    opf_options=opf_options,
    plot_error=False,
    optimize_nodal_capacity=True,
    nodal_capacity_sign=-1.0,
    capacity_nodes_idx=np.array([10, 11]),
)
print("Non-linear nodal capacity (p.u.):", res_nl.nodal_capacity)
```

#### Step 4 — Result Interpretation & Diagnostics
| Observation | Meaning | Action |
| :--- | :--- | :--- |
| **`nodal_capacity` is `0` at a bus** | An adjacent branch or voltage limit is already binding at the base case | Inspect binding constraints or relax/reinforce the limiting element |
| **Linear and non-linear results differ** | Voltage bounds, losses, or reactive limits are active in AC-OPF | Use `run_nonlinear_opf` for final voltage-constrained interconnection studies |
| **Multi-bus `capacity_nodes_idx` lower than sum of single-bus runs** | Candidate buses share upstream/downstream transmission bottlenecks | Evaluate joint vs. individual `capacity_nodes_idx` runs to isolate shared corridors |
| **Units of output** | `nodal_capacity_vars.P` and `nodal_capacity` are reported in `p.u.` on system base | Multiply by system `Sbase` (MVA) if MW values are needed |

#### Key Parameters & Result Fields Reference
| Symbol | Role | Notes |
| :--- | :--- | :--- |
| `optimize_nodal_capacity` | Enables hosting capacity in `run_nonlinear_opf` | Linear OPF uses `dispatch_mode=OpfDispatchMode.NodalCapacity` |
| `nodal_capacity_sign` | Optimization sense | `> 0` for generation hosting, `< 0` for load hosting |
| `capacity_nodes_idx` | Candidate bus indices | `IntVec` of buses where nodal capacity is optimized |
| `res.nodal_capacity_vars.P` | Linear OPF result | Optimized nodal capacity array (p.u.) |
| `res.nodal_capacity` | Non-linear AC-OPF result | `Mat` in `NodalCapacityTimeSeriesResults` |

---

<!-- BEGIN RESULTS REGISTERED PROPERTIES -->

## Registered Result Properties

### `NodalCapacityTimeSeriesResults` registered properties

The nodal hosting capacity result stores the optimized capacity at the selected capacity buses.

| Property | Type | Description |
|----------|------|-------------|
| `capacity_nodes_idx` | `IntVec` | Bus indices where nodal hosting capacity was optimized. |
| `nodal_capacity` | `Mat` | Optimized nodal hosting capacity at the selected buses. |
<!-- END RESULTS REGISTERED PROPERTIES -->

## API

### Linear hosting capacity

Using the API shortcut it is very easy to specify a nodal hosting optimization.

The key parameters are:
- optimize_nodal_capacity: Optimize for hosting capacity?
- nodal_capacity_sign: Sense of the optimization (>0 for generation hosting, <0 for load hosting)
- capacity_nodes_idx: array of bus indices to optimize.

```python
import os
import numpy as np
import VeraGridEngine as gce

fname = os.path.join('data', 'grids', 'IEEE 14 zip costs.veragrid')
grid = gce.FileOpen(fname).open()

# Linear OPF
res, model = gce.run_linear_opf_ts(
    grid=grid,
    dispatch_mode=gce.OpfDispatchMode.NodalCapacity,
    time_indices=None,
    nodal_capacity_sign=-1.0,
    capacity_nodes_idx=np.array([10, 11])
)

print('P linear nodal capacity: ', res.nodal_capacity_vars.P)
```

> P linear nodal hosting capacity: [4.85736901, 1.52653874] p.u.

### Non-linear example for IEEE-14.

Observe that we are using the more complex objects formation of the code instead of the API shortcut.
Here, the key parameters are passed onto the `OptimalPowerFlowOptions object.

```python
import os
import numpy as np
import VeraGridEngine as vg

fname = os.path.join('data', 'grids', 'IEEE 14 zip costs.veragrid')
grid = vg.FileOpen(fname).open()

# Nonlinear OPF
pf_options = vg.PowerFlowOptions(solver_type=vg.SolverType.NR)

# declare the optimal power flow options
opf_options = vg.OptimalPowerFlowOptions(
    solver=vg.SolverType.NONLINEAR_OPF,
    ips_tolerance=1e-8,
    ips_iterations=50,
    verbose=0,
    acopf_mode=vg.AcOpfMode.ACOPFstd
)

# Run a non-linear ACOPF to get the hosting capacity
res = vg.run_nonlinear_opf(
    grid=grid,
    opf_options=opf_options,
    plot_error=False,
    optimize_nodal_capacity=True,
    nodal_capacity_sign=-1.0,
    capacity_nodes_idx=np.array([10, 11])
)

print('P non-linear nodal capacity: ', res.nodal_capacity)
```
> P non-linear nodal hosting capacity: [5.0114640, 1.693406] p.u.
 

