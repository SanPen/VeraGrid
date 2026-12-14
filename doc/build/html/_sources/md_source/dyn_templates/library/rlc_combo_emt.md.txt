# RLC Combo

<!-- veragrid-block-introduction:start -->
**RLC Combo** represents passive network physics through resistance, inductance, capacitance, coupling, or switching topology. Its equations enforce voltage-current constitutive relations and therefore affect energy storage, damping, propagation, fault current, or grounding behavior.

## Typical use

- Use it to reproduce the electrical path between sources, converters, machines, and loads.
- Keep phases, terminal orientation, connection type, and SI/per-unit parameter bases consistent.
<!-- veragrid-block-introduction:end -->

Combined EMT passive branch with configurable R, L, and C terms.

## Internal composition

RLC Combo is a composite phase-selective shunt. It can include any combination
of resistive, inductive, and capacitive child branches and builds one copy per
enabled phase. The branches share the same terminal voltage and their currents
are combined into the exported network injection.

General options control the R/L/C inclusion flags, phase mask, star connection,
and direct component values. Applying a structural change rebuilds the child
blocks while preserving surviving ports by semantic phase identity.

The default is a grounded-star, three-wire ABC block with R, L, and C enabled.

The `topology` option arranges the selected components in each phase (or
delta branch). `Parallel` is the default and keeps the original shunt
equations. `Series` connects the selected components one after the other, for
example R-L, R-C or R-L-C. A series block records its topology in the saved
model, so reopening it in the dynamic editor keeps the arrangement.

## Load-governed constant-impedance equivalent

A static Load can derive its EMT model from its own data instead of an
assigned template, like the built-in EMT load of PowerFactory ElmLod. Set the
Load property `emt_equivalent` (EMT category of the Load tables):

| Value | EMT model |
| --- | --- |
| `Template` (default) | The assigned EMT template, unchanged. |
| `Constant Z parallel` | Parallel R/L/C derived from the Load. |
| `Constant Z series` | Series R/L/C derived from the Load. |

With a constant-impedance option, every EMT run rebuilds the Load model from
its connection (all star types and Delta), active phases and per-phase P/Q,
sized at the solved power-flow voltage. The element kind is chosen per phase:
Q > 0 uses R-L, Q < 0 uses R-C and Q = 0 uses R, so one Load can mix them.
The EMT log reports the choice for each Load and phase.

As in PowerFactory and ParaEMT, the equivalent is a constant impedance fixed
at EMT initialization from the power-flow operating point. Changing P or Q
during the run, for example through a sign change of Q, does not switch the
elements; rebuild the EMT problem instead.

Only the selection is saved with the grid. The derived model is never saved,
nor are its R, L and C values, and it does not replace the Load's assigned
template or user EMT model. Returning to `Template` uses that model again
unchanged.

For an unbalanced Load, run a three-phase power flow: a balanced power flow
cannot supply the unbalanced operating point, so the EMT start would not be
periodic and the log warns about it. With a three-phase power flow, a floating
star uses the solved load neutral (`load_Vn`): each branch is sized at its
phase-to-neutral voltage, the neutral and branch states start from that
operating point, and the source is initialized with the power seen at the bus
terminal. Without a matching three-phase result the neutral starts at the mean
of the phase voltages, which is exact only for equal phase admittances. EMT rejects
a delta Load with fewer than two active phases and identifies the Load in the
topology error; opening it instead could invalidate the power-flow operating
point. NeutralStar is built through the same wrapper but is not yet verified,
because it needs a four-wire network.

With the per-phase voltage V and power S = P + jQ on the system base
(delta branches A-B, B-C, C-A use phases A, B, C):

$$
Z_{series} = \frac{V^2}{3\,\overline{S}}, \qquad
R_{par} = \frac{V^2}{3P}, \qquad
L_{par} = \frac{V^2}{3\,Q\,\omega}, \qquad
C_{par} = \frac{-3\,Q}{\omega V^2}
$$

