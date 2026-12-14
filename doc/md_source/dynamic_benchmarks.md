# 🧪 Dynamic simulation benchmarks

This page collects cross-software validation evidence for VeraGrid's dynamic
simulation tools. It covers RMS time-domain simulation, RMS small-signal
stability, and EMT Floquet stability.

For the formulation and result interfaces themselves, see
[RMS simulations](rms_simulations.md), [EMT simulations](emt_simulations.md),
[RMS Small-Signal stability](small_signal_stability_rms.md), and
[EMT Small-Signal stability](small_signal_stability_emt.md).

A benchmark is meaningful only when both programs represent the same physical
system, start from equivalent operating points, and expose comparable states.
Visual agreement is useful, but it is not sufficient on its own. The studies
below therefore combine trajectories or spectra with numerical error metrics
and an explicit description of the comparison scope.

## Benchmark map

| Reference software | VeraGrid study | Main comparison |
|---|---|---|
| OpenDSS | RMS time domain | Classical generator response to a temporary three-phase fault |
| ANDES | RMS time domain | Common physical-state trajectories, with and without an event |
| ANDES | RMS small signal | State matrix, eigenvalues, and participation factors from a common operating point |
| DIgSILENT PowerFactory | RMS time domain | Responses of an interconnected system containing standard dynamic models |
| STAMP | RMS time domain | SG1 speed response to a load-conductance step |
| STAMP | RMS small signal | Eigenvalues of an equivalent WSCC dynamic model |
| STAMP | EMT Floquet | Rightmost continuous-time exponents derived from Floquet multipliers |
| PowerSimulationsDynamics.jl | RMS time domain | Event trajectories and timing for four benchmark networks |
| PowerSimulationsDynamics.jl | RMS small signal | Matched modal spectra for four benchmark networks |

The comparisons do not claim that the programs use the same internal
formulation. They test whether equivalent models produce consistent physical
results within the stated experiment.

## How to read the results

The following quantities appear throughout this page:

- **Maximum absolute error** is the largest absolute difference over all
  compared samples and states.
- **RMSE** is the root-mean-square error over all compared samples and states.
- **Maximum per-state relative RMSE** is the largest value of
  $100\,\mathrm{RMSE}(x)/\mathrm{RMS}(x_{ref})$ among the compared states. It
  is reported as a percentage and keeps each state normalized by its own
  reference trajectory.
- **Relative state-matrix error** is
  $\lVert A_{VG}-A_{ref}\rVert_F/\lVert A_{ref}\rVert_F$.
- **Eigenvalue error** is evaluated after matching the nearest corresponding
  modes. A relative percentage can become misleading for a mode very close to
  zero, so the absolute error and the spectrum plot must also be inspected.
- **Participation-factor error** is meaningful only for non-repeated modes.
  The basis of a repeated eigenspace is not unique.

The ANDES timing values are wall-clock measurements from ten complete
repetitions. Tables report the arithmetic mean and sample standard deviation.
They characterize the measured environment and are not general performance
guarantees: software version, hardware, linear algebra libraries, compilation
caches, background load, and solver settings can all change the result.

## 1. ANDES comparison

ANDES is an open-source Python framework for power-system dynamic analysis. It
provides an independent reference implementation for the phasor-domain tests.
The validation covers five systems of increasing size:

| Case | Compared states and modes |
|---|---:|
| Kundur two-area system without shunts | 8 |
| IEEE 14-bus system | 56 |
| IEEE 39-bus system | 130 |
| NPCC 140-bus system | 334 |
| WECC 179-bus system | 507 |

The comparisons use every common physical state. State names are mapped
between the two programs before values are compared. ANDES retains some
`BusFreq`, zero-time-constant, and limiter auxiliary states that VeraGrid folds
into algebraic equations. Those implementation-specific states are reported,
but they are not incorrectly paired with unrelated VeraGrid states.

### 1.1 RMS small-signal stability

The RMS small-signal study compares three layers of the calculation:

1. the exported state inventory;
2. the linearized state matrix and its eigenvalues;
3. participation factors for non-repeated modes.

