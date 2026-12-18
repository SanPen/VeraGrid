# ⚡ Short-Circuit

Short-circuit current calculations are essential for the safe and reliable operation of power systems. They ensure that
equipment such as circuit breakers, transformers, and grounding systems can withstand fault conditions, and they guide
the correct setting of protection relays. These studies are performed during system design and periodically updated
to account for network changes, equipment ageing, and new loads.

Faults can occur between phases or between phases and earth, with the three-phase fault being the only balanced type.
Most faults are unbalanced and can evolve during the fault period, for example, a single-phase-to-earth fault becoming
a two-phase-to-earth fault. In overhead line systems, about 90% of faults occur on the lines, 70% of which are
phase-to-ground. Weather events such as lightning, wind, ice, and salt pollution are the main causes, followed by
equipment failures and human error.

---

## 0. Zero-to-Hero Guide: Short-Circuit Analysis

This section takes you from the physics of pre-fault network linearization and Thévenin/Norton equivalents to simulating balanced and unbalanced faults in either the $abc$ phase reference frame or sequence components in VeraGrid.

### 0.1 Academic & Physical Foundations

#### Level 1 — Why Short-Circuit Studies Matter
Short-circuit calculations determine peak fault currents, short-circuit MVA, and post-fault bus voltages when a fault occurs between phases or between phase(s) and earth (with single line-to-ground faults accounting for ~70% of overhead line faults). These quantities are critical for sizing circuit breakers, verifying thermal/mechanical withstand of transformers and grounding systems, and coordinating protection relays.

#### Level 2 — Pre-Fault Power Flow & Network Linearization
Rather than running an iterative non-linear solver during a fault, VeraGrid first solves a pre-fault power flow ($\vec{U}_{pf}, \vec{S}_{pf}$) and **linearizes** the entire network into passive admittances so the faulted state is solved directly via Ohm's law:
- **Loads:** Constant-power ($\vec{S}_0$) and constant-current ($\vec{I}_0$) loads are converted to equivalent admittances using the pre-fault voltage $\vec{U}_{pf}$ and added to constant-admittance loads $\vec{Y}_0$:

$$
\vec{Y}_{0_S} = \frac{\vec{S}_0^*}{U_{pf}^2}, \qquad \vec{Y}_{0_I} = \frac{\vec{I}_0}{\vec{U}_{pf}}, \qquad \vec{Y}_{\text{loads}} = \vec{Y}_0 + \vec{Y}_{0_S} + \vec{Y}_{0_I}
$$

- **Generators:** A generator's internal flux—and thus its internal EMF $\vec{E}$—remains constant at the instant of the fault. Using its $3 \times 3$ $abc$ impedance matrix (or sequence impedances $Z_0, Z_1, Z_2$ transformed via Fortescue's matrix with $\vec{a} = e^{j2\pi/3}$), VeraGrid converts the Thévenin source into a bus-referenced **Norton current** $\vec{I}_N = \vec{Y}_{\text{gen}} \vec{E}$:

$$
\vec{E} = \vec{U}_{pf} + \vec{Z}_{\text{gen}} \cdot \vec{I}_{pf} = \vec{U}_{pf} + \frac{\vec{S}_{pf}^*}{\vec{Y}_{\text{gen}} \cdot \vec{U}_{pf}^*}, \qquad \vec{I}_N = \vec{Y}_{\text{gen}} \cdot \vec{E}
$$

- **Total Linearized System & Fault Admittance:** Adding the branch admittance $\vec{Y}_b$ and the fault admittance $\vec{Y}_f = 1/\vec{Z}_f$ at the faulted bus/phases gives the post-fault bus voltages non-iteratively:

$$
\vec{Y}_{\text{linear}} = \vec{Y}_b + \vec{Y}_{\text{loads}} + \vec{Y}_{\text{gen}} + \vec{Y}_f, \qquad \vec{U}_{sc} = \vec{Y}_{\text{linear}}^{-1} \cdot \vec{I}_N
$$

#### Level 3 — Phase Reference Frame vs. Sequence Components in VeraGrid
VeraGrid supports two complementary formulations:
- **Phase Reference Frame (`MethodShortCircuit.phases`):** Models the $3 \times 3$ $abc$ phase network directly without sequence transformations. Sequence generator impedances $Z_0, Z_1, Z_2$ are mapped into the $3 \times 3$ $\vec{Z}_{gen_{abc}}$ matrix via Fortescue's $\vec{a} = e^{j2\pi/3}$, and the fault is stamped directly as $\vec{Y}_f$ on the faulted phase(s) (e.g., only the $(a, a)$ entry $\vec{Y}_f^a$ is nonzero for an `LG` fault on phase `a`). Ideal for unbalanced distribution feeders and arbitrary fault types.
- **Sequence Components:** Classical symmetrical-component formulation for balanced and unbalanced faults (`FaultType.LG`, `LL`, `LLG`, `LLL`, `LLLG`) using positive ($1$), negative ($2$), and zero ($0$) sequence impedance matrices $\mathbf{Z}$. For a 3-phase fault at bus $i$, the fault current and post-fault voltage vector are:

$$
\mathbf{I}_i = -\frac{\mathbf{V}_{\text{pre-failure}, i}}{\mathbf{Z}_{i, i} + z_f}, \qquad \mathbf{V}_{\text{post-failure}} = \mathbf{V}_{\text{pre-failure}} + \mathbf{Z} \mathbf{I}
$$

#### Level 4 — Modeling Requirements & Common Pitfalls
| Pitfall / Symptom | Root Cause | Fix in VeraGrid |
| :--- | :--- | :--- |
| **Unrealistic or singular fault currents** | Missing or zero generator/source $Z_0, Z_1, Z_2$ impedances | Populate sequence or $3 \times 3$ $abc$ impedances on all generators/external grids. |
| **Zero-sequence current vanishes on `LG` / `DLG` faults** | Missing grounding/neutral path or ungrounded transformer/generator connection | Check zero-sequence connections and grounding impedances on transformers and generators. |
| **Pre-fault power flow diverges before short-circuit** | Base case is unsolvable or missing `pf_results` | Solve and verify `PowerFlowDriver` first, then pass `pf_results=pf.results` into `ShortCircuitDriver`. |
| **Wrong phase or fault type simulated** | `ShortCircuitEvent` missing or misconfigured `phases`/`fault_type` | Verify `device`, `fault_type`, `method`, and `phases` on the attached `ShortCircuitEvent`. |

---

### 0.2 Step-by-Step Practical Guide

#### Step 1 — Checklist of Required Grid Elements
Before running a short-circuit study, verify your `MultiCircuit` contains:
1. **Solvable Base AC Grid**: At least one Slack bus, valid branch impedances, and loads/generators so the pre-fault power flow converges.
2. **Generator Short-Circuit Impedances**: Sequence impedances ($Z_0, Z_1, Z_2$) or $3 \times 3$ $abc$ impedance matrices on generators/sources (and zero-sequence branch/transformer parameters for ground faults).
3. **Fault Definition (`ShortCircuitEvent`)**: Target bus (`device`), `fault_type` (`FaultType.LG`, `LL`, `LLG`, `LLL`, `LLLG`), `method` (`MethodShortCircuit.phases` or sequence), `phases` (e.g., `PhasesShortCircuit.a`), and optional fault impedance $z_f$.

#### Step 2 — Path A: Running Short-Circuit via the VeraGrid GUI
1. **Attach a Fault Event**: Right-click or select the target bus and attach a **Short-Circuit Event**, specifying the **Fault type** (`LG`, `LL`, `LLG`, `LLL`, `LLLG`), **Method** (phase frame or sequence), affected **Phases**, and fault impedance.
2. **Run Simulation**: Click **Short-Circuit** on the simulation toolbar (VeraGrid automatically runs the pre-fault power flow if needed).
3. **Inspect Results**: View post-fault bus voltages, short-circuit power (`SCpower`), and branch fault currents across phases $a, b, c$ or sequences $0, 1, 2$.

#### Step 3 — Path B: Complete Python API Workflow
```python
import VeraGridEngine as gce

# 1. Load grid
grid = gce.open_file("path/to/South Island of New Zealand.veragrid")
fault_index = 2

# 2. Quick one-liner (auto-runs pre-fault power flow)
quick_res = gce.short_circuit(grid, fault_index, fault_type=gce.FaultType.LG)
print("Quick LG Short-Circuit Power:", quick_res.SCpower[fault_index])

# 3. Explicit workflow: pre-fault PowerFlowDriver + ShortCircuitEvent + ShortCircuitDriver
pf_options = gce.PowerFlowOptions()
pf = gce.PowerFlowDriver(grid, pf_options)
pf.run()

grid.add_short_circuit_event(
    gce.ShortCircuitEvent(
        device=grid.buses[fault_index],
        fault_type=gce.FaultType.LG,
        method=gce.MethodShortCircuit.phases,
        phases=gce.PhasesShortCircuit.a,
    )
)

sc_options = gce.ShortCircuitOptions()
sc = gce.ShortCircuitDriver(
    grid,
    options=sc_options,
    pf_options=pf_options,
    pf_results=pf.results,
)
sc.run()

print("Short-Circuit Power at faulted bus:", sc.results.SCpower[fault_index])
print("Positive-sequence bus voltages:", sc.results.voltage1)
```

#### Step 4 — Interpreting `ShortCircuitResults`
- **`SCpower`**: Complex short-circuit power at each bus (MVA), used to assess fault level against switchgear interrupting ratings.
- **Sequence Quantities (`voltage1/2/0`, `If1/2/0`, `It1/2/0`, `Sf1/2/0`)**: Positive-, negative-, and zero-sequence bus voltages and branch currents/flows; balanced 3-phase faults excite only sequence `1`, whereas `LG`/`DLG` faults excite `0`, `1`, and `2`.
- **Phase Quantities (`voltageN`, etc.)**: Neutral and phase-resolved voltages/currents when running in the phase reference frame.

