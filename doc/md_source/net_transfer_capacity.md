# 🚢 Net transfer capacity optimization

## Settings

Open **Settings** and select the corresponding page:

**NTC Optimization**

![NTC Optimization settings](figures/settings/vg-setting-ntc-optimization.png)

**Linear NTC**

![Linear NTC settings](figures/settings/vg-setting-linear-ntc.png)

**Area / Zone Transfer**

![Area / Zone Transfer settings](figures/settings/vg-setting-area-zone-transfer.png)


The net transfer capacity optimization is an optimization routine that
tries to move as much power between two given areas as possible.
This optimization is done using linear programming.



---

## 0. Zero-to-Hero Guide: Net Transfer Capacity (NTC) Optimization in VeraGrid

This guide connects the linearized inter-area transfer LP formulation to VeraGrid's snapshot and time-series Net Transfer Capacity (NTC) optimization drivers.

### 0.1 Academic & Physical Foundations

#### Level 1 — Intuition: Why Net Transfer Capacity Matters
System operators and market planners must determine the maximum active power that can be safely transferred from a sending area $A_{\text{send}}$ to a receiving area $A_{\text{receive}}$ without violating thermal branch ratings, HVDC/VSC limits, or $N-1$ contingency constraints.

#### Level 2 — Linearized Lossless Transfer Formulation
VeraGrid formulates NTC as a Linear Program (LP) that maximizes the inter-area power increment $\Delta P_{\text{Send}} = \Delta P_{\text{Receive}}$. Nodal increments are distributed across sending and receiving buses via participation shares ($\text{share}_i$, akin to GLSKs):

$$
\Delta P_i = \text{share}_i \cdot \Delta P_{\text{Send}} \quad \forall i \in A_{\text{send}}, \qquad \Delta P_i = \text{share}_i \cdot \Delta P_{\text{Receive}} \quad \forall i \in A_{\text{receive}}, \qquad P_{\text{balance}, i} = P_{\text{base}, i} + \Delta P_i
$$

Branch flows and phase-shifter angles $\tau_k$ follow the DC network equations with slack reference $\theta_{\text{slack}} = 0$, subject to thermal ratings and Bucherot's nodal balance:

$$
f_k = \frac{\theta_f - \theta_t + \tau_k}{x_k}, \qquad -\text{rate}_k \le f_k \le \text{rate}_k, \qquad \sum_i P_{\text{balance}, i} = 0
$$

Because the formulation is strictly lossless, the base-case injections must satisfy $\sum_i P_{\text{base}, i} = 0$ to numerical precision. HVDC lines operate either in power-control mode ($-\text{rate}_k \le f_k \le \text{rate}_k$) or in piecewise-linear angle-droop mode (AC emulation via Big-M binary selectors $z_{\text{neg}} + z_{\text{mid}} + z_{\text{pos}} = 1$).

#### Level 3 — VeraGrid Implementation & Solver Options
- **Area Extraction**: `grid.get_inter_aggregation_info(objects_from=[...], objects_to=[...])` resolves `idx_bus_from` and `idx_bus_to`.
- **Options (`OptimalNetTransferCapacityOptions`)**: Configures `transfer_method` (`AvailableTransferMode`, e.g., `AvailableTransferMode.InstalledPower`), `transmission_reliability_margin`, `branch_exchange_sensitivity`, `use_branch_exchange_sensitivity`, `branch_rating_contribution`, `monitor_only_ntc_load_rule_branches`, `skip_generation_limits`, `consider_contingencies`, and `consider_slacks`, together with `OptimalPowerFlowOptions` and `LinearAnalysisOptions`.
- **Drivers & Results**: `OptimalNetTransferCapacityDriver` solves snapshots into `OptimalNetTransferCapacityResults`; `OptimalNetTransferCapacityTimeSeriesDriver` solves `time_indices` into `OptimalNetTransferCapacityTimeSeriesResults`. Key outputs include `inter_area_flows`, `structural_inter_area_flows`, `alpha` (flow sensitivity to transfer), `bus_shadow_prices`, `overloads`, `load_shedding`, and `converged`.

