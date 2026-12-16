# 🕸️ Procedural Grid Expansion

## 0. Zero-to-Hero Guide: Procedural Grid Expansion

This section takes you from the limitations of fixed-candidate Transmission Network Expansion Planning (TNEP) to designing and applying optimal network topologies directly on VeraGrid's **Map Widget**.

### 0.1 Conceptual & Mathematical Foundations

#### Level 1 — Why Fixed-Candidate TNEP Gets Trapped
Classical Transmission Network Expansion Planning (TNEP) optimizers require the engineer to supply a pre-defined list of candidate corridors. If a better routing option—such as branching from an intermediate junction rather than running parallel point-to-point cables—is missing from that candidate list, even a global optimizer is trapped in a suboptimal topology. Procedural Grid Expansion removes this rigidity by generating candidate topologies automatically from spatial substation coordinates.

#### Level 2 — Coupled Topology Design & Template Allocation
VeraGrid decomposes expansion planning into two coupled subproblems that can be solved together or independently:
- **Topology Design (Steiner Tree + VSA)**: Given $N$ substations to interconnect, a **Steiner Tree** introduces auxiliary junction nodes (*Steiner Points*) and constructs a Minimum Spanning Tree ($N - 1$ edges plus Steiner edges) that minimizes total cable length:

$$
\min_{\mathcal{S},\, \mathcal{T}} \sum_{(u, v) \in \mathcal{T}(\mathcal{V} \cup \mathcal{S})} \ell(u, v)
$$

  Optimal Steiner Point coordinates $\mathcal{S}$ are found using the **Vortex Search Algorithm (VSA)**, a nature-inspired metaheuristic that iteratively shrinks search circles around promising regions.
- **Template Allocation (NSGA3)**: Once the topology is proposed (or fixed by the user), **NSGA3** assigns discrete catalogue equipment (`Line` or `Transformer2W` templates) to each edge while respecting nominal voltage compatibility (for example, only allocating catalogue transformers whose high and low rated voltages match the connected buses).

#### Level 3 — VeraGrid Implementation on the Map Widget
Procedural Grid Expansion is integrated directly into VeraGrid's **Map Widget** and equipment catalogue:
1. It uses the existing grid's nominal voltage levels and catalogue templates as the source database.
2. It auto-selects the nearest existing **Connection substations candidates** when you click **Get candidates**.
3. It lets you **Preview** the Steiner/spanning topology on the map before committing it with **Apply**, which adds the new branches and buses to both the **Map Widget** and the circuit diagram—and prompts you to register the expansion as an **Investment** for [Investment Optimization](investment_optimization.md).

#### Level 4 — Pitfalls & Edge Cases
- **Unsupported New Voltage Levels**: If a planned substation uses a nominal voltage that does not already exist in the grid, VeraGrid raises a warning because the Steiner Tree method draws from existing grid infrastructure and catalogue templates.
- **Forgetting to Focus the Map Widget**: You must click the **Map Widget** on the right-hand panel before clicking the **Procedural Grid Expansion** button.
- **Missing Catalogue Templates**: Ensure your grid catalogue contains valid line/transformer templates matching the planned substation voltage levels before running template allocation.

---

### 0.2 Step-by-Step Practical Guide

#### Prerequisites Checklist
1. A grid model that has an associated **Map Widget** with geographic substation coordinates.
2. Equipment catalogue entries (lines and transformers) covering the nominal voltage levels of the planned expansion.
3. Planned substations created using nominal voltage levels that already exist in the current grid.

#### Path A — GUI Workflow (Map Widget)
1. **Open the Grid**: Load a georeferenced network model (for example, the New York transmission grid) with an active **Map Widget**.
2. **Place Planned Substations**: Add the planned substations on the map, ensuring their nominal voltage levels already exist in the grid.
3. **Select Target Substations**: Select the planned substations you want to connect to the existing network.
4. **Open Procedural Grid Expansion**: Click on the **Map Widget** in the right-hand panel, then click the **Procedural Grid Expansion** button.
5. **Pick Connection Candidates**: Set the number of candidate connection substations and click **Get candidates**; the closest existing substations populate the **Connection substations candidates** box automatically.
6. **Preview & Apply**: Choose your planning method, click **Preview** to inspect the proposed Steiner/MST topology, and click **Apply** to write the expansion to the database, **Map Widget**, and circuit diagram.
7. **Register as Investment (Optional)**: Accept the pop-up prompt to save the expansion as an investment for downstream **Investment Evaluation**.

#### Path B — Downstream Python Check (Inspecting & Solving the Expanded Grid)
After applying the expansion in the GUI and saving the `.veragrid` file (with optional investment groups), you can verify the expanded network and run power flow in Python:

```python
import VeraGridEngine.api as gce

# 1. Load the expanded .veragrid model saved from the Map Widget workflow
grid = gce.open_file("expanded_grid.veragrid")

# 2. Inspect newly added substations, buses, and branches
print("Substations:", len(grid.substations))
print("Buses:", len(grid.buses))
print("Lines:", len(grid.lines))
print("Investment groups:", len(grid.investments_groups))

# 3. Verify electrical feasibility of the expanded topology
pf_res = gce.power_flow(grid)
print("Converged:", pf_res.converged, "| Error:", pf_res.error)
```