---

## Short-Circuit in the Phase Reference Frame

In VeraGrid, modelling the network directly in the phase reference frame allows short-circuit faults of any type to be
simulated by adding a fault impedance at the desired bus. This avoids sequence transformations and provides voltage and
current results directly in their real phase values, simplifying both setup and analysis.

### Linearisation

The first step in performing the short-circuit calculation is to determine the state of the network prior to the fault.
To achieve this, VeraGrid will perform the three-phase power flow calculation, which has been developed to determine
the voltage at each bus before the fault $\vec{U}_{pf}$. This initial step will also provide the other electrical
magnitudes of the system, such as the admittance matrix of the branches $\vec{Y}_b$, the power $\vec{S}_0$,
current $\vec{I}_0$, and admittance $\vec{Y}_0$ matrices of the loads or shunt elements, and the complex power vector
for each bus $\vec{S}_{pf}$.

Once the power flow calculation has been performed and the necessary results obtained, the second step is to linearise
the entire system, that is, to convert all power and current injections to their equivalent admittance values.
This way, the system can be solved simply by applying Ohm's law, without the need for any iterative algorithms like
Newton-Raphson.

The admittance of the branches, $\vec{Y}_b$, is already known, as well as that of the loads defined as constant
admittance, $\vec{Y}_0$. However, the loads defined as constant power must be converted by dividing by the square of
the voltage vector's magnitude:

$$
\vec{Y}_{0_S} = \dfrac{\vec{S}_0^*}{U_{pf}^2}
$$

The loads defined as constant current must also be converted to their equivalent admittance by dividing by the voltage
vector:

$$
\vec{Y}_{0_I} = \dfrac{\vec{I}_0}{\vec{U}_{pf}}
$$

Therefore, the sum of these three admittances will make up the admittance matrix of the loads:

$$
\vec{Y}_{\text{loads}} = \vec{Y}_0 + \vec{Y}_{0_S} + \vec{Y}_{0_I}
$$

In the unbalanced three-phase power flow simulation, the generators had been modelled as simple power injections into
the system, which was completely valid. However, this is not sufficient when performing the short-circuit analysis, as
the impedance of the generator must also be taken into account. VeraGrid has been programmed to accept a $3 \times 3$
impedance matrix, which includes both the self and mutual impedances between the $abc$ phases. Furthermore, it is
common to encounter generator impedances in the sequence domain. Therefore, Fortescue’s theorem must be applied to
obtain the equivalent values for the three phases:

$$
\vec{Z}_{gen_{abc}} =
\begin{bmatrix}
\vec{Z}_0 + \vec{Z}_1 + \vec{Z}_2 & \vec{Z}_0 + \vec{a}\vec{Z}_1 + \vec{a}^2\vec{Z}_2 & \vec{Z}_0 + \vec{a}^2\vec{Z}_1 + \vec{a}\vec{Z}_2 \\
\vec{Z}_0 + \vec{a}^2\vec{Z}_1 + \vec{a}\vec{Z}_2 & \vec{Z}_0 + \vec{Z}_1 + \vec{Z}_2 & \vec{Z}_0 + \vec{a}\vec{Z}_1 + \vec{a}^2\vec{Z}_2 \\
\vec{Z}_0 + \vec{a}\vec{Z}_1 + \vec{a}^2\vec{Z}_2 & \vec{Z}_0 + \vec{a}^2\vec{Z}_1 + \vec{a}\vec{Z}_2 & \vec{Z}_0 + \vec{Z}_1 + \vec{Z}_2
\end{bmatrix}
$$

Where the transformation eigenvector $\vec{a} = e^{j2\pi/3}$ is used. Then, the impedance matrix is linearly inverted 
to finally find the admittance of the generators:

$$
\vec{Y}_{\text{gen}} = \dfrac{1}{\vec{Z}_{\text{gen}}}
$$

Finally, the only remaining admittance to be obtained is that of the fault itself. For instance, in the case of a
phase-to-earth fault, this impedance must be connected between the affected phase and earth. This fault impedance
$\vec{Z}_{f}$ shall be specified by the VeraGrid user on the bus on which the short-circuit is to be simulated, as well
as the short-circuit type and the affected phases. Again, this impedance will be inverted to obtain the fault admittance:

$$
\vec{Y}_{f} = \dfrac{1}{\vec{Z}_{f}}
$$

Thus, the total linearised admittance will be equal to the sum of the admittance of the branches, the loads, the
generators, and the fault admittance:

$$
\vec{Y}_{\text{linear}} = \vec{Y}_b + \vec{Y}_{\text{loads}} + \vec{Y}_{\text{gen}} + \vec{Y}_{f}
$$

### Induced Electromotive Force

Another key parameter that must be transferred from the power flow to the short-circuit analysis is the induced
electromotive force (EMF) in the generators, $\vec{E}$, as this is the only voltage that will not change during the
fault. The electromotive force depends on the flux induced in the machine's rotor, and therefore on the excitation
current. It can be assumed that the internal voltage $\vec{E}$ of the generator remains constant during the duration
of the fault. The generator could be modelled during the short-circuit using the classic Thévenin equivalent, that is,
as an ideal voltage source in series with the generator’s impedance, as shown in the electrical circuit of figure bellow:

<div style="text-align: center;">
    <img src="https://github.com/SanPen/VeraGrid/blob/master/doc/md_source/figures/3ph_thevenin.png?raw=true"
    alt="Generator's Thevenin"
    title="Generator's Thevenin"
    width="50%"/>
</div>

This circuit allows us to obtain the value of the induced electromotive force, given the voltage $\vec{U}_{pf}$ and
power $\vec{S}_{pf}$ before the fault at the generator’s output bus:

$$
\vec{E} = \vec{U}_{pf} + \vec{Z}_{\text{gen}} \cdot \vec{I}_{pf} = \vec{U}_{pf} + \dfrac{\vec{S}_{pf}^*}{\vec{Y}_{\text{gen}} \cdot \vec{U}_{pf}^*}
$$

### Norton Current and Short-Circuit Voltage

However, this would require to add a fictitious bus into the original system between the generator’s impedance and the
ideal voltage source. This presents a significant challenge because both the values of the power flow voltage vector
$\vec{U}_{pf}$ and the already linearised admittance matrix $\vec{Y}_{\text{linear}}$ are referenced by bus, and all
these connections would be more difficult to handle. Therefore, the generator is modelled using its Norton equivalent,
that is, an ideal current source in parallel with the generator’s impedance, as shown in the following schematic:

<div style="text-align: center;">
    <img src="https://github.com/SanPen/VeraGrid/blob/master/doc/md_source/figures/3ph_norton.png?raw=true"
    alt="Generator's Norton"
    title="Generator's Norton"
    width="40%"/>
</div>

The Norton current source will take the value of the internal voltage multiplied by its admittance:

$$
\vec{I}_{N} = \vec{Y}_{\text{gen}} \cdot \ \vec{E}
$$

This Norton current vector will be of size $n$ buses, but only the nodes with a connected generator will have these
founded values, while the rest will simply have a value of zero. Finally, this current vector $\vec{I}_{N}$ will be
multiplied by the inverse of the linearised admittance matrix $\vec{Y}_{\text{linear}}$ of size $n \times n$,
resulting in the short-circuit voltage vector for the different buses:

$$
\vec{U}_{sc} = \vec{Y}_{\text{linear}}^{-1} \cdot \vec{I}_{N}
$$

### Fault connections and the meaning of fault impedance

`ShortCircuitEvent.r_fault` and `x_fault` define **one complex impedance**
$z_f=r_f+jx_f$ in per unit on the system MVA base and the faulted bus's
line-to-line voltage base. For values in ohms, use
$Z_{\rm base}=V_{\rm LL,kV}^2/S_{\rm base,MVA}$ and
$z_f=Z_{f,\Omega}/Z_{\rm base}$. For example, on a 100 MVA, 20 kV base,
$Z_{\rm base}=4\ \Omega$, so $2+j1\ \Omega$ is $0.5+j0.25$ p.u.

The position of $z_f$ matters. The sketches below show **the fault network
connected at the faulted bus**, not the source or transmission network. A,
B and C are conductors; `G` is the ground reference; `o` is an isolated
connection point. The same $z_f$ is used in each marked branch:

```text
LG: one phase to ground               LL: two phases connected together

  A ----[ zf ]---- G                   B ----[ zf ]---- C
  B   (healthy)                        A   (healthy)
  C   (healthy)

LLG: two separate phase-ground impedances

  B ----[ zf ]---- G
  C ----[ zf ]---- G                  A   (healthy)

  NOT this different circuit:          B ----+
                                               +----[ zf ]---- G
                                       C ----+

LLL: three phases, no ground            LLLG: three phase-ground branches

          A                                  A ----[ zf ]---- G
         / \                                 B ----[ zf ]---- G
      [3zf] [3zf]                            C ----[ zf ]---- G
       /       \
      B--[3zf]--C

  Equivalent floating star: A, B and C each connect through zf to o;
  o is NOT connected to ground. Every side of the equivalent delta is 3zf.
```

For `LLG`, $z_f$ is **not** a single impedance shared by two directly
shorted phases. For `LLL`, it is the **per-phase star-equivalent impedance**,
not the impedance of each side of the delta. Confusing these definitions
changes results for finite impedance. In particular, a delta with $z_f$ per
side is a different circuit, equivalent to $z_f/3$ per star arm.

For balanced source and network impedances, `LLL` and `LLLG` have the same
positive-sequence current for the same $z_f$. They are still different physical
networks: the floating LLL star has no ground connection, while LLLG does.
For an unbalanced phase-domain network their results need not coincide.