#### Level 4 — Interpretation & Common Pitfalls
- **Base-Case Balance Requirement**: If $\sum P_{\text{base}, i} \neq 0$ (e.g., due to uncompensated AC losses), the lossless LP cannot close Bucherot's balance without slack adjustments—always verify `abs(res.nodal_balance.sum()) < 1e-6`.
- **Structural vs. Constrained NTC**: `inter_area_flows` should be bounded by `structural_inter_area_flows` once network thermal/contingency limits are active.
- **Hard Limits vs. Slacks**: Setting `consider_slacks=True` prevents infeasibility on congested cases by exposing `overloads` and `load_shedding`, whereas `consider_slacks=False` enforces hard limits.

---

### 0.2 Step-by-Step Practical Guide

#### Step 1 — Required Inputs Checklist
1. **Zonal/Area Assignments**: Buses assigned to `grid.areas` (or zones) so sending and receiving regions can be queried.
2. **Balanced Lossless Base Case**: Generation and load balanced to numerical precision ($\sum P_{\text{base}, i} = 0$) with branch thermal ratings defined.
3. **Contingency Groups (Optional)**: `grid.contingency_groups` populated if `consider_contingencies=True`.

#### Step 2 — Path A: GUI Workflow
1. **Assign Areas**: Ensure sending and receiving buses belong to distinct areas in the grid.
2. **Configure NTC Settings**: Open the NTC settings panel (shown above) to select sending/receiving areas, `transfer_method`, `transmission_reliability_margin`, `branch_exchange_sensitivity`, and contingency/slack flags.
3. **Run & Inspect**: Execute the NTC optimization and inspect `inter_area_flows`, `alpha` sensitivities, `loading`, and limiting branches.

#### Step 3 — Path B: Python API Snippet
```python
import VeraGridEngine as gce

# 1. Load grid and extract sending/receiving bus indices
grid = gce.open_file("test/data/grids/ACTIVSg2000.veragrid")
info = grid.get_inter_aggregation_info(
    objects_from=[grid.areas[6]],
    objects_to=[grid.areas[7]],
)

# 2. Configure OPF, linear analysis, and NTC options
opf_options = gce.OptimalPowerFlowOptions(
    consider_contingencies=True,
    contingency_groups_used=grid.contingency_groups,
)
lin_options = gce.LinearAnalysisOptions()
ntc_options = gce.OptimalNetTransferCapacityOptions(
    sending_bus_idx=info.idx_bus_from,
    receiving_bus_idx=info.idx_bus_to,
    transfer_method=gce.AvailableTransferMode.InstalledPower,
    loading_threshold_to_report=98.0,
    skip_generation_limits=True,
    transmission_reliability_margin=0.1,
    branch_exchange_sensitivity=0.05,
    use_branch_exchange_sensitivity=True,
    branch_rating_contribution=1.0,
    monitor_only_ntc_load_rule_branches=False,
    consider_contingencies=False,
    consider_slacks=True,
    opf_options=opf_options,
    lin_options=lin_options,
)

# 3. Run snapshot and time-series NTC drivers
drv = gce.OptimalNetTransferCapacityDriver(grid, ntc_options)
drv.run()
res = drv.results
assert abs(res.nodal_balance.sum()) < 1e-6
assert res.converged
assert res.inter_area_flows < res.structural_inter_area_flows
print("Snapshot NTC:", res.inter_area_flows, "Structural:", res.structural_inter_area_flows)

ts_drv = gce.OptimalNetTransferCapacityTimeSeriesDriver(
    grid, ntc_options, time_indices=grid.get_all_time_indices()
)
ts_drv.run()
assert ts_drv.results.converged.all()
```