The solved bus voltages are checked as a prerequisite to ensure that both
linearizations start from the same operating point. Their differences are not
reported as small-signal results.

All exported eigenvalues are retained. In WECC179, 21 repeated modes are
included in the eigenvalue comparison and spectrum but excluded from the
participation-factor norm because their individual eigenvectors can rotate
within the repeated eigenspace.

#### Linearization and modal agreement

| Case | Mean eigenvalue error | Maximum eigenvalue error | Relative $A$ error | Relative participation-factor error |
|---|---:|---:|---:|---:|
| Kundur | 0.000036% | 0.000070% | $1.692\times10^{-10}$ | $2.503\times10^{-5}$ |
| IEEE14 | 0.000001% | 0.000009% | $1.835\times10^{-9}$ | 0 |
| IEEE39 | 0.000012% | 0.000074% | $6.902\times10^{-8}$ | $7.683\times10^{-6}$ |
| NPCC140 | &lt;0.000001% | 0.000008% | $5.658\times10^{-8}$ | $2.249\times10^{-6}$ |
| WECC179 | 0.000040% | 0.000559% | $6.024\times10^{-7}$ | $3.075\times10^{-5}$ |

The mean absolute eigenvalue errors range from
$2.568\times10^{-8}\ \mathrm{s}^{-1}$ for NPCC140 to
$4.376\times10^{-6}\ \mathrm{s}^{-1}$ for WECC179. The largest absolute
state-matrix entry difference occurs in WECC179, but the matrix also contains
entries of approximately 540,000. Its relative Frobenius error is therefore
the more informative value: $6.024\times10^{-7}$.

#### Eigenvalue spectra

![Kundur eigenvalue comparison between ANDES and VeraGrid](./figures/dynamics/Benchmarking/sdomain_eigenvalues_kundur_andes_veragrid.png)

*Kundur two-area system. The ANDES circles and VeraGrid crosses overlap at the
resolution of the complete spectrum.*

![IEEE14 eigenvalue comparison between ANDES and VeraGrid](./figures/dynamics/Benchmarking/sdomain_eigenvalues_IEEE14_andes_veragrid.png)

*IEEE14 complete eigenvalue spectrum.*

![IEEE39 eigenvalue comparison between ANDES and VeraGrid](./figures/dynamics/Benchmarking/sdomain_eigenvalues_IEEE13_Andes_veragrid.png)

*IEEE39 complete eigenvalue spectrum.*

![NPCC140 eigenvalue comparison between ANDES and VeraGrid](./figures/dynamics/Benchmarking/sdomain_eigenvalues_npcc140_andes_veragrid.png)

*NPCC140 complete eigenvalue spectrum.*

![WECC179 eigenvalue comparison between ANDES and VeraGrid](./figures/dynamics/Benchmarking/sdomain_eigenvalues_wecc179_andes_veragrid.png)

*WECC179 complete eigenvalue spectrum, including the repeated modes retained in
the eigenvalue comparison.*

The complete spectra show the global modal agreement, while the numerical
errors in the table provide the corresponding quantitative comparison near the
stability boundary.

Participation-factor agreement is summarized by the relative errors in the
table. Repeated WECC179 modes are excluded from this metric because their
individual eigenvector bases are not unique.

#### Recorded small-signal timings

The primary timing comparison is the **warm small-signal calculation**: the
second complete call after one warm-up, including state-matrix construction,
eigensolution, participation factors, and result assembly. Both engines have
already prepared and initialized their problems at this boundary.

| Case | ANDES mean ± std (s) | VeraGrid mean ± std (s) | ANDES/VG |
|---|---:|---:|---:|
| Kundur | 0.000893 ± 0.000191 | 0.001717 ± 0.000494 | 0.520 |
| IEEE14 | 0.003304 ± 0.000737 | 0.006844 ± 0.010778 | 0.483 |
| IEEE39 | 0.304851 ± 0.093430 | 0.016564 ± 0.000904 | 18.404 |
| NPCC140 | 1.043203 ± 0.399341 | 0.253027 ± 0.086723 | 4.123 |
| WECC179 | 1.174386 ± 0.449940 | 0.428232 ± 0.160363 | 2.742 |