The sequence method computes LG for phase A and LL/LLG for B-C internally,
then rotates zero- and negative-sequence quantities and the reported current
to the selected phases. For legacy events with `phases=abc` on an unbalanced
fault, the historical A or B-C convention remains in effect. The phase method
requires a phase selection consistent with the fault. The sequence method
assumes a sequence-model network and a balanced pre-fault state; use the phase
method for intrinsically unbalanced networks.
`MethodShortCircuit.sequences_vsc` is a separate converter-limited,
positive-sequence solver. It supports balanced `LLL` and `LLLG` only; it
rejects `LG`, `LL`, and `LLG` rather than modelling an unbalanced fault as a
three-phase fault. The comparisons below concern `sequences` and `phases`.

**Compatibility:** LLG sequence calculations previously put $z_f$ in the
common ground path; LLL phase calculations previously put $z_f$ on each delta
side. Those results change when $z_f$ is non-negligible. Existing saved events
retain their data but now use the connections shown above. A common-ground LLG
is a different topology and is not represented by these LLG event parameters.

#### Reproducing the OpenDSS comparison

OpenDSS `Fault` is a resistive element. In the following no-load example, the
20 kV source and feeder use the indicated sequence impedances in ohms. The
fault is at `F`; export currents after selecting one of the fault statements.
Phase A is node 1, B is node 2, C is node 3, and node 0 is ground.

```text
Clear
New Circuit.FaultComparison basekv=20 pu=1 phases=3 bus1=Source R1=0.2 X1=2 R0=0.4 X0=4
New Line.Feeder bus1=Source bus2=F phases=3 length=1 units=km R1=0.3 X1=1 R0=0.6 X0=2 C1=0 C0=0
! Insert exactly one statement from the table below here.
Set controlmode=off
Solve
Export currents fault_currents.csv
```

| Fault | Example OpenDSS statement for $z_f=2\ \Omega$ |
|---|---|
| LG A | `New Fault.Test phases=1 bus1=F.1 r=2` |
| LL B-C | `New Fault.Test phases=1 bus1=F.2 bus2=F.3 r=2` |
| LLG B-C | `New Fault.Test phases=2 bus1=F.2.3 r=2` |
| LLL | `New Fault.Test phases=3 bus1=F.1.2.3 bus2=F.2.3.1 r=6` |
| LLLG | `New Fault.Test phases=3 bus1=F.1.2.3 r=2` |

Change node numbers to select other phases. In LLL, `r=6` places 6 ohms on
each delta side, giving the requested 2 ohms per equivalent star arm. The
exported **receiving-end feeder currents into the fault**, in kA, include
2.40192 at −56.31° for LG A, 2.98142 at −153.43° for LL B, and 2.57868 at
−162.74° / 2.91267 at 59.65° for LLG B/C. LLL and LLLG each give 2.95689
at −50.19° in phase A. The automated test checks all three conductor choices,
both methods, the phase voltages, and all three OpenDSS phase currents.

For a complex impedance, use an OpenDSS `Reactor` instead of `Fault`, with the
same bus connections and `R=2 X=1`; use `R=6 X=3` for the LLL delta. The tests
also compare those independently exported values. OpenDSS cannot stamp a
zero-ohm `Fault`; VeraGrid's phase method bounds very small impedances at
$10^{-8}$ p.u. and its driver represents an exact zero by a small finite value.

For reproducibility, these are the OpenDSS feeder currents **into the fault**
for $z_f=2+j1\ \Omega$. Entries show magnitude in kA and angle in degrees;
`–` is zero. The test stores both magnitude and angle rather than comparing
only magnitudes, so an incorrect phase rotation cannot pass unnoticed.

| Fault | A | B | C |
|---|---:|---:|---:|
| LG A | 2.03771 ∠ −61.93° | – | – |
| LG B | – | 2.03771 ∠ 178.07° | – |
| LG C | – | – | 2.03771 ∠ 58.07° |
| LL AB | 2.62613 ∠ −36.80° | 2.62613 ∠ 143.20° | – |
| LL BC | – | 2.62613 ∠ −156.80° | 2.62613 ∠ 23.20° |
| LL CA | 2.62613 ∠ −96.80° | – | 2.62613 ∠ 83.20° |
| LLG AB | 2.19529 ∠ −51.17° | 2.38405 ∠ 173.26° | – |
| LLG BC | – | 2.19529 ∠ −171.17° | 2.38405 ∠ 53.26° |
| LLG CA | 2.38405 ∠ −66.74° | – | 2.19529 ∠ 68.83° |
| LLL | 2.44796 ∠ −57.99° | 2.44796 ∠ −177.99° | 2.44796 ∠ 62.01° |
| LLLG | 2.44796 ∠ −57.99° | 2.44796 ∠ −177.99° | 2.44796 ∠ 62.01° |

The sequence result `ICurrent` reports a single phasor: the affected phase
for LG, the first phase in the selected cyclic pair for LL, and the affected
phase with the greatest magnitude for LLG. For LLL/LLLG it reports phase A.
The phase method also exposes `ICurrentA`, `ICurrentB`, and `ICurrentC`.