#### Step 4 — Result Interpretation & Diagnostics
| Observation | Likely Cause | Recommended Action |
| :--- | :--- | :--- |
| **`converged` is `False`** | Infeasible hard limits (`consider_slacks=False`) or unbalanced base case | Enable `consider_slacks=True` and check `overloads` / `load_shedding`. |
| **`abs(res.nodal_balance.sum()) > 1e-6`** | Base injections do not sum to zero | Verify lossless base dispatch balance before running NTC. |
| **Very high or unbounded NTC** | `skip_generation_limits=True` with no binding monitored corridors | Check `use_branch_exchange_sensitivity` threshold and branch ratings. |
| **Zero NTC with `consider_slacks=True`** | Base case already overloaded before any transfer increment | Inspect `overloads` and `contingency_flows_list` at $\Delta P = 0$. |

---

<!-- BEGIN RESULTS REGISTERED PROPERTIES -->

## Registered Result Properties

### `OptimalNetTransferCapacityResults` registered properties

The snapshot NTC result stores the optimized transfer state, monitored elements, and contingency report data.

| Property | Type | Description |
|----------|------|-------------|
| `bus_names` | `StrVec` | Names aligned with bus-indexed result arrays. |
| `branch_names` | `StrVec` | Names aligned with branch-indexed result arrays. |
| `hvdc_names` | `StrVec` | Names aligned with HVDC line-indexed result arrays. |
| `vsc_names` | `StrVec` | Names aligned with VSC converter-indexed result arrays. |
| `contingency_group_names` | `StrVec` | Names aligned with contingency group-indexed result arrays. |
| `bus_types` | `IntVec` | Bus type code used by the solved numerical model. |
| `voltage` | `CxVec` | Complex bus voltage solution. |
| `Sbus` | `CxVec` | Complex bus power injection. |
| `dSbus` | `CxVec` | Complex bus power-injection increment used by the transfer study. |
| `bus_shadow_prices` | `Vec` | Bus shadow price or nodal marginal value. |
| `load_shedding` | `Vec` | Load shedding result. |
| `Sf` | `CxVec` | Complex branch power flow at the from side. |
| `St` | `CxVec` | Complex branch power flow at the to side. |
| `overloads` | `Vec` | Overload slack or overload result. |
| `loading` | `Vec` | Branch loading result. |
| `losses` | `Vec` | Complex branch losses. |
| `phase_shift` | `Vec` | Branch phase-shift angle result. |
| `rates` | `Vec` | Normal monitored element rates. |
| `contingency_rates` | `Vec` | Contingency monitored element rates. |
| `alpha` | `Vec` | Sensitivity of monitored flow to the studied transfer. |
| `monitor_logic` | `ObjVec` | Monitor-selection logic associated with each monitored element. |
| `hvdc_Pf` | `Vec` | HVDC result field `hvdc_Pf`. |
| `hvdc_loading` | `Vec` | HVDC result field `hvdc_loading`. |
| `hvdc_losses` | `Vec` | HVDC result field `hvdc_losses`. |
| `vsc_Pf` | `Vec` | VSC result field `vsc_Pf`. |
| `vsc_loading` | `Vec` | VSC result field `vsc_loading`. |
| `vsc_losses` | `Vec` | VSC result field `vsc_losses`. |
| `converged` | `bool` | Convergence flag for the solved case or time step. |
| `inter_area_flows` | `float` | Computed inter-area flow for the studied transfer. |
| `structural_inter_area_flows` | `float` | Structural inter-area transfer limit before optimization constraints. |
| `contingency_flows_list` | `list` | List of contingency flow records. |
| `sending_bus_idx` | `list` | Bus indices belonging to the sending side of the transfer. |
| `receiving_bus_idx` | `list` | Bus indices belonging to the receiving side of the transfer. |
| `inter_space_branches` | `list` | Branches connecting the sending and receiving areas. |
| `inter_space_hvdc` | `list` | HVDC lines connecting the sending and receiving areas. |
| `inter_space_vsc` | `list` | VSC converters connecting the sending and receiving areas. |