#### Interpreting Results
| Output / Visual Cue | Meaning | Next Step |
| :--- | :--- | :--- |
| **Preview lines & Steiner Points on Map** | Proposed minimum-length topology connecting planned and candidate substations | Adjust candidate count or method if corridors cross restricted areas, then click **Apply**. |
| **Updated Circuit Diagram (right panel)** | New buses and branches added automatically to the schematic | Inspect branch parameters and assigned catalogue templates. |
| **Investment Pop-Up** | Allows grouping the new assets into an `InvestmentsGroup` | Proceed to [Investment Optimization](investment_optimization.md) to evaluate CAPEX vs. operational savings. |

---

## Introduction
Transmission Network Expansion Planning (TNEP) represents a complex optimization problem requiring 
the simultaneous integration of interdependent technical and economic variables. Neglecting these 
factors results in suboptimal network designs characterized by excessive costs, operational 
inefficiencies, and reduced system security.

The literature identifies optimization techniques like Genetic Algorithms to isolate high performing 
solutions through population based evolution. However, these methodologies are typically constrained 
by the requirement for a fixed network topology.

The Procedural Grid Expansion feature overcomes the topological rigidity of traditional optimization 
which in turn minimizes the risk of local optima entrapment and enables a flexible evaluation of 
transmission expansion alternatives.

## Methodology
There are many ways to approach and solve a TNEP problem, and the best candidate depends on the 
problem conditions. That is why the procedural grid expansion feature offers a range of methods 
the user can choose from.

Since the Transmission Expansion Planning problem can be broken down into two subproblems - topology 
design and template allocation - the user can choose to solve one or both problems simultaneously. 
This could be useful in a case where the topology has already been decided and only the selection of 
templates is to be decided.

### Topology design methods

**Steiner Tree:** Steiner trees are graphs with N-1 edges that leverage auxiliary nodes called 
Steiner Points to minimize overall cable length. Once the nodes to be connected are known, a Minimum 
Spanning Tree algorithm finds the length-minimizing edge combination. The algorithm used to find optimal 
Steiner Point connections is the Vortex Search Algorithm (VSA), a nature-inspired method that mimics 
the behavior of vortices in fluid dynamics. More details can be found in the source paper 
[Sustainable Metaheuristic-Based Planning of Rural Medium-Voltage Grids: A Comparative Study of Spanning and Steiner Tree Topologies for Cost-Efficient Electrification](https://www.mdpi.com/2071-1050/17/18/8145).

### Template allocation methods

**NSGA3:** Genetic Algorithms perform remarkably well for optimization problems with discrete 
decision variables, particularly once the topology is fixed. In this context, the catalogue 
elements are defined by the topology, and the options are limited by the catalogue. For example, 
if two buses have different nominal voltages, the algorithm will only try to allocate transformers 
from the catalogue that have the same high and low rated voltages. More details can be found 
in [Investment Optimization](investment_optimization.md).

## User guide

To expand your network using VeraGrid, follow the steps below. This example was made using the New York transmission grid:

**Step 1:** Open a grid model that has a Map widget associated with it.

![Procedural grid screenshot](figures/Procedural_grid/Screenshot_1.png)

**Step 2:** Add the substations that are planned for construction in the map.

![Procedural grid screenshot](figures/Procedural_grid/Screenshot_2_1.png)

⚠️ WARNING - If the added substations have a voltage level that does not exist in the current grid, the following message will pop up.

![Procedural grid screenshot](figures/Procedural_grid/Screenshot_2_2.png)

This is done because the Steiner Tree method uses the existing grid infrastructure as the source database to expand the network. Indeed, it is unusual to consider new voltage levels in the grid.

**Step 3:** Select the substations you want to connect with the rest of the network.

![Procedural grid screenshot](figures/Procedural_grid/Screenshot_3.png)

**Step 4:** Click on the Procedural Grid Expansion button. Do not forget to click on the Map Widget on the right hand side panel before!

![Procedural grid screenshot](figures/Procedural_grid/Screenshot_4.png)

**Step 5:** Select the amount of candidate substations to connect the planned to be constructed substations and click on Get candidates. The closest ones will be chosen automatically and will appear on the Connection substations candidates box.

![Procedural grid screenshot](figures/Procedural_grid/Screenshot_5.png)

**Step 6:** Select the method that adapts best to the planning process you follow and click on Preview to observe the topology.

![Procedural grid screenshot](figures/Procedural_grid/Screenshot_6.png)

**Step 7:** If you are satisfied with the preview, click on Apply to add the expansion to the database and the Map widget.

A pop-up window will appear to add the grid expansion as an investment. This could be useful to run an Investment Evaluation later.

![Investment prompt](figures/Procedural_grid/Screenshot_7_1.png)


You can visualize the expanded grid in the Map widget view.

![Procedural grid screenshot](figures/Procedural_grid/Screenshot_7_2.png)

You can also inspect the circuit diagram of the expansion that has been automatically added on the right panel.

![Procedural grid screenshot](figures/Procedural_grid/Screenshot_7_3.png)