The published [Sguerrero94 IEEE 9-bus exercise](https://github.com/Sguerrero94/veragrid-sistemas-potencia/tree/main/07-cortocircuito)
provides a further regression case: $Z_f=50+j25\ \Omega$ at 230 kV, and
1.1 p.u. equivalent voltage. It reports 1.455 kA for LLLG, 1.404 kA for LG,
1.633 kA for LL and 1.444 kA for the larger LLG phase current. Some missing
parameters were fitted to the reference, so agreement is **not independent
validation**. VeraGrid uses pre-fault power-flow voltage rather than directly
implementing the IEC 60909 equivalent-voltage procedure; the test scales the
linear fault solution to 1.1 p.u. as in the exercise.

### Single Line-to-Ground Fault (SLG)

A single line-to-ground fault (SLG) occurs when one phase conductor accidentally makes contact with the ground.
It is illustrated in the figure bellow for phase a, and the corresponding fault admittance matrix is given by:

$$
\vec{Y}_{f} =
\begin{bmatrix}
    \vec{Y}_{f}^a & 0 & 0 \\
    0 & 0 & 0 \\
    0 & 0 & 0 \\
\end{bmatrix}
$$

<div style="text-align: center;">
    <img src="https://github.com/SanPen/VeraGrid/blob/master/doc/md_source/figures/3ph_SLG.png?raw=true"
    alt="Single Line-to-Ground Fault (SLG)"
    title="Single Line-to-Ground Fault (SLG)"
    width="30%"/>
</div>

```python
import VeraGridEngine.api as gce
from VeraGridEngine.enumerations import FaultType, MethodShortCircuit, PhasesShortCircuit

grid.add_short_circuit_event(
    gce.ShortCircuitEvent(
        device=grid.buses[4],
        fault_type=FaultType.LG,
        method=MethodShortCircuit.phases,
        phases=PhasesShortCircuit.a
    )
)
```

### Line-to-Line Fault (LL)

A line-to-line fault (LL) occurs when two phase conductors come into contact with each other.
The following figure shows the fault between phases c and a, and the corresponding fault admittance matrix is given by:

$$
\vec{Y}_{f} =
\begin{bmatrix}
    \vec{Y}_{f}^{ca} & 0 & -\vec{Y}_{f}^{ca} \\
    0 & 0 & 0 \\
    -\vec{Y}_{f}^{ca} & 0 & \vec{Y}_{f}^{ca} \\
\end{bmatrix}
$$

<div style="text-align: center;">
    <img src="https://github.com/SanPen/VeraGrid/blob/master/doc/md_source/figures/3ph_LL.png?raw=true"
    alt="Line-to-Line Fault (LL)"
    title="Line-to-Line Fault (LL)"
    width="30%"/>
</div>

```python
import VeraGridEngine.api as gce
from VeraGridEngine.enumerations import FaultType, MethodShortCircuit, PhasesShortCircuit

grid.add_short_circuit_event(
    gce.ShortCircuitEvent(
        device=grid.buses[4],
        fault_type=FaultType.LL,
        method=MethodShortCircuit.phases,
        phases=PhasesShortCircuit.ca
    )
)
```

### Double Line-to-Ground Fault (DLG)

A double line-to-ground fault (DLG) occurs when two phase conductors simultaneously make contact with the ground.
The following figure illustrates the fault involving phases c and a, and the corresponding fault admittance matrix
is given by:

$$
\vec{Y}_{f} =
\begin{bmatrix}
    \vec{Y}_{f}^a & 0 & 0 \\
    0 & 0 & 0 \\
    0 & 0 & \vec{Y}_{f}^c \\
\end{bmatrix}
$$

<div style="text-align: center;">
    <img src="https://github.com/SanPen/VeraGrid/blob/master/doc/md_source/figures/3ph_DLG.png?raw=true"
    alt="Double Line-to-Ground Fault (DLG)"
    title="Double Line-to-Ground Fault (DLG)"
    width="40%"/>
</div>

```python
import VeraGridEngine.api as gce
from VeraGridEngine.enumerations import FaultType, MethodShortCircuit, PhasesShortCircuit

grid.add_short_circuit_event(
    gce.ShortCircuitEvent(
        device=grid.buses[4],
        fault_type=FaultType.LLG,
        method=MethodShortCircuit.phases,
        phases=PhasesShortCircuit.ca
    )
)
```

### Three-Phase Fault (LLL)

A three-phase (LLL) fault occurs when all three phase conductors come into contact with each other.
The following figure shows the fault between phases a, b, and c, and the corresponding fault admittance matrix is given by:

$$
\vec{Y}_{f} =
\begin{bmatrix}
    \vec{Y}_{f}^{ab} + \vec{Y}_{f}^{ca} & -\vec{Y}_{f}^{ab} & -\vec{Y}_{f}^{ca} \\
    -\vec{Y}_{f}^{ab} & \vec{Y}_{f}^{ab} + \vec{Y}_{f}^{bc} & -\vec{Y}_{f}^{bc} \\
    -\vec{Y}_{f}^{ca} & -\vec{Y}_{f}^{bc} & \vec{Y}_{f}^{bc} + \vec{Y}_{f}^{ca} \\
\end{bmatrix}
$$



<div style="text-align: center;">
    <img src="https://github.com/SanPen/VeraGrid/blob/master/doc/md_source/figures/3ph_LLL.png?raw=true"
    alt="Three-Phase Fault (LLL)"
    title="Three-Phase Fault (LLL)"
    width="40%"/>
</div>

```python
import VeraGridEngine.api as gce
from VeraGridEngine.enumerations import FaultType, MethodShortCircuit, PhasesShortCircuit

grid.add_short_circuit_event(
    gce.ShortCircuitEvent(
        device=grid.buses[4],
        fault_type=FaultType.LLL,
        method=MethodShortCircuit.phases,
        phases=PhasesShortCircuit.abc
    )
)
```

### Three-Phase-to-Ground Fault (LLLG)

A three-phase-to-ground (LLLG) fault occurs when all three-phase conductors come into simultaneous contact with the
ground. The following figure illustrates the fault involving phases a, b, and c, and the corresponding fault admittance
matrix is given by:

$$
\vec{Y}_{f} =
\begin{bmatrix}
    \vec{Y}_{f}^a & 0 & 0 \\
    0 & \vec{Y}_{f}^b & 0 \\
    0 & 0 & \vec{Y}_{f}^c \\
\end{bmatrix}
$$

<div style="text-align: center;">
    <img src="https://github.com/SanPen/VeraGrid/blob/master/doc/md_source/figures/3ph_LLLG.png?raw=true"
    alt="Three-Phase-to-Ground Fault (LLLG)"
    title="Three-Phase-to-Ground Fault (LLLG)"
    width="40%"/>
</div>

```python
import VeraGridEngine.api as gce
from VeraGridEngine.enumerations import FaultType, MethodShortCircuit, PhasesShortCircuit

grid.add_short_circuit_event(
    gce.ShortCircuitEvent(
        device=grid.buses[4],
        fault_type=FaultType.LLLG,
        method=MethodShortCircuit.phases,
        phases=PhasesShortCircuit.abc
    )
)
```

### Benchmark - SLG Fault in the IEEE 13 Node Test Feeder

The short-circuit calculation method can be tested using the 13-bus test network, which was already constructed for
the power flow. As shown in the schematic of the figure bellow, a fault will be simulated on phase \textit{a} to earth
at bus 634 with two fault impedance values.

<div style="text-align: center;">
    <img src="https://github.com/SanPen/VeraGrid/blob/master/doc/md_source/figures/3ph_SC_IEEE_13.png?raw=true"
    alt="Short-Circuit at the IEEE 13 Node Test Feeder"
    title="Short-Circuit at the IEEE 13 Node Test Feeder"
    width="99%"/>
</div>

A generator has been added to bus 632, providing an equivalent power to the network to which the system was connected.
The sequence impedance values for the generator are $Z_1 = 0.004 + 0.5j$ p.u. for the positive sequence,
$Z_2 = 0.02 + 0.5j$ p.u. for the negative sequence, and $Z_0 = 0.01 + 0.08j$ p.u. for the zero sequence.

```python
import VeraGridEngine.api as gce
from VeraGridEngine import WindingType, ShuntConnectionType
import numpy as np
from VeraGridEngine.enumerations import FaultType, MethodShortCircuit, PhasesShortCircuit

logger = gce.Logger()

grid = gce.MultiCircuit()
grid.fBase = 60

# ----------------------------------------------------------------------------------------------------------------------
# Buses
# ----------------------------------------------------------------------------------------------------------------------
bus_632 = gce.Bus(name='632', Vnom=4.16, xpos=0, ypos=0)
bus_632.is_slack = True
grid.add_bus(obj=bus_632)
gen = gce.Generator(vset=1.0, r1=0.004, x1=0.5, r2=0.02, x2=0.5, r0=0.01, x0=0.08)
grid.add_generator(bus=bus_632, api_obj=gen)

bus_645 = gce.Bus(name='645', Vnom=4.16, xpos=-100 * 5, ypos=0)
grid.add_bus(obj=bus_645)

bus_646 = gce.Bus(name='646', Vnom=4.16, xpos=-200 * 5, ypos=0)
grid.add_bus(obj=bus_646)

bus_633 = gce.Bus(name='633', Vnom=4.16, xpos=100 * 5, ypos=0)
grid.add_bus(obj=bus_633)

# Affected Bus 634 -----------------------------------------------------------------------------------------------------
bus_634 = gce.Bus(name='634', Vnom=0.48, xpos=200 * 5, ypos=0, r_fault=0.1)
grid.add_bus(obj=bus_634)
# ----------------------------------------------------------------------------------------------------------------------

bus_671 = gce.Bus(name='671', Vnom=4.16, xpos=0, ypos=100 * 5)
grid.add_bus(obj=bus_671)

bus_684 = gce.Bus(name='684', Vnom=4.16, xpos=-100 * 5, ypos=100 * 5)
grid.add_bus(obj=bus_684)

bus_611 = gce.Bus(name='611', Vnom=4.16, xpos=-200 * 5, ypos=100 * 5)
grid.add_bus(obj=bus_611)

bus_675 = gce.Bus(name='675', Vnom=4.16, xpos=200 * 5, ypos=100 * 5)
grid.add_bus(obj=bus_675)

bus_680 = gce.Bus(name='680', Vnom=4.16, xpos=0, ypos=200 * 5)
grid.add_bus(obj=bus_680)

bus_652 = gce.Bus(name='652', Vnom=4.16, xpos=-100 * 5, ypos=200 * 5)
grid.add_bus(obj=bus_652)

# ----------------------------------------------------------------------------------------------------------------------
# Impedances [Ohm/km]
# ----------------------------------------------------------------------------------------------------------------------
z_601 = np.array([
    [0.3465 + 1j * 1.0179, 0.1560 + 1j * 0.5017, 0.1580 + 1j * 0.4236],
    [0.1560 + 1j * 0.5017, 0.3375 + 1j * 1.0478, 0.1535 + 1j * 0.3849],
    [0.1580 + 1j * 0.4236, 0.1535 + 1j * 0.3849, 0.3414 + 1j * 1.0348]
], dtype=complex) / 1.60934

z_602 = np.array([
    [0.7526 + 1j * 1.1814, 0.1580 + 1j * 0.4236, 0.1560 + 1j * 0.5017],
    [0.1580 + 1j * 0.4236, 0.7475 + 1j * 1.1983, 0.1535 + 1j * 0.3849],
    [0.1560 + 1j * 0.5017, 0.1535 + 1j * 0.3849, 0.7436 + 1j * 1.2112]
], dtype=complex) / 1.60934

z_603 = np.array([
    [1.3294 + 1j * 1.3471, 0.2066 + 1j * 0.4591],
    [0.2066 + 1j * 0.4591, 1.3238 + 1j * 1.3569]
], dtype=complex) / 1.60934

z_604 = np.array([
    [1.3238 + 1j * 1.3569, 0.2066 + 1j * 0.4591],
    [0.2066 + 1j * 0.4591, 1.3294 + 1j * 1.3471]
], dtype=complex) / 1.60934

z_605 = np.array([
    [1.3292 + 1j * 1.3475]
], dtype=complex) / 1.60934

z_606 = np.array([
    [0.7982 + 1j * 0.4463, 0.3192 + 1j * 0.0328, 0.2849 + 1j * -0.0143],
    [0.3192 + 1j * 0.0328, 0.7891 + 1j * 0.4041, 0.3192 + 1j * 0.0328],
    [0.2849 + 1j * -0.0143, 0.3192 + 1j * 0.0328, 0.7982 + 1j * 0.4463]
], dtype=complex) / 1.60934

z_607 = np.array([
    [1.3425 + 1j * 0.5124]
], dtype=complex) / 1.60934

# ----------------------------------------------------------------------------------------------------------------------
# Admittances [S/km]
# ----------------------------------------------------------------------------------------------------------------------
y_601 = np.array([
    [1j * 6.2998, 1j * -1.9958, 1j * -1.2595],
    [1j * -1.9958, 1j * 5.9597, 1j * -0.7417],
    [1j * -1.2595, 1j * -0.7417, 1j * 5.6386]
], dtype=complex) / 10 ** 6 / 1.60934

y_602 = np.array([
    [1j * 5.6990, 1j * -1.0817, 1j * -1.6905],
    [1j * -1.0817, 1j * 5.1795, 1j * -0.6588],
    [1j * -1.6905, 1j * -0.6588, 1j * 5.4246]
], dtype=complex) / 10 ** 6 / 1.60934

y_603 = np.array([
    [1j * 4.7097, 1j * -0.8999],
    [1j * -0.8999, 1j * 4.6658]
], dtype=complex) / 10 ** 6 / 1.60934

y_604 = np.array([
    [1j * 4.6658, 1j * -0.8999],
    [1j * -0.8999, 1j * 4.7097]
], dtype=complex) / 10 ** 6 / 1.60934

y_605 = np.array([
    [1j * 4.5193]
], dtype=complex) / 10 ** 6 / 1.60934

y_606 = np.array([
    [1j * 96.8897, 1j * 0.0000, 1j * 0.0000],
    [1j * 0.0000, 1j * 96.8897, 1j * 0.0000],
    [1j * 0.0000, 1j * 0.0000, 1j * 96.8897]
], dtype=complex) / 10 ** 6 / 1.60934

y_607 = np.array([
    [1j * 88.9912]
], dtype=complex) / 10 ** 6 / 1.60934

# ----------------------------------------------------------------------------------------------------------------------
# Loads
# ----------------------------------------------------------------------------------------------------------------------
load_634 = gce.Load(P1=0.160,
                    Q1=0.110,
                    P2=0.120,
                    Q2=0.090,
                    P3=0.120,
                    Q3=0.090)
load_634.conn = ShuntConnectionType.GroundedStar
grid.add_load(bus=bus_634, api_obj=load_634)

load_645 = gce.Load(P1=0.0,
                    Q1=0.0,
                    P2=0.170,
                    Q2=0.125,
                    P3=0.0,
                    Q3=0.0)
load_645.conn = ShuntConnectionType.GroundedStar
grid.add_load(bus=bus_645, api_obj=load_645)

load_646 = gce.Load(G1=0.0,
                    B1=0.0,
                    G2=0.230,
                    B2=-0.132,
                    G3=0.0,
                    B3=0.0)
load_646.conn = ShuntConnectionType.Delta
grid.add_load(bus=bus_646, api_obj=load_646)

load_652 = gce.Load(G1=0.128,
                    B1=-0.086,
                    G2=0.0,
                    B2=0.0,
                    G3=0.0,
                    B3=0.0)
load_652.conn = ShuntConnectionType.GroundedStar
grid.add_load(bus=bus_652, api_obj=load_652)

load_671 = gce.Load(P1=0.385,
                    Q1=0.220,
                    P2=0.385,
                    Q2=0.220,
                    P3=0.385,
                    Q3=0.220)
load_671.conn = ShuntConnectionType.Delta
grid.add_load(bus=bus_671, api_obj=load_671)

load_675 = gce.Load(P1=0.485,
                    Q1=0.190,
                    P2=0.068,
                    Q2=0.060,
                    P3=0.290,
                    Q3=0.212)
load_675.conn = ShuntConnectionType.GroundedStar
grid.add_load(bus=bus_675, api_obj=load_675)

load_671_692 = gce.Load(Ir1=0.0,
                        Ii1=0.0,
                        Ir2=0.0,
                        Ii2=0.0,
                        Ir3=0.170,
                        Ii3=0.151)
load_671_692.conn = ShuntConnectionType.Delta
grid.add_load(bus=bus_671, api_obj=load_671_692)

load_611 = gce.Load(Ir1=0.0,
                    Ii1=0.0,
                    Ir2=0.0,
                    Ii2=0.0,
                    Ir3=0.170,
                    Ii3=0.080)
load_611.conn = ShuntConnectionType.GroundedStar
grid.add_load(bus=bus_611, api_obj=load_611)

load_632_distrib = gce.Load(P1=0.017 / 2,
                            Q1=0.010 / 2,
                            P2=0.066 / 2,
                            Q2=0.038 / 2,
                            P3=0.117 / 2,
                            Q3=0.068 / 2)
load_632_distrib.conn = ShuntConnectionType.GroundedStar
grid.add_load(bus=bus_632, api_obj=load_632_distrib)

load_671_distrib = gce.Load(P1=0.017 / 2,
                            Q1=0.010 / 2,
                            P2=0.066 / 2,
                            Q2=0.038 / 2,
                            P3=0.117 / 2,
                            Q3=0.068 / 2)
load_671_distrib.conn = ShuntConnectionType.GroundedStar
grid.add_load(bus=bus_671, api_obj=load_671_distrib)

# ----------------------------------------------------------------------------------------------------------------------
# Capacitors
# ----------------------------------------------------------------------------------------------------------------------
cap_675 = gce.Shunt(B1=0.2,
                    B2=0.2,
                    B3=0.2)
cap_675.conn = ShuntConnectionType.GroundedStar
grid.add_shunt(bus=bus_675, api_obj=cap_675)

cap_611 = gce.Shunt(B1=0.0,
                    B2=0.0,
                    B3=0.1)
cap_611.conn = ShuntConnectionType.GroundedStar
grid.add_shunt(bus=bus_611, api_obj=cap_611)

# ----------------------------------------------------------------------------------------------------------------------
# Line Configurations
# ----------------------------------------------------------------------------------------------------------------------
config_601 = gce.create_known_abc_overhead_template(name='Config. 601',
                                                    z_abc=z_601,
                                                    ysh_abc=y_601,
                                                    phases=np.array([1, 2, 3]),
                                                    Vnom=4.16,
                                                    frequency=60)
grid.add_overhead_line(config_601)

config_602 = gce.create_known_abc_overhead_template(name='Config. 602',
                                                    z_abc=z_602,
                                                    ysh_abc=y_602,
                                                    phases=np.array([1, 2, 3]),
                                                    Vnom=4.16,
                                                    frequency=60)
grid.add_overhead_line(config_602)

config_603 = gce.create_known_abc_overhead_template(name='Config. 603',
                                                    z_abc=z_603,
                                                    ysh_abc=y_603,
                                                    phases=np.array([2, 3]),
                                                    Vnom=4.16,
                                                    frequency=60)
grid.add_overhead_line(config_603)

config_604 = gce.create_known_abc_overhead_template(name='Config. 604',
                                                    z_abc=z_604,
                                                    ysh_abc=y_604,
                                                    phases=np.array([1, 3]),
                                                    Vnom=4.16,
                                                    frequency=60)
grid.add_overhead_line(config_604)

config_605 = gce.create_known_abc_overhead_template(name='Config. 605',
                                                    z_abc=z_605,
                                                    ysh_abc=y_605,
                                                    phases=np.array([3]),
                                                    Vnom=4.16,
                                                    frequency=60)
grid.add_overhead_line(config_605)

config_606 = gce.create_known_abc_overhead_template(name='Config. 606',
                                                    z_abc=z_606,
                                                    ysh_abc=y_606,
                                                    phases=np.array([1, 2, 3]),
                                                    Vnom=4.16,
                                                    frequency=60)
grid.add_overhead_line(config_606)

config_607 = gce.create_known_abc_overhead_template(name='Config. 607',
                                                    z_abc=z_607,
                                                    ysh_abc=y_607,
                                                    phases=np.array([1]),
                                                    Vnom=4.16,
                                                    frequency=60)
grid.add_overhead_line(config_607)

# ----------------------------------------------------------------------------------------------------------------------
# Lines and Transformers
# ----------------------------------------------------------------------------------------------------------------------
line_632_645 = gce.Line(bus_from=bus_632,
                        bus_to=bus_645,
                        length=500 * 0.0003048)
line_632_645.apply_template(config_603, grid.Sbase, grid.fBase, logger)
grid.add_line(obj=line_632_645)

line_645_646 = gce.Line(bus_from=bus_645,
                        bus_to=bus_646,
                        length=300 * 0.0003048)
line_645_646.apply_template(config_603, grid.Sbase, grid.fBase, logger)
grid.add_line(obj=line_645_646)

line_632_633 = gce.Line(bus_from=bus_632,
                        bus_to=bus_633,
                        length=500 * 0.0003048)
line_632_633.apply_template(config_602, grid.Sbase, grid.fBase, logger)
grid.add_line(obj=line_632_633)

XFM_1 = gce.Transformer2W(name='XFM-1',
                          bus_from=bus_633,
                          bus_to=bus_634,
                          HV=4.16,
                          LV=0.48,
                          nominal_power=0.5,
                          rate=0.5,
                          r=1.1 * 2,
                          x=2 * 2)
XFM_1.conn_f = WindingType.GroundedStar
XFM_1.conn_t = WindingType.GroundedStar
grid.add_transformer2w(XFM_1)

line_632_671 = gce.Line(bus_from=bus_632,
                        bus_to=bus_671,
                        length=2000 * 0.0003048)
line_632_671.apply_template(config_601, grid.Sbase, grid.fBase, logger)
grid.add_line(obj=line_632_671)

line_671_684 = gce.Line(bus_from=bus_671,
                        bus_to=bus_684,
                        length=300 * 0.0003048)
line_671_684.apply_template(config_604, grid.Sbase, grid.fBase, logger)
grid.add_line(obj=line_671_684)

line_684_611 = gce.Line(bus_from=bus_684,
                        bus_to=bus_611,
                        length=300 * 0.0003048)
line_684_611.apply_template(config_605, grid.Sbase, grid.fBase, logger)
grid.add_line(obj=line_684_611)

line_671_675 = gce.Line(bus_from=bus_671,
                        bus_to=bus_675,
                        length=500 * 0.0003048)
line_671_675.apply_template(config_606, grid.Sbase, grid.fBase, logger)
grid.add_line(obj=line_671_675)

line_684_652 = gce.Line(bus_from=bus_684,
                        bus_to=bus_652,
                        length=800 * 0.0003048)
line_684_652.apply_template(config_607, grid.Sbase, grid.fBase, logger)
grid.add_line(obj=line_684_652)

line_671_680 = gce.Line(bus_from=bus_671,
                        bus_to=bus_680,
                        length=1000 * 0.0003048)
line_671_680.apply_template(config_601, grid.Sbase, grid.fBase, logger)
grid.add_line(obj=line_671_680)

# ----------------------------------------------------------------------------------------------------------------------
# Run power flow
# ----------------------------------------------------------------------------------------------------------------------
res_pf = gce.power_flow(grid=grid, options=gce.PowerFlowOptions(three_phase_unbalanced=True))

# ----------------------------------------------------------------------------------------------------------------------
# Short-circuit
# ----------------------------------------------------------------------------------------------------------------------

grid.add_short_circuit_event(
    gce.ShortCircuitEvent(
        device=grid.buses[4],
        fault_type=FaultType.LG,
        method=MethodShortCircuit.phases,
        phases=PhasesShortCircuit.a
    )
)

sc_driver = gce.ShortCircuitDriver(grid=grid,
                                   options=gce.ShortCircuitOptions(),
                                   pf_options=gce.PowerFlowOptions(three_phase_unbalanced=True),
                                   pf_results=res_pf,
                                   pf_results3ph=None)
sc_driver.run()

res_sc = sc_driver.results
print(res_sc.get_voltage_3ph_df())
```

The following figure shows the VeraGrid results for the voltage magnitude across the various system buses in the faulted
phase a. As expected, there is a sharp voltage drop at the affected bus (634), as well as a significant reduction at
the bus immediately upstream of the fault (633), which becomes more pronounced as the fault resistance decreases.

<div style="text-align: center;">
    <img src="https://github.com/SanPen/VeraGrid/blob/master/doc/md_source/figures/3ph_SC_phaseA.png?raw=true"
    alt="Short-Circuit results for phase a"
    title="Short-Circuit results for phase a"
    width="75%"/>
</div>

On the other hand, the following figures present the voltage profiles for the healthy phases b and c.
A slight voltage rise can be observed at the most affected buses (634 and 633), while the voltage decreases across the
remaining buses in the network.

<div style="text-align: center;">
    <img src="https://github.com/SanPen/VeraGrid/blob/master/doc/md_source/figures/3ph_SC_phaseB.png?raw=true"
    alt="Short-Circuit results for phase b"
    title="Short-Circuit results for phase b"
    width="75%"/>
</div>

<div style="text-align: center;">
    <img src="https://github.com/SanPen/VeraGrid/blob/master/doc/md_source/figures/3ph_SC_phaseC.png?raw=true"
    alt="Short-Circuit results for phase c"
    title="Short-Circuit results for phase c"
    width="75%"/>
</div>

## Short-Circuit in the Sequence Components

VeraGrid has also unbalanced short-circuit calculations in the sequence and rectangular components.

### API

 Now let's run a line-ground short circuit in the third bus of
the South island of New Zealand grid example from reference book
Computer Analysis of Power Systems by J. Arrillaga and C.P. Arnold.

```python
import os
import VeraGridEngine as gce

folder = os.path.join('..', 'Grids_and_profiles', 'grids')
fname = os.path.join(folder, 'South Island of New Zealand.veragrid')

grid = gce.open_file(filename=fname)

# Define fault index explicitly
fault_index = 2

# Run a Line-Ground short circuit on the bus at index 2
# Since we do not provide any power flow results, it will run one for us
results = gce.short_circuit(grid, fault_index, fault_type=gce.FaultType.LG)

print("Short circuit power: ", results.SCpower[fault_index])
```

A more elaborated way to run the simulation, controlling all the steps:

```python
import os
import VeraGridEngine as gce

folder = os.path.join('..', 'Grids_and_profiles', 'grids')
fname = os.path.join(folder, 'South Island of New Zealand.veragrid')

grid = gce.open_file(filename=fname)

pf_options = gce.PowerFlowOptions()
pf = gce.PowerFlowDriver(grid, pf_options)
pf.run()

fault_index = 2

grid.add_short_circuit_event(
    gce.ShortCircuitEvent(
        device=grid.buses[fault_index],
        fault_type=FaultType.LG,
        method=MethodShortCircuit.phases,
        phases=PhasesShortCircuit.a
    )
)

sc = gce.ShortCircuitDriver(grid, options=sc_options,
                            pf_options=pf_options,
                            pf_results=pf.results)
sc.run()

print("Short circuit power: ", sc.results.SCpower[fault_index])
```

Output:

```text
Short circuit power:  -217.00 MW - 680.35j MVAr
```

Sequence voltage, currents and powers are also available.

### Theory

The sequence-component short-circuit solver (`MethodShortCircuit.sequences`, implemented in `short_circuit_sequences.py`) uses **superposition from the solved pre-fault power flow** rather than a simplified IEC 60909 / ANSI impedance network.

#### Sequence Admittance Matrices ($Y_0, Y_1, Y_2$)

1. **Positive Sequence ($Y_1$):**
   - For balanced 3-phase faults (`short_circuit_ph3`), VeraGrid reuses the power-flow admittance matrix `nc.get_admittance_matrices().Ybus` (which includes branch series $R, X$, branch shunt $G, B$ line-charging admittances, transformer tap/phase-shift models, and per-bus shunts `nc.get_Yshunt_bus_pu()`), and adds the positive-sequence shunt admittances of generators, batteries, and synchronous condensers (`get_Yshunt(seq=1)`).
   - For unbalanced faults (`short_circuit_unbalanced`), `compute_admittances_seq(..., seq=1)` builds $Y_1$ with branch $R, X, G, B$, transformer vector-group clock rotation $e^{j \pi k / 6}$, `nc.get_Yshunt_bus_pu()`, and generator/battery/synchronous-condenser positive-sequence admittances.
2. **Negative Sequence ($Y_2$):**
   - Built via `compute_admittances_seq(..., seq=2)` using branch $R_2, X_2, G_2, B_2$, opposite transformer clock rotation $e^{-j \pi k / 6}$, and `get_Yshunt(seq=2)` for generators, batteries, and synchronous condensers.
   - Note that `nc.get_Yshunt_bus_pu()` (bus shunts and shunt devices) is **only** included in $Y_1$, not in $Y_0$ or $Y_2$, because `NumericalCircuit` shunt bus data does not carry separate zero/negative-sequence parameters.
3. **Zero Sequence ($Y_0$):**
   - Built via `compute_admittances_seq(..., seq=0)` using branch $R_0, X_0, G_0, B_0$, transformer winding grounding/connection rules (`compute_zero_sequence_series_admittances`, where ungrounded star or delta windings block the zero-sequence series path), and `get_Yshunt(seq=0)` for generators, batteries, and synchronous condensers.
4. **Comparison with IEC 60909 / ANSI (e.g., PowerFactory / PTW):**
   - Because VeraGrid retains branch shunt susceptances $B$ (line charging) and bus shunts in $Y_1$ (and $G_0/B_0, G_2/B_2$ on branches) and uses the pre-fault power-flow voltage $\mathbf{V}_{\text{pre}}$ (without a voltage factor $c$), results in high-impedance converter-dominated grids can differ from IEC 60909 calculations where line capacitances and shunts are neglected.

#### Pre-Fault Voltages

Both `short_circuit_ph3` and `short_circuit_unbalanced` use the solved pre-fault positive-sequence voltage vector $\mathbf{V}_{\text{pre}}$ directly from the power flow (`Vpf`), which already accounts for slack-bus angles and transformer tap/vector-group phase shifts.

### 3-Phase Short Circuit (`calc_short_circuit_seq_3p`)

For a balanced 3-phase fault (`FaultType.LLL` or `FaultType.LLLG`) at bus $i$ with fault impedance $z_f$:

1. **Thévenin Impedance at the Faulted Bus:**
   Solve $Y_1 \mathbf{Z}_{\text{col}} = \mathbf{e}_i$ via `safe_spsolve`, and extract the diagonal Thévenin impedance $Z_{ii} = \mathbf{Z}_{\text{col}}[i]$.
2. **Fault Current Injection (p.u.):**
   $$
   I_{f,\text{pu}} = \frac{V_{\text{pre}, i}}{Z_{ii} + z_f}
   $$
   Form the injection vector $\mathbf{I}_f$ with $\mathbf{I}_f[i] = I_{f,\text{pu}}$ and zero elsewhere.
3. **Post-Fault Bus Voltages (p.u.):**
   Solve $Y_1 \Delta \mathbf{V} = \mathbf{I}_f$ and apply superposition:
   $$
   \mathbf{V}_{\text{post}} = \mathbf{V}_{\text{pre}} - \Delta \mathbf{V}
   $$
4. **Reported Bus Fault Current and Short-Circuit Power (`ICurrent`, `SCpower`):**
   Both `ICurrent` (kA) and `SCpower` (MVA) are populated **only at the faulted bus $i$** (all non-faulted buses remain zero):
   $$
   I_{\text{base}, i} = \frac{S_{\text{base}}}{\sqrt{3}\, V_{\text{nom}, i}}, \qquad
   \text{ICurrent}[i] = I_{\text{base}, i} \cdot I_{f,\text{pu}}, \qquad
   \text{SCpower}[i] = S_{\text{base}} \cdot V_{\text{pre}, i} \cdot I_{f,\text{pu}}^*
   $$
   where $S_{\text{base}}$ is in MVA and $V_{\text{nom}, i}$ is the nominal line-to-line voltage in kV.

### Unbalanced Short Circuits (`calc_short_circuit_seq_unbalanced`)

For `FaultType.LG`, `FaultType.LL`, and `FaultType.LLG` at bus $i$ with fault impedance $z_f$ and pre-fault positive-sequence voltage $V_{\text{pre}, i}$:

1. **Sequence Thévenin Impedances:**
   Solve $Y_0 \mathbf{Z}_0 = \mathbf{e}_i$, $Y_1 \mathbf{Z}_1 = \mathbf{e}_i$, $Y_2 \mathbf{Z}_2 = \mathbf{e}_i$ to obtain $Z_{\text{th}0}, Z_{\text{th}1}, Z_{\text{th}2}$ at bus $i$.
2. **Sequence Fault Currents (p.u.):**
   - **Single Line-to-Ground (`LG`, phase $a$):**
     $$
     I_0 = I_1 = I_2 = \frac{V_{\text{pre}, i}}{Z_{\text{th}0} + Z_{\text{th}1} + Z_{\text{th}2} + 3 z_f}
     $$
   - **Line-to-Line (`LL`, phases $b$–$c$):**
     $$
     I_0 = 0, \qquad I_1 = \frac{V_{\text{pre}, i}}{Z_{\text{th}1} + Z_{\text{th}2} + z_f}, \qquad I_2 = -I_1
     $$
   - **Double Line-to-Ground (`LLG`, phases $b$–$c$–ground):**
     Each faulted conductor has its own $z_f$ to ground. Since $I_a=0$,
     $I_0+I_1+I_2=0$. Eliminating the fault-point voltages gives the positive
     sequence $Z_{\rm th1}+z_f$ in series with the parallel combination of
     $Z_{\rm th2}+z_f$ and $Z_{\rm th0}+z_f$:
     $$
     I_1 = \frac{V_{\text{pre}, i}}{Z_{\text{th}1}+z_f + \dfrac{(Z_{\text{th}2}+z_f)(Z_{\text{th}0}+z_f)}{Z_{\text{th}2} + Z_{\text{th}0} + 2 z_f}}, \qquad
     I_0 = -I_1 \frac{Z_{\text{th}2}+z_f}{Z_{\text{th}2} + Z_{\text{th}0} + 2 z_f}, \qquad
     I_2 = -I_1 \frac{Z_{\text{th}0}+z_f}{Z_{\text{th}2} + Z_{\text{th}0} + 2 z_f}
     $$
3. **Post-Fault Sequence Voltages:**
   Solve $Y_0 \Delta \mathbf{V}_0 = \mathbf{I}_{0,\text{vec}}$, $Y_1 \Delta \mathbf{V}_1 = \mathbf{I}_{1,\text{vec}}$, $Y_2 \Delta \mathbf{V}_2 = \mathbf{I}_{2,\text{vec}}$, then:
   $$
   \mathbf{V}_0 = -\Delta \mathbf{V}_0, \qquad \mathbf{V}_1 = \mathbf{V}_{\text{pre}} - \Delta \mathbf{V}_1, \qquad \mathbf{V}_2 = -\Delta \mathbf{V}_2
   $$
4. **Phase Fault Current (`ICurrent`) and Short-Circuit Power (`SCpower`):**
   Sequence fault currents are converted to the faulted phase current in p.u. using Fortescue's operator $a = e^{j 2\pi / 3}$:
   - **`LG`:** $I_{f,\text{pu}} = I_a = I_0 + I_1 + I_2 = 3 I_1$
   - **`LL`:** $I_{f,\text{pu}} = I_b = I_0 + a^2 I_1 + a I_2 = -j\sqrt{3}\, I_1$
   - **`LLG`:** $I_b = I_0 + a^2 I_1 + a I_2$ and $I_c = I_0 + a I_1 + a^2 I_2$; `ICurrent[i]` reports the faulted phase with the larger current magnitude.

   Scaling to physical units at the faulted bus $i$ uses the same three-phase line base current $I_{\text{base}, i} = S_{\text{base}} / (\sqrt{3}\, V_{\text{nom}, i})$:
   $$
   \text{ICurrent}[i] = I_{\text{base}, i} \cdot I_{f,\text{pu}}, \qquad
   \text{SCpower}[i] = S_{\text{base}} \cdot V_{\text{pre}, i} \cdot I_{f,\text{pu}}^*
   $$

### Singular Matrix Handling and `fault_solved`

If any sequence admittance matrix (most commonly $Y_0$ when no generator, external grid, or grounded transformer provides a zero-sequence path) is singular, `safe_spsolve` catches the rank/singularity error, logs `"Short-circuit matrix is singular"` to `logger`, and returns zero fallback fault currents and powers. `ShortCircuitDriver` checks whether the solve completed without new logger errors and sets `results.fault_solved[k_sc] = 0` on failure (and `1` on a valid solve), allowing downstream tools such as protection coordination to distinguish a failed solve from a zero-current fault.

### Benchmark — Sequence Faults vs. OpenDSS-C

The sequence-component solver (`MethodShortCircuit.sequences`) is benchmarked in `tests/ShortCircuit/test_opendss_sequence_benchmark.py` against **OpenDSS-C 10.0.0.1** on a 4-bus, dual-voltage (115 kV / 20 kV) system with a **Dyn1** transformer (`vector_group_number=1`, $-30^\circ$ phase shift and zero-sequence isolation on the 115 kV delta side, grounded star on the 20 kV side) and faults applied at bus `B4` (20 kV):

```dss
Clear
New Circuit.SC_Benchmark basekv=115 pu=1.00 phases=3 bus1=B1 R1=0.66125 X1=6.6125 R0=1.3225 X0=13.225
New Line.L12 bus1=B1 bus2=B2 phases=3 R1=1.3225 X1=13.225 R0=3.9675 X0=39.675 C1=0 C0=0 units=km length=1
New Transformer.T23 phases=3 windings=2 xhl=8.0 %loadloss=0.8
~ wdg=1 bus=B2 conn=delta kv=115 kva=100000
~ wdg=2 bus=B3 conn=wye   kv=20  kva=100000
New Line.L34 bus1=B3 bus2=B4 phases=3 R1=0.08 X1=0.60 R0=0.24 X0=1.80 C1=0 C0=0 units=km length=1
Set Voltagebases=[115 20]
Calcvoltagebases
Solve
```

| Fault Case at `B4` (20 kV) | OpenDSS-C ($I_k$ [kA], $\angle$ [deg]) | VeraGrid (`ICurrent` [kA], $\angle$ [deg]) |
| :--- | :---: | :---: |
| `LLL` bolted ($R_f \approx 0\ \Omega$) | $7.54854\ \angle -113.54^\circ$ | $7.54854\ \angle -113.54^\circ$ |
| `LLL` with $R_f = 2.0\ \Omega$ | $4.35566\ \angle -64.98^\circ$ | $4.35566\ \angle -64.98^\circ$ |
| `LG` bolted (phase $a$) | $6.66604\ \angle -113.19^\circ$ | $6.66604\ \angle -113.19^\circ$ |
| `LL` bolted (phases $b$–$c$) | $6.53723\ \angle\ 156.46^\circ$ | $6.53723\ \angle\ 156.46^\circ$ |
| `LLG` bolted (phases $b$–$c$–g) | $7.21587\ \angle\ 132.03^\circ$ | $7.21588\ \angle\ 132.03^\circ$ |

#### Example 2 — 20 kV 50 km Capacitive Feeder with Fault Resistance ($R_f = 1.5\ \Omega$)

This case verifies that branch shunt capacitances (`C1 = 12 nF/km`, `C0 = 6 nF/km` at 60 Hz) and non-zero fault impedance $Z_f$ on unbalanced faults match OpenDSS-C:

```dss
Clear
New Circuit.Ex2_Cap basekv=20 pu=1.00 phases=3 bus1=B1 R1=0.2 X1=2.0 R0=0.4 X0=4.0
New Line.L12 bus1=B1 bus2=B2 phases=3 R1=0.5 X1=3.0 R0=1.5 X0=9.0 C1=12.0 C0=6.0 units=km length=50
Set Voltagebases=[20]
Calcvoltagebases
Solve
```

| Fault Case at `B2` ($R_f = 1.5\ \Omega$) | OpenDSS-C ($I_k$ [A], $\angle$ [deg]) | VeraGrid (`ICurrent` [A], $\angle$ [deg]) |
| :--- | :---: | :---: |
| `LG` (phase $a$) | $44.816\ \angle -80.20^\circ$ | $44.796\ \angle -80.20^\circ$ |
| `LL` (phases $b$–$c$) | $64.866\ \angle -170.32^\circ$ | $64.836\ \angle -170.32^\circ$ |
| `LLG` (phase $c$ is largest) | $66.816\ \angle\ 23.80^\circ$ | Within 0.5% and 0.5° |

#### Example 3 — 138 kV Meshed 3-Bus, 2-Source Ring

This case validates multi-source meshed networks (two sources at `B1` and `B2` feeding a fault at `B3`):

```dss
Clear
New Circuit.Ex3_Mesh basekv=138 pu=1.00 phases=3 bus1=B1 R1=1.9044 X1=19.044 R0=3.8088 X0=38.088
New Vsource.S2 bus1=B2 basekv=138 pu=1.00 angle=0 phases=3 R1=2.8566 X1=28.566 R0=5.7132 X0=57.132
New Line.L12 bus1=B1 bus2=B2 phases=3 R1=3.8088 X1=38.088 R0=11.4264 X0=114.264 C1=0 C0=0 units=km length=1
New Line.L13 bus1=B1 bus2=B3 phases=3 R1=1.9044 X1=22.8528 R0=5.7132 X0=68.5584 C1=0 C0=0 units=km length=1
New Line.L23 bus1=B2 bus2=B3 phases=3 R1=2.8566 X1=28.566 R0=8.5698 X0=85.698 C1=0 C0=0 units=km length=1
Set Voltagebases=[138]
Calcvoltagebases
Solve
```

| Fault Case at `B3` (138 kV) | OpenDSS-C ($I_k$ [A], $\angle$ [deg]) | VeraGrid (`ICurrent` [A], $\angle$ [deg]) |
| :--- | :---: | :---: |
| `LLL` bolted | $3284.03\ \angle -84.58^\circ$ | $3284.03\ \angle -84.58^\circ$ |
| `LG` bolted (phase $a$) | $2176.68\ \angle -84.61^\circ$ | $2176.68\ \angle -84.61^\circ$ |
| `LL` bolted (phases $b$–$c$) | $2844.05\ \angle -174.58^\circ$ | $2844.05\ \angle -174.58^\circ$ |
| `LLG` bolted (phase $c$ max) | $2958.81\ \angle\ 21.39^\circ$ | $2958.82\ \angle\ 21.39^\circ$ |

<!-- BEGIN RESULTS REGISTERED PROPERTIES -->

## Registered Result Properties

### `ShortCircuitResults` registered properties

The short-circuit result stores sequence, phase, branch, HVDC, VSC, and fault-current quantities.

| Property | Type | Description |
|----------|------|-------------|
| `bus_names` | `StrVec` | Names aligned with bus-indexed result arrays. |
| `branch_names` | `StrVec` | Names aligned with branch-indexed result arrays. |
| `hvdc_names` | `StrVec` | Names aligned with HVDC line-indexed result arrays. |
| `sc_names` | `StrVec` | Names aligned with short-circuit element-indexed result arrays. |
| `bus_types` | `IntVec` | Bus type code used by the solved numerical model. |
| `F` | `IntVec` | Branch from-bus index for each branch. |
| `T` | `IntVec` | Branch to-bus index for each branch. |
| `hvdc_F` | `IntVec` | HVDC from-bus index for each HVDC line. |
| `hvdc_T` | `IntVec` | HVDC to-bus index for each HVDC line. |
| `bus_area_indices` | `IntVec` | Area index assigned to each bus. |
| `area_names` | `IntVec` | Area names or area identifiers used for inter-area aggregation. |
| `Sbus1` | `CxVec` | Complex bus power injection for positive sequence. |
| `voltage1` | `CxVec` | Complex bus voltage solution for positive sequence. |
| `Sf1` | `CxVec` | Complex branch power flow at the from side for positive sequence. |
| `St1` | `CxVec` | Complex branch power flow at the to side for positive sequence. |
| `If1` | `CxVec` | Complex branch current at the from side for positive sequence. |
| `It1` | `CxVec` | Complex branch current at the to side for positive sequence. |
| `Vbranch1` | `CxVec` | Complex branch voltage result for positive sequence. |
| `loading1` | `CxVec` | Loading result for positive sequence. |
| `losses1` | `CxVec` | Losses result for positive sequence. |
| `Sbus0` | `CxVec` | Complex bus power injection for zero sequence. |
| `voltage0` | `CxVec` | Complex bus voltage solution for zero sequence. |
| `Sf0` | `CxVec` | Complex branch power flow at the from side for zero sequence. |
| `St0` | `CxVec` | Complex branch power flow at the to side for zero sequence. |
| `If0` | `CxVec` | Complex branch current at the from side for zero sequence. |
| `It0` | `CxVec` | Complex branch current at the to side for zero sequence. |
| `Vbranch0` | `CxVec` | Complex branch voltage result for zero sequence. |
| `loading0` | `CxVec` | Loading result for zero sequence. |
| `losses0` | `CxVec` | Losses result for zero sequence. |
| `Sbus2` | `CxVec` | Complex bus power injection for negative sequence. |
| `voltage2` | `CxVec` | Complex bus voltage solution for negative sequence. |
| `Sf2` | `CxVec` | Complex branch power flow at the from side for negative sequence. |
| `St2` | `CxVec` | Complex branch power flow at the to side for negative sequence. |
| `If2` | `CxVec` | Complex branch current at the from side for negative sequence. |
| `It2` | `CxVec` | Complex branch current at the to side for negative sequence. |
| `Vbranch2` | `CxVec` | Complex branch voltage result for negative sequence. |
| `loading2` | `CxVec` | Loading result for negative sequence. |
| `losses2` | `CxVec` | Losses result for negative sequence. |
| `SbusN` | `CxVec` | Complex bus power injection for neutral. |
| `voltageN` | `CxVec` | Complex bus voltage solution for neutral. |
| `SfN` | `CxVec` | Complex branch power flow at the from side for neutral. |
| `StN` | `CxVec` | Complex branch power flow at the to side for neutral. |
| `IfN` | `CxVec` | Complex branch current at the from side for neutral. |
| `ItN` | `CxVec` | Complex branch current at the to side for neutral. |
| `VbranchN` | `CxVec` | Complex branch voltage result for neutral. |
| `loadingN` | `CxVec` | Loading result for neutral. |
| `lossesN` | `CxVec` | Losses result for neutral. |
| `SbusA` | `CxVec` | Complex bus power injection for phase A. |
| `voltageA` | `CxVec` | Complex bus voltage solution for phase A. |
| `SfA` | `CxVec` | Complex branch power flow at the from side for phase A. |
| `StA` | `CxVec` | Complex branch power flow at the to side for phase A. |
| `IfA` | `CxVec` | Complex branch current at the from side for phase A. |
| `ItA` | `CxVec` | Complex branch current at the to side for phase A. |
| `VbranchA` | `CxVec` | Complex branch voltage result for phase A. |
| `loadingA` | `CxVec` | Loading result for phase A. |
| `lossesA` | `CxVec` | Losses result for phase A. |
| `SbusB` | `CxVec` | Complex bus power injection for phase B. |
| `voltageB` | `CxVec` | Complex bus voltage solution for phase B. |
| `SfB` | `CxVec` | Complex branch power flow at the from side for phase B. |
| `StB` | `CxVec` | Complex branch power flow at the to side for phase B. |
| `IfB` | `CxVec` | Complex branch current at the from side for phase B. |
| `ItB` | `CxVec` | Complex branch current at the to side for phase B. |
| `VbranchB` | `CxVec` | Complex branch voltage result for phase B. |
| `loadingB` | `CxVec` | Loading result for phase B. |
| `lossesB` | `CxVec` | Losses result for phase B. |
| `SbusC` | `CxVec` | Complex bus power injection for phase C. |
| `voltageC` | `CxVec` | Complex bus voltage solution for phase C. |
| `SfC` | `CxVec` | Complex branch power flow at the from side for phase C. |
| `StC` | `CxVec` | Complex branch power flow at the to side for phase C. |
| `IfC` | `CxVec` | Complex branch current at the from side for phase C. |
| `ItC` | `CxVec` | Complex branch current at the to side for phase C. |
| `VbranchC` | `CxVec` | Complex branch voltage result for phase C. |
| `loadingC` | `CxVec` | Loading result for phase C. |
| `lossesC` | `CxVec` | Losses result for phase C. |
| `hvdc_losses` | `Vec` | HVDC result field `hvdc_losses`. |
| `hvdc_Pf` | `Vec` | HVDC result field `hvdc_Pf`. |
| `hvdc_Pt` | `Vec` | HVDC result field `hvdc_Pt`. |
| `hvdc_loading` | `Vec` | HVDC result field `hvdc_loading`. |
| `vsc_If` | `Vec` | VSC result field `vsc_If`. |
| `vsc_It` | `CxVec` | VSC result field `vsc_It`. |
| `vsc_Pfp` | `Vec` | VSC result field `vsc_Pfp`. |
| `vsc_Pfn` | `Vec` | VSC result field `vsc_Pfn`. |
| `vsc_St` | `CxVec` | VSC result field `vsc_St`. |
| `vsc_losses` | `Vec` | VSC result field `vsc_losses`. |
| `vsc_loading` | `Vec` | VSC result field `vsc_loading`. |
| `SCpower` | `CxVec` | Short-circuit power result. |
| `SCpowerA` | `CxVec` | Short-circuit power result for phase A. |
| `SCpowerB` | `CxVec` | Short-circuit power result for phase B. |
| `SCpowerC` | `CxVec` | Short-circuit power result for phase C. |
| `ICurrent` | `CxVec` | Short-circuit current result. |
| `ICurrentA` | `CxVec` | Short-circuit current result for phase A. |
| `ICurrentB` | `CxVec` | Short-circuit current result for phase B. |
| `ICurrentC` | `CxVec` | Short-circuit current result for phase C. |
<!-- END RESULTS REGISTERED PROPERTIES -->

## OpenDSS fault-current and power check

The saved OpenDSS-C reference for the 115/20 kV four-bus Dyn1 network is
checked by {download}`test_opendss_sequence_benchmark.py <../../src/tests/ShortCircuit/test_opendss_sequence_benchmark.py>`.
It compares three-phase, line-to-ground, line-to-line and double-line-to-ground
fault currents, including phase angle, against both sequence and phase-domain
calculations. The phase-domain checks use the three-phase prefault power flow
and test both zero and 0.0001 Ω fault resistance. For the reference bolted
faults, the checked current magnitudes are 7.54854, 6.66604, 6.53723 and
7.21587 kA respectively. The balanced three-phase short-circuit power
magnitude is approximately 261.5 MVA at 20 kV and 1 pu prefault voltage.

For phase-domain results, `ICurrentA/B/C` are complex fault currents in kA;
`ICurrent` is the phase current with the largest magnitude. `SCpowerA/B/C`
are the complex products of each prefault phase voltage and its conjugate
fault current, in MVA; `SCpower` is their sum. Thus this short-circuit power
is a prefault-voltage-based quantity, not the power dissipated at the fault.
The tests derive the power reference from the saved OpenDSS current and the
prefault voltage; OpenDSS did not independently export that power quantity.
Sequence-domain `SCpower` follows its existing selected-current convention,
which differs from the sum of phases for unbalanced faults.

The phase solver approximates impedances below 1e-8 pu by 1e-8 pu to avoid an
ill-conditioned bolted-fault matrix. The feeder benchmark uses OpenDSS fault
study exports and samples three buses; its reference and VeraGrid prefault
load treatments may differ, so those comparisons do not isolate solver error.

For example, the checked-in feeder comparisons at the listed buses give:

| Feeder and fault bus | Three-phase OpenDSS / VeraGrid (kA) | Line-ground OpenDSS / VeraGrid (kA) | Line-line OpenDSS / VeraGrid (kA) |
| --- | ---: | ---: | ---: |
| 4-bus, n4 | 4.638 / 4.841 | 3.369 / 3.632 | 3.902 / 4.128 |
| IEEE 13-bus, 680 | 4.498 / 4.270 | 2.446 / 2.369 | 4.000 / 3.815 |
| IEEE 37-bus fixed taps, 799r | 3.445 / 3.459 | 0.002 / 0.00226 | 2.943 / 2.961 |

These are partial imports with logged model and control limitations. The
37-bus OpenDSS fault export rounds the ground current to 1 A, so the 2 A
reference cannot support a precise percentage comparison. The complete
tables and per-phase VeraGrid current and power values are beside each
case's DSS input under `benchmarks/opendss_comparison/data/ieee/IEEETestCases/`.

A [follow-up investigation](../../benchmarks/opendss_comparison/investigations/short_circuit/README.md)
found that the first and repeated OpenDSS fault-study solves can differ, that
the 13-bus master moves regulator taps before the comparison disables
controls, and that explicit 37-bus ground-fault currents are much less
different than the rounded fault-study export suggests. The original table
above retains the first-solve results; it should not be read as a measure of
solver accuracy without those qualifications.
