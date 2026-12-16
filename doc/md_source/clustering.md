# 🎳 Clustering

## Settings

Open **Settings** and select the corresponding page:

**Clustering**

![Clustering settings](figures/settings/vg-setting-clustering.png)

**Node Grouping**

![Node Grouping settings](figures/settings/vg-setting-node-grouping.png)


In VeraGrid you can perform a clustering simulation.
This will create a ClusteringResults object that we can "recycle" 
to run other time series simulations.



For instance, if we have a yearly (8760h) profile,
and we run a 400h cluster, then when running a
time series power flow with clustering, you will only
simulate 400 time steps, and then the results will be expanded
to 8760 time stamps afterward using the clustering information.

The clustering activation button is next to the clustering 
run button in the simulations buttons ribbon or the simulations menu.

---

## 0. Zero-to-Hero Guide: Clustering

This section shows how to compress long time-series simulations (such as 8,760 hourly steps) into a small set of representative operating points using k-means clustering and expand the results back to the full horizon.

### 0.1 Conceptual & Mathematical Foundations

#### Level 1 — Why Full-Year Time-Series Simulation Needs Compression
Simulating 8,760 hourly snapshots of a large transmission or distribution grid can be computationally expensive. Yet many hours share nearly identical demand and renewable generation patterns. If you can identify a smaller set of $K \ll T$ representative hours (for example, $K = 200$ or $K = 400$), simulate only those $K$ snapshots, and weight them by how often similar hours occur, you recover the statistical behavior of the full year at a fraction of the runtime.

#### Level 2 — Core Clustering & Snap-to-Original Formulation
In power system operation, dispatchable generators react to the *a-priori* non-dispatchable injections (loads and non-manageable renewable generation). VeraGrid forms a data matrix $X \in \mathbb{R}^{T \times D}$ whose $T$ rows are time steps and whose $D$ columns are load and non-dispatchable generator profiles:

1. **k-Means Clustering**: Partition the $T$ rows of $X$ into $K$ clusters with mathematical centroids $\{\mu_1, \dots, \mu_K\}$.
2. **Snapping Centroids to Real Snapshots**: A raw centroid $\mu_k$ is a synthetic average that never occurred in the original dataset. To keep every simulated snapshot physically real and intuitive, VeraGrid snaps each $\mu_k$ to its closest actual time step $t_k^* = \arg\min_{t} \| X_{t, :} - \mu_k \|_2$.
3. **Probability Weighting & Expansion**: Each representative index $t_k^*$ receives a weight $p_k$ (`sampled_probabilities`) proportional to its cluster size, and `original_sample_idx` maps every original time step $t \in \{0, \dots, T-1\}$ back to its assigned representative index for full-horizon result reconstruction.

#### Level 3 — VeraGrid Implementation: `ClusteringDriver` & `ClusteringResults`
VeraGrid decouples clustering from downstream solvers so one clustering pass can be recycled across multiple studies:
- **`ClusteringDriver(grid=grid, options=ClusteringAnalysisOptions(n_points=K))`** computes `ClusteringResults` containing `time_indices` (`IntVec`), `sampled_probabilities` (`Vec`), and `original_sample_idx` (`IntVec`).
- **Driver Integration**: Passing `clustering_results=cl_drv.results` into `PowerFlowTimeSeriesDriver` instructs the solver to simulate only the `K` indices in `time_indices` and automatically expand the resulting `PowerFlowTimeSeriesResults` back to all $T$ time steps.

#### Level 4 — Pitfalls & Edge Cases
- **Choosing Too Few Clusters ($K$)**: Very small `n_points` can miss rare peak-load or high-renewable extreme hours, distorting tail quantiles of voltages and branch loadings.
- **Inter-Temporal Storage Coupling**: Snapshot clustering treats time steps as independent operating points; if your study depends on chronological reservoir or battery state-of-charge trajectories, use chronological time-series OPF or `SddpDriver` instead.
- **Missing Time Profiles**: Clustering requires `grid` to have time-series profiles populated before running `ClusteringDriver`.

---

### 0.2 Step-by-Step Practical Guide

#### Prerequisites Checklist
1. A `MultiCircuit` with populated time-series profiles (for example, `IEEE39_1W.veragrid` or an 8,760-hour yearly model).
2. A target cluster count `n_points` (e.g., `200` for weekly/quick screening or `400` for annual studies).

#### Path A — GUI Workflow
1. **Load a Grid with Time-Series Profiles**: Open your `.veragrid` model in VeraGrid.
2. **Run Clustering**: Click the **Clustering** run button in the simulations ribbon or simulations menu to compute `ClusteringResults`.
3. **Activate Clustering for Time Series**: Toggle the **clustering activation button** (located right next to the clustering run button in the simulations ribbon or simulations menu).
4. **Run Time-Series Power Flow**: Launch **Power Flow Time Series**; VeraGrid simulates only the clustered time indices and expands the results back to the full timeline automatically.

