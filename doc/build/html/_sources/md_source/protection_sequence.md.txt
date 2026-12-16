# ⚡ Protection Operation Sequences

For an OpenDSS recloser comparison, see the [sequence benchmark](#opendss-benchmark-fast-trip-reclose-and-lockout).

A protection operation sequence follows protective devices through a **single fault scenario**: a relay detects a fault, trips, its breaker opens, and other devices respond to the changed network. A recloser can close its switch again; a fuse can melt and clear individual poles. VeraGrid runs **every active sequence case in the database** in one study, with a separate independent network state and result for each case.

Use this study when a static time-current comparison is insufficient—for example, when a fast recloser temporarily clears a fault before a downstream fuse melts, then recloses onto a fault that has either disappeared or remains. For static primary/backup grading margins across all pairs and faults, see [Protection coordination](protection_coordination.md).

> **Model scope:** This implementation is a **steady-state proof of concept**: each switching change triggers a new power-flow and short-circuit calculation. It is not an electromagnetic-transient simulation or a certified model of a particular relay, breaker, or fuse. Presets and example settings are illustrations, not equipment settings.

---

## From zero to hero: a fault sequence on a 60-bus feeder

This worked chapter starts from distribution-protection fundamentals and the 60-bus network data, enters permanent and temporary `B10` fault cases in VeraGrid, follows their switching events on the timeline, and compares two reclosing intervals. No prior protection-study experience is required; all settings are illustrative.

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

### 5. Protection devices and sequence setup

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

#### Walkthrough: configuring the `B10` sequence cases

On a working copy, inspect these existing database objects (use **Add new object** `+` only when creating new entries from scratch):

1. **Switches (`Branches → Switch`):** Confirm `Mid recloser switch` (`T08 → T09`) and `Lateral B fuse switch` (`T13 → B01`) are active, closed, non-reduced, with `R = 0.0001`, `X = 0.0002`.
2. **Mid recloser (`Protection → Recloser`):** Select `Mid recloser` (`device` and `breaker` = `Mid recloser switch`, `terminal_to` unchecked, `phase_pickup = 100 A`, `ground_pickup = 45 A`, `breaker_time = 0.05 s`, `fast_shots = 1`, `reclose_count = 2`, `interval_1 = 0.5 s`, `interval_2 = 1.5 s`, `reset_time = 15 s`). Open its editor → **Protection curves** tab to inspect **Phase fast**, **Ground fast**, **Phase delayed**, and **Ground delayed** (click **Apply curves** after edits).

![VeraGrid recloser editor showing the phase fast curve and its table](figures/protection/zero_to_hero_60/recloser_curve_editor.png)

3. **Lateral B fuse (`Protection → Fuse`):** Select `Lateral B fuse` (`device` and `breaker` = `Lateral B fuse switch`, `rated_current = 35 A`, `delay = 0.03 s`, minimum-melting points from the B-fuse column above).
4. **Short-circuit event (`Contingencies → Short circuit event`):** Select `B10 phase A-ground` (`device = B10`, `fault_type = LG`, `method = phases`, `phases = a`, `r_fault = 0.005 p.u.`, `x_fault = 0 p.u.`, `constz` and `active` checked). Using `method = phases` is required so the sequence can track individual fuse poles. The project defines four active bus faults in total: `A10 three-phase` (`LLLG`, `abc`), `B10 phase A-ground` (`LG`, `a`), `C10 phase A-ground` (`LG`, `a`), and `T29 three-phase` (`LLLG`, `abc`).

![VeraGrid database showing the example short-circuit events](figures/protection/zero_to_hero_60/database_fault_events.png)

5. **Sequence cases (`Protection → Protection sequence case`):** Both `B10` cases point to the **same** `B10 phase A-ground` fault and leave `group` empty (so all active devices participate). `B10 phase A-ground permanent` leaves `temporary_fault` unchecked; `B10 temporary, clears at 0.30 s` checks `temporary_fault` and sets `clearing_time = 0.30 s`. All five sequence cases in the project are active:

| Case | Fault | Temporary? | Clearing time |
|---|---|---|---:|
| `A10 three-phase permanent` | `A10 three-phase` | No | — |
| `B10 phase A-ground permanent` | `B10 phase A-ground` | No | — |
| `C10 phase A-ground permanent` | `C10 phase A-ground` | No | — |
| `T29 three-phase permanent` | `T29 three-phase` | No | — |
| `B10 temporary, clears at 0.30 s` | `B10 phase A-ground` | Yes | 0.30 s |

![VeraGrid database showing the 60-bus example's sequence cases](figures/protection/zero_to_hero_60/database_sequence_cases.png)

### 6. Running the study and comparing permanent vs. temporary faults

1. Select **Protection operation sequence** from the **Short Circuit** toolbar dropdown (or **Simulations** menu).
2. Open the completed study in **Results → Protections** tab and expand **B10 phase A-ground permanent**.
3. The discrete **Event timeline** appears above the table; select **Events**, **Event targets**, or **Switches** to inspect details. Because the recloser resets near $16\ \mathrm{s}$, drag a zoom rectangle over **$0$–$1.1\ \mathrm{s}$** to inspect the early switching events clearly.

![VeraGrid event timeline for the B10 permanent case, zoomed to the first 1.1 seconds](figures/protection/zero_to_hero_60/sequence_timeline_zoom.png)

Hover over any marker to see its action, time, and targets (`trip` is the relay decision; `open` is the physical breaker opening after the `0.05 s` breaker time).

Both `B10` cases start from the exact same initial circuit and fault:

| Time (s) | Permanent `B10` fault | Temporary `B10` fault (`0.30 s`) |
|---:|---|---|
| 0.00 | Fault begins | Fault begins |
| 0.10 | Mid recloser issues a `trip` | Mid recloser issues a `trip` |
| 0.15 | Mid recloser switch `open`s | Mid recloser switch `open`s |
| 0.30 | Fault remains present (isolated) | Fault clears by case assumption |
| 0.65 | Mid recloser `close`s | Mid recloser `close`s |
| 0.90 | **Lateral B fuse phase A opens** after fault returns | No B fuse opening; supply restored |
| 15.90 / 15.65 | Mid recloser resets at 15.90 s | Mid recloser resets at 15.65 s |

This illustrates **fuse saving**:
- On the **temporary fault**, the recloser's fast shot interrupts fault current at `0.15 s` before the fuse melts, the fault disappears at `0.30 s`, and reclosing at `0.65 s` restores service with the fuse intact.
- On the **permanent fault**, the fault returns when the recloser closes at `0.65 s`, and **Lateral B fuse phase A** melts and opens at `0.90 s`, isolating only phase A of lateral B.

The **Switches** report confirms the final pole states:

| Final state | Permanent `B10` | Temporary `B10` |
|---|---|---|
| Mid recloser A/B/C | closed / closed / closed | closed / closed / closed |
| Lateral B fuse A/B/C | **open / closed / closed** | closed / closed / closed |
| Fault present | 1 | 0 |
| Fault network may be energized | 1 | 0 |

> **Safety note:** In the permanent case, `Fault network may be energized` remains `1` because healthy poles and connected portions of the network remain energized. Never use this flag as a dead-conductor or safety-isolation guarantee—always inspect phase and topology states.

In `T29 three-phase permanent`, the mid recloser trips at $\approx 0.10\ \mathrm{s}$ (opens at $0.15\ \mathrm{s}$) while the downstream relay has already tripped at $0.15\ \mathrm{s}$ (opens at $0.20\ \mathrm{s}$)—explaining the negative static margin between them.

### 7. Worked comparison: changing the reclosing interval (`0.5 s` vs. `0.1 s`)

1. Enable **Settings → File → Save results in .veragrid files** and save your reference run via **File → Save As**.
2. In a working copy, double-click **Mid recloser** on the schematic and change `interval_1` from **0.5 s** to **0.1 s** (leaving all curves, pickups, and `interval_2` unchanged).
3. Save and rerun **Protection operation sequence**.

Because `interval_1` is measured from breaker opening (`0.15 s`), the first reclose shifts from $0.15 + 0.50 = \mathbf{0.65\ s}$ to $0.15 + 0.10 = \mathbf{0.25\ s}$:

| Event or outcome | Temporary (`0.5 s` interval) | Temporary (`0.1 s` interval) | Permanent (`0.5 s` interval) | Permanent (`0.1 s` interval) |
|---|---:|---:|---:|---:|
| Recloser trip | 0.10 s | 0.10 s | 0.10 s | 0.10 s |
| Recloser opens | 0.15 s | 0.15 s | 0.15 s | 0.15 s |
| First reclose | 0.65 s | **0.25 s** | 0.65 s | **0.25 s** |
| Assumed fault clearing | 0.30 s | 0.30 s | — | — |
| B fuse phase A opens | Does not open | Does not open | 0.90 s | **0.50 s** |
| Final B fuse A/B/C | closed / closed / closed | closed / closed / closed | open / closed / closed | open / closed / closed |

With the `0.1 s` interval, the recloser closes *before* the assumed `0.30 s` temporary fault clearing, and in the permanent case the B fuse clears earlier at `0.50 s` instead of `0.90 s`. Meanwhile, the static [protection coordination](protection_coordination.md) margin remains unchanged (`-0.15 s`) because `interval_1` only acts after the first opening.

---

## When to use the study

- Check which relay, recloser, or fuse operates first for a defined fault.
- Follow breaker opening, successive recloser shots, lockout, and fault clearing.
- Compare permanent and temporary faults at the same location without duplicating the electrical fault definition.
- Inspect final switch-pole states and whether the fault remains present and potentially energized.
- Compare different sets of participating protection devices through reusable groups.

A sequence shows only the scenarios you declare; it does not automatically discover all possible faults, dispatches, or topology states.

## The data model

A project contains electrical devices, short-circuit events, and **Protection sequence cases**. Each case supplies the assumptions for one run:

| Database property | Meaning |
|---|---|
| `name` and `active` | Identify and enable the case. Inactive cases are not run. |
| `fault` | Reference to an existing short-circuit event (bus, method, phases, and impedance remain on that event). |
| `temporary_fault` | If false, the fault stays present until switching isolates it. If true, it disappears at `clearing_time`. |
| `clearing_time` | Nonnegative finite seconds from fault inception; used only for a temporary fault (zero is permitted). |
| `group` | Optional `ProtectionDeviceGroup`. If empty, all active relays, reclosers, and fuses participate. |

![VeraGrid database showing the example sequence cases](figures/protection/sequence_cases.png)

An inactive fault is reported as skipped; an invalid/missing fault, missing controlled switch, or incompatible switch setting causes that case to fail without stopping other cases.

### Reusing a device group

Add a **Protection device group** and **Protection group members** in the database (each active member links a group to one relay, recloser, or fuse) and assign the group to any number of cases. Inactive members/devices do not participate, and an empty, invalid, or duplicate-member group fails that case. Leave `group` empty on the **case** (not on the member) to include all active protections. A sequence case is not a primary/backup pair—every participating device may act.

## How a batch runs

1. VeraGrid reads all active sequence cases from the project, resolving each case's fault and participating devices.
2. A matching, successful short-circuit study is reused; if missing or stale, the driver runs the required prefault power flow(s) and short-circuit study.
3. Each case starts fresh from the original circuit and original solved fault—switch positions, relay timers, and recloser shots never carry over between cases.
4. The driver advances time to the next protection or fault event. Whenever a switch or pole changes, it recalculates the copied circuit's prefault state and fault currents/voltages before evaluating subsequent decisions.
5. VeraGrid records the trace and final state for each case in one `ProtectionSequenceResults` object.

A case status of `success` means the sequence was calculated, not that the scheme is coordinated or the fault was cleared. Always check the events, final states, and study log.

## Timing and equipment behavior

- **Relays:** Enabled elements evaluate measured quantities against their settings (see [Protection coordination](protection_coordination.md) for curves and ANSI elements), accumulate operating fractions across current changes, and reset according to their instantaneous or electromechanical reset configuration. `breaker_time` is added to relay trip time.
- **Fuses:** In a phase-domain sequence, each pole accumulates melting independently, latches its clearing interval at melting, and opens only its corresponding switch pole. Fuses require **distinct, active, initially closed, non-reduced switches with finite nonzero impedance** and **phase-domain faults** (`method = phases`).
- **Reclosers:** Follow `fast_shots` (and instantaneous stages on shot 1) before switching to delayed curves, track `reclose_count` open intervals (`interval_1`–`interval_4`), report **lockout** if attempts are exhausted, and reset after `reset_time` below pickup. Optional `voltage_reclose_enabled` waits for the supervised bus to meet `voltage_reclose_threshold` before timing the open interval. Each recloser requires a dedicated controlled switch.

## Using the interface

1. Configure network switches, fault events, and protection devices.
2. In **Model → Database → Protection**, add **Protection sequence cases** referencing existing faults (and optional **Protection device groups**).
3. Run **Protection operation sequence** from the **Short Circuit** toolbar dropdown or **Simulations** menu.
4. In **Results → Protections**, expand a case to inspect its **Event timeline** and switch between **Events**, **Event targets**, **Fault state**, **Switches**, and **Protection devices**.
5. To view final switch states on the schematic, select **Protection operation sequence** in the diagram result selector and choose a case in the combinations tree (**All cases** restores unfiltered tables). Switches display **green/solid** (all closed), **red/dotted** (all open), or **orange/dashed** (partial pole opening); hover for A/B/C pole states.

![VeraGrid Short Circuit toolbar dropdown with protection studies](figures/protection/short_circuit_menu.png)

### Quick-start example: permanent and temporary fault

Open {download}`Fuse and recloser feeder <../../examples/protection/fuse_recloser.veragrid>` (which includes a recloser, a downstream fuse, and three active phase-domain cases) and run **Protection operation sequence**:
- **Phase-A permanent case:** recloser trips at $\approx 0.08\ \mathrm{s}$, opens at $0.11\ \mathrm{s}$, recloses at $0.61\ \mathrm{s}$, and the A fuse pole opens at $\approx 0.85\ \mathrm{s}$.
- **Temporary `0.30 s` case:** the fault disappears before reclosing, leaving all fuse poles closed.

The companion {download}`Relay coordination feeder <../../examples/protection/relay_coordination.veragrid>` contains three sequence-domain fault cases (`examples/protection/build_examples.py` builds both projects).

## Results and persistence

| Result type | Contents |
|---|---|
| `ProtectionSequenceCasesReport` | Every enabled case, its fault, `success`/`skipped`/`failed`/`cancelled` status, diagnostic, clearing assumption, and final fault state |
| `ProtectionSequenceReport` | Ordered event labels and times in seconds, identified by case and fault |
| `ProtectionSequenceFinalState` | Fault presence and possible energization per case (`0` with valid flag `False` when unavailable) |
| `ProtectionSequenceSwitchStates` | Final A/B/C switch states per case (`1` = closed, `0` = open) |

`ProtectionSequenceResults` additionally stores `case_idtags`, `case_fault_idtags`, `case_names`, `case_fault_names`, `case_group_idtags`, `case_status`, `case_errors`, `case_clearing_times`, `case_temporary_fault`, `case_fault_states`, `case_state_valid`, `participant_case_indices`, `participant_device_idtags`, `event_case_indices`, `switch_case_indices`, `event_device_idtags`, `event_switch_idtags`, and `switch_idtags`. Use full IDs and case indices for programmatic joins.

Save projects with **Settings → File → Save results in .veragrid files** to preserve sequence reports across sessions.

## Python API

```python
from pathlib import Path
from VeraGridEngine.api import (
    FileOpen, DeviceType, PowerFlowOptions, ShortCircuitOptions, ShortCircuitDriver,
    ProtectionSequenceCase, ResultTypes,
)
from VeraGridEngine.Simulations.ProtectionCoordination.protection_sequence_driver import ProtectionSequenceDriver

path = Path("examples/protection/fuse_recloser.veragrid")
grid = FileOpen(str(path)).open()
for case in grid.get_elements_by_type(DeviceType.ProtectionSequenceCaseDevice):
    case.active = False

fault = grid.short_circuit_event[0]  # Phase A to ground, already configured in the example.
grid.add_element(ProtectionSequenceCase(name="Permanent", fault=fault))
grid.add_element(ProtectionSequenceCase(name="Temporary 0.30 s", fault=fault,
                                        temporary_fault=True, clearing_time=0.30))

fault_study = ShortCircuitDriver(grid=grid, options=ShortCircuitOptions(),
                                 pf_options=PowerFlowOptions(), pf_results=None, pf_results3ph=None)
study = ProtectionSequenceDriver(fault_study)
study.run()
print(study.results.mdl(ResultTypes.ProtectionSequenceCasesReport).to_df())
print(study.results.mdl(ResultTypes.ProtectionSequenceReport).to_df())
print(study.results.mdl(ResultTypes.ProtectionSequenceSwitchStates).to_df())
if study.logger.has_errors():
    print(study.logger)
```

To restrict a case to a reusable `ProtectionDeviceGroup`:

```python
from VeraGridEngine.api import ProtectionDeviceGroup, ProtectionGroupMember

group = ProtectionDeviceGroup(name="Feeder protections")
grid.add_element(group)
for device in grid.get_elements_by_type(DeviceType.RecloserDevice):
    grid.add_element(ProtectionGroupMember(group=group, device=device))
for device in grid.get_elements_by_type(DeviceType.FuseDevice):
    grid.add_element(ProtectionGroupMember(group=group, device=device))

grid.add_element(ProtectionSequenceCase(name="Grouped permanent fault", fault=fault, group=group))
```

`ProtectionSequenceDriver(fault_study)` reads active database cases automatically; passing explicit `relays` and `fault_index` invokes the legacy single-case interface.

## Limits and troubleshooting

- **No cases:** Add and enable `ProtectionSequenceCase` entries in the database before running; a fault event alone is not a sequence case.
- **Failed prerequisite:** Check the case report and log; ensure converged prefault power flows, valid bus faults, finite circuit values, and appropriate source impedances.
- **Fuse/phase mismatch:** Per-pole fuse operation requires phase-domain faults (`method = phases`) and distinct, non-reduced, finite-impedance switches. Use a `ProtectionDeviceGroup` to exclude unrelated fuses from sequence-domain cases.
- **Mixed fault methods:** Sequence-domain and phase-domain cases can coexist in one batch; each switching recalculation solves the selected case's method.
- **Approximations:** Does not simulate waveform transients, CT saturation, communications, breaker failure, detailed arcs, or vendor-specific logic. Verify all results and settings against equipment specifications.

## OpenDSS benchmark: fast trip, reclose and lockout

OpenDSS input: {download}`recloser_sequence/master.dss <../../benchmarks/opendss_comparison/data/feature_benchmarks/recloser_sequence/master.dss>`. The repository contains the {download}`case runner <../../benchmarks/opendss_comparison/data/feature_benchmarks/recloser_sequence/run.py>`, {download}`shared comparison code <../../benchmarks/opendss_comparison/feature_benchmarks.py>` and {download}`comparison table <../../benchmarks/opendss_comparison/data/feature_benchmarks/recloser_sequence/sequence.csv>`. Run the case from the repository root with:

```bash
.venv/bin/python benchmarks/opendss_comparison/data/feature_benchmarks/recloser_sequence/run.py
```

The runner expects the neighboring `OpenDSS-C/OpenDSSC` build; it needs the repository layout and installed VeraGrid dependencies. To use another executable, run the full suite with `.venv/bin/python benchmarks/opendss_comparison/benchmark.py --opendss /path/to/OpenDSSC`. `compared` means values were produced, not that an accuracy threshold passed.

The `recloser_sequence` case applies a permanent three-phase 0.01 Ω fault to a feeder with one recloser. It has one fast shot, one delayed shot and a 0.2 s reclose interval. The OpenDSS event log and VeraGrid sequence are compared by operation and timestamp:

| Operation | OpenDSS (s) | VeraGrid (s) |
| --- | ---: | ---: |
| Open, fast shot | 0.21 | 0.20 |
| Reclose | 0.41 | 0.40 |
| Open, delayed shot | 0.81 | 0.80 |
| Lockout | 0.81 | 0.80 |

![Recloser opening and closing sequence](figures/opendss_benchmarks/recloser.png)

The sequence calculation applies each event to a numerical circuit and recalculates the operating point and fault. It does not change the source grid. The OpenDSS run again uses 0.01 s duty steps. These cases do not cover every curve, phase-selective fuse operation, source, transformer or control mode; inspect the import log and case reports before extending a comparison.