`ANDES/VG` is ANDES time divided by VeraGrid time. A value above one is the
factor by which VeraGrid was faster; a value below one means ANDES was faster.
On the directly comparable calculation, ANDES is faster for Kundur and IEEE14,
whereas VeraGrid is approximately 18.4 times faster for IEEE39, 4.1 times for
NPCC140, and 2.7 times for WECC179. The large IEEE14 VeraGrid deviation reflects
an isolated slow observation and should be considered when interpreting its
mean.

For completeness, the next table adds each engine's own post-power-flow
preparation to the warm small-signal calculation. Case construction, power
flow, warm-up, export, comparison, and figure generation remain excluded.

| Case | ANDES mean ± std (s) | VeraGrid mean ± std (s) | ANDES/VG |
|---|---:|---:|---:|
| Kundur | 0.044340 ± 0.009668 | 0.161635 ± 0.005548 | 0.274 |
| IEEE14 | 0.067438 ± 0.006387 | 0.593131 ± 0.129084 | 0.114 |
| IEEE39 | 0.411049 ± 0.114728 | 0.892825 ± 0.097345 | 0.460 |
| NPCC140 | 1.274944 ± 0.762382 | 11.329419 ± 4.821830 | 0.113 |
| WECC179 | 1.347892 ± 0.438019 | 11.982219 ± 6.233291 | 0.112 |

These broader totals are architecture-dependent and are not a phase-for-phase
preparation benchmark. ANDES reuses pregenerated numerical functions, while
VeraGrid constructs and numerically compiles its RMS problem during the
measured preparation stage. The table therefore describes each engine's normal
elapsed path from a solved power flow to a small-signal result, not equivalent
internal work.

### 1.2 RMS time-domain simulation

Two time-domain scenarios were compared with the fixed-step Backward Euler
method and a nonlinear tolerance of $10^{-6}$:

- **Base response:** 1 ms step, 1 s horizon, and the same
  $10^{-4}$ pu initial rotor-speed perturbation on the same machine.
- **Event response:** 1 ms step, 2 s horizon, initially unperturbed equilibrium,
  and an additive $10^{-4}$ pu rotor-speed-state step at $t=0.2$ s.

The event cases contain the complete requested 2,001-point time grid. No
adaptive time-step reduction was accepted. Both programs solve the power flow
twice: the first solve is an excluded warm-up and the second supplies the
operating point used to initialize RMS. Power-flow and file-export time are
excluded from the RMS timing totals.

#### Common-state trajectory agreement

| Case | Base maximum absolute error | Base absolute RMSE | Base maximum relative RMSE | Event maximum absolute error | Event absolute RMSE | Event maximum relative RMSE |
|---|---:|---:|---:|---:|---:|---:|
| Kundur | $4.614090\times10^{-7}$ | $1.634310\times10^{-7}$ | $7.514587\times10^{-4}\%$ | $4.614090\times10^{-7}$ | $1.623597\times10^{-7}$ | $4.696515\times10^{-4}\%$ |
| IEEE14 | $1.169618\times10^{-4}$ | $1.189578\times10^{-5}$ | $1.374257\times10^{-2}\%$ | $1.169618\times10^{-4}$ | $8.522585\times10^{-6}$ | $9.892989\times10^{-3}\%$ |
| IEEE39 | $5.694499\times10^{-6}$ | $7.339123\times10^{-7}$ | $2.222097\times10^{-4}\%$ | $5.694629\times10^{-6}$ | $7.339001\times10^{-7}$ | $2.230197\times10^{-4}\%$ |
| NPCC140 | $4.776740\times10^{-7}$ | $6.554336\times10^{-8}$ | $4.386829\times10^{-5}\%$ | $4.777500\times10^{-7}$ | $6.554303\times10^{-8}$ | $4.386213\times10^{-5}\%$ |
| WECC179 | $1.535531\times10^{-3}$ | $4.515396\times10^{-5}$ | $5.201215\times10^{-1}\%$ | $1.535531\times10^{-3}$ | $3.827806\times10^{-5}$ | $7.563554\times10^{-1}\%$ |

