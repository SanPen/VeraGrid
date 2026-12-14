# 🔎 Grid analysis

VeraGrid includes a grid analysis dashboard that combines structural checks, issue grouping,
safe auto-fixes, and sigma stability information in one place.

---

## 0. Zero-to-Hero Guide: Auditing & Repairing Models with Grid Analysis

This section takes you from understanding why power-flow models fail silently or diverge to using VeraGrid's **Data analysis dashboard**, health scoring, sigma stability margin, and **Fix safe issues** workflow to prepare clean, solvable grids.

### 0.1 Conceptual & Architectural Foundations

#### Level 1 — Why Model Auditing Must Precede Simulation
Imported or hand-edited power-system models frequently contain subtle data defects—out-of-range impedances, negative limits where disallowed, inverted min/max bounds, transformer virtual tap mismatches, or electrically weak buses. Running a power flow or OPF directly on an unvalidated grid often leads to mysterious non-convergence or physically meaningless dispatch results.

#### Level 2 — Core Architecture: Severity Classes, Grouping & Health Score
VeraGrid's grid analysis dashboard audits the active `MultiCircuit` and organizes diagnostics into a structured health model:
- **Four severity classes**: `Error`, `Warning`, `Information`, and `Divergence`, with `critical = errors + divergences`.
- **Three-way grouping**: Findings are grouped by **severity**, **message**, and **object type**, exposing systemic data issues (such as a batch of misconfigured lines or transformers) instead of forcing element-by-element debugging.
- **Asset-normalized scoring**: Findings are converted into an `issue_score` (`0–100`) and optionally blended with a `sigma_score` (`0–100`) into an `overall_score` and letter grade (`A` for `>= 90` down to `F` for `< 60`).

#### Level 3 — How VeraGrid Implements Scoring, Sigma & Safe Auto-Fixes
- **Weighted penalty & size scaling**: VeraGrid computes:

$$
\text{penalty} = 12.0 \cdot \text{errors} + 4.0 \cdot \text{warnings} + 0.1 \cdot \text{information} + 16.0 \cdot \text{divergences}
$$

  and normalizes by $\text{asset\_scale} = \max(3.0, \sqrt{\text{asset\_count}} \times 1.8)$ across buses, lines, two-winding transformers, windings, loads, generators, batteries, static generators, and shunts, so large grids are not unfairly penalized:

$$
\text{issue\_score} = \text{clamp}\!\left(100.0 - \frac{\text{penalty}}{\text{asset\_scale}} \times 10.0,\; 0.0,\; 100.0\right)
$$

- **Sigma stability integration**: When sigma analysis is available, VeraGrid computes `normalized_margin = ((0.65 * min_distance) + (0.35 * mean_distance)) / 0.25`, clamps `sigma_score = clamp(normalized_margin * 100.0, 0.0, 100.0)` (subtracting `20` points if sigma does not converge), and blends `overall_score = round(0.75 * issue_score + 0.25 * sigma_score)` (or `round(issue_score)` when sigma is unavailable). Grades map to `A` (`>= 90`), `B` (`>= 80`), `C` (`>= 70`), `D` (`>= 60`), and `F` (`< 60`).
- **Deterministic repairs (`Fix safe issues`)**: Auto-fixable findings—clamping out-of-range values, correcting disallowed negatives, fixing inverted ranges, and correcting transformer virtual tap assignments—are repaired deterministically and the score is recomputed immediately.

#### Level 4 — Common Pitfalls & Best Practices
- **Ignoring `Divergence` findings**: Even a single `Divergence` carries a `16.0` penalty weight and counts toward `critical` findings; resolve critical items before trusting downstream OPF or contingency studies.
- **Assuming `Fix safe issues` fixes everything**: `Fix safe issues` only touches findings marked as safe deterministic repairs; missing topology connections, islanded buses, or severe reactive power deficits still require engineering review.
- **Skipping time-series checks**: Use the dashboard's assessment controls when you also want time-series profiles analyzed or corrected, not just the snapshot.

---

### 0.2 Step-by-Step Practical Guide

#### Step 1 — Prerequisites Checklist
1. Load or build your `MultiCircuit` in VeraGrid.
2. Ensure base grid parameters (`Base power`, `Base frequency`) are set as intended in **Settings** $\rightarrow$ **Base settings**.
3. If you want sigma stability margins included in `overall_score`, ensure the grid has a valid slack/reference bus so sigma analysis can run.