The series branch inductance is Im Z / omega when Im Z > 0. When Im Z < 0, the
capacitance is -1/(omega Im Z). Inductor currents and capacitor voltages start
from the periodic power-flow phasor, so the run starts in steady state. The
delta branch voltage assumes 120-degree phase spacing.

Known limits:

* NeutralStar is not verified on a four-wire network.
* Delta sizing is exact only for 120-degree phase spacing.
* The derived model is held by the Load while a problem is built; build one
  EMT problem at a time for the same circuit.

## Shunt-governed constant-impedance equivalent

Static Shunts and ControllableShunts have the same `emt_equivalent` property
(EMT category of their tables), with the same values. The enumeration is
shared with the Load (`EmtImpedanceEquivalent`); its saved values did not
change, so files saved with the Load option still open.

With a constant-impedance option, every EMT run rebuilds the shunt model from
its connection (all star types and Delta), active phases and per-phase
admittance y = G + jB, where G and B are the MW and MVAr consumed and supplied
at 1 pu, as the power flow stamps them: explicit phase values, otherwise the
balanced total split over three phases, converted from kW/kvar when `use_kw` is
set. A discrete ControllableShunt uses the cumulative step admittance of the
power flow (step 0 off, step k switches the first k blocks on). Like the
three-phase power flow, a ControllableShunt splits its admittance over all three
phases whatever its phase flags (its Delta and FloatingStar stamps are then the
same equal floating star);
only a locked one with explicit phase values keeps them. A fixed NeutralStar
shunt without a neutral conductor is a floating star, as in the power flow.

A ControllableShunt in Continuous or QV droop mode, or with a NeutralStar
connection, has no fixed power-flow admittance (its controller sets B, or the
three-phase power flow cannot stamp it). It keeps its assigned template model,
as with `Template`, and the log warns.

B > 0 is capacitive, so the shunt is the Load builder with P = G and Q = -B:

| Phase susceptance | Element |
| --- | --- |
| B > 0 | R-C |
| B < 0 | R-L |
| B = 0 | R |

The impedance does not depend on the power-flow voltage. A star branch has
Z = 1/(3y) on the EMT phase current base; a delta branch A-B, B-C or C-A uses
the admittance of phase A, B or C as power at nominal voltage, so it carries
y/3 between two phases, like the three-phase power-flow delta stamp, and
Z = 1/y. Series and parallel give the same 60 Hz admittance and differ at
other frequencies. A floating star starts at its admittance-weighted neutral,
which is the shunt neutral published by the three-phase power flow
(`shunt_Vn`). A delta shunt with fewer than two active phases is rejected with
a topology error. The EMT log reports the choice for each shunt and phase.

Only the selection is saved. Because the three-phase power flow computes bus
power through the admittance matrix, which already contains the shunt, the
sources are not asked to supply it a second time.

Known limits:

* Use a three-phase power flow. A balanced power flow reports the generator
  power of a slack bus without the power of a shunt at that bus, so the EMT
  start is not periodic there.
* The three-phase power flow does not apply `use_kw` to a fixed Shunt; the EMT
  equivalent converts it, so that case does not start periodically.
* NeutralStar is not verified on a four-wire network, and the derived model is
  held by the shunt while a problem is built, as for the Load.

## Shunt filter layouts (ElmShnt-like)

A fixed `Shunt` can describe each branch as a filter network, like the
layouts of PowerFactory ElmShnt. `filter_layout` selects it:

| Layout | Branch network |
| --- | --- |
| None (default) | the entered G/B, unchanged behavior |
| R-L | R in series with L (reactor) |
| C | C (capacitor bank) |
| R-L-C | R, L and C in series (tuned filter) |
| R-L-C-Rp | C in series with (R-L in parallel with Rp); Rp = 0 is not considered |

`filter_input` selects the sizing data:

* Design: `filter_Q`, the rated reactive power magnitude of the three phases
  at the bus Vnom in Mvar (R-L absorbs it, C and R-L-C supply it at fnom);
  `filter_nres`, the tuning order fres/fnom (fres = nres fnom is derived); and
  `filter_quality`, the reactor quality factor q = X/R at fnom.
* Layout: `filter_R` (ohm), `filter_X` (ohm at fnom) and `filter_B` (uS at
  fnom) of one branch. A non-positive X or B means no inductor or capacitor:
  R-L with X = 0 is a pure R, R-L-C with X = 0 a series R-C (with Rp folded
  into `R || Rp`), and C or R-L-C without a positive B is open.
* `filter_Rp` (ohm) is always entered directly.

Each branch takes one third of the power at its nominal voltage `Vb`, the
phase voltage Vnom/sqrt(3) for a star and Vnom for a delta. With the
ElmShnt r1031 relations:

$$
Q_{cap} = Q\left(1 - \frac{1}{n^2}\right), \qquad Q_{rea} = Q\,(n^2 - 1), \qquad
X = \frac{V_b^2}{Q_{rea}/3}, \qquad B = \frac{Q_{cap}/3}{V_b^2}, \qquad R = \frac{X}{q}
$$

R-L uses `Qrea = Q` and C uses `Qcap = Q`; `q = 0` gives `R = 0`. For a
delta this is the ElmShnt 3PH-D row `X = 3 Un^2/Qrea` and
`B = Qcap/(3 Un^2)`, and the series L-C resonates at `n fnom`. A
non-positive Q, a tuning order `n <= 1` for the R-L-C layouts, a zero B in an
R-L-C or a zero series impedance leaves the filter open (zero admittance).

With a layout, G/B are derived at fnom and are read-only: every phase gets
`Ga + jBa = Y(fnom) Vb^2` (MW/MVAr, kW/kvar with `use_kw`) and the totals are
three times that value. The balanced and three-phase power flows, short
circuit and RMS read them through the normal shunt getters, at every time
step; the GSLV export writes the derived values at every time step. The
stored G/B and their profiles are kept: files and copies save the stored
values next to the layout fields, so the stored G/B come back when the layout
returns to None, also after reopening. G0/B0 are not derived: the
zero-sequence admittance stays the stored value. Other exporters that read
the G/B profiles directly (power-grid-model) still see the stored profiles.
An investment that sets a derived G/B is rejected and logged as "Cannot cast
value".

In EMT, a Shunt with a layout and a constant-impedance `emt_equivalent`
(series or parallel, which give the same exact network here) builds the
layout network on the EMT base `Zbase = Vnom^2/Sbase`, with
`L = X/(2 pi fBase)` and `C = B/(2 pi fBase)`, for GroundedStar,
FloatingStar, NeutralStar without neutral (floating) and Delta. Its periodic
start, source seed and floating neutral use the derived admittance, so the
start matches the three-phase power flow. An open layout keeps the template
model and logs a warning. The limits above apply. Only the fixed `Shunt`
has layouts; `ControllableShunt` steps are not covered.

## Interface table

| Category | Name | Meaning | Units |
| --- | --- | --- | --- |
| Terminal | `p` | Positive terminal | model-dependent |
| Terminal | `n` | Negative terminal | model-dependent |
| Parameter | `R` | Resistance | ohm |
| Parameter | `L` | Inductance | H |
| Parameter | `C` | Capacitance | F |

## Constitutive relations

$$
i_R = \frac{v}{R}, \qquad
\frac{di_L}{dt} = \frac{v}{L}, \qquad
i_C = C\frac{dv}{dt}
$$

Series topology:

$$
v = R\,i + L\frac{di}{dt} + v_C, \qquad \frac{dv_C}{dt} = \frac{i}{C}
$$

## How to use it

- Disable components that are not part of the physical shunt.
- Keep enabled component values inside their valid ranges.
- Match phases and connection type to the static topology before initialization.