The maximum absolute error and absolute RMSE are raw differences after aligning
common physical states and removing the common rotor-angle reference offset.
They retain the native units of each state, mainly per unit with rotor angles
in radians; because the aggregate metrics combine different state types, they
do not have one common physical unit. The percentage column is different: each
state is normalized separately against the RMS magnitude of its ANDES
trajectory, and the table reports the largest relative RMSE among those states.

The case-level diagnostics are important for interpreting the largest number:

- **Kundur:** the remaining difference is almost entirely a sub-microradian
  rotor-angle offset; rotor-speed differences are about $10^{-11}$ pu.
- **IEEE14:** the maximum residue is localized in zero-time-constant ESST3A
  `LAW2` states. The tested TGOV1 lower-limit transition agrees to
  $7.61\times10^{-10}$.
- **IEEE39:** the largest differences are nearly constant micro-scale offsets
  in governor and exciter states. They do not grow through the trajectory.
- **NPCC140:** every common trajectory remains below
  $5\times10^{-7}$ absolute error.
- **WECC179:** the largest difference is localized in ESST3A `LAW2` and the
  IEEEG1 limiter chain. VeraGrid's IEEEG1 template represents the normal
  interior-limiter regime and omits the ANDES valve-rate and anti-windup
  branches. The two models are therefore not globally equivalent after a
  limiter changes branch.

The close state matrices demonstrate local equivalence in the selected
linearization branch. They do not, by themselves, prove nonlinear equivalence
for every event or limiter regime.

#### Representative base trajectories

![Kundur representative RMS state trajectories](./figures/dynamics/Benchmarking/representative_state_trajectories_kundur_andes_veragrid.png)

*Kundur representative physical states for the 1 s base response.*

![IEEE14 representative RMS state trajectories](./figures/dynamics/Benchmarking/representative_state_trajectories_ieee14_andes_veragrid.png)

*IEEE14 representative physical states. The visible ESST3A `LAW2` differences
are consistent with the case diagnostics above.*

![IEEE39 representative RMS state trajectories](./figures/dynamics/Benchmarking/representative_state_trajectories_ieee39_andes_veragrid.png)

*IEEE39 representative physical states. The small, nearly constant offsets do
not develop into a growing trajectory divergence.*

![NPCC140 representative RMS state trajectories](./figures/dynamics/Benchmarking/representative_state_trajectories_npcc140_andes_veragrid.png)

*NPCC140 representative physical states.*

The base-case maximum errors and RMSE values are reported in the common-state
agreement table. The figures are therefore used to show the physical
trajectories and their agreement, while the table provides the error scale
without duplicating one additional error plot per system.

#### Representative event trajectory

![WECC179 RMS event trajectories at 0.2 s](./figures/dynamics/Benchmarking/representative_state_trajectories_wecc179_andes_veragrid.png)

*WECC179 response to the event at $t=0.2$ s. The selected states expose the
documented ESST3A and IEEEG1 limiter-chain differences.*

The event marker and the four most informative physical trajectories are shown
directly in the figure. Their aggregate maximum error and RMSE are given in the
table above, and the case-level discussion identifies the states and model
branches responsible for the difference.

#### Recorded RMS timings

The directly comparable calculation is **RMS integration**, measured after each
engine has prepared and initialized its own problem. It includes all fixed
Backward Euler steps and, for the event scenario, the split at $t=0.2$ s.

| Case | Base ANDES mean ± std (s) | Base VG mean ± std (s) | Base ANDES/VG | Event ANDES mean ± std (s) | Event VG mean ± std (s) | Event ANDES/VG |
|---|---:|---:|---:|---:|---:|---:|
| Kundur | 5.414615 ± 1.856615 | 3.965593 ± 1.153345 | 1.365 | 6.762453 ± 2.805028 | 6.974620 ± 0.538050 | 0.970 |
| IEEE14 | 18.688004 ± 1.788384 | 6.015145 ± 1.375258 | 3.107 | 30.499956 ± 1.724160 | 10.418102 ± 0.838289 | 2.928 |
| IEEE39 | 7.224755 ± 3.466185 | 11.845605 ± 0.964343 | 0.610 | 15.262547 ± 1.414052 | 22.604439 ± 1.445518 | 0.675 |
| NPCC140 | 7.142562 ± 1.037540 | 30.571816 ± 13.414692 | 0.234 | 12.916480 ± 1.299054 | 78.756701 ± 4.986353 | 0.164 |
| WECC179 | 15.428264 ± 1.357984 | 49.741284 ± 1.043232 | 0.310 | 64.333863 ± 15.846082 | 92.207225 ± 1.309779 | 0.698 |