#### Step 2 — Path A: Auditing & Repairing in the VeraGrid GUI
1. **Open the Data analysis dashboard**: Review the executive overview (`overall_score`, letter grade `A–F`, and `critical = errors + divergences`).
2. **Filter & group findings**: In the findings explorer, filter by **severity**, **object type**, **fixability**, or search text to isolate systemic issues (e.g., all transformers with virtual tap mismatches).
3. **Inspect balance & sigma views**: Check the **balance explorer** (active/reactive balance by area, zone, or country) and **sigma stability view** for buses near or outside the sigma boundary.
4. **Apply safe auto-fixes**: Click **Fix safe issues** to apply deterministic corrections and watch the dashboard recompute `overall_score`.
5. **Export audit records**: Export findings to Excel or the complete dashboard report to Excel, HTML, or PDF.

#### Step 3 — Path B: Python Inspection (`InputsAnalysisDriver` & `SigmaAnalysisDriver`)
From the **Scripting** tab or a standalone `VeraGridEngine` script, you can inspect input summaries and run sigma stability checks programmatically:

```python
import VeraGridEngine as vg

grid = vg.open_file("path/to/grid.veragrid")

# 1. Inspect input data summary tables (e.g., LoadPower)
inputs_driver = vg.InputsAnalysisDriver(grid=grid)
load_df = inputs_driver.results.mdl(vg.ResultTypes.LoadPower).to_df()
print(load_df.head())

# 2. Run SigmaAnalysisDriver to inspect bus stability distances
sigma_driver = vg.SigmaAnalysisDriver(grid=grid, options=vg.PowerFlowOptions())
sigma_driver.run()
sigma_res = sigma_driver.results
print("Sigma converged:", sigma_res.converged)
```

#### Step 4 — Verification & Next Steps
| Check / Symptom | Where to Look | Target / Resolution |
| :--- | :--- | :--- |
| **Critical blockers remaining** | `critical = errors + divergences` | Reduce `critical` to `0` before running OPF/contingency studies. |
| **Overall grid health** | `overall_score` & grade (`A–F`) | Aim for `>= 90` (`A`) or `>= 80` (`B`) after **Fix safe issues**. |
| **Low `sigma_score`** | Sigma stability view | Inspect buses with smallest `min_distance` for weak voltage support or excessive loading. |

---

## What the analysis does

The dashboard inspects the current grid model and reports findings such as:

- inconsistent or suspicious input values
- values outside accepted ranges
- topology or modelling warnings
- non-converging sigma analysis
- buses whose sigma points fall outside the sigma stability curve

The findings are grouped by:

- severity
- message
- object type

This makes it easier to see repeated problem families such as line data issues,
bus-level sigma issues, or transformer parameter inconsistencies.

## Severity classes

The grid analysis dashboard uses four severity classes:

- `Error`
- `Warning`
- `Information`
- `Divergence`

The `critical findings` count shown in the dashboard is:

```text
critical = errors + divergences
```

## Dashboard score

The dashboard computes an `issue score` in the interval `[0, 100]`.
This score depends on the number of findings and their severity.

The weighted penalty is:

```text
penalty =
  12.0 * errors +
   4.0 * warnings +
   0.1 * information +
  16.0 * divergences
```

The penalty is then scaled by the size of the grid:

```text
asset_scale = max(3.0, sqrt(asset_count) * 1.8)
issue_score = 100.0 - ((penalty / asset_scale) * 10.0)
```

Finally, the score is clamped to the interval `[0, 100]`.

This scaling avoids punishing large systems only because they contain more assets.

### Counted assets

The asset count used by the score includes:

- buses
- lines
- two-winding transformers
- windings
- loads
- generators
- batteries
- static generators
- shunts

## Sigma contribution

If sigma analysis is available, VeraGrid also computes a `sigma score`.

The sigma score is based on:

- the minimum sigma distance
- the mean sigma distance

The normalized sigma margin is:

```text
normalized_margin = ((0.65 * min_distance) + (0.35 * mean_distance)) / 0.25
sigma_score = clamp(normalized_margin * 100.0, 0.0, 100.0)
```

If sigma does not converge, VeraGrid subtracts `20` points from the sigma score.

## Final score and grade

If sigma is available, the final score is:

```text
overall_score = round(0.75 * issue_score + 0.25 * sigma_score)
```

If sigma is not available, the final score is simply:

```text
overall_score = round(issue_score)
```

The grade mapping is:

- `A`: score `>= 90`
- `B`: score `>= 80`
- `C`: score `>= 70`
- `D`: score `>= 60`
- `F`: score `< 60`

## Safe fixes

Some findings are marked as auto-fixable.
These are issues for which VeraGrid can apply a deterministic correction from the dashboard.

Examples include:

- clamping values to accepted ranges
- correcting negative values where they are not allowed
- fixing inverted ranges
- correcting transformer virtual tap assignments

Only the findings recognized as safe deterministic fixes are affected by the
`Fix safe issues` action.