#### Path B — Python API Workflow
Compute 200 representative time steps with `ClusteringDriver` and recycle them in `PowerFlowTimeSeriesDriver`:

```python
import VeraGridEngine as vg

# 1. Load a grid with time-series profiles
grid = vg.open_file("IEEE39_1W.veragrid")

# 2. Configure and run clustering analysis
cl_options = vg.ClusteringAnalysisOptions(n_points=200)
cl_drv = vg.ClusteringDriver(grid=grid, options=cl_options)
cl_drv.run()

# Inspect selected representative time indices and probabilities
cl_res = cl_drv.results
print("Selected steps:", len(cl_res.time_indices))
print("Sum of probabilities:", cl_res.sampled_probabilities.sum())

# 3. Run a clustered time-series power flow (auto-expands to full horizon)
pf_options = vg.PowerFlowOptions()
pf_ts_driver = vg.PowerFlowTimeSeriesDriver(
    grid=grid,
    options=pf_options,
    clustering_results=cl_res,
)
pf_ts_driver.run()

pf_res: vg.PowerFlowTimeSeriesResults = pf_ts_driver.results
print("Expanded bus voltage shape:", pf_res.voltage.shape)
```

#### Interpreting Results
| Property / Output | Meaning | What to Verify |
| :--- | :--- | :--- |
| `cl_res.time_indices` | Indices of the $K$ representative real snapshots | Length equals `n_points` (or fewer if duplicate centroids snap to the same step). |
| `cl_res.sampled_probabilities` | Probability weight of each representative snapshot | Sums to `1.0`; used to weight statistical CDFs. |
| `cl_res.original_sample_idx` | Mapping from each original time step $t$ to its cluster sample | Lets `PowerFlowTimeSeriesDriver` expand `K` simulated steps back to all $T$ steps. |

---

<!-- BEGIN RESULTS REGISTERED PROPERTIES -->

## Registered Result Properties

### `ClusteringResults` registered properties

The clustering result stores the representative time-step selection used by time-series reductions.

| Property | Type | Description |
|----------|------|-------------|
| `time_indices` | `IntVec` | Time indices represented by the result object. |
| `sampled_probabilities` | `Vec` | Probability assigned to each sampled or clustered time step. |
| `original_sample_idx` | `IntVec` | Map from expanded time steps to the selected clustered samples. |
<!-- END RESULTS REGISTERED PROPERTIES -->

## API

The following is an example of how to use the clustering in
conjunction with a time series simulation programmatically.

```python
import VeraGridEngine as vg

# import some grid with time series
grid = vg.open_file("IEEE39_1W.veragrid")

# run a clustering analysis
cl_options = vg.ClusteringAnalysisOptions(n_points=200)
cl_drv = vg.ClusteringDriver(grid=grid, options=cl_options)
cl_drv.run()

# run a time series simulation, using the clustering information
pf_options =vg.PowerFlowOptions()
pf_ts_driver = vg.PowerFlowTimeSeriesDriver(
    grid=grid,
    options=pf_options,
    clustering_results=cl_drv.results
)

pf_ts_driver.run()

pf_res: vg.PowerFlowTimeSeriesResults = pf_ts_driver.results
```

Observe that by passing the `clustering_results` argument
to the driver, it will automatically run the time steps
given by the clustering and expand the results after the simulation.

Cool, right?


## Theory

Either in power systems markets, or centralized dispatch,
the "dispatcheable" generation reacts to the non-dispatcheable
injections (Load + non-manageable renewable generation)
Hence, we can assemble a matrix of profiles with T time steps and 
Load + non-dispatcheable generators as columns. This data
represents the behaviour of the grid, since any later dispatch would be
just a reaction to the a-priori data.

Running a simple k-means clustering over this matrix, we can
readily obtain the cluster centers. The cluster center are new
points that did not exist in the original data matrix. 
It would be mathematically correct, to simulate the cluster centers
and report back those results. However, less technified users would freak out.

So, in order for people not to lose their marbles, we adapt the cluster
centers to the closest original data point. In this fashion we can
find which indices of the original time series, represent better the
mathematical cluster centers. From that, we compute the probability
of each original time step for later expansion of simulated results with the
adapted cluster centers.  

This has proven to work well enough in practice, yielding similar 
cumulative density functions as the probabilistic power flow 
(in the case of power flow with clustering)

![powerflow_clustering_vs_stochastic.png](figures/powerflow_clustering_vs_stochastic.png)![](figures/)