The integration means favor VeraGrid for IEEE14, are close for Kundur once the
observed deviations are considered, and favor ANDES for IEEE39, NPCC140, and
WECC179. In the two largest systems, VeraGrid's integration time is dominated
by right-hand-side evaluation rather than Jacobian assembly or the linear
solve.

The broader post-power-flow workflow totals add engine-specific problem
preparation and initialization to integration. Case construction, power flow,
export, comparison, and figure generation are excluded.

| Case | Base ANDES mean ± std (s) | Base VG mean ± std (s) | Base ANDES/VG | Event ANDES mean ± std (s) | Event VG mean ± std (s) | Event ANDES/VG |
|---|---:|---:|---:|---:|---:|---:|
| Kundur | 5.518729 ± 1.841457 | 4.822109 ± 1.269407 | 1.144 | 6.827898 ± 2.838630 | 7.583715 ± 0.546392 | 0.900 |
| IEEE14 | 18.809339 ± 1.788085 | 7.739914 ± 1.383769 | 2.430 | 30.824915 ± 1.546609 | 12.313081 ± 0.836796 | 2.503 |
| IEEE39 | 7.313634 ± 3.501322 | 15.305193 ± 1.000791 | 0.478 | 15.376218 ± 1.329599 | 25.835393 ± 1.267568 | 0.595 |
| NPCC140 | 7.236551 ± 1.016468 | 41.612193 ± 16.829092 | 0.174 | 13.073083 ± 1.560770 | 91.578962 ± 5.824346 | 0.143 |
| WECC179 | 15.526179 ± 1.354005 | 66.135862 ± 1.832948 | 0.235 | 64.506117 ± 15.895182 | 108.385250 ± 1.543091 | 0.595 |

These workflow totals are architecture-dependent. ANDES setup and
initialization reuse pregenerated numerical functions, whereas VeraGrid builds,
initializes, and numerically compiles `RmsProblemDae` in this phase. The totals
therefore compare each engine's normal elapsed workflow after power flow; they
must not be interpreted as evidence that both programs execute the same
preparation operation at different speeds.

## 2. PowerFactory comparison

### 2.1 RMS time-domain comparison

The RMS validation uses an interconnected system containing international
standard dynamic models. Multiple events are applied and equivalent output
signals from VeraGrid and DIgSILENT PowerFactory are overlaid. The recorded
study reports relative errors on the order of $10^{-5}$ for the compared
responses.

This comparison exercises the complete workflow rather than an isolated block:
network solution, model initialization, event processing, DAE integration, and
result extraction.

![PowerFactory and VeraGrid HVDC current-reference responses](./figures/dynamics/Benchmarking/comparison_powerfactory_hvdc.png)

*PowerFactory and VeraGrid master/slave $d$- and $q$-axis current-reference
responses. The shaded intervals identify the applied active-power,
reactive-power, and DC-voltage events.*

### 2.2 PowerFactory DGS import coverage

The PowerFactory DGS parser was tested with approximately twelve example
networks, up to 240 buses, and a scope of 56 device types. The tested cases
imported successfully. This is an interoperability result rather than a
dynamic-solver benchmark: it shows the range of PowerFactory network data that
can be transferred into VeraGrid before carrying out a study.

## 3. STAMP comparison

STAMP provides an independent implementation for the WSCC validation. The
comparison covers an RMS equilibrium, an EMT periodic orbit, and an RMS
time-domain load event.

