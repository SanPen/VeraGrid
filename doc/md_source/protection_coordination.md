# 🛡️ Protection Coordination

For an OpenDSS primary and backup comparison, see the [coordination benchmark](#opendss-benchmark-primary-and-backup-relays).

Protection coordination studies how protective devices respond to faults and whether the device closest to a fault clears it before its backup operates. VeraGrid provides two complementary studies:

- **Protection coordination** compares all active database primary/backup pairs across all declared short-circuit events using their calculated fault currents and voltages.
- [Protection operation sequence](protection_sequence.md) simulates each active sequence case independently over time, opening switches/poles and recalculating the network after switching.

The two studies answer different questions. Protection coordination screens settings and grading margins across many faults; operation sequences show how a specific fault, breaker openings, fuse pole operations, and reclose attempts interact over time.

---

## From zero to hero: coordination on a 60-bus feeder

This worked walkthrough starts from distribution-protection fundamentals and the 60-bus network data, enters the `B10` fault and coordination pair in VeraGrid, runs the study, and interprets the calculated grading margins and time-current (TCC) plot. No prior protection-study experience is required. Settings are illustrative, and several comparisons deliberately fail their grading criterion to highlight how to read the results.

### 1. Opening the 60-bus case study

1. Download the {download}`60-bus VeraGrid project <../../examples/protection/zero_to_hero_60.veragrid>` and note where you save it.
2. Start VeraGrid, choose **File → Open**, and select the downloaded `.veragrid` file.
3. Open the schematic, zoom and pan to explore the feeder, and use the labelled map below to locate the devices.
4. Use **File → Save As** to create your own working copy so you can always return to the original settings.

> **Saved results:** The project includes pre-computed results for the short-circuit, coordination, and operation-sequence studies. To inspect them without re-running, go to **Results → Saved results in this file**, expand a session, right-click a study, and select **Load results from disk**. Whenever you change a setting, run the study again—saved results always reflect the model at the time they were computed.

### 2. Fundamentals of distribution protection

A **distribution feeder** carries electricity from a substation to loads along a network of lines. A **bus** represents an electrical connection point, and a **branch** connects two buses (lines or switches here). The feeder is **radial**: with all switches in their normal positions, each load has a single path to the source.

Because the feeder is radial, device placement matters:
- A device at the entrance of a lateral can disconnect a faulted lateral while keeping the rest of the feeder energized.
- An upstream device may also sense the fault current, but operating it disconnects a much larger portion of the network.

A **fault** is an unintended electrical connection (for example, a phase-to-ground fault when an energized conductor contacts the ground). Fault current depends on the source, the impedances between the source and fault, the fault impedance, and the phases involved—so a three-phase fault and a phase-to-ground fault at the same bus generally produce different currents.

Four device concepts appear in this feeder:
- **Protective relay:** Monitors electrical quantities and issues a trip command when its operating conditions are met.
- **Circuit breaker:** Receives the trip command and opens the circuit; opening is not instantaneous, so **breaker time** must be added to relay operating time to get **clearing time**.
- **Fuse:** Interrupts current by melting and clearing the affected pole.
- **Recloser:** Combines protection and switching. After opening, it can close again following a specified **reclosing interval** to restore supply after a temporary fault, or perform further operations on a persistent fault.

For a given fault, the device expected to clear it first provides **primary protection**, while an upstream device provides **backup protection** if the primary fails to clear. **Selectivity** is the ability to isolate only the faulted section while leaving as much of the network in service as practicable. Overcurrent elements begin responding above a **pickup** current, and an **inverse-time** characteristic operates faster at higher multiples of pickup. See the [SEL distribution-feeder protection paper](https://cms-cdn.selinc.com/assets/Literature/Publications/Technical%20Papers/6941_AdaptiveCoordination_DK_20200610_Web2.pdf?v=20210325-213517) and the [U.S. Department of Energy distribution-system report](https://www.energy.gov/sites/prod/files/2017/01/f34/Electricity%20Distribution%20System%20Baseline%20Report.pdf) for further background.

### 3. Units, power, and the per-unit base

In VeraGrid's protection models:
- **Device settings** use **primary amperes** ($\mathrm{A}$) for current and **seconds** ($\mathrm{s}$) for time.
- **Network impedances** use **per unit** ($\mathrm{p.u.}$) on the system base.

For a three-phase system with line-to-line voltage base $V_{LL,\mathrm{base}}$ and apparent-power base $S_{3\phi,\mathrm{base}}$:

$$
Z_{\mathrm{base}} = \frac{V_{LL,\mathrm{base}}^2}{S_{3\phi,\mathrm{base}}}, \qquad
I_{\mathrm{base}} = \frac{S_{3\phi,\mathrm{base}}}{\sqrt{3}\,V_{LL,\mathrm{base}}}.
$$

With $11\ \mathrm{kV}$ and $100\ \mathrm{MVA}$, $Z_{\mathrm{base}} = 11^2 / 100 = 1.21\ \Omega$ and $I_{\mathrm{base}} \approx 5{,}249\ \mathrm{A}$. For example, a $0.030\ \Omega$ line resistance is $0.030 / 1.21 \approx 0.02479\ \mathrm{p.u.}$, and the fault resistance in this project is `0.005 p.u.` ($\approx 0.00605\ \Omega$).

For tabulated relay and fuse curves, the horizontal coordinate is a **multiple of pickup** (or rated current): with a $100\ \mathrm{A}$ pickup, a multiple of $5$ represents $500\ \mathrm{A}$. To estimate balanced load current:

$$
I \approx \frac{S_{3\phi}}{\sqrt{3}\,V_{LL}}.
$$

At $11\ \mathrm{kV}$, $1\ \mathrm{MVA}$ corresponds to approximately $52.5\ \mathrm{A}$—useful for checking that pickups sit safely above normal load current.

### 4. The 60-bus distribution system

![Labelled 60-bus topology with switches and declared fault locations](figures/protection/hero_60_topology.png)

Red stars mark the four declared fault locations and orange squares mark the six switches operated by protection devices (drawing distances do not represent electrical impedances).

| Item | This project |
|---|---|
| System base and nominal voltage | $100\ \mathrm{MVA}$; $11\ \mathrm{kV}$ line-to-line |
| Buses | **60**: 30 trunk buses (`T00`–`T29`) and three 10-bus laterals (`A01`–`A10`, `B01`–`B10`, `C01`–`C10`) |
| Source | One source generator (`Grid source`) at slack bus `T00` |
| Branches | 53 lines and 6 closed, non-reduced switches (59 branches total) |
| Loads | 59 balanced constant-impedance loads, one at each non-source bus |
| Protection | 2 relays, 1 recloser, and 3 fuses |
| Declared studies | 4 faults, 5 coordination pairs, and 5 sequence cases |

The main trunk runs from `T00` to `T29`; lateral A taps off `T06`, lateral B off `T13`, and lateral C off `T20`. Tracing the path from `T00` to `B10` passes through the **Head breaker**, **Mid recloser switch**, and **Lateral B fuse switch**. By contrast, lateral A branches off before the mid recloser, so a fault at `A10` is not downstream of the mid recloser.

![VeraGrid schematic overview of the 60-bus project](figures/protection/zero_to_hero_60/schematic_overview.png)

Zooming in around the mid recloser and lateral B shows how VeraGrid links protection symbols:

![VeraGrid schematic detail showing the mid recloser and lateral B fuse](figures/protection/zero_to_hero_60/schematic_detail.png)

The **blue dotted** line connects each protection tag to the branch terminal it monitors; the **orange dashed** line connects it to the switch it operates (these are functional links, not CT wiring).

#### Electrical representation

- **Source (`Grid source` at slack bus `T00`):** `Vnom = 11 kV` on all 60 buses, with finite sequence impedances on the $100\ \mathrm{MVA}$ base: positive/negative `R1 = R2 = 0.004`, `X1 = X2 = 0.080` p.u.; zero `R0 = 0.012`, `X0 = 0.240` p.u.
- **Switches (6 branches):** Initially closed with `R = 0.0001 p.u.`, `X = 0.0002 p.u.`, and **reducible = false** so the phase-domain sequence retains them for individual fuse-pole operations:
  - `T00 → T01`: `Head breaker` (Head relay)
  - `T08 → T09`: `Mid recloser switch` (Mid recloser)
  - `T16 → T17`: `Downstream breaker` (Downstream relay)
  - `T06 → A01`: `Lateral A fuse switch` (Lateral A fuse)
  - `T13 → B01`: `Lateral B fuse switch` (Lateral B fuse)
  - `T20 → C01`: `Lateral C fuse switch` (Lateral C fuse)
- **Lines (53 branches):** Identical $0.15\ \mathrm{km}$ sections ($0.20 + j0.15\ \Omega/\mathrm{km}$ pos/neg; $0.60 + j0.45\ \Omega/\mathrm{km}$ zero), entered as **total per-unit values per line** (`length = 0.15 km`, zero shunts, `8 MVA` rating): `R1 = R2 = 0.0247934`, `X1 = X2 = 0.0185950`, `R0 = 0.0743802`, `X0 = 0.0557851` p.u.
- **Loads (59 ZIP constant-impedance loads):** Only `G` and `B` are nonzero (`P = Q = I = 0`), totaling **2.13 MW and 0.764 MVAr at 1 p.u.** (trunk cycles `(0.035, -0.012)` to `(0.050, -0.018)` starting at `T01` with `(0.040, -0.014)`; laterals cycle `(0.025, -0.009)` to `(0.035, -0.013)` starting at `*01` with `(0.030, -0.011)`). As an optional check, a three-phase power flow with reactive-power control disabled converges with phase-A voltages around **0.9920–1.0000 p.u.**

You can inspect or edit all network data under **Model → Database** (set the property filter above the table to **All**).

### 5. Protection devices and study setup

All six protection devices are already present in `zero_to_hero_60.veragrid` (double-click a tag on the schematic or open **Model → Database → Protection**):

| Device | Monitored & controlled switch | Phase pickup | Ground pickup | Breaker time |
|---|---|---:|---:|---:|
| Head relay | Head breaker | 220 A | 80 A | 0.05 s |
| Mid recloser | Mid recloser switch | 100 A | 45 A | 0.05 s |
| Downstream relay | Downstream breaker | 60 A | 30 A | 0.05 s |

Each relay/recloser has enabled phase and ground inverse-time elements sharing the following tabulated curve points (multiples of pickup, time multiplier `1`):

| Multiple | Head relay (s) | Mid recloser fast (s) | Downstream relay (s) |
|---:|---:|---:|---:|
| 1 | 12 | 6 | 7 |
| 2 | 5 | 2 | 2.5 |
| 5 | 2 | 0.5 | 0.7 |
| 10 | 1 | 0.2 | 0.3 |
| 20 | 0.6 | 0.1 | 0.15 |

The **Mid recloser** also has **delayed** phase and ground curves (`1 → 10 s`, `2 → 4 s`, `5 → 1.2 s`, `10 → 0.55 s`, `20 → 0.3 s`), **1 fast shot**, **2 reclose attempts** (`interval_1 = 0.5 s`, `interval_2 = 1.5 s`), a `15 s` reset time, and voltage supervision disabled.

**Lateral A fuse**, **Lateral B fuse**, and **Lateral C fuse** each have `rated_current = 35 A`, `delay = 0.03 s`, and an empty total-clearing curve (so clearing time = melting time + `0.03 s`):

| Multiple of rated current | A and C melt time (s) | B melt time (s) |
|---:|---:|---:|
| 1 | 3 | 3 |
| 2 | 1 | 1 |
| 5 | 0.32 | 0.50 |
| 10 | 0.16 | 0.30 |
| 20 | 0.09 | 0.22 |

Lateral B fuse is deliberately slower than A and C so the mid recloser's fast shot can interrupt a temporary `B10` fault before the fuse melts (**fuse saving**).

#### Walkthrough: configuring the `B10` coordination case

On a working copy, inspect these existing database objects (use **Add new object** `+` only when creating new entries from scratch):

1. **Switches (`Branches → Switch`):** Confirm `Mid recloser switch` (`T08 → T09`) and `Lateral B fuse switch` (`T13 → B01`) are active, closed, non-reduced, with `R = 0.0001`, `X = 0.0002`.
2. **Mid recloser (`Protection → Recloser`):** Select `Mid recloser` (`device` and `breaker` = `Mid recloser switch`, `terminal_to` unchecked, `phase_pickup = 100 A`, `ground_pickup = 45 A`, `breaker_time = 0.05 s`, `fast_shots = 1`, `reclose_count = 2`, `interval_1 = 0.5 s`, `interval_2 = 1.5 s`, `reset_time = 15 s`). Open its editor → **Protection curves** tab to inspect **Phase fast**, **Ground fast**, **Phase delayed**, and **Ground delayed** (click **Apply curves** after edits).

![VeraGrid recloser editor showing the phase fast curve and its table](figures/protection/zero_to_hero_60/recloser_curve_editor.png)

3. **Lateral B fuse (`Protection → Fuse`):** Select `Lateral B fuse` (`device` and `breaker` = `Lateral B fuse switch`, `rated_current = 35 A`, `delay = 0.03 s`, minimum-melting points from the B-fuse column above).
4. **Short-circuit event (`Contingencies → Short circuit event`):** Select `B10 phase A-ground` (`device = B10`, `fault_type = LG`, `method = phases`, `phases = a`, `r_fault = 0.005 p.u.`, `x_fault = 0 p.u.`, `constz` and `active` checked). The project defines four active bus faults in total: `A10 three-phase` (`LLLG`, `abc`), `B10 phase A-ground` (`LG`, `a`), `C10 phase A-ground` (`LG`, `a`), and `T29 three-phase` (`LLLG`, `abc`).

![VeraGrid database showing the example short-circuit events](figures/protection/zero_to_hero_60/database_fault_events.png)

5. **Coordination pair (`Protection → Protection coordination pair`):** Select `B fuse / recloser` (`primary = Lateral B fuse`, `backup = Mid recloser`, `minimum_margin = 0.30 s`, `active` checked). The five active pairs in the project are:

| Pair name | Primary | Backup | Minimum margin |
|---|---|---|---:|
| `A fuse / head` | Lateral A fuse | Head relay | 0.30 s |
| `B fuse / recloser` | Lateral B fuse | Mid recloser | 0.30 s |
| `C fuse / downstream` | Lateral C fuse | Downstream relay | 0.30 s |
| `Downstream / recloser` | Downstream relay | Mid recloser | 0.30 s |
| `Recloser / head` | Mid recloser | Head relay | 0.30 s |

![VeraGrid database showing the five protection coordination pairs](figures/protection/zero_to_hero_60/database_coordination_pairs.png)

### 6. Running and interpreting the coordination results

1. On the **Short Circuit** toolbar dropdown (or **Simulations** menu), select **Protection coordination**.
2. VeraGrid evaluates 4 active faults $\times$ 5 active pairs = **20 comparisons** (all 20 finish with execution status `success`).
3. Open **Results → Protection coordination → Protections** tab. Expand a fault and select a pair to view its **Time-current diagram** above the table; select **Coordination** for numerical margins and **Availability (1 = available)** when checking whether a device picked up.

> **Important:** `success` means the calculation finished without solver errors—it does **not** mean the pair passed coordination. Unavailable times display as `0.000`, which does **not** mean instantaneous tripping; always check **Availability** and **Coordination determined**.

#### Positive margin: `A10 three-phase → A fuse / head`

- A fuse phase current: `10,634 A`, clearing time: `0.12 s`
- Head relay phase current: `10,692 A`, operating time: `0.60 s`
- **Margin:** $0.60 - 0.12 = \mathbf{0.48\ s} \ge 0.30\ \mathrm{s}$ (**Coordinated**)

#### Negative margin: `B10 phase A-ground → B fuse / recloser`

- B fuse sees $\approx 4{,}670\ \mathrm{A}$ and clears in **0.25 s**; Mid recloser fast element operates in **0.10 s**.
- **Margin:** $0.10 - 0.25 = \mathbf{-0.15\ s} < 0.30\ \mathrm{s}$ (not coordinated on the first shot—intentional for fuse saving).

![VeraGrid B10 time-current coordination plot](figures/protection/zero_to_hero_60/coordination_curve.png)

On the logarithmic TCC plot, current increases left-to-right (referred to $11\ \mathrm{kV}$) and time increases bottom-to-top. Blue shows the B fuse clearing curve, orange shows the recloser phase/ground curves, and circular markers show the fault operating points (the fast recloser sits below the fuse curve at $4{,}670\ \mathrm{A}$).

#### Additional comparisons across the 60-bus feeder

| Selected fault and pair | Primary clear (s) | Backup operate (s) | Margin (s) | Interpretation |
|---|---:|---:|---:|---|
| `C10` / C fuse–downstream | 0.12 | 0.15 | 0.03 | Both operate, but $0.03\ \mathrm{s} < 0.30\ \mathrm{s}$ |
| `T29` / downstream–recloser | 0.20 | 0.10 | -0.10 | Fast upstream recloser acts before downstream relay |
| `B10` / recloser–head | 0.15 | 0.60 | 0.45 | Coordinated backup between recloser and head relay |
| `B10` / A fuse–head | unavailable | 0.60 | unavailable | Lateral A is not on the `B10` fault path; not a valid pass |

If you change the mid recloser's first reclose interval (`interval_1`) from `0.5 s` to `0.1 s` and rerun **Protection coordination**, the static margin for `B10` remains **$-0.15\ \mathrm{s}$** because reclosing occurs *after* the first opening. See [Protection operation sequence](protection_sequence.md) to follow how that interval change transforms the dynamic switching sequence.

---

## Example Projects

Native VeraGrid projects accompanying this guide:

- {download}`60-bus Zero-to-Hero feeder <../../examples/protection/zero_to_hero_60.veragrid>` — complete 60-bus feeder with relays, recloser, fuses, coordination pairs, and sequence cases.
- {download}`Relay coordination feeder <../../examples/protection/relay_coordination.veragrid>` — two relays, a stored primary/backup pair, a schematic, and three sequence-domain faults.
- {download}`Fuse and recloser feeder <../../examples/protection/fuse_recloser.veragrid>` — a fast/slow recloser, a downstream fuse, a schematic, and two phase-domain faults.

Running a protection study prepares required power-flow and short-circuit prerequisites automatically when missing or stale. Settings are illustrative and can be regenerated with `examples/protection/build_examples.py` and `examples/protection/build_zero_to_hero_60.py`.

> **Model scope:** This implementation is a **steady-state proof of concept**. Its devices, settings, drivers, and UI are native to VeraGrid (with some characteristics following OpenDSS reference curves, without requiring OpenDSS). It is not an electromagnetic transient simulation or a certified model of a particular manufacturer's relay.

## Protection and selectivity

Consider a radial feeder with an upstream backup breaker and a downstream primary breaker:

```text
Source ── Backup breaker ── feeder ── Primary breaker ── Fault
              │                            │
         Backup relay                 Primary relay
```

For a comparison in VeraGrid, the grading margin is:

$$
\Delta t = t_{\mathrm{backup,operate}} - t_{\mathrm{primary,clear}}.
$$

- **Primary clearing time:** relay trip time plus `breaker_time`, or fuse total clearing time.
- **Backup operating time:** relay trip time (without backup breaker time), or fuse minimum melting time.

The pair passes when $\Delta t \ge \text{minimum\_margin}$. For example, a primary tripping at $0.20\ \mathrm{s}$ with a $0.05\ \mathrm{s}$ breaker time ($0.25\ \mathrm{s}$ clearing) against a backup tripping at $0.60\ \mathrm{s}$ yields a $0.35\ \mathrm{s}$ margin, passing a $0.30\ \mathrm{s}$ requirement.

## The Protection Model

### Persistent objects

| Object | Purpose | Important references |
|--------|---------|---------------------|
| `OvercurrentRelayDevice` | Relay with current, voltage, power, directional, and distance elements | Monitored branch and optional controlled switch |
| `FuseDevice` | Per-phase minimum-melting and total-clearing characteristics | Monitored branch and optional controlled switch |
| `RecloserDevice` | Relay with fast and delayed shots, reclosing, and lockout | Monitored branch, controlled switch, and optional voltage-supervision bus |
| `ProtectionCoordinationPair` | Stored primary/backup relationship and required margin | Two distinct protection devices |

`OvercurrentRelayDevice` supports optional ANSI elements 46, 27, 59, 47, 32R, 67, and 21 in addition to phase/ground overcurrent. `RecloserDevice` inherits those relay settings and adds shot and reclose settings. Inactive devices (`active = False`) do not participate in studies.

### Monitored branch and controlled switch

`device` identifies the monitored branch (`terminal_to = False` selects `from`; `True` selects `to`), and `breaker` identifies the controlled switch (which may be a different branch). Static coordination can evaluate a device without a controlled switch, whereas an [operation sequence](protection_sequence.md) requires one (ordinary relays may share a breaker; reclosers and fuses in a sequence require dedicated switches). VeraGrid prevents deleting referenced branches, switches, buses, or protection devices until references are removed.

### Curves are part of the device settings

Time-current and time-voltage curves are embedded data in the owning device, edited in the device editor and saved with it. They do not require state-estimation measurement devices.

## Inputs and Electrical Quantities

A coordination study requires:
1. A circuit with source impedances, branch parameters, nominal voltages, and protection devices.
2. Suitable power-flow and short-circuit settings for the declared events.
3. One or more active short-circuit events (sequence-domain or phase-domain **bus faults**; phase-domain is required for per-pole fuse operation in sequences).
4. At least one active `ProtectionCoordinationPair`.

### Current and voltage bases

Current settings are primary amperes:

$$
I_{\mathrm{base}} = \frac{1000 S_{\mathrm{base}}}{\sqrt{3}\,V_{\mathrm{nom}}}\quad\text{A}.
$$

At the monitored terminal, phase current is the largest phase magnitude and ground current is the magnitude of the **phasor sum**:

$$
I_{\mathrm{phase}} = \max(|I_a|, |I_b|, |I_c|), \qquad
I_{\mathrm{residual}} = |I_a + I_b + I_c| = |3I_0|.
$$

Negative-sequence current is $|I_2|$. Balanced three-phase faults have high phase current and nearly zero residual and negative-sequence current. Voltage thresholds are per unit on the terminal base; distance reaches are in primary ohms; reverse active power is in kW; and time settings/outputs are in seconds.

## Overcurrent Characteristics

Phase and ground elements are independently enabled; the relay trips on the earliest operating enabled element, and breaker opening adds `breaker_time`.

### Definite time and instantaneous elements

Definite-time elements operate at their configured delay at or above pickup. Optional phase and ground instantaneous pickups (`0` disables) use a fixed $0.01\ \mathrm{s}$ element time when faster than the timed element (applied on the first shot for a recloser).

### Tabulated inverse-time curves

For $M = I / I_{\mathrm{pickup}}$, points must have strictly increasing positive multiples and positive times. Between $(M_1, t_1)$ and $(M_2, t_2)$, VeraGrid interpolates logarithmically:

$$
\log t = \log t_1 + \frac{\log M - \log M_1}{\log M_2 - \log M_1}(\log t_2 - \log t_1),
$$

multiplied by the element's time multiplier (no operation below the first point; final time held above the last point).

### Analytical IEC and IEEE curves

Analytical modes implement:

$$
t = T\left(\frac{A}{M^p - 1} + B\right), \qquad M > 1,
$$

where $T$ is the time multiplier/dial:

| Mode | $A$ | $p$ | $B$ |
|------|----:|----:|----:|
| IEC standard inverse | 0.14 | 0.02 | 0 |
| IEC very inverse | 13.5 | 1 | 0 |
| IEC extremely inverse | 80 | 2 | 0 |
| IEC long-time inverse | 120 | 1 | 0 |
| IEC short-time inverse | 0.05 | 0.04 | 0 |
| IEEE moderately inverse | 0.0515 | 0.02 | 0.114 |
| IEEE very inverse | 19.61 | 2 | 0.491 |
| IEEE extremely inverse | 28.2 | 2 | 0.1217 |

### Reset and accumulated operation

In an operation sequence, phase and ground stages carry independent operating fractions advancing by $\Delta t / t_{\mathrm{op}}$ and tripping at $1$. Stages can reset instantaneously or use an electromechanical reset model (via a reset curve, zero-current reset time, or IEC/IEEE analytical reset).

## Other Relay Elements

| Function | Settings and operating principle |
|----------|----------------------------------|
| **46: negative-sequence current** | `negative_pickup`, `negative_base_current`, `negative_i2t`, `negative_delay`. Positive delay gives definite time; zero delay uses $I_2^2 t$. |
| **27: undervoltage** | `undervoltage_pickup`, `undervoltage_delay` or `undervoltage_curve`. Uses lowest monitored phase-voltage magnitude. |
| **59: overvoltage** | `overvoltage_pickup`, `overvoltage_delay` or `overvoltage_curve`. Uses highest monitored phase-voltage magnitude. |
| **47: negative-sequence voltage** | `negative_voltage_pickup`, `negative_voltage_delay`. Operates at or above $|V_2|$ pickup. |
| **32R: reverse power** | `reverse_power_pickup` (kW), `reverse_power_delay`. Uses entering-the-branch active power sign convention. |
| **67: directional phase overcurrent** | Low/high boundaries, angles, magnitude boundary, outer/inner timing, and optional forward-power blocking. |
| **21: distance** | Positive/zero-sequence impedance, phase/ground reaches, direction, Rectangular/Mho characteristic, and delay for Zones 1, 2, and 3. |

### Negative-sequence current (46)

With `negative_delay = 0` and $|I_2| \ge \text{negative\_pickup}$:

$$
t_{46} = K\left(\frac{I_{\mathrm{base,46}}}{|I_2|}\right)^2,
$$

where $I_{\mathrm{base,46}}$ is `negative_base_current` and $K$ is `negative_i2t`.

### Voltage (27/59) and reverse power (32R)

With an empty voltage curve, 27 operates strictly below pickup and 59 strictly above pickup; a populated voltage curve provides **stepped** thresholds and delays that override definite settings. The 32R element sums phase active powers entering the monitored terminal and operates when power is less than $-\text{reverse\_power\_pickup}$.

### Directional overcurrent (67) and distance protection (21)

Directional 67 evaluates each phase current relative to its phase voltage (collapsed voltage is not polarized); use **Plot directional** to inspect boundaries and fault markers. Distance 21 computes apparent impedance for loops AG, BG, CG, AB, BC, CA in primary ohms:

$$
k_0 = \frac{Z_0 - Z_1}{3Z_1}, \qquad
Z_{AG} = \frac{V_a}{I_a + k_0(I_a + I_b + I_c)}, \qquad
Z_{AB} = \frac{V_a - V_b}{I_a - I_b}.
$$

Zones 1, 2, and 3 trip after their configured delays inside **Rectangular** or **Mho** characteristics (**Plot distance** displays element reaches and fault impedances).

## Fuses and Reclosers

- **Fuses:** `rated_current` scales the melting and optional total-clearing curves (if total-clearing is empty, clearing = melting + `delay`). In phase-domain sequences, each pole melts and opens independently on a dedicated, active, initially closed, non-reduced, finite-impedance switch.
- **Reclosers:** `fast_shots` sets fast initial shots before switching to delayed curves; `reclose_count` permits up to 4 open intervals (`interval_1`–`interval_4`) before **lockout**; `reset_time` resets the shot counter when closed below pickup. Optional `voltage_reclose_enabled` waits for `voltage_reclose_bus` (or monitored terminal) to satisfy `voltage_reclose_threshold` under `RecloseVoltageMode.AnyPhase` or `AllPhases`.

## Using the Interface

1. Model switches for devices that should operate, then right-click a branch to **Add overcurrent relay**, **Add fuse**, or **Add recloser** (or add via **Model → Database → Protection**).
2. Configure monitored branch (`device`), `terminal_to`, controlled `breaker`, `active`, element pickups/delays, `breaker_time`, and curves in the **Protection curves** tab (**Apply curves** to save).
3. Define active short-circuit events and **Protection coordination pairs** in **Model → Database** (use **Edit coordination pairs and plots** from the context menu for current, voltage, directional, or distance plots).
4. Run **Protection coordination** from the **Short Circuit** toolbar dropdown or **Simulations** menu, and inspect results in the **Protections** tab.

![VeraGrid schematic of the relay coordination feeder](figures/protection/schematic.png)

![VeraGrid relay editor showing the example phase curve](figures/protection/relay_editor.png)

![VeraGrid Short Circuit toolbar dropdown with protection studies](figures/protection/short_circuit_menu.png)

![VeraGrid time-current plot with primary, backup and fault markers](figures/protection/time_current_curves.png)

![VeraGrid coordination report for the example faults](figures/protection/coordination_results.png)

### Quick-start: two relays at three fault locations

Open {download}`relay_coordination.veragrid <../../examples/protection/relay_coordination.veragrid>` and run **Protection coordination**:
- **End three-phase:** $\approx 0.290\ \mathrm{s}$ primary clearing, $0.705\ \mathrm{s}$ backup operation $\rightarrow 0.415\ \mathrm{s}$ margin (passes $0.30\ \mathrm{s}$).
- **End phase-ground:** $\approx 0.458\ \mathrm{s}$ margin (passes $0.30\ \mathrm{s}$).
- **Junction phase-ground:** upstream of the primary breaker, so the primary does not pick up—verify via **Availability** rather than treating a zero margin as a pass.

## Results

### Coordination result tables

`ProtectionCoordinationResults.mdl(result_type)` exposes:

| Result type | Contents |
|-------------|----------|
| `ProtectionCoordinationCasesReport` | Status and diagnostic for every active pair/fault combination |
| `ProtectionCoordinationReport` | Pair/fault currents, primary clearing, backup operation, margin, and pass state |
| `ProtectionFusePhaseReport` | Per-fuse A/B/C currents, melting, and clearing times |
| `ProtectionFusePairReport` | Per-phase primary clearing, backup melting, and margin for comparable fuse pairs |
| `ProtectionNegativeSequenceReport` | Primary and backup $|I_2|$ and 46 times |
| `ProtectionVoltageReport` | Minimum and maximum phase voltages and 27/59 times |
| `ProtectionPowerReport` | Terminal active power and 32R times |
| `ProtectionNegativeVoltageReport` | $|V_2|$ and 47 times |
| `ProtectionDirectionalReport` | Per-phase current and 67 operation times |
| `ProtectionDistanceReport` | Zone 1 loop impedances and times for both devices |
| `ProtectionDistanceZonesReport` | Per-loop operation times for zones 1, 2, and 3 |
| `ProtectionSensitivityReport` | Whether primary and backup grading times are available |

Unavailable quantities are stored as `0.0` with their `*_valid` flag set to `False`; inspect **Availability (1 = available)** and **Coordination determined** before interpreting results. Tables convert to DataFrames via `mdl(result_type).to_df()`.

### Registered result properties

| Property | Contents |
|----------|----------|
| `labels`, `values` | Pair/fault labels and main coordination values |
| `fuse_labels`, `fuse_values` | Fuse/fault labels and per-phase current, melting, and clearing values |
| `phase_pair_labels`, `phase_pair_values` | Fuse-pair/fault/phase labels and coordination values |
| `negative_values` | Negative-sequence current and 46 times |
| `voltage_values` | Phase voltage extrema and 27/59 times |
| `power_values` | Terminal active power and 32R times |
| `negative_voltage_values` | Negative-sequence voltage and 47 times |
| `directional_values` | Phase currents and 67 times |
| `distance_values`, `distance_zone_values` | Loop impedances and zone operation times |
| `grading_version` | Grading interpretation version for saved reports |

`fault_idtags` and `pair_idtags` identify successful rows; `case_*` arrays retain every attempted pair/fault, its status, and any error.

## Python API

```python
from VeraGridEngine.api import (
    Bus, FaultType, Generator, Line, MultiCircuit, OvercurrentRelayDevice,
    PowerFlowDriver, PowerFlowOptions, ResultTypes, ShortCircuitDriver,
    ShortCircuitEvent, ShortCircuitOptions, Switch, ProtectionCoordinationPair,
)
from VeraGridEngine.Simulations.ProtectionCoordination.protection_coordination_driver import (
    ProtectionCoordinationDriver,
)

grid = MultiCircuit(name="Protected feeder", Sbase=100.0)
source = grid.add_bus(Bus(name="Source", Vnom=10.0, is_slack=True))
upstream = grid.add_bus(Bus(name="Upstream", Vnom=10.0))
junction = grid.add_bus(Bus(name="Junction", Vnom=10.0))
downstream = grid.add_bus(Bus(name="Downstream", Vnom=10.0))
fault_bus = grid.add_bus(Bus(name="Fault", Vnom=10.0))

grid.add_generator(source, Generator(r0=0.01, x0=0.2, r1=0.01, x1=0.2, r2=0.01, x2=0.2))
backup_breaker = Switch(name="Backup breaker", bus_from=source, bus_to=upstream, r=0.001, x=0.01)
primary_breaker = Switch(name="Primary breaker", bus_from=junction, bus_to=downstream, r=0.001, x=0.01)
backup_breaker.reducible = False
primary_breaker.reducible = False
grid.add_switch(backup_breaker)
grid.add_switch(primary_breaker)
grid.add_line(Line(bus_from=upstream, bus_to=junction, r=0.01, x=0.1, r0=0.02, x0=0.2))
grid.add_line(Line(bus_from=downstream, bus_to=fault_bus, r=0.01, x=0.1, r0=0.02, x0=0.2))

primary = OvercurrentRelayDevice(
    name="Primary", device=primary_breaker, breaker=primary_breaker,
    phase_pickup=100.0, phase_delay=0.2, breaker_time=0.05,
)
backup = OvercurrentRelayDevice(
    name="Backup", device=backup_breaker, breaker=backup_breaker,
    phase_pickup=100.0, phase_delay=0.6, breaker_time=0.05,
)
grid.add_element(primary)
grid.add_element(backup)
grid.add_short_circuit_event(ShortCircuitEvent(name="Feeder fault", device=fault_bus, fault_type=FaultType.LLLG))

options = PowerFlowOptions(control_q=False)
power_flow = PowerFlowDriver(grid, options)
power_flow.run()
if not power_flow.results.converged or power_flow.logger.has_errors():
    raise RuntimeError(str(power_flow.logger))

fault = ShortCircuitDriver(grid, ShortCircuitOptions(), options, power_flow.results, None)
fault.run()
if fault.logger.has_errors():
    raise RuntimeError(str(fault.logger))

grid.add_element(ProtectionCoordinationPair(
    name="Primary and backup", primary=primary, backup=backup, minimum_margin=0.3
))
coordination = ProtectionCoordinationDriver(fault)
coordination.run()
if coordination.logger.has_errors():
    raise RuntimeError(str(coordination.logger))
print(coordination.results.mdl(ResultTypes.ProtectionCoordinationReport).to_df())
```

### Device configuration & single-device inspection

```python
from VeraGridEngine.api import FuseDevice, RecloserDevice
from VeraGridEngine.enumerations import ProtectionTimeMode, RecloseVoltageMode
from VeraGridEngine.Simulations.ProtectionCoordination.protection_coordination import evaluate_device_fault

# Tabulated inverse-time curve (or IECStandard, IEEEVery, etc.)
primary.phase_mode = ProtectionTimeMode.Inverse
primary.phase_pickup = 200.0  # A
primary.phase_time_multiplier = 0.5
primary.phase_curve.parse([[1.0, 10.0], [2.0, 2.0], [10.0, 0.2]])

# Fuse
fuse = FuseDevice(name="Feeder fuse", device=primary_breaker, breaker=primary_breaker, rated_current=100.0)
fuse.curve.parse([[1.0, 10.0], [2.0, 1.0], [10.0, 0.1]])
fuse.clearing_curve.parse([[1.0, 12.0], [2.0, 1.2], [10.0, 0.15]])
grid.add_element(fuse)

# Voltage-supervised recloser
recloser = RecloserDevice(name="Feeder recloser", device=primary_breaker, breaker=primary_breaker)
recloser.phase_pickup = 150.0
recloser.reclose_count = 2
recloser.interval_1 = 0.5
recloser.interval_2 = 2.0
recloser.voltage_reclose_enabled = True
recloser.voltage_reclose_bus = junction
recloser.voltage_reclose_threshold = 0.9
recloser.voltage_reclose_mode = RecloseVoltageMode.AllPhases
grid.add_element(recloser)

# Single-device fault evaluation
relay_result = evaluate_device_fault(fault, primary, fault_index=0)
print(relay_result.phase_current_a, relay_result.ground_current_a, relay_result.clearing_time)
```

## Limitations and Troubleshooting

- **Static vs. switching:** A passing static margin assumes original fault currents remain unchanged. Use [Protection operation sequence](protection_sequence.md) to verify switching interactions.
- **Study scope:** Coordination evaluates declared active faults against active pairs; it does not auto-generate unmodelled fault locations or operating dispatches.
- **Fault and prefault data:** Requires converged power flow and valid bus-fault results; check `ProtectionCoordinationCasesReport` and the study log when a case fails.
- **Switch modelling:** Sequence devices require active controlled switches; fuses require distinct, initially closed, non-reduced, finite-impedance switches and phase-domain faults for per-pole operation.
- **Measurements:** Currents are measured at the selected terminal on its primary base; avoid monitoring reduced branches whose current may be indeterminate.
- **Models & engineering review:** Steady-state sequence models do not simulate waveform transients, CT saturation, communications, or manufacturer-specific logic. Verify all inputs, curves, and results against equipment datasheets before field decisions.

## OpenDSS benchmark: primary and backup relays

OpenDSS input: {download}`protection_sequence/master.dss <../../benchmarks/opendss_comparison/data/feature_benchmarks/protection_sequence/master.dss>`. The repository contains the {download}`case runner <../../benchmarks/opendss_comparison/data/feature_benchmarks/protection_sequence/run.py>`, {download}`shared comparison code <../../benchmarks/opendss_comparison/feature_benchmarks.py>` and {download}`comparison table <../../benchmarks/opendss_comparison/data/feature_benchmarks/protection_sequence/coordination.csv>`. Run the case from the repository root with:

```bash
.venv/bin/python benchmarks/opendss_comparison/data/feature_benchmarks/protection_sequence/run.py
```

The runner expects the neighboring `OpenDSS-C/OpenDSSC` build; it needs the repository layout and installed VeraGrid dependencies. To use another executable, run the full suite with `.venv/bin/python benchmarks/opendss_comparison/benchmark.py --opendss /path/to/OpenDSSC`. `compared` means values were produced, not that an accuracy threshold passed.

The `protection_sequence` case has a source, two feeder sections, and primary and backup relays. A three-phase fault of 0.01 Ω is applied at the load bus. VeraGrid uses a three-phase prefault power flow and phase-domain short circuit. To obtain independent reference times, OpenDSS runs the same fault twice, disabling the other relay in each run. Both solvers use 0.2 s primary and 0.6 s backup settings.

| Quantity | OpenDSS (s) | VeraGrid (s) |
| --- | ---: | ---: |
| Primary opening | 0.21 | 0.20 |
| Backup opening | 0.61 | 0.60 |
| Coordination margin | 0.40 | 0.40 |

OpenDSS runs in duty mode with 0.01 s steps; VeraGrid records continuous event times. The 0.01 s opening-time difference is retained in the output. The combined run also checks that the primary opens before the backup operates. Raw event logs are saved beside the comparison table.

![Primary and backup relay clearing times](figures/opendss_benchmarks/coordination.png)