### `OptimalNetTransferCapacityTimeSeriesResults` registered properties

The time-series NTC result stores the optimized transfer state and monitored quantities for each simulated time index.

| Property | Type | Description |
|----------|------|-------------|
| `time_indices` | `DateVec` | Time indices represented by the result object. |
| `bus_names` | `StrVec` | Names aligned with bus-indexed result arrays. |
| `branch_names` | `StrVec` | Names aligned with branch-indexed result arrays. |
| `hvdc_names` | `StrVec` | Names aligned with HVDC line-indexed result arrays. |
| `contingency_group_names` | `StrVec` | Names aligned with contingency group-indexed result arrays. |
| `bus_types` | `IntVec` | Bus type code used by the solved numerical model. |
| `voltage` | `CxMat` | Complex bus voltage solution. |
| `Sbus` | `CxMat` | Complex bus power injection. |
| `dSbus` | `CxMat` | Complex bus power-injection increment used by the transfer study. |
| `bus_shadow_prices` | `CxMat` | Bus shadow price or nodal marginal value. |
| `load_shedding` | `CxMat` | Load shedding result. |
| `Sf` | `CxMat` | Complex branch power flow at the from side. |
| `St` | `CxMat` | Complex branch power flow at the to side. |
| `overloads` | `CxMat` | Overload slack or overload result. |
| `loading` | `CxMat` | Branch loading result. |
| `losses` | `CxMat` | Complex branch losses. |
| `phase_shift` | `CxMat` | Branch phase-shift angle result. |
| `rates` | `Vec` | Normal monitored element rates. |
| `contingency_rates` | `Vec` | Contingency monitored element rates. |
| `alpha` | `CxMat` | Sensitivity of monitored flow to the studied transfer. |
| `monitor_logic` | `ObjMat` | Monitor-selection logic associated with each monitored element. |
| `hvdc_Pf` | `Mat` | HVDC result field `hvdc_Pf`. |
| `hvdc_loading` | `Mat` | HVDC result field `hvdc_loading`. |
| `hvdc_losses` | `Mat` | HVDC result field `hvdc_losses`. |
| `vsc_Pf` | `Mat` | VSC result field `vsc_Pf`. |
| `vsc_loading` | `Mat` | VSC result field `vsc_loading`. |
| `vsc_losses` | `Mat` | VSC result field `vsc_losses`. |
| `sending_bus_idx` | `list` | Bus indices belonging to the sending side of the transfer. |
| `receiving_bus_idx` | `list` | Bus indices belonging to the receiving side of the transfer. |
| `inter_space_branches` | `list` | Branches connecting the sending and receiving areas. |
| `inter_space_hvdc` | `list` | HVDC lines connecting the sending and receiving areas. |
| `inter_space_vsc` | `list` | VSC converters connecting the sending and receiving areas. |
| `converged` | `BoolVec` | Convergence flag for the solved case or time step. |
| `inter_area_flows` | `Vec` | Computed inter-area flow for the studied transfer. |
| `contingency_flows_list` | `list` | List of contingency flow records. |

### `AvailableTransferCapacityResults` registered properties

The snapshot available-transfer-capacity result currently has no registered persisted properties.

This result object currently does not register persisted result properties.

### `AvailableTransferCapacityTimeSeriesResults` registered properties

The time-series available-transfer-capacity result currently has no registered persisted properties.

This result object currently does not register persisted result properties.
<!-- END RESULTS REGISTERED PROPERTIES -->

## API