The saved nonlinear WSCC model inputs, STAMP reference CSV files, and
standalone benchmark runners are documented in
[`benchmarks/stamp_wscc/README.md`](../../benchmarks/stamp_wscc/README.md).
The modal runners load committed `.veragrid` grids and do not launch STAMP at
run time. The time-domain workflow includes a separate MATLAB/Simulink script
for regenerating the STAMP reference trajectory; the saved results can be
compared without MATLAB. The EMT runner compares a fixed rightmost subset
because its additional and strongly damped modes are not all directly
comparable with STAMP's RMS reference.

### 3.1 RMS small-signal comparison

The RMS benchmark uses a WSCC system with equivalent components, network data,
operating point, and dynamic equations. VeraGrid's native grid models are
replaced by fully dynamic models containing the states required for the STAMP
comparison. The complete 88-state spectra are matched one-to-one in the
complex plane. The recorded maximum eigenvalue distance is
$2.24427\times10^{-8}\ \mathrm{s}^{-1}$.

This replacement is important: comparing a native algebraic network model with
a fully dynamic network realization would mix formulation differences with
solver differences. The benchmark instead aligns the mathematical model before
matching the modes.

![STAMP and VeraGrid WSCC eigenvalue comparison](./figures/dynamics/Benchmarking/WSCC_SG_GFOR_GFOL_eigenvalue_comparison.png)

*STAMP and VeraGrid WSCC spectra for a fully dynamic network, dynamic lines
only, and a fully algebraic network. Circles and crosses overlap at the plotted
resolution in all three matched formulations.*

### 3.2 EMT Floquet comparison

For the EMT model, VeraGrid integrates the variational system over one complete
period to obtain the monodromy operator. Its Floquet multipliers $\mu$ are
converted to continuous-time exponents using

$$
\lambda = \frac{\log(\mu)}{T},
$$

where $T$ is the periodic-orbit period. The resulting rightmost exponents are
compared with the STAMP RMS eigenvalues.

The saved **nonlinear** EMT fixture uses the synchronous generator speed as
the converter frame reference. Its maximum distance over the 10 rightmost
matched STAMP modes is $0.00204335\ \mathrm{s}^{-1}$; the dominant-mode
distance is $0.0001083\ \mathrm{s}^{-1}$. Strongly damped, far-left EMT modes
are less precise because their one-period multipliers are extremely small.
The full EMT model also contains three-phase modes with no one-to-one RMS
counterpart.

![Corrected nonlinear VeraGrid EMT Floquet spectrum against the STAMP RMS reference](./figures/dynamics/Benchmarking/stamp_wscc_nonlinear_emt_spectrum.png)

*Corrected nonlinear EMT run: 124 Floquet exponents and the 88 STAMP RMS
reference modes. The left panel shows the visible range from `-2500` to
`20 s^-1`; additional far-left EMT modes are outside that range. The right
panel zooms in on the rightmost modes.*

### 3.3 RMS time-domain comparison

The time-domain benchmark applies a 1% conductance increase to Load 1 at
$t=0.01$ s and simulates for $0.3$ s with a fixed $10^{-5}$ s step. The
compared observable is the SG1 speed in per unit. STAMP uses explicit Euler
(`ode1`), while VeraGrid uses implicit Backward Euler with a Newton tolerance
of $10^{-9}$, so the elapsed times describe the stated implementations rather
than a matched-solver speed comparison.

STAMP records three simulations after an untimed warm-up; VeraGrid has one
recorded simulation. STAMP's samples are 29.231, 13.328, and 12.576 s, giving a
median of 13.328 s. VeraGrid's simulation takes 128.156 s, or 9.616 times the
STAMP median. Model generation and first Simulink compilation are excluded
from the STAMP samples; power flow and event setup are excluded from the
VeraGrid simulation time.

| SG1 speed comparison | Value |
|---|---:|
| RMSE | $7.43\times10^{-8}$ pu |
| Maximum absolute error | $1.82\times10^{-7}$ pu |

Both trajectories start at 1 pu and finish near 0.999926 pu. The numerical
agreement is therefore strong for this event, but the timing ratio must be
interpreted with the different integrators and unequal sample counts stated
above.

## 4. PowerSimulationsDynamics.jl comparison

The PowerSimulationsDynamics.jl benchmarks use equivalent models, network
data, operating points, and events. They cover both RMS small-signal analysis
and RMS time-domain simulation for four systems.

