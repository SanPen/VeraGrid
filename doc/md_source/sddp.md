# 💧🔋 Stochastic Dual Dynamic Programming (SDDP)

## Settings

Open **Settings** and select the corresponding page:

**SDDP**

![SDDP settings](figures/settings/vg-setting-sddp.png)


Stochastic Dual Dynamic Programming (**SDDP**) in VeraGrid is a multi-stage stochastic optimization study designed to compute the optimal operating policy and the **marginal opportunity value of stored energy** across hydro reservoirs and battery energy storage systems:

- **Water Value ($\text{WV}$)**: The marginal reduction in expected future system operating cost achieved by storing one additional cubic meter of water ($\text{currency}/\text{m}^3$, or equivalent $\text{currency}/\text{MWh}$) in a `FluidNode` reservoir.
- **Battery Electricity Value ($\text{BV}$)**: The marginal reduction in expected future system operating cost achieved by holding one additional megawatt-hour of stored electrical energy ($\text{currency}/\text{MWh}$) in a `Battery`.

---

## 0. Zero-to-Hero Guide: Academic Foundations & Creating an SDDP Study in VeraGrid

This section takes you from first principles (deterministic economic dispatch and Bellman's equation) to a complete, production-ready multi-stage stochastic hydro-battery study in VeraGrid.

### 0.1 Academic Foundations (From Economic Dispatch to SDDP)

#### Level 1 — Why Static & Myopic OPF Cannot Price Storage
In a single-snapshot Optimal Power Flow (OPF), fuel-free hydro turbines and batteries have zero direct marginal fuel cost ($c_{\text{hydro}} \approx 0$). A myopic optimizer therefore discharges every available megawatt-hour of water and battery energy immediately until storage hits its lower bound. In real power systems, stored energy has an **opportunity cost** (future thermal fuel saved, or load shedding avoided, in later hours/days/seasons).

#### Level 2 — Multi-Stage Stochastic Dynamic Programming (Bellman's Equation)
Partition the planning horizon into $S$ sequential stages $s = 0, 1, \dots, S-1$ with incoming storage state $x_{s-1} = (e_{s-1}, v_{s-1})$ (battery energies $e_{s-1}$ and reservoir volumes $v_{s-1}$) and stochastic realization $\omega_s$ (inflows, demand, renewable output, fuel prices). By **Bellman's Principle of Optimality**, the minimum expected cost from stage $s$ onward satisfies:

$$
V_s(x_{s-1}, \omega_s) = \min_{u_s, x_s} \left\{ c_s(u_s, \omega_s) + \gamma \, \mathbb{E}_{\omega_{s+1} \mid \omega_s} \!\left[ V_{s+1}(x_s, \omega_{s+1}) \right] \right\} \quad \text{s.t. } (u_s, x_s) \in \mathcal{F}_s(x_{s-1}, \omega_s)
$$

where $\gamma \in (0, 1]$ is the per-stage discount factor and $\mathcal{Q}_{s+1}(x_s \mid \omega_s) := \mathbb{E}_{\omega_{s+1} \mid \omega_s}[V_{s+1}(x_s, \omega_{s+1})]$ is the **Future Cost Function (FCF)**. Discretizing $x_s$ on a grid requires $M^{N_{\text{batt}} + N_{\text{fluid}}}$ evaluations per stage—intractable beyond 2–3 reservoirs (*Bellman's curse of dimensionality*).

#### Level 3 — Convexity, LP Duality & Exact Subgradients
Because every stage subproblem is a **Linear Program (LP)** in which the incoming state $x_{s-1}$ enters **only on the right-hand side** of the initial storage balance equations ($x_{s,0} = R x_{s-1} + \dots$), classical LP sensitivity theory guarantees two fundamental properties:

1. **Convexity of the FCF**: $\mathcal{Q}_{s+1}(x_s)$ is a **convex, piecewise-linear** function of $x_s$.
2. **Exact Analytical Subgradients**: At any trial state $\hat{x}_s$, solving stage $s+1$ for scenario $\omega$ yields the optimal dual multiplier (shadow price) $\lambda_{s+1}(\omega)$ on the initial storage continuity constraint. The exact subgradient of $V_{s+1}$ with respect to $x_s$ is:

$$
\pi_s(\omega) = \nabla_{x_s} V_{s+1}(\hat{x}_s, \omega) = R^\top \lambda_{s+1}(\omega)
$$

with $R = I$ for batteries and $R = \text{diag}(\rho_0)$ (retention factor) for hydro reservoirs. The negative subgradient $-\pi_s$ is the physical **marginal Water Value / Battery Value**.

#### Level 4 — Pereira & Pinto's SDDP Cutting-Plane Algorithm
Instead of gridding the state space, SDDP (Pereira & Pinto, 1991) builds an **outer linear approximation** of $\mathcal{Q}_{s+1}(x_s)$ using supporting hyperplanes (**Benders cuts**):

$$
\theta_s \ge \alpha_s^{(\ell)} + \sum_{k=1}^{N_{\text{batt}}} \pi_{\text{batt}, s, k}^{(\ell)} \, e_{s, k}^{\text{pu}} + \sum_{m=1}^{N_{\text{fluid}}} \pi_{\text{fluid}, s, m}^{(\ell)} \, v_{s, m}, \qquad \forall \ell \in \mathcal{C}_s
$$

Each SDDP iteration alternates two passes:
- **Forward Pass (Policy Simulation & Upper Bound)**: Sample $K$ scenario paths $\omega^{(1)}, \dots, \omega^{(K)}$ (either IID or via a Markov transition matrix $P$). Solve stages $s = 0 \to S-1$ sequentially using the current cuts $\mathcal{C}_s$, recording visited trial storage states $\hat{x}_s^{(m)}$ and cumulative realized path costs to estimate a statistical **Upper Bound ($\text{UB}$)**.
- **Backward Pass (Cut Generation & Lower Bound)**: Sweep backward $s = S-1 \to 1$. At each trial state $\hat{x}_{s-1}^{(m)}$, solve stage $s$ across **all** child scenarios $\omega \in \{0, \dots, \Omega-1\}$, aggregate $\bar{Q}_s$ and $\bar{\pi}_{s-1}$ using risk-adjusted weights $\tilde{p}_\omega$, and append a new supporting hyperplane to $\mathcal{C}_{s-1}$. Re-solving stage $0$ yields the exact deterministic **Lower Bound ($\text{LB}$)**.

#### Level 5 — Time-Consistent Risk Aversion ($\text{CVaR}_\alpha$) & Markov Regimes
To hedge against severe droughts or price spikes without breaking LP linearity, VeraGrid embeds a nested convex risk measure at every stage boundary:

$$
\mathcal{R}_{\lambda, \alpha}(Z) = (1 - \lambda)\,\mathbb{E}_p[Z] + \lambda\,\text{CVaR}_\alpha(Z) = \sum_{\omega=0}^{\Omega-1} \tilde{p}_\omega Z_\omega
$$

where $\tilde{p}_\omega = (1 - \lambda) p_\omega + \lambda q_\omega^{\text{CVaR}}$ up-weights the worst $\alpha$-tail of scenario costs $Z_\omega$ (Rockafellar & Uryasev, 2000). When hydrological regimes persist across stages, a row-stochastic **Markov transition matrix** $P \in \mathbb{R}^{\Omega \times \Omega}$ conditions both forward sampling and backward cut families (`scenario_stage_cuts[scn][stage]`).

#### Level 6 — Cascaded Delays, Cyclic Boundaries & Operational Coupling
- **River Transport Delay (`path_delay_steps`)**: Models finite water travel time $\tau_{\text{delay}}$ (in time steps) along a `FluidPath` from an upstream reservoir/turbine to a downstream reservoir.
- **Cyclic Horizon (`cyclic_horizon=True`)**: Wraps Stage-0 marginal storage subgradients to the end of Stage $S-1$ so finite-horizon studies do not artificially drain reservoirs at the last hour.
- **Short-Term OPF Coupling (`opf_options.sddp_cuts`) & Bid Curves (`to_bid_curves`)**: Exports learned stage cuts into high-resolution short-term OPF runs and converts the FCF slope into staircase opportunity-cost market bids ($\text{currency}/\text{MWh}$).

---

### 0.2 How to Create an SDDP Study in VeraGrid (Step-by-Step)

#### Step 1 — Checklist of Required Grid Elements
Before running SDDP, ensure your `MultiCircuit` contains:
1. **Time Horizon (`grid.time_profile`)**: Hourly (or multi-hour) `DatetimeIndex` covering at least 2 stages (e.g., 24–168 steps).
2. **Stochastic Scenarios (`grid.scenarios`)**: Either defined manually (`Dry`, `Normal`, `Wet` with probabilities) or generated automatically from baseline inflows via the **PAR(p) Inflow Generator**.
3. **Storage Assets**:
   - **Hydro**: `FluidNode` reservoirs with `min_level < max_level`, valid `initial_level`, `spillage_cost > 0`, and `FluidTurbine` (plus optional `FluidPump`, `FluidP2x`, and `FluidPath` river links). *Note:* Pure junction nodes with `max_level == 0.0` are treated as zero-storage hydraulic junctions.
   - **Batteries**: `Battery` devices with `Enom > 0`, `Pmin < 0 < Pmax`, `min_soc`, `max_soc`, `soc`, and charge/discharge efficiencies.
4. **Generation Merit Order & Slack**: Dispatchable thermal generators with distinct marginal costs (`Cost` / `Cost_prof`) so storage arbitrage has an economic signal, plus sufficient transmission/generation capacity to avoid artificial load shedding.

#### Step 2 — Path A: Building & Running via the VeraGrid GUI
1. **Load or Build Your Grid**: Open a hydrothermal/battery `.veragrid` model (for example, `SDDP_demo.veragrid` in `VeraGridDemos/Client facing demos/SDDP/`).
2. **Generate Stochastic Hydro Scenarios (Optional)**: If your model only has a single deterministic inflow profile, open **Settings** $\rightarrow$ **Sddp**, choose **PAR(p) scenarios** (e.g., `3`), and click **Generate PAR(p) inflow scenarios** to automatically fit a seasonal $\text{PAR}(1)$ model, populate `grid.scenarios`, and calibrate the Markov transition matrix.
3. **Configure SDDP Parameters (`Settings` $\rightarrow$ `Sddp`)**:
   - Set **Time grouping** / **Stage length** (e.g., `Daily` or `12` steps per stage).
   - Set **Max iterations** (`10–25`), **Forward samples** (`4–8`), and **Risk aversion ($\lambda$)** / **CVaR quantile ($\alpha$)**.
   - Enable **Cyclic horizon** and **Prune dominated cuts** for multi-day operational planning.
4. **Run SDDP**: Click **OPF** dropdown $\rightarrow$ **Stochastic Dual Dynamic Programming (SDDP)**.
5. **Inspect Results (`Results` $\rightarrow$ `Stochastic Dual Dynamic Programming`)**:
   - **Fluid nodes**: `SDDP stage water value`, `Fluid value`, and separate scenario fluid-level and water-value tables for P10, P50, P90 and Mean.
   - **Batteries**: `SDDP stage battery value`, `Battery energy value`, and separate scenario battery-energy tables for P10, P50, P90 and Mean.
   - **Reports**: `SDDP convergence` ($\text{LB}$ vs. $\text{UB}$), `SDDP Benders cuts`, and `SDDP bid curves`.
6. **Couple into Short-Term OPF or Export Cuts**:
   - Click **Export cuts...** to save the polyhedral FCF to JSON (or **Import cuts...** to warm-start a future run).
   - Check **Use SDDP cuts in OPF TS**, choose **OPF cut stage**, restrict the time slider to a short-term window (e.g., first 12 hours), and run **OPF Time Series** to enforce the long-term water/battery values in short-term dispatch.

#### Step 3 — Path B: Minimal End-to-End Python Recipe
```python
import VeraGridEngine.api as gce

# 1. Load a hydrothermal + battery grid with time_profile
grid = gce.open_file("path/to/hydro_battery_grid.veragrid")

# 2. (Optional) Generate 3 PAR(1) hydro scenarios + calibrated Markov matrix
transition_matrix = gce.fit_and_generate_par_inflow_scenarios(
    grid=grid,
    n_scenarios=3,
    ar_order=1,
    period=24,
    random_seed=42,
)

# 3. Configure & run SDDP
options = gce.SddpOptions(
    time_grouping=gce.TimeGrouping.NoGrouping,
    stage_length=12,
    max_iterations=15,
    n_forward_samples=4,
    risk_measure_lambda=0.5,
    cvar_alpha=0.25,
    cyclic_horizon=True,
    prune_cuts=True,
    transition_matrix=transition_matrix,
)
results = gce.sddp(grid=grid, options=options)

# 4. Inspect Water Values, Bid Curves & Save Cuts
print("Stage 0 Water Values:", results.stage_water_values[0, :])
print("Stage 0 Battery Values:", results.stage_battery_values[0, :])
bid_curves_df = results.to_bid_curves(stage_idx=0, n_blocks=12)
results.save_cuts_json("learned_sddp_cuts.json")
```

#### Step 4 — Common Modeling Pitfalls & Diagnostics
| Symptom | Root Cause | Fix |
| :--- | :--- | :--- |
| **Reservoirs / batteries drain to `min_soc` at end of horizon** | Finite-horizon cutoff assigns zero value after stage $S-1$ | Enable `cyclic_horizon=True` or set `terminal_water_value` / `terminal_battery_value`. |
| **Water/Battery Values jump to `500+ EUR/MWh`** | Load shedding or reservoir spillage penalty triggered in one stage | Verify branch thermal ratings, thermal `Pmax`, and `FluidNode.max_level` vs. cumulative inflows. |
| **`LB` rises above `UB` temporarily** | Small forward sample size `n_forward_samples` in early iterations | Increase `n_forward_samples` (e.g., `4–8`) and `max_iterations` (`15–25`). |
| **Long runtime on large grids** | Many stages $\times$ iterations $\times$ forward samples | Increase `stage_length` (e.g., `24h` daily stages) or set `zonal_grouping=ZonalGrouping.All` for screening studies. |

---

## 1. Introduction

### Why Multi-Stage Storage Valuation Needs SDDP

In hydrothermal and storage-rich grids, dispatch decisions taken today couple forward in time through reservoir levels and battery state of charge (SoC):

- Generating with water or discharging a battery today avoids immediate thermal generation cost, but depletes storage that may be needed in future stages to avoid expensive peaker generation or load shedding during a drought or renewable shortfall.
- Conversely, storing water or charging a battery today risks forced spillage or curtailment if future inflows or renewable injections are high.

Solving a single monolithic scenario tree over $S$ stages with $\Omega$ scenarios per stage requires solving an LP of size $\mathcal{O}(\Omega^S)$, which explodes exponentially with the number of stages (the *curse of dimensionality*).

**SDDP** (introduced by Pereira & Pinto, 1991, and extended in modern literature with coherent risk measures and intra-stage chronological co-optimization) overcomes this curse of dimensionality by:

1. **Decomposing the horizon into $S$ contiguous stages** ($\mathcal{T}_0, \mathcal{T}_1, \dots, \mathcal{T}_{S-1}$), where each stage solves a chronological linear DC-OPF (or copper-plate OPF) over its intra-stage time steps (e.g., 6 hours, 24 hours, or 168 hours).
2. **Approximating the convex Future Cost Function (FCF) $\mathcal{Q}_{s+1}(e_s, v_s)$** at the boundary of each stage using an outer polyhedral approximation built from **Benders supporting hyperplanes (cuts)**.
3. **Extracting exact analytical subgradients from LP duality**: the slopes of the Benders cuts with respect to terminal battery energy $e_s$ and reservoir volume $v_s$ are the exact dual shadow prices of the initial storage balance constraints in stage $s+1$.
4. **Incorporating time-consistent Risk Aversion ($\text{CVaR}_\alpha$)** via closed-form dual probability re-weighting in the backward pass, keeping every stage subproblem 100% linear while hedging against extreme dry-inflow or high-net-load scenarios.

| Capability | Monolithic Time-Series OPF | SDDP (`SddpDriver`) |
| :--- | :--- | :--- |
| **Uncertainty Model** | Single deterministic scenario (`scn_idx`) | Multi-scenario stochastic ensemble (`grid.scenarios` with probabilities) |
| **Scaling with Horizon $S$** | Single large LP over all $T$ steps | Linear in number of stages $S$ and scenarios $\Omega$ |
| **Risk Measure** | Risk-neutral deterministic cost | Risk-neutral $\mathbb{E}[\cdot]$ or Risk-Averse Nested $(1-\lambda)\mathbb{E}[\cdot] + \lambda\,\text{CVaR}_\alpha[\cdot]$ |
| **Primary Outputs** | Single-trajectory dispatch & duals | Expected dispatch, 3D scenario trajectories, stage Water/Battery Values, and reusable Benders cuts $\mathcal{Q}_{s+1}(e_s, v_s)$ |

---

## 2. Theory

### 2.1 Stage Partitioning and State Variables

Let the modeled time indices $\mathcal{T} = \{0, 1, \dots, T-1\}$ be partitioned into $S$ contiguous stages:

$$
\mathcal{T} = \bigcup_{s=0}^{S-1} \mathcal{T}_s, \qquad \mathcal{T}_s = \{t_{s,\text{start}}, \dots, t_{s,\text{end}}\}
$$

The inter-stage state vector carried from stage $s-1$ into stage $s$ consists of:

- **Battery stored energies**: $e_{s-1} \in \mathbb{R}^{N_{\text{batt}}}$ in $\text{MWh}$
- **Hydro reservoir fluid levels**: $v_{s-1} \in \mathbb{R}^{N_{\text{fluid}}}$ in $\text{m}^3$

Inside stage $s$, all intra-stage time steps $t \in \mathcal{T}_s$ are solved simultaneously as a chronological Linear OPF time-series subproblem, capturing intra-stage ramping, diurnal solar/load shapes, and short-duration battery cycling while coupling to future stages $s+1 \dots S-1$ at the stage boundary $t_{s,\text{end}}$.

---

### 2.2 Stage Subproblem Formulation

For stage $s \in \{0, \dots, S-1\}$, scenario $\omega \in \{0, \dots, \Omega-1\}$, and incoming state $(e_{s-1}, v_{s-1})$, the stage LP minimizes the stage operating cost plus the discounted Future Cost Function approximation $\gamma\,\theta_s$:

$$
\begin{aligned}
Q_s(e_{s-1}, v_{s-1}, \omega) = \min_{u_s, e, v, \theta_s} \quad & \sum_{t \in \mathcal{T}_s} f_{\text{stage}, t}(u_t, \omega) + \gamma \, \theta_s \\
\text{s.t.} \quad & \text{DC-OPF nodal balance, branch ratings, HVDC/VSC limits} \quad \forall t \in \mathcal{T}_s
\end{aligned}
$$

#### Battery State Continuity (`add_linear_battery_formulation`)

For each active battery $k \in \{0, \dots, N_{\text{batt}}-1\}$ with charging power $p_{t,k}^- \ge 0$ (p.u.), discharging power $p_{t,k}^+ \ge 0$ (p.u.), and stored energy variable $e_{t,k}^{\text{pu}} = e_{t,k} / S_{\text{base}}$:

- **First step of the stage ($\tau = 0$, corresponding to global step $t_{s,\text{start}}$)**:

$$
e_{0, k}^{\text{pu}} = \frac{e_{s-1, k}}{S_{\text{base}}} + \Delta t_0 \left(\eta_{c, k} \, p_{0, k}^- - \frac{p_{0, k}^+}{\eta_{d, k}}\right) \qquad : \quad \lambda_{\text{batt}, 0, k}
$$

- **Subsequent steps inside the stage ($\tau = 1, \dots, |\mathcal{T}_s|-1$)**:

$$
e_{\tau, k}^{\text{pu}} = e_{\tau-1, k}^{\text{pu}} + \Delta t_\tau \left(\eta_{c, k} \, p_{\tau, k}^- - \frac{p_{\tau, k}^+}{\eta_{d, k}}\right) \qquad : \quad \lambda_{\text{batt}, \tau, k}
$$

#### Hydro Reservoir Continuity (`add_hydro_formulation`)

For each fluid node (reservoir) $m \in \{0, \dots, N_{\text{fluid}}-1\}$ with volume $v_{\tau, m}$ in $\text{m}^3$, natural rain/snowmelt inflow $I_{\tau, m}(\omega)$ in $\text{m}^3/\text{s}$, upstream river/pump inflow $q_{\tau, m}^{\text{in}}$ in $\text{m}^3/\text{s}$, P2X flow $q_{\tau, m}^{\text{p2x}}$ in $\text{m}^3/\text{s}$, spillage $s_{\tau, m}$ in $\text{m}^3/\text{s}$, turbine/river outflow $q_{\tau, m}^{\text{out}}$ in $\text{m}^3/\text{s}$, step duration $\Delta \tau$ in seconds, and retention factor $\rho_{\tau, m} = (1 - \text{loss\_factor}_{\tau, m})^{\Delta \tau / 3600}$:

- **First step of the stage ($\tau = 0$)**:

$$
v_{0, m} = \rho_{0, m} \, v_{s-1, m} + \Delta \tau_0 \left(I_{0, m}(\omega) + q_{0, m}^{\text{in}} + q_{0, m}^{\text{p2x}} - s_{0, m} - q_{0, m}^{\text{out}}\right) \qquad : \quad \lambda_{\text{fluid}, 0, m}
$$

- **Subsequent steps inside the stage ($\tau = 1, \dots, |\mathcal{T}_s|-1$)**:

$$
v_{\tau, m} = \rho_{\tau, m} \, v_{\tau-1, m} + \Delta \tau_\tau \left(I_{\tau, m}(\omega) + q_{\tau, m}^{\text{in}} + q_{\tau, m}^{\text{p2x}} - s_{\tau, m} - q_{\tau, m}^{\text{out}}\right) \qquad : \quad \lambda_{\text{fluid}, \tau, m}
$$

#### Future Cost Function Epigraph Constraints (`add_sddp_fcf_cuts_formulation`)

At the terminal time step $\tau_{\text{last}} = |\mathcal{T}_s| - 1$ of stage $s$, the epigraph variable $\theta_s$ (`sddp_fcf_theta`) is lower-bounded by all accumulated Benders cuts $\ell \in \mathcal{C}_s$:

$$
\theta_s - \sum_{k=1}^{N_{\text{batt}}} \pi_{\text{batt}, s, k}^{(\ell)} \, e_{\tau_{\text{last}}, k}^{\text{pu}} - \sum_{m=1}^{N_{\text{fluid}}} \pi_{\text{fluid}, s, m}^{(\ell)} \, v_{\tau_{\text{last}}, m} \ge \alpha_s^{(\ell)}, \qquad \forall \ell \in \mathcal{C}_s
$$

For the final stage $s = S-1$ (or before any cuts are generated at stage $s$), $\mathcal{C}_{S-1} = \emptyset$ and $\theta_{S-1} = 0$.

---

### 2.3 Exact Dual Subgradients and Unit Scaling

In VeraGrid's Linear OPF formulation (`linear_opf_ts.py`):

1. **Battery Marginal Value (`BatteryVars.energy_value`)**:
   - Both the LP objective terms ($c_{1,g} p_{t,g}^{\text{pu}}$) and the battery energy variable ($e_{t,k}^{\text{pu}} = e_{t,k} / S_{\text{base}}$) are scaled by $1 / S_{\text{base}}$.
   - Therefore, $S_{\text{base}}$ cancels in the dual derivative, and the negative constraint dual is directly in $\text{currency}/\text{MWh}$:

$$
\text{BV}_{\tau, k} = \texttt{batt\_vars.energy\_value}[\tau, k] = -\lambda_{\text{batt}, \tau, k} \quad \left[\frac{\text{currency}}{\text{MWh}}\right]
$$

   - Because $e_{s-1, k} / S_{\text{base}}$ appears only on the right-hand side of the $\tau = 0$ battery balance equation with coefficient $+1$, the exact subgradient of $Q_s$ with respect to $e_{s-1, k}^{\text{pu}}$ is:

$$
\pi_{\text{batt}, s-1, k}(\omega) = \frac{\partial Q_s(e_{s-1}, v_{s-1}, \omega)}{\partial (e_{s-1, k} / S_{\text{base}})} = +\lambda_{\text{batt}, 0, k}(\omega) = -\text{BV}_{0, k}(\omega)
$$

2. **Hydro Reservoir Water Value (`FluidNodeVars.fluid_value`)**:
   - The reservoir volume variable $v_{\tau, m}$ is in physical $\text{m}^3$, so the negative dual of the water balance constraint is:

$$
\text{WV}_{\tau, m} = \texttt{fluid\_node\_vars.fluid\_value}[\tau, m] = -\lambda_{\text{fluid}, \tau, m} \quad \left[\frac{\text{LP cost units}}{\text{m}^3}\right]
$$

   - Because $v_{s-1, m}$ appears only on the right-hand side of the $\tau = 0$ water balance equation with coefficient $+\rho_{0, m}$, the exact subgradient of $Q_s$ with respect to $v_{s-1, m}$ is:

$$
\pi_{\text{fluid}, s-1, m}(\omega) = \frac{\partial Q_s(e_{s-1}, v_{s-1}, \omega)}{\partial v_{s-1, m}} = +\rho_{0, m}\lambda_{\text{fluid}, 0, m}(\omega) = -\rho_{0, m}\,\text{WV}_{0, m}(\omega)
$$

3. **Supporting Hyperplane Intercept ($\alpha_{s-1}$)**:
   Given the forward trial state $(\hat{e}_{s-1}, \hat{v}_{s-1})$ and risk-adjusted scenario weights $\tilde{p}_\omega$:

$$
\bar{Q}_s = \sum_{\omega=0}^{\Omega-1} \tilde{p}_\omega Q_s(\hat{e}_{s-1}, \hat{v}_{s-1}, \omega), \quad
\bar{\pi}_{\text{batt}, s-1} = \sum_{\omega=0}^{\Omega-1} \tilde{p}_\omega \pi_{\text{batt}, s-1}(\omega), \quad
\bar{\pi}_{\text{fluid}, s-1} = \sum_{\omega=0}^{\Omega-1} \tilde{p}_\omega \pi_{\text{fluid}, s-1}(\omega)
$$

$$
\alpha_{s-1} = \bar{Q}_s - \sum_{k=1}^{N_{\text{batt}}} \bar{\pi}_{\text{batt}, s-1, k} \left(\frac{\hat{e}_{s-1, k}}{S_{\text{base}}}\right) - \sum_{m=1}^{N_{\text{fluid}}} \bar{\pi}_{\text{fluid}, s-1, m} \, \hat{v}_{s-1, m}
$$

---

### 2.4 Risk-Averse Nested $\text{CVaR}_\alpha$ Re-Weighting

When `risk_measure_lambda` ($\lambda \in [0, 1]$) is greater than zero, SDDP replaces the risk-neutral expectation $\mathbb{E}_p[Z]$ at each stage boundary with the convex combination of expectation and Conditional Value-at-Risk ($\text{CVaR}_\alpha$) at tail probability $\alpha = \texttt{cvar\_alpha} \in (0, 1]$:

$$
\mathcal{R}_{\lambda, \alpha}(Z) = (1 - \lambda)\,\mathbb{E}_p[Z] + \lambda\,\text{CVaR}_\alpha(Z) = \max_{q \in \mathcal{U}_{\lambda, \alpha}(p)} \sum_{\omega=0}^{\Omega-1} q_\omega Z_\omega
$$

By sorting the scenario objective values in descending order $Z_{\sigma(0)} \ge Z_{\sigma(1)} \ge \dots \ge Z_{\sigma(\Omega-1)}$ (from highest cost to lowest cost), the maximizing CVaR distribution $q^{\text{CVaR}}$ assigns weight $p_{\sigma(j)} / \alpha$ to the worst scenarios until the cumulative probability reaches $\alpha$. The resulting risk-adjusted probability weight used to average $\bar{Q}_s$, $\bar{\pi}_{\text{batt}, s-1}$, and $\bar{\pi}_{\text{fluid}, s-1}$ is:

$$
\tilde{p}_\omega = (1 - \lambda)\,p_\omega + \lambda\,q_\omega^{\text{CVaR}}
$$

This formulation preserves 100% LP linearity in every stage while systematically increasing the marginal value of stored water and battery energy to hedge against high-cost dry/shortfall scenarios.

![](figures/sddp/sddp_fcf_and_marginal_values.png)

- **Panel A (Polyhedral Future Cost Function & Benders Cuts)**: Illustrates how the Stage-0 Future Cost Function $\mathcal{Q}_1(e_0, v_0)$ is constructed as the point-wise maximum (upper envelope) of the linear Benders cut hyperplanes accumulated across SDDP iterations. Under Risk-Averse $\text{CVaR}_\alpha$ ($\lambda = 0.6, \alpha = 0.25$), the envelope shifts upward and steepens at low reservoir levels because high-cost drought scenarios receive higher probability weight $\tilde{p}_\omega$.
- **Panel B (Marginal Water & Battery Value vs. Reservoir Storage)**: Shows the negative subgradient ($-\partial \mathcal{Q}_1 / \partial v_0$ and $-\partial \mathcal{Q}_1 / \partial e_0$) of the active supporting hyperplane as a function of reservoir volume $v_0$. When water is scarce ($v_0 < 1.8\,\text{hm}^3$), the marginal Water Value rises toward the thermal peaker/curtailment cost ($\sim 88\text{--}99\,\text{EUR/MWh}$), whereas at high reservoir levels ($v_0 > 2.3\,\text{hm}^3$) it drops to the base thermal replacement cost ($\sim 32\text{--}33\,\text{EUR/MWh}$). Risk aversion adds a positive precautionary valuation premium across intermediate and low storage states.

---

### 2.5 Markov-Chain Scenario Persistence (`transition_matrix`)

Hydrological inflows and multi-day weather regimes exhibit strong serial correlation (a dry week is more likely to be followed by another dry week than by a wet flood week). When a row-stochastic transition matrix $P \in \mathbb{R}^{\Omega \times \Omega}$ (`SddpOptions.transition_matrix`) is provided, where $P_{i, j} = \mathbb{P}(\omega_{s+1} = j \mid \omega_s = i)$:

1. **Forward Pass Sampling**: Given current stage scenario $\omega_{s-1} = i$, the next stage scenario $\omega_s$ is sampled according to row $P_{i, :}$.
2. **State-Conditional Benders Cuts**: In the backward pass at stage $s$, each parent scenario $i \in \{0, \dots, \Omega-1\}$ forms its own risk-adjusted probability distribution $\tilde{p}^{(i)} = \text{CVaR}_{\lambda, \alpha}(P_{i, :})$ over child scenarios $j \in \{0, \dots, \Omega-1\}$ and appends a scenario-conditional cut to $\mathcal{C}_{s-1, i}$ (`results.scenario_stage_cuts[i][s-1]`), while also updating the unconditional expected cut family $\mathcal{C}_{s-1}$.

---

### 2.6 End-of-Horizon Boundary Conditions, Cyclic Horizon & Cut Pruning

Without a terminal boundary condition at the final stage $S-1$ ($\mathcal{Q}_S \equiv 0$), a finite-horizon optimization will naturally draw reservoirs and batteries down to their minimum operating bounds at the last time step. VeraGrid provides two mechanisms in `SddpOptions` to prevent artificial end-of-horizon emptying:

1. **Explicit Terminal Salvage Values (`terminal_water_value`, `terminal_battery_value`)**:
   Injects a terminal hyperplane at stage $S-1$ that credits terminal storage above the initial reference level at user-specified marginal water values ($\text{LP units}/\text{m}^3$) and battery values ($\text{currency}/\text{MWh}$).
2. **Steady-State Cyclic Horizon (`cyclic_horizon=True`)**:
   Wraps the Stage-0 marginal storage subgradients around to the end of stage $S-1$, anchoring a terminal Benders cut at the initial storage state $(e_{\text{init}}, v_{\text{init}})$ together with a non-negativity floor $\theta_{S-1} \ge 0$. Any net storage depletion over the horizon below $(e_{\text{init}}, v_{\text{init}})$ is penalized at the learned Stage-0 marginal storage price.
3. **Dominated Benders Cut Pruning (`prune_cuts=True`, `max_cuts_per_stage`)**:
   Periodically evaluates all accumulated cuts at the visited trial states `(trial_battery_energy_mwh, trial_fluid_level_m3)` and retains only cuts that are active (within numerical tolerance) at one or more trial states, keeping stage LPs compact over long multi-iteration runs.

---

### 2.7 Coupling Learned SDDP Cuts into Short-Term OPF & Market Bid Curves

Once a medium- or long-term SDDP run has converged, its polyhedral Future Cost Function at any stage $s$ can be exported and injected directly into a high-resolution short-term `OptimalPowerFlowTimeSeriesDriver` run via `opf_options.sddp_cuts = sddp_results.export_cuts_for_stage(stage_idx=s)`. The short-term Linear OPF appends the auxiliary epigraph variable $\theta_{\text{FCF}}$ and the Benders cut hyperplanes to its terminal time step $T-1$, ensuring that short-term hourly or 15-minute dispatch values end-of-horizon water and battery storage identically to the long-term stochastic policy.

In addition, `sddp_results.to_bid_curves(stage_idx=s, n_blocks=...)` discretizes the Future Cost Function across storage blocks to produce piecewise-constant opportunity-cost market offer curves ($\text{currency}/\text{MWh}$) for both hydro reservoirs and batteries.

---

### 2.8 SDDP Forward-Backward Algorithm

```mermaid
flowchart TD
    INIT["1. Initialize Stage Partitioning, Initial Storage (e_0, v_0) & Terminal Salvage Cuts"] --> FW
    subgraph LOOP["Iterative Forward-Backward SDDP Loop"]
        FW["2. Forward Pass (Monte Carlo Simulation)\nSample K scenario paths (IID or Markov P)\nSolve Stage 0 .. S-1 forward using current cuts\nRecord trial states (e_s^m, v_s^m) & Upper Bound"]
        BW["3. Backward Pass (Benders Cut Generation)\nFor stage s = S-1 down to 1 and each trial state m:\nSolve all scenarios omega = 0 .. Omega-1\nCompute CVaR / Markov weights & append SddpCut to Stage s-1"]
        PR["4. Cyclic Wrap-Around & Dominated Cut Pruning\nOptionally wrap Stage-0 subgradients to Stage S-1\nand prune inactive cuts"]
        LB["5. Lower Bound & Convergence Check\nSolve Stage 0 across all scenarios with updated cuts\nEvaluate Lower Bound & check stopping tolerance"]
        FW --> BW --> PR --> LB
    end
    LB -->|"Not converged & it < max_iterations"| FW
    LB -->|"Converged"| EVAL["6. Final Policy Evaluation\nSimulate converged policy across all scenarios\nPopulate expected 2D, scenario 3D & bid curve results"]
```

---

## 3. VeraGrid Structures

### 3.1 Input Data Structures

SDDP builds directly on three standard `MultiCircuit` structures:

1. **Stochastic Scenarios (`grid.scenarios`)**:
   - Each scenario is a `StochasticScenario(name=..., probability=...)` object owned by `MultiCircuit`.
   - Scenario probabilities are automatically normalized by `SddpDriver` so that $\sum_{\omega} p_\omega = 1$.
2. **Scenario-Aware Device Profiles (`ProfileFloat` with shape `(nt, n_scenarios)`)**:
   - Every profile on any device (`Load.P_prof`, `Generator.P_prof`, `Generator.Cost_prof`, `FluidNode.inflow_prof`, `FluidNode.spillage_cost_prof`, etc.) holds one column per `StochasticScenario`.
   - During stage compilation, `compile_numerical_circuit_at(circuit=grid, t_idx=t, scn_idx=omega)` extracts column `omega` at time step `t`.
3. **Hydro & Battery Storage Devices**:
   - `FluidNode`: Hydro reservoir with `min_level` ($\text{hm}^3$), `max_level` ($\text{hm}^3$), `initial_level` ($\text{hm}^3$), `min_soc` ($\text{p.u.}$), `max_soc` ($\text{p.u.}$), `inflow` ($\text{m}^3/\text{s}$), `loss_factor` ($\text{p.u./h}$), and `spillage_cost` ($\text{currency}/(\text{m}^3/\text{s})$).
   - `FluidTurbine` / `FluidPump` / `FluidP2x`: Couples a `FluidNode` to an electrical `Generator`.
   - `FluidPath`: River channel or conduit linking an upstream `source` `FluidNode` to a downstream `target` `FluidNode`.
   - `Battery`: Electrical energy storage with `Enom` ($\text{MWh}$), `Pmin` ($\text{MW}$), `Pmax` ($\text{MW}$), `soc_0` ($\text{p.u.}$), `min_soc` ($\text{p.u.}$), `max_soc` ($\text{p.u.}$), `charge_efficiency` ($\text{p.u.}$), and `discharge_efficiency` ($\text{p.u.}$).

---

### 3.2 `SddpOptions`

`SddpOptions` (in `VeraGridEngine.Simulations.Sddp.sddp_options`) configures the stage partitioning, solver, sampling, convergence, boundary conditions, Markov transitions, cut pruning, and risk parameters:

| Property | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| `time_grouping` | `TimeGrouping` | `TimeGrouping.Daily` | Calendar stage partitioning (`Daily`, `Weekly`, `Monthly`, `Hourly`, or `NoGrouping` for 1 step per stage). |
| `stage_length` | `int` | `0` | Fixed number of time steps per stage. When `> 0`, overrides `time_grouping` and slices the horizon into blocks of `stage_length` steps. |
| `zonal_grouping` | `ZonalGrouping` | `ZonalGrouping.NoGrouping` | Network representation inside each stage (`NoGrouping` for full DC-OPF with branch limits, `All` for copper-plate balance). |
| `mip_solver` | `MIPSolvers` | `MIPSolvers.HIGHS` | Linear/MIP solver backend (`HIGHS`, `CBC`, `SCIP`, `GUROBI`, `CPLEX`, `XPRESS`, `COPT`). |
| `mip_framework` | `MIPFramework` | `MIPFramework.PuLP` | Optimization modeling interface. |
| `dispatch_mode` | `OpfDispatchMode` | `OpfDispatchMode.Normal` | Stage dispatch formulation mode. |
| `max_iterations` | `int` | `20` | Maximum number of forward-backward SDDP iterations. |
| `n_forward_samples` | `int` | `5` | Number of Monte Carlo forward paths sampled per iteration. |
| `convergence_tol` | `float` | `1e-3` | Relative convergence tolerance on lower-bound stabilization (and optimality gap when `n_scenarios == 1`). |
| `risk_measure_lambda` | `float` | `0.0` | Weight $\lambda \in [0, 1]$ blending Risk-Neutral expectation ($\lambda = 0$) and $\text{CVaR}_\alpha$ ($\lambda = 1$). |
| `cvar_alpha` | `float` | `0.15` | Tail probability quantile $\alpha \in (0, 1]$ for Conditional Value-at-Risk ($\text{CVaR}_\alpha$). |
| `discount_factor` | `float` | `1.0` | Per-stage discount factor $\gamma \in (0, 1]$. |
| `terminal_water_value` | `float \| Vec \| None` | `None` | Optional end-of-horizon salvage water value in `LP cost units / m3` applied at final stage $S-1$. |
| `terminal_battery_value` | `float \| Vec \| None` | `None` | Optional end-of-horizon salvage battery value in `currency / MWh` applied at final stage $S-1$. |
| `cyclic_horizon` | `bool` | `False` | When `True`, wraps Stage-0 storage subgradients around to the end of Stage $S-1$ to prevent end-of-horizon storage depletion. |
| `prune_cuts` | `bool` | `False` | When `True`, periodically prunes dominated (inactive) Benders cuts at visited trial states. |
| `max_cuts_per_stage` | `int` | `0` | Maximum cuts retained per stage when `prune_cuts=True` (`0` = keep all cuts active at trial points). |
| `transition_matrix` | `Mat \| None` | `None` | Optional row-stochastic Markov transition matrix $P \in \mathbb{R}^{\Omega \times \Omega}$ across scenarios. |
| `initial_cuts` | `List[List[SddpCut]] \| None` | `None` | Optional pre-existing Benders cuts per stage (`initial_cuts[s]`) used to warm-start SDDP from a previous run or JSON export. |
| `path_delay_steps` | `Dict[int, int] \| IntVec \| None` | `None` | Optional integer time-step river transport delay $\tau_{\text{delay}} \ge 0$ per `FluidPath` index for cascaded multi-reservoir hydro networks. |
| `random_seed` | `int` | `42` | Random seed for reproducible Monte Carlo scenario sampling. |
| `verbose` | `int` | `0` | Verbosity level (`> 0` prints iteration bounds). |
| `opf_options` | `OptimalPowerFlowOptions` | `None` | Embedded `OptimalPowerFlowOptions` instance for intra-stage OPF settings. |

---

### 3.3 `SddpCut`

Each Benders cut generated in the backward pass is stored as an `SddpCut` object (in `VeraGridEngine.Simulations.Sddp.sddp_cut`) and supports dictionary serialization via `to_dict()` and `SddpCut.from_dict(...)`:

| Attribute / Property | Type | Description |
| :--- | :--- | :--- |
| `stage_idx` | `int` | Stage index $s$ whose terminal state $(e_s, v_s)$ is constrained by this cut. |
| `iteration` | `int` | SDDP iteration index (0-based) that produced the cut (`-1` for terminal boundary cuts). |
| `trial_idx` | `int` | Forward trial sample index (0-based) around which the cut was linearized. |
| `sbase` | `float` | System base power $S_{\text{base}}$ in MVA. |
| `expected_lp_cost` | `float` | Risk-weighted expected stage-$s+1$ LP objective value $\bar{Q}_{s+1}$ at the trial state. |
| `lp_intercept` | `float` | Hyperplane constant intercept $\alpha_s$ in LP objective units. |
| `lp_pi_battery_pu` | `Vec` | Subgradient vector $\partial Q_{s+1} / \partial (e_s / S_{\text{base}})$ of shape `(n_batt,)`. |
| `lp_pi_fluid` | `Vec` | Subgradient vector $\partial Q_{s+1} / \partial v_s$ of shape `(n_fluid_node,)`. |
| `trial_battery_energy_mwh` | `Vec` | Forward trial battery stored energy vector $\hat{e}_s$ in $\text{MWh}$. |
| `trial_fluid_level_m3` | `Vec` | Forward trial reservoir volume vector $\hat{v}_s$ in $\text{m}^3$. |
| `water_values` | `Vec` | Marginal water value vector $-\pi_{\text{fluid}, s}$ in $\text{LP cost units}/\text{m}^3$. |
| `battery_values` | `Vec` | Marginal battery electricity value vector $-\pi_{\text{batt}, s}^{\text{pu}}$ in $\text{currency}/\text{MWh}$. |

---

### 3.4 `SddpResults` Registered Result Properties

<!-- BEGIN RESULTS REGISTERED PROPERTIES -->

## Registered Result Properties

### `SddpResults` registered properties

`SddpResults` inherits all chronological time-series arrays from `OptimalPowerFlowTimeSeriesResults` (holding the probability-weighted expected trajectory across scenarios) and registers the following SDDP-specific properties and multi-scenario arrays:

| Property | Type | Description |
| :--- | :--- | :--- |
| `lower_bounds` | `Vec` | SDDP Bellman lower bound history across iterations. |
| `upper_bounds` | `Vec` | SDDP simulated forward upper bound history across iterations. |
| `stage_water_values` | `Mat` | Expected stage-boundary water values of shape `(n_stages, n_fluid_node)` in `currency / m3` (LP cost units). |
| `stage_battery_values` | `Mat` | Expected stage-boundary battery energy values of shape `(n_stages, n_batt)` in `currency / MWh`. |
| `fluid_node_fluid_value` | `Mat` | Chronological expected water value per time step of shape `(nt, n_fluid_node)`. |
| `battery_energy_value` | `Mat` | Chronological expected battery energy value per time step of shape `(nt, n_batt)` in `currency / MWh`. |
| `fluid_node_current_level` | `Mat` | Chronological expected reservoir level of shape `(nt, n_fluid_node)` in `m3`. |
| `battery_energy` | `Mat` | Chronological expected battery stored energy of shape `(nt, n_batt)` in `MWh`. |
| `scenario_fluid_level` | `NDArray` | 3D scenario-resolved reservoir levels of shape `(nt, n_fluid_node, n_scenarios)` in `m3`. |
| `scenario_fluid_value` | `NDArray` | 3D scenario-resolved water values of shape `(nt, n_fluid_node, n_scenarios)`. |
| `scenario_battery_energy` | `NDArray` | 3D scenario-resolved battery energies of shape `(nt, n_batt, n_scenarios)` in `MWh`. |
| `scenario_battery_value` | `NDArray` | 3D scenario-resolved battery energy values of shape `(nt, n_batt, n_scenarios)` in `currency / MWh`. |
| `scenario_total_cost` | `Mat` | 2D scenario-resolved system operating cost per step of shape `(nt, n_scenarios)`. |
| `stage_cuts` | `List[List[SddpCut]]` | Learned Benders cuts per stage (`stage_cuts[s]` holds all cuts for the end of stage `s`). |
| `scenario_stage_cuts` | `List[List[List[SddpCut]]]` | Scenario-conditional Benders cuts (`scenario_stage_cuts[scn][s]`) when `transition_matrix` is active. |

<!-- END RESULTS REGISTERED PROPERTIES -->

#### Result Tables Available via `results.mdl(result_type)`

In addition to all standard `OptimalPowerFlowTimeSeriesResults` tables (`BusShadowPrices`, `GeneratorPower`, `BatteryPower`, `BatteryEnergy`, `FluidNodeCurrentLevel`, `FluidNodeFlowIn`, `FluidNodeFlowOut`, `FluidNodeSpillage`, etc.), `SddpResults` exposes:

- `ResultTypes.FluidNodeFluidValue`: Chronological water value per reservoir `(nt, n_fluid_node)`.
- `ResultTypes.BatteryEnergyValue`: Chronological battery electricity value per battery `(nt, n_batt)`.
- `ResultTypes.SddpStageWaterValue`: Stage-boundary water values `(n_stages, n_fluid_node)`.
- `ResultTypes.SddpStageBatteryValue`: Stage-boundary battery energy values `(n_stages, n_batt)`.
- `ResultTypes.SddpConvergence`: Iteration-by-iteration Lower Bound and Upper Bound convergence table `(n_iterations, 2)`.
- `ResultTypes.SddpBendersCuts`: Complete table of learned Benders cuts across all stages and iterations.
- `ResultTypes.SddpBidCurves`: Piecewise-constant opportunity-cost market bid curves across discretized storage blocks for every hydro reservoir and battery.
- `ResultTypes.SddpScenarioFluidLevelP10`, `P50`, `P90` and `Mean`: separate reservoir-level tables, each `(nt, n_fluid_node)`.
- `ResultTypes.SddpScenarioWaterValueP10`, `P50`, `P90` and `Mean`: separate water-value tables, each `(nt, n_fluid_node)`.
- `ResultTypes.SddpScenarioBatteryEnergyP10`, `P50`, `P90` and `Mean`: separate battery-energy tables, each `(nt, n_batt)`.

Each table uses asset names as its columns. The statistics are unweighted summaries of scenario columns, which in stochastic runs are conditional sample means; unvisited scenario-stage combinations remain zero. They are not probability-weighted path quantiles or confidence intervals. Each result computes its own array from the scenario data.

---

## 4. GUI Usage

Running a multi-stage Stochastic Dual Dynamic Programming (SDDP) study and inspecting the resulting Water Values, Battery Electricity Values, Benders Cuts, and Opportunity-Cost Market Bid Curves in the VeraGrid GUI follows a four-step workflow:

### 4.1 Step 1 — Configure Time Series, Scenarios, and Storage Assets

1. **Time Horizon and Stochastic Scenarios**:
   - Define the study time horizon (`time_profile`) and, for stochastic studies, add scenarios (`Dry`, `Normal`, `Wet`, etc.) along with their occurrence probabilities in the **Scenarios** manager.
   - Populate scenario-dependent profiles such as reservoir natural inflows (`FluidNode.inflow_prof`), renewable generation, and electrical load (`Load.P_prof`).
2. **Hydro Reservoirs and Battery Storage**:
   - In the **Fluid Nodes** table, set `min_level` ($\text{hm}^3$), `max_level` ($\text{hm}^3$), `initial_level` ($\text{hm}^3$), `min_soc`, `max_soc`, and `inflow` ($\text{m}^3/\text{s}$).
   - Connect each reservoir's `FluidTurbine` (and optional `FluidPump` / `FluidP2x`) to its corresponding electrical `Generator` and connect downstream river discharge paths via `FluidPath`.
   - In the **Batteries** table, verify `Enom` ($\text{MWh}$), `Pmin` ($\text{MW}$), `Pmax` ($\text{MW}$), `soc_0`, `min_soc`, `max_soc`, `charge_efficiency`, and `discharge_efficiency`.

---

### 4.2 Step 2 — Configure the Dedicated `Sddp` Settings Tab

Open the **Settings** top tab and select the **Sddp** sub-tab at the bottom bar (`Settings` $\rightarrow$ `Sddp`). All SDDP preferences are automatically persisted in `gui_config.json` across sessions and are grouped into three panels:

![](figures/sddp/sddp_gui_settings_tab.png)

- **Stage and solver settings**:
  - **Time grouping**: Selects the calendar stage partitioning (`Daily`, `Weekly`, `Monthly`, `Hourly`, or `NoGrouping` for single-step stages).
  - **Stage length (0=Auto)**: Overrides calendar grouping when `> 0` by slicing the horizon into fixed blocks of $L$ time steps per stage.
  - **Zone grouping**: Selects full nodal DC-OPF with branch flow limits (`No grouping`) or copper-plate balance (`All`).
  - **Dispatch mode**: Selects the intra-stage dispatch mode (`Normal`, `UnitCommitment`, `InterAreaRedispatch`, `GenerationExpansionPlanning`).
  - **Use SDDP cuts in OPF TS** and **OPF cut stage**: When checked, automatically injects the learned SDDP Benders cuts at the selected stage boundary into `OptimalPowerFlowOptions.sddp_cuts` whenever an OPF Time Series simulation is launched from the GUI.
  - **Export cuts (JSON)** and **Import cuts (JSON)**: Saves learned Benders cuts to a JSON file (`results.save_cuts_json(...)`) or loads a previously saved JSON cut file (`load_cuts_from_json(...)`) to warm-start SDDP (`SddpOptions.initial_cuts`) or couple into OPF Time Series.
  - **PAR(p) scenarios** and **Generate PAR(p) scenarios**: Fits a Periodic Autoregressive $\text{PAR}(p)$ model to the existing `FluidNode` inflow profiles, populates `grid.scenarios` and 2D `FluidNode.inflow_prof` trajectories, and calibrates the Markov regime transition matrix (`fit_and_generate_par_inflow_scenarios`).
  - Intra-stage linear/MIP solver settings (`MIP framework`, `MIP solver`, slack distribution, ramps, etc.) are shared with the `Opf` settings tab.
- **Algorithm and convergence**:
  - **Max iterations**: Maximum number of forward-backward SDDP iterations.
  - **Forward samples**: Number of Monte Carlo scenario paths sampled per forward pass.
  - **Convergence tol.**: Relative stopping tolerance ($10^{-k}$) on lower-bound stabilization.
  - **Discount factor ($\gamma$)**: Per-stage discount factor $\gamma \in (0, 1]$.
  - **Random seed**: Seed for reproducible Monte Carlo scenario sampling.
- **Risk, boundary and cut pruning**:
  - **Risk aversion ($\lambda$)** and **CVaR quantile ($\alpha$)**: Convex combination weight $\lambda \in [0, 1]$ and tail probability quantile $\alpha \in (0, 1]$ for coherent $(1-\lambda)\,\mathbb{E} + \lambda\,\text{CVaR}_\alpha$ risk-averse backward cuts.
  - **Terminal water value** and **Terminal battery value**: Explicit end-of-horizon salvage values ($\text{LP units}/\text{m}^3$ and $\text{currency}/\text{MWh}$) appended after the final stage.
  - **Max cuts/stage (0=All)**: Upper cap on retained Benders cuts per stage when pruning is enabled.
  - **Cyclic horizon**: Wraps Stage-0 storage subgradients around to the final stage to prevent artificial end-of-horizon storage emptying.
  - **Prune dominated cuts**: Periodically removes inactive Benders cuts across visited trial states.

---

### 4.3 Step 3 — Launch the SDDP Simulation

Trigger the SDDP driver using either:
- **Main Toolbar**: Click the **OPF** dropdown menu button (green optimal power flow icon) and choose **Stochastic Dual Dynamic Programming (SDDP)**, or
- **Top Menu Bar**: Select **Simulations** $\rightarrow$ **Optimal power flow** $\rightarrow$ **Stochastic Dual Dynamic Programming (SDDP)**.

During execution, the status bar displays iteration progress (`SDDP iteration k/N: solving backward Benders cuts...`) and updates the diagram colouring upon completion.

---

### 4.4 Step 4 — Inspect Water Values, Benders Cuts, and Bid Curves in the `Results` Tab

Switch to the **Results** top tab and expand **Stochastic Dual Dynamic Programming** in the left results tree:

1. **Reservoir Water Values & Battery Energy Values (`Fluid nodes` / `Batteries`)**:
   - Select **Fluid nodes** $\rightarrow$ **Fluid value** for the chronological marginal water value trajectory `(nt, n_fluid_node)` or **SDDP stage water value** for the stage-boundary water values `(n_stages, n_fluid_node)`.
   - Select **Batteries** $\rightarrow$ **Battery energy value** or **SDDP stage battery value** for the marginal value of stored battery energy in $\text{currency}/\text{MWh}$.

![](figures/sddp/sddp_gui_results_water_values.png)

2. **Learned Benders Cuts & Convergence (`Reports` $\rightarrow$ `SDDP Benders cuts` / `SDDP convergence`)**:
   - Select **Reports** $\rightarrow$ **SDDP Benders cuts** to inspect the full polyhedral Future Cost Function table (stage index, iteration, trial index, LP hyperplane intercept $\alpha_s$, expected future cost $\bar{Q}_{s+1}$, and per-reservoir / per-battery marginal slopes).
   - Select **Reports** $\rightarrow$ **SDDP convergence** to inspect or plot the iteration-by-iteration Bellman Lower Bound and Monte Carlo Upper Bound trajectories.

![](figures/sddp/sddp_gui_results_benders_cuts.png)

3. **Opportunity-Cost Market Bid Curves (`Reports` $\rightarrow$ `SDDP bid curves`)**:
   - Select **Reports** $\rightarrow$ **SDDP bid curves** to view the piecewise-constant opportunity-cost offer blocks discretized across storage levels (`Block`, `StorageFrom`, `StorageTo`, `StorageMidpoint`, `FutureCost Currency`, `MarginalValue Currency per MWh`, and `MarginalValue LP per Unit`).

![](figures/sddp/sddp_gui_results_bid_curves.png)

---

## 5. API Examples

### 5.1 Building a Hydrothermal + Battery Multi-Scenario Grid

The helper function below constructs a 2-bus hydrothermal and battery storage system with `FluidNode` reservoirs, a `FluidTurbine` coupled to a hydro `Generator`, a downstream `FluidPath`, a `Battery`, thermal generators, and scenario-dependent inflow and load profiles:

```python
import numpy as np
import pandas as pd
import VeraGridEngine.api as gce


def build_hydro_battery_grid(
    n_hours: int = 24,
    n_scenarios: int = 1,
) -> gce.MultiCircuit:
    grid = gce.MultiCircuit(name="Hydro_Battery_SDDP_System")

    dates = pd.date_range(start="2026-01-01 00:00:00", periods=n_hours, freq="1h")
    grid.time_profile = dates

    if n_scenarios == 3:
        grid.scenarios = [
            gce.StochasticScenario(name="Dry_HighLoad", probability=0.25),
            gce.StochasticScenario(name="Normal", probability=0.50),
            gce.StochasticScenario(name="Wet_LowLoad", probability=0.25),
        ]
    else:
        grid.scenarios = [gce.StochasticScenario(name="Base", probability=1.0)]

    bus_1 = gce.Bus(name="Bus_1_Hydro", Vnom=110.0)
    bus_2 = gce.Bus(name="Bus_2_Load", Vnom=110.0)
    grid.add_bus(bus_1)
    grid.add_bus(bus_2)
    grid.add_line(
        gce.Line(name="Line_1_2", bus_from=bus_1, bus_to=bus_2, r=0.005, x=0.05, rate=100.0)
    )

    gen_hydro = gce.Generator(name="Hydro_Turbine_Gen", P=0.0, Pmin=0.0, Pmax=50.0, Cost=0.0)
    gen_base = gce.Generator(name="Thermal_Base_Gen", P=20.0, Pmin=0.0, Pmax=35.0, Cost=35.0)
    gen_peaker = gce.Generator(name="Thermal_Peaker_Gen", P=10.0, Pmin=0.0, Pmax=80.0, Cost=95.0)
    grid.add_generator(bus=bus_1, api_obj=gen_hydro)
    grid.add_generator(bus=bus_1, api_obj=gen_base)
    grid.add_generator(bus=bus_2, api_obj=gen_peaker)

    battery = gce.Battery(
        name="Grid_Battery_1",
        P=0.0,
        Pmin=-25.0,
        Pmax=25.0,
        Cost=0.5,
        Enom=60.0,
        soc=0.50,
        min_soc=0.10,
        max_soc=0.95,
        charge_efficiency=0.95,
        discharge_efficiency=0.95,
    )
    grid.add_battery(bus=bus_2, api_obj=battery)

    upper_reservoir = gce.FluidNode(
        name="Upper_Reservoir",
        min_level=1.0,
        max_level=10.0,
        min_soc=0.10,
        max_soc=1.00,
        current_level=2.2,
        spillage_cost=500.0,
        inflow=12.0,
        loss_factor=0.0,
        bus=bus_1,
    )
    downstream_sink = gce.FluidNode(
        name="Downstream_River_Sink",
        min_level=0.0,
        max_level=50.0,
        min_soc=0.0,
        max_soc=1.0,
        current_level=5.0,
        spillage_cost=0.0,
        inflow=0.0,
        loss_factor=0.0,
    )
    grid.add_fluid_node(upper_reservoir)
    grid.add_fluid_node(downstream_sink)
    grid.add_fluid_path(
        gce.FluidPath(
            name="Tailrace_River_Path",
            source=upper_reservoir,
            target=downstream_sink,
            min_flow=0.0,
            max_flow=200.0,
            loss_factor=0.0,
        )
    )
    grid.add_fluid_turbine(
        upper_reservoir,
        gce.FluidTurbine(
            name="Hydro_Turbine_1",
            efficiency=0.90,
            max_flow_rate=45.0,
            plant=upper_reservoir,
            generator=gen_hydro,
        ),
    )

    load = gce.Load(name="City_Load", P=50.0, Q=10.0)
    grid.add_load(bus=bus_2, api_obj=load)

    grid.format_profiles(index=dates)
    grid.scenarios = grid.scenarios

    hours_vec = np.arange(n_hours, dtype=float)
    base_load_mw = (
        48.0
        + 18.0 * np.sin(2.0 * np.pi * (hours_vec - 6.0) / 24.0)
        + 12.0 * np.sin(4.0 * np.pi * (hours_vec - 4.0) / 24.0)
    )
    base_inflow_m3s = 12.0 + 4.0 * np.cos(2.0 * np.pi * hours_vec / 24.0)
    base_cost_profile = 32.0 + 3.0 * np.cos(2.0 * np.pi * hours_vec / 24.0) + 0.15 * hours_vec
    peaker_cost_profile = (
        90.0 + 15.0 * np.sin(2.0 * np.pi * (hours_vec - 7.0) / 24.0) + 0.25 * hours_vec
    )

    if n_scenarios == 3:
        load.P_prof.set(
            np.column_stack([1.10 * base_load_mw, 1.00 * base_load_mw, 0.90 * base_load_mw])
        )
        upper_reservoir.inflow_prof.set(
            np.column_stack([0.40 * base_inflow_m3s, 1.00 * base_inflow_m3s, 1.80 * base_inflow_m3s])
        )
        gen_base.Cost_prof.set(
            np.column_stack([base_cost_profile, base_cost_profile, base_cost_profile])
        )
        gen_peaker.Cost_prof.set(
            np.column_stack([peaker_cost_profile, peaker_cost_profile, peaker_cost_profile])
        )
    else:
        load.P_prof.set(base_load_mw)
        upper_reservoir.inflow_prof.set(base_inflow_m3s)
        gen_base.Cost_prof.set(base_cost_profile)
        gen_peaker.Cost_prof.set(peaker_cost_profile)

    return grid
```

---

### 5.2 Deterministic Multi-Stage Verification vs. Monolithic OPF

When `grid.scenarios` has a single deterministic scenario (`n_scenarios = 1`), multi-stage SDDP is mathematically equivalent to Benders stage decomposition of the full-horizon Linear OPF and converges to the exact same objective cost, terminal storage states, and marginal water/battery values:

```python
# Build a 24-hour 2-bus hydrothermal + battery system (1 deterministic scenario)
grid = build_hydro_battery_grid(n_hours=24, n_scenarios=1)

opf_options = gce.OptimalPowerFlowOptions(
    zonal_grouping=gce.ZonalGrouping.NoGrouping,
    time_grouping=gce.TimeGrouping.NoGrouping,
    mip_solver=gce.MIPSolvers.HIGHS,
)

# 1. Solve monolithic 24-hour Linear OPF Time Series
mono_drv = gce.OptimalPowerFlowTimeSeriesDriver(
    grid=grid,
    options=opf_options,
    scn_idx=0,
)
mono_drv.run()

# 2. Solve 4-stage SDDP (4 stages x 6 hours = 24 hours)
sddp_options = gce.SddpOptions(
    time_grouping=gce.TimeGrouping.NoGrouping,
    stage_length=6,
    max_iterations=25,
    n_forward_samples=1,
    convergence_tol=1e-5,
    discount_factor=1.0,
    risk_measure_lambda=0.0,
    opf_options=opf_options,
)
sddp_drv = gce.SddpDriver(grid=grid, options=sddp_options)
sddp_drv.run()

print("Final Lower Bound:", sddp_drv.results.lower_bounds[-1])
print("Final Upper Bound:", sddp_drv.results.upper_bounds[-1])
print("Stage-0 Water Value (Mono vs SDDP):",
      mono_drv.results.fluid_node_fluid_value[0, 0],
      sddp_drv.results.fluid_node_fluid_value[0, 0])
print("Stage-0 Battery Value (Mono vs SDDP):",
      mono_drv.results.battery_energy_value[0, 0],
      sddp_drv.results.battery_energy_value[0, 0])
```

![](figures/sddp/sddp_convergence_and_verification.png)

- **Panel A (Benders Lower & Upper Bound Convergence)**: Tracks the Bellman Lower Bound $\underline{z}^{(k)}$ and the simulated forward Upper Bound $\bar{z}^{(k)}$ across iterations. By iteration 5, the two bounds meet at the exact monolithic 24-hour OPF objective (`16,362.93 EUR`), converging to a relative optimality gap of $1.74 \times 10^{-16}$ at iteration 8.
- **Panel B (Combined Deliverable Storage Trajectory)**: Compares the total deliverable stored energy (hydro reservoir volume converted at the turbine factor of $1000\,\text{MWh}/\text{hm}^3$ plus battery SoC in $\text{MWh}$) between the monolithic 24-hour OPF and the 4-stage SDDP decomposition (`stage_length = 6` hours). The two trajectories overlap to machine precision ($\max |\Delta E_t| = 8.19 \times 10^{-12}\,\text{MWh}$), and Stage-0 Water Value and Battery Value match with zero error (`0.00e+00`).

---

### 5.3 Multi-Scenario Stochastic SDDP (Risk-Neutral vs. Risk-Averse $\text{CVaR}_\alpha$)

To compute Water Values and Battery Electricity Values under hydrological and load uncertainty (`Dry`, `Normal`, `Wet` scenarios):

```python
# Build a 24-hour 3-scenario (Dry / Normal / Wet) hydrothermal + battery system
grid = build_hydro_battery_grid(n_hours=24, n_scenarios=3)

opf_options = gce.OptimalPowerFlowOptions(
    zonal_grouping=gce.ZonalGrouping.NoGrouping,
    time_grouping=gce.TimeGrouping.NoGrouping,
    mip_solver=gce.MIPSolvers.HIGHS,
)

# Risk-Averse Nested CVaR SDDP (lambda = 0.6, alpha = 0.25)
ra_options = gce.SddpOptions(
    time_grouping=gce.TimeGrouping.NoGrouping,
    stage_length=6,
    max_iterations=30,
    n_forward_samples=6,
    convergence_tol=1e-3,
    discount_factor=1.0,
    risk_measure_lambda=0.6,
    cvar_alpha=0.25,
    opf_options=opf_options,
    random_seed=123,
)

ra_driver = gce.SddpDriver(grid=grid, options=ra_options)
ra_driver.run()

# Expected chronological trajectories (weighted by scenario probabilities)
print("Expected Water Values (LP/m3):\n", ra_driver.results.fluid_node_fluid_value)
print("Expected Battery Values (EUR/MWh):\n", ra_driver.results.battery_energy_value)

# Stage-boundary Water and Battery Values
print("Stage Water Values:\n", ra_driver.results.stage_water_values)
print("Stage Battery Values:\n", ra_driver.results.stage_battery_values)

# Scenario-specific 3D trajectories: shape (nt, n_device, n_scenarios)
dry_battery_values = ra_driver.results.scenario_battery_value[:, 0, 0]
wet_battery_values = ra_driver.results.scenario_battery_value[:, 0, 2]
```

![](figures/sddp/sddp_stochastic_scenarios_fan.png)

- **Panel A (Hydro Reservoir Volume Fan)**: Shows the 3D scenario trajectories (`results.scenario_fluid_level`) alongside the probability-weighted expected trajectory (`results.fluid_node_current_level`). In the `Dry + High Load` scenario, reservoir storage is drawn down more rapidly during peak hours and hits the minimum operating reserve ($1.0\,\text{hm}^3$) by hour 20, whereas `Wet + Low Load` preserves higher carryover storage.
- **Panel B (Battery Stored Energy Fan)**: Shows how the 100 MWh battery adapts to each scenario under the shared Benders cuts: in `Dry + High Load`, the battery charges aggressively during early morning hours to 50 MWh so it can discharge into the constrained evening peak; in `Wet + Low Load`, abundant late-stage hydro and solar allow the battery to recharge at near-zero marginal cost at the end of the horizon.
- **Panel C (Marginal Water & Battery Values)**: Compares the chronological marginal value of battery storage (`results.scenario_battery_value` and `results.battery_energy_value`) with the expected marginal Water Value (`results.fluid_node_fluid_value` converted to $\text{EUR/MWh}$). In the final stage, marginal storage value remains high ($\sim 36\,\text{EUR/MWh}$) in `Dry + High Load` and `Normal` scenarios, but drops to $0\,\text{EUR/MWh}$ in `Wet + Low Load` due to unpriced surplus inflow and solar energy.

---

### 5.4 Querying the Future Cost Function & Exporting Benders Cuts

Once `SddpDriver.run()` finishes, `SddpResults.evaluate_storage_values(...)` can be called to evaluate the piecewise-linear Future Cost Function $\mathcal{Q}_{s+1}(e_s, v_s)$ and obtain the active marginal Water Values and Battery Values at **any** hypothetical reservoir level or battery state of charge (e.g., to build opportunity-cost bid curves for Day-Ahead market clearing):

```python
import numpy as np
from VeraGridEngine.enumerations import ResultTypes

# Query Stage 0 Future Cost Function across candidate reservoir volumes (1.2 to 3.0 hm3)
sbase = float(grid.Sbase)
turbine_mwh_per_m3 = 1.0 / 3600.0

for level_hm3 in [1.20, 1.80, 2.20, 3.00]:
    future_lp_cost, wv_vec, bv_vec = ra_driver.results.evaluate_storage_values(
        stage_idx=0,
        battery_energy_mwh=np.array([30.0], dtype=float),
        fluid_level_m3=np.array([level_hm3 * 1e6, 5.0 * 1e6], dtype=float),
    )
    wv_eur_per_mwh = (float(wv_vec[0]) * sbase) / turbine_mwh_per_m3
    print(
        f"Reservoir = {level_hm3:4.2f} hm3 -> "
        f"Future Cost = {future_lp_cost * sbase:8.2f} EUR | "
        f"Water Value = {wv_eur_per_mwh:6.2f} EUR/MWh | "
        f"Battery Value = {bv_vec[0]:6.2f} EUR/MWh"
    )

# Export all learned Benders cuts as a pandas DataFrame
cuts_df = ra_driver.results.cuts_to_dataframe()
print(cuts_df.head())

# Or retrieve standard VeraGrid ResultsTable objects via mdl()
conv_table = ra_driver.results.mdl(ResultTypes.SddpConvergence)
wv_stage_table = ra_driver.results.mdl(ResultTypes.SddpStageWaterValue)
bv_stage_table = ra_driver.results.mdl(ResultTypes.SddpStageBatteryValue)
cuts_table = ra_driver.results.mdl(ResultTypes.SddpBendersCuts)
bid_table = ra_driver.results.mdl(ResultTypes.SddpBidCurves)
```

---

### 5.5 Coupled Short-Term OPF (`opf_options.sddp_cuts`), Markov Transitions, Cyclic Horizon & Market Bid Curves

The example below demonstrates four production workflows:
1. Calling the top-level convenience function `gce.sddp(grid, options=...)` with a Markov-chain transition matrix (`transition_matrix`), steady-state cyclic boundary conditions (`cyclic_horizon=True`), and dominated cut pruning (`prune_cuts=True`).
2. Exporting the learned Benders cuts at the end of Stage 1 (`sddp_res.export_cuts_for_stage(stage_idx=1)`) and injecting them into a short-term 12-hour `OptimalPowerFlowTimeSeriesDriver` via `opf_options.sddp_cuts`.
3. Generating discretized opportunity-cost market bid curves via `sddp_res.to_bid_curves(stage_idx=0, n_blocks=16)`.

```python
import numpy as np
import VeraGridEngine.api as gce

# 1. Solve 3-scenario SDDP with Markov persistence, Cyclic Horizon, and Cut Pruning
grid = build_hydro_battery_grid(n_hours=24, n_scenarios=3)

# Row-stochastic Markov transition matrix across (Dry, Normal, Wet)
transition_matrix = np.array(
    [
        [0.75, 0.20, 0.05],  # Dry -> (75% Dry, 20% Normal, 5% Wet)
        [0.20, 0.60, 0.20],  # Normal -> (20% Dry, 60% Normal, 20% Wet)
        [0.05, 0.20, 0.75],  # Wet -> (5% Dry, 20% Normal, 75% Wet)
    ],
    dtype=float,
)

sddp_options = gce.SddpOptions(
    time_grouping=gce.TimeGrouping.NoGrouping,
    stage_length=6,
    max_iterations=25,
    n_forward_samples=6,
    convergence_tol=1e-3,
    risk_measure_lambda=0.6,
    cvar_alpha=0.25,
    transition_matrix=transition_matrix,
    cyclic_horizon=True,
    prune_cuts=True,
    max_cuts_per_stage=20,
    random_seed=123,
)

sddp_res = gce.sddp(grid=grid, options=sddp_options)

# 2. Couple learned Stage-1 Benders cuts into a short-term 12-hour OPF run
short_term_opf_opts = gce.OptimalPowerFlowOptions(
    zonal_grouping=gce.ZonalGrouping.NoGrouping,
    time_grouping=gce.TimeGrouping.NoGrouping,
    mip_solver=gce.MIPSolvers.HIGHS,
    sddp_cuts=sddp_res.export_cuts_for_stage(stage_idx=1, scenario_idx=0),
    sddp_discount_factor=1.0,
)
short_term_drv = gce.OptimalPowerFlowTimeSeriesDriver(
    grid=grid,
    options=short_term_opf_opts,
    time_indices=np.arange(0, 12, dtype=int),
    scn_idx=0,
)
short_term_drv.run()

# 3. Export piecewise-constant opportunity-cost market bid curves
bid_curves_df = sddp_res.to_bid_curves(stage_idx=0, n_blocks=16)
print(bid_curves_df.head(10))
```

![](figures/sddp/sddp_terminal_cuts_and_bid_curves.png)

- **Panel A (Coupling SDDP Cuts into Short-Term OPF & Cyclic Horizon)**: Compares four storage trajectories:
  - A **12-hour Myopic OPF without SDDP Cuts** (orange dotted) sees zero value beyond hour 11 and prematurely depletes deliverable storage down to the minimum operating reserve ($283\,\text{MWh}$).
  - A **12-hour Short-Term OPF coupled with SDDP Stage-1 Cuts** (`opf_options.sddp_cuts`, magenta circles) reproduces the exact first 12 hours of the **24-hour SDDP Finite Horizon** trajectory (blue dashed), preserving $528\,\text{MWh}$ at hour 11 to cover evening peak load.
  - Enabling **Steady-State Cyclic Horizon (`cyclic_horizon=True`)** (green solid) wraps Stage-0 marginal storage values around to Stage $S-1$, preventing end-of-day storage drawdown and restoring end-of-day deliverable storage to $\sim 636\,\text{MWh}$.
- **Panel B (Exported Market Bid Curves via `results.to_bid_curves`)**: Displays the staircase opportunity-cost bid curves ($\text{EUR/MWh}$) across 16 discretized reservoir volume blocks $v_0 \in [1.0, 3.6]\,\text{hm}^3$. Under the **IID Finite Horizon** policy (blue dash-dot), marginal opportunity cost steps down from $98.9\,\text{EUR/MWh}$ at low storage through $68.0\,\text{EUR/MWh}$ and $54.8\,\text{EUR/MWh}$ down to $33.4\,\text{EUR/MWh}$ at high storage. Under **Markov Persistence + Cyclic Horizon** (green solid), multi-stage drought persistence and end-of-day replenish requirements keep the hydro opportunity-cost bid curve elevated between $84.9\,\text{EUR/MWh}$ and $94.8\,\text{EUR/MWh}$.

---

### 5.6 `PAR(p)` Hydro Inflow Generator, River Transport Delay, JSON Cut Persistence & Scenario Quantile Fans

The example below demonstrates:
1. Fitting a Periodic Autoregressive $\text{PAR}(2)$ model to baseline reservoir inflows via `gce.fit_and_generate_par_inflow_scenarios(...)` to automatically populate `grid.scenarios`, 2D `FluidNode.inflow_prof`, and a row-stochastic Markov regime transition matrix.
2. Modeling cascaded river transport travel time (`path_delay_steps={0: 2}`) between upstream and downstream `FluidNode` reservoirs.
3. Saving learned Benders cuts to JSON (`sddp_res.save_cuts_json(...)`), loading them back (`gce.load_cuts_from_json(...)`), and warm-starting a subsequent SDDP run (`initial_cuts=loaded_cuts`).
4. Querying separate scenario statistic tables (`P10`, `P50`, `P90`, `Mean`) for fluid levels, water values and battery energy.

```python
import VeraGridEngine.api as gce

# 1. Start from a 1-scenario grid and generate 3 PAR(2) inflow scenarios + Markov matrix
grid = build_hydro_battery_grid(n_hours=24, n_scenarios=1)
transition_matrix = gce.fit_and_generate_par_inflow_scenarios(
    grid=grid,
    n_scenarios=3,
    ar_order=2,
    period=6,
    cv=0.30,
    persistence=0.65,
    random_seed=99,
)

# 2. Solve SDDP with a 2-step river travel time delay on FluidPath 0
opts = gce.SddpOptions(
    time_grouping=gce.TimeGrouping.NoGrouping,
    stage_length=6,
    max_iterations=15,
    n_forward_samples=4,
    transition_matrix=transition_matrix,
    path_delay_steps={0: 2},
    random_seed=99,
)
sddp_res = gce.sddp(grid=grid, options=opts)

# 3. Export cuts to JSON and warm-start a new SDDP run
sddp_res.save_cuts_json("sddp_benders_cuts.json")
loaded_cuts = gce.load_cuts_from_json("sddp_benders_cuts.json")

warm_opts = gce.SddpOptions(
    time_grouping=gce.TimeGrouping.NoGrouping,
    stage_length=6,
    max_iterations=5,
    n_forward_samples=4,
    transition_matrix=transition_matrix,
    path_delay_steps={0: 2},
    initial_cuts=loaded_cuts,
    random_seed=99,
)
warm_res = gce.sddp(grid=grid, options=warm_opts)

# 4. Extract separate statistics, with one column per asset
level_p50 = warm_res.mdl(gce.ResultTypes.SddpScenarioFluidLevelP50)
water_value_p90 = warm_res.mdl(gce.ResultTypes.SddpScenarioWaterValueP90)
battery_mean = warm_res.mdl(gce.ResultTypes.SddpScenarioBatteryEnergyMean)
```