```python
import VeraGridEngine as gce

fname = os.path.join('test', 'data', 'grids', 'ACTIVSg2000.veragrid')
grid = gce.open_file(fname)

info = grid.get_inter_aggregation_info(
    objects_from=[grid.areas[6]],  # Coast
    objects_to=[grid.areas[7]]  # East
)

# declare the opf options
opf_options = gce.OptimalPowerFlowOptions(
    consider_contingencies=True,
    contingency_groups_used=grid.contingency_groups
)

# declare the linear analysis options
lin_options = gce.LinearAnalysisOptions()

# declare the NTC options
ntc_options = gce.OptimalNetTransferCapacityOptions(
    sending_bus_idx=info.idx_bus_from,
    receiving_bus_idx=info.idx_bus_to,
    transfer_method=gce.AvailableTransferMode.InstalledPower,
    loading_threshold_to_report=98.0,
    skip_generation_limits=True,
    transmission_reliability_margin=0.1,
    branch_exchange_sensitivity=0.05,
    use_branch_exchange_sensitivity=True,
    branch_rating_contribution=1.0,
    monitor_only_ntc_load_rule_branches=False,
    consider_contingencies=False,
    consider_slacks=True,  # False enforces hard limits; robust solver recovery remains available
    opf_options=opf_options,
    lin_options=lin_options
)

# declate the driver and run
drv = gce.OptimalNetTransferCapacityDriver(grid, ntc_options)
drv.run()

res = drv.results
ntc_no_contingencies = res.inter_area_flows

# check basics from the results
assert abs(res.nodal_balance.sum()) < 1e-6
assert res.converged
assert res.inter_area_flows < res.structural_inter_area_flows
```

To run a time series of NTC optimizations:
```python
# same inputs as before ...

# declare the time series NTC driver
drv = gce.OptimalNetTransferCapacityTimeSeriesDriver(
    grid, 
    ntc_options,
    time_indices=grid.get_all_time_indices()
)
drv.run()

res = drv.results
assert abs(res.nodal_balance.sum()) < 1e-6
assert res.converged.all()
```

## Theory 

We decide to compute the injections per node directly.
We use a function to summ up all generation present at a
node and obtain the power injection limits of that node.


The power increment sent, must be equal to the power increment received:

$$
    \Delta P_{Send} = \Delta P_{Receive}
$$

Where:

$$
    \Delta P_i = share_i \cdot  \Delta P_{Send} \quad \forall i \in send
$$

$$
    \Delta P_i = share_i \cdot  \Delta P_{Receive} \quad \forall i \in receive
$$

Finally, we add the nodal injection to the nodal balance summation

$$
    P_{{balance}_i} = Pbase_i + \Delta P_i
$$


>   To apply these equations, the generation and the load must be numerically equal in the grid,
    this is, equal to the complete precision of the computer. This requirement is impossible in real life
    since there would be losses; However, in this formulation we are
    forcing everything to be linear and lossless. This means the the summation of the
    $Pbase` vector must be exactly zero.


-$A_{send}$: Node indices of the sending area.

-$A_{receive}$: Node indices of the receiving area.

-$\Delta P_i$: Power increment at the node i.

-$P_{{balance}_i}$: Power balance at the node i. In the end this will be a summation of terms.

-$share_i$: scale for the increment at the node i. This is akin to the GLSK's.

-$Pbase_i$: Power injection (generation - load) of the base situation at the node i.


### Branches


The flow at the "from" node in a branch is:

$$
    flow_k = \frac{\theta_f - \theta_t}{x_k}
$$

In case of a phase shifter transformer:

$$
    flow_k = \frac{\theta_f - \theta_t + \tau_k}{x_k}
$$

We need to limit the flow to the line specified rating:

$$
    - rate_k \leq flow_k \leq rate_k
$$

Finally, we add the flows to the nodal balance summation:

$$
    P_{{balance}_f} -= flow_k
$$

$$
    P_{{balance}_t} += flow_k
$$

-$f$: index of the node "from"

-$t$: index of the node "to"

-$\theta_f$: Nodal voltage angle at the node f.

-$\theta_t$: Nodal voltage angle at the node t.

-$x_k$: Branch k reactance.

-$rate_k$: Branch k power rating.

-$\tau_k$: Tap angle of the branch k.

-$P_f$: Power balance at the node f.

-$P_t$: Power balance at the node t.


### HVDC converters


These are controlled branches for which the flow is determined by a control equation.
The $flow_k` value will differ depending on the control mode chosen:

#### Power control mode

This is the most common control mode of an HVDC
converter, where the active power send is controlled and fixed.
For out optimization, the variable $flow_k` is an optimization value
that moves freely between the +/- rating values.

$$
    - rate_k \leq flow_k \leq rate_k
$$


#### Angle droop mode (AC emulation)

This is a very uncommon control decision solely used by the INELFE HVDC
between Spain and France. It is uncommon because the DC equipment is made
to vary depending on an AC magnitude measured as the difference between
the AC voltage angle at the AC sides of both converters.
This can only work because the two areas are also joined by AC lines already.

For the purpose of running an old-fashioned ac power flow, this is very
convenient, since we don't need to come up with a proper DC formulation
using voltage magnitudes on top of using the classic linear formulations
based on susceptances and angles.

This mode, introduces some complexity; The angles are only coupled by the
expression "$y`" when the converter power is within limits, otherwise
the converter flow is set to the maximum value and the angles are set free.
This is of course because of the artificial coupling imposed by the math,
since in reality the voltage angles are independent of this of that control
mode. To appropriately express this, we need to use a piece-wise function
formulation:

$$
    flow_k =
    \begin{cases}
        -rate_k & if \quad  flow\_lin \le -rate_k \\
        P_0 + k(\theta_f - \theta_t) & if \quad -rate_k < flow\_lin < rate_k \\
        rate_k & if \quad flow\_lin \ge rate_k
    \end{cases}
$$

To implement this piecewise function we need to perform a serious
amount of MIP magic.

Selector constraint:

$$
    z_{neg} + z_{mid} + z_{pos} = 1
$$

Linear flow expression:

$$
    flow\_lin = P_0 + k(\theta_f - \theta_t)
$$

Lower flow definitionNegative flow saturation:

$$
    flow_k \le -rate_k + M(1 - z_{neg}) \\
    flow_k \ge -rate_k - M(1 - z_{neg}) \\
    flow\_lin \le -rate_k + M(1 - z_{neg})
$$

Mid-range: the droop operation zone:

$$
    flow_k \le flow\_lin + M(1 - z_{mid}) \\
    flow_k \ge flow\_lin - M(1 - z_{mid}) \\
    flow\_lin \le rate_k - \varepsilon + M(1 - z_{mid}) \\
    flow\_lin \ge -rate_k + \varepsilon - M(1 - z_{mid})
$$

Upper flow definitionNegative flow saturation:

$$
    flow_k \le rate_k + M(1 - z_{pos}) \\
    flow_k \ge rate_k - M(1 - z_{pos}) \\
    flow\_lin \ge rate_k - M(1 - z_{pos})
$$

- $K_k$: Arbitrary control parameter used.
- $P0_k$: Base power (i.e. the given market exchange for the line).
- $flow_k$: real variable to be computed
- $flow\_lin$: Auxiliary variable.
- $rate_k$: maximum allowable flow in either direction
- $M$: large constant for Big-M logic (e.g., $M \ge 2 \cdot rate`)
- $\varepsilon$: small tolerance for strict inequalities
- $z_{neg}, z_{mid}, z_{pos} \in \{0, 1\}`

Finally, we add the flows to the nodal balance summation, just like we would with the branches:

$$
    P_{{balance}_f} -= flow_k
$$

$$
    P_{{balance}_t} += flow_k
$$

### Nodal balance

To respect the nodal flows, we create constraints where every nodal power
summation is equal to zero to fulfill the Bucherot theorem:
*All power summation at a node is zero*.


$$
    \sum^{Nodes}_i {P_{{balance}_i} =0 }
$$


The expressions contained in $P_{{balance}_i}$ will be dependent on the angles
$\theta$ because of the branches and HVDC formulations.
Therefore, the angles will be solved by the optimization too.
However, we must take care to set the slack angles to exactly zero:

$$
    \theta_{slack} = 0
$$