The committed `.veragrid` inputs, Julia reference CSVs, reproducible runner,
package versions, and detailed comparison contract are documented in
[`benchmarks/powersystems_julia/README.md`](../../benchmarks/powersystems_julia/README.md).
The comparison runners use saved Julia results and do not require a Julia
installation. Separate Julia and VeraGrid measurement scripts reproduce the
timing studies.

### 4.1 RMS small-signal comparison

| Case | Finite modes in each program | Recorded modal agreement |
|---|---:|---|
| Two-bus single-machine infinite-bus | 2 | Maximum difference approximately $1.23\times10^{-10}\ \mathrm{s}^{-1}$ |
| Three-bus system | 27 | Rightmost difference $8.89\times10^{-8}\ \mathrm{s}^{-1}$; maximum difference $5.29\times10^{-6}\ \mathrm{s}^{-1}$ |
| IEEE 9-bus system | 45 | Median difference approximately $2.4\times10^{-7}\ \mathrm{s}^{-1}$; maximum $1.12\times10^{-4}\ \mathrm{s}^{-1}$ |
| WECC 240-bus system | 234 of 1,658 | Right-edge window $\operatorname{Re}(\lambda)\geq-0.1\ \mathrm{s}^{-1}$; maximum $7.64\times10^{-4}\ \mathrm{s}^{-1}$ |

For WECC 240, the recorded after-first-run small-signal eigenanalysis took
$3.15268\ \mathrm{s}$ in Julia and a median of $4.5152\ \mathrm{s}$ across 20
VeraGrid runs on the same machine. VeraGrid therefore took $1.4321$ times as
long for the eigenanalysis. The Julia value is one after-first-run sample,
whereas the VeraGrid value is the median of 20 measurements. Model
construction, power flow, and initialization are reported separately by the
executable benchmark.

VeraGrid's sparse SSA variant requested 100 modes and took a median of
$3.38921\ \mathrm{s}$ across 20 after-first-run measurements, compared with
$4.5152\ \mathrm{s}$ for all 1,658 dense modes. This is a $1.3323$ times
speedup. The sparse modes match the full Julia reference spectrum with a
recorded maximum distance of $2.61\times10^{-6}\ \mathrm{s}^{-1}$. The Julia
timing is for its dense full-spectrum analysis and is not used as a direct
sparse timing comparison.

Modes are paired by nearest distance in the complex plane. Equal finite-mode
counts confirm that the compared state spaces have the same retained modal
dimension, but mode count alone is not a validation. The rightmost-mode match,
individual distances, and full spectra must be inspected together.

![PowerSimulationsDynamics.jl and VeraGrid eigenvalue spectra](./figures/dynamics/Benchmarking/validated_eigenvalue_comparison.png)

*Matched spectra for the two-bus, three-bus, and IEEE9 systems. The numerical
matching errors are reported in the table above.*

### 4.2 RMS time-domain comparison

The RMS time-domain benchmark applies one event at $t=1$ s in each system: a
generator reference change in the two-bus, three-bus, and IEEE9 cases, and a
line trip in WECC 240. Each engine performs ten fresh simulations sequentially
on the same host. The first repetition contains cold compilation and is kept in
the raw CSV files; the table summarizes repetitions 2–10 as the median with
the 10th and 90th percentiles.

VeraGrid uses its vectorized adaptive BDF1–5 power-balance formulation;
PowerSimulationsDynamics.jl uses adaptive Sundials IDA. Both reproduce the
same event, but the integration ratios are descriptive because the numerical
algorithms are different. `Julia/VG` is Julia time divided by VeraGrid time, so
a value above one means VeraGrid was faster.

| Case | VeraGrid total (s) | Julia total (s) | Julia/VG | VeraGrid integration (s) | Julia integration (s) | Julia/VG | VeraGrid RMSE |
|---|---:|---:|---:|---:|---:|---:|---:|
| Two bus, 10 s | 0.232 [0.224, 0.245] | 0.0159 [0.0150, 0.0244] | 0.069 | 0.175 [0.171, 0.188] | 0.00176 [0.00170, 0.00202] | 0.010 | $1.24\times10^{-3}$ |
| Three bus, 10 s | 0.526 [0.509, 0.567] | 0.0199 [0.0190, 0.0233] | 0.038 | 0.345 [0.326, 0.373] | 0.00442 [0.00430, 0.00468] | 0.013 | $1.45\times10^{-7}$ |
| IEEE9, 2 s | 0.341 [0.324, 0.353] | 0.0191 [0.0188, 0.0209] | 0.056 | 0.131 [0.122, 0.134] | 0.00282 [0.00276, 0.00320] | 0.022 | $4.85\times10^{-7}$ |
| WECC 240, 20 s | 35.1 [34.4, 36.7] | 23.8 [23.0, 28.5] | 0.678 | 14.9 [14.6, 15.5] | 15.9 [15.6, 20.2] | 1.067 | $1.11\times10^{-4}$ |

![PowerSimulationsDynamics.jl and VeraGrid RMS timings](./figures/dynamics/Benchmarking/powersystems_julia_rms_case_timing.png)

*Complete workflow and integration timings for repetitions 2–10. Dots are
individual observations and horizontal bars are medians; both axes use a
logarithmic time scale.*

The WECC result illustrates why integration and complete workflow must remain
separate. Over the 20 s horizon VeraGrid integration is slightly faster, while
its complete workflow is slower because problem construction takes longer. A
separate 5 s WECC study shows a larger integration difference: VeraGrid takes
5.90 [5.83, 6.16] s and Julia 14.43 [12.01, 18.22] s, so VeraGrid integration
is 2.45 times faster. The corresponding complete times are 25.56 [24.93,
25.94] s and 23.28 [20.28, 27.99] s, respectively, and the trajectory RMSE is
$8.13\times10^{-5}$ pu.

![Five-second WECC RMS timing comparison](./figures/dynamics/Benchmarking/powersystems_julia_wecc_five_second_comparison.png)

*Warm-run medians for the focused five-second WECC 240 study. VeraGrid is
faster during integration, while Julia has the shorter complete workflow.*

## OpenDSS comparison: classical generator RMS response

OpenDSS input: {download}`rms_generator/master.dss <../../benchmarks/opendss_comparison/data/feature_benchmarks/rms_generator/master.dss>`. The repository contains the {download}`case runner <../../benchmarks/opendss_comparison/data/feature_benchmarks/rms_generator/run.py>`, {download}`shared comparison code <../../benchmarks/opendss_comparison/feature_benchmarks.py>` and {download}`comparison table <../../benchmarks/opendss_comparison/data/feature_benchmarks/rms_generator/rms_comparison.csv>`. Run the case from the repository root with:

```bash
.venv/bin/python benchmarks/opendss_comparison/data/feature_benchmarks/rms_generator/run.py
```

The runner expects the neighboring `OpenDSS-C/OpenDSSC` build; it needs the repository layout and installed VeraGrid dependencies. To use another executable, run the full suite with `.venv/bin/python benchmarks/opendss_comparison/benchmark.py --opendss /path/to/OpenDSSC`. `compared` means values were produced, not that an accuracy threshold passed.

The `rms_generator` case compares a 5 MVA, 60 Hz classical generator during a balanced 5 Ω fault applied at 0.1 s and cleared at 0.2 s. The native importer creates its constant-PQ power-flow model and GENCLS RMS parameters. The benchmark constructs the fault events explicitly and represents the ideal source with a fixed-rotor machine. OpenDSS uses predictor-corrector steps and VeraGrid uses implicit trapezoidal steps, both 5 ms.

| Maximum absolute difference | Value |
| --- | ---: |
| Generator terminal voltage | 0.000287 pu |
| Generator active power | 0.222 MW |
| Rotor angle | 0.574° |
| Frequency | 0.0282 Hz |

![Classical generator RMS comparison](figures/opendss_benchmarks/rms_comparison.png)

The full time traces and reference input are in `benchmarks/opendss_comparison/data/feature_benchmarks/rms_generator/`. This case is a comparison, not a validation of all dynamic models. OpenDSS script events, custom dynamic models, unbalanced generators and non-constant-PQ generator models are not imported.
