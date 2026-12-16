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
its connection (all star types and Delta), active phases and per-phase ZIP
data, sized at the solved power-flow voltage. With a three-phase power flow,
each phase (or delta branch) uses the power that power flow consumes there:

$$
S_{eff} = S + |V|\,\overline{I} + |V|^2\,\overline{Y}
$$

at the branch voltage |V| (a delta branch uses |V| conj(I)/sqrt(3) and
|V|^2 conj(Y)/3, as the three-phase delta stamp). The phase data are read
exactly as the three-phase power flow reads them: a GroundedStar uses its
explicit phases when any is nonzero and otherwise splits the total; a
FloatingStar uses its explicit phases only when all three are nonzero (else
that component draws nothing); NeutralStar and Delta use their explicit phase
(branch) values only, ignoring totals; `use_kw` is not applied, as in the
three-phase power flow. With a balanced power flow, the balanced operating
power of the Load (totals, kW-scaled with `use_kw`) is split equally. The
element kind is chosen per phase: consumed Q > 0 uses R-L, Q < 0 uses R-C and
Q = 0 uses R, so one Load can mix them. The EMT log reports the choice and
the S, I|V| and Z|V|^2 parts for each Load and phase.

As in PowerFactory and ParaEMT, the equivalent is a constant impedance fixed
at EMT initialization from the power-flow operating point. Changing P or Q
during the run, for example through a sign change of Q, does not switch the
elements; rebuild the EMT problem instead.

Only the selection is saved with the grid. Each EMT problem owns its
Load equivalent; neither the derived model nor its R, L and C values are
saved. The derived model does not replace the Load's assigned template or
user EMT model. Returning to `Template` uses that model again unchanged.

For an unbalanced Load, run a three-phase power flow: a balanced power flow
cannot supply the unbalanced operating point, so the EMT start would not be
periodic and the log warns about it. With a three-phase power flow, a floating
star uses the solved load neutral (`load_Vn`): each branch is sized at its
phase-to-neutral voltage, the neutral and branch states start from that
operating point, and the source is initialized with the power seen at the bus
terminal. The three-phase power flow solves the S, I and Y parts of a floating
star as separate stars, each with its own zero-current neutral (the Y part is
Kron-reduced to sum(Y V)/sum(Y), which is the reported `load_Vn` whenever Y is
present). The single EMT star therefore carries the sum of their exact terminal
currents, and the logged S, I|V| and Z|V|^2 parts are those currents' powers at
the common branch voltage (equal to the formula above when the neutrals
coincide); the Y part removed from the source seed uses the Y neutral.
Without a matching three-phase result the neutral starts at the mean
of the phase voltages, which is exact only for equal phase admittances. The
three-phase power flow does not read the Load phase flags (only the bus
phases), whereas EMT connects only the active Load phases, so a Load with a
disabled phase that still carries data does not match the power flow. EMT rejects
a delta Load with fewer than two active phases and identifies the Load in the
topology error; opening it instead could invalidate the power-flow operating
point. NeutralStar is built through the same wrapper but is not yet verified,
because it needs a four-wire network.

With the per-phase branch voltage V and power S = P + jQ (the S_eff above)
on the system base (delta branches A-B, B-C, C-A use phases A, B, C):

$$
Z_{series} = \frac{V^2}{3\,\overline{S}}, \qquad
R_{par} = \frac{V^2}{3P}, \qquad
L_{par} = \frac{V^2}{3\,Q\,\omega}, \qquad
C_{par} = \frac{-3\,Q}{\omega V^2}
$$

The series branch inductance is Im Z / omega when Im Z > 0. When Im Z < 0, the
capacitance is -1/(omega Im Z). Inductor currents and capacitor voltages start
from the periodic power-flow phasor, so the run starts in steady state. The
delta branch voltage |Vf - Vt| is taken from the three-phase power-flow
phasors; with a balanced power flow it is sqrt(3) times the phase voltage.

Known limits:

* NeutralStar is not verified on a four-wire network.
* With a balanced power flow, sizing is exact only for a balanced Load.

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

Only the selection is saved. Each EMT problem owns its shunt equivalent
without replacing the assigned template or user EMT model. Because the
three-phase power flow computes bus power through the admittance matrix,
which already contains the shunt, the sources are not asked to supply it a
second time.

Known limits:

* Use a three-phase power flow. A balanced power flow reports the generator
  power of a slack bus without the power of a shunt at that bus, so the EMT
  start is not periodic there.
* The three-phase power flow does not apply `use_kw` to a fixed Shunt; the EMT
  equivalent converts it, so that case does not start periodically.
* NeutralStar is not verified on a four-wire network.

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

## Series element layouts (ElmSind/ElmScap-like)

A `SeriesReactance` is the static owner of a two-terminal series passive
element, like PowerFactory ElmSind (series reactor) and ElmScap (series
capacitor). `layout` selects the network:

| Layout | Series network |
| --- | --- |
| None (default) | the entered R/X, unchanged behavior |
| R-L | R in series with L (reactor) |
| C | C (series capacitor) |
| R-L-C | R, L and C in series |

`layout_input` selects the sizing data:

* Physical: `layout_R_ohm` (ohm), `layout_L_mH` (mH) and `layout_C_uF` (uF);
  `X_L = w L` and `X_C = 1/(w C)` at `w = 2 pi fBase`.
* Rated: the reactor `rated_Sn` (MVA), `rated_uk` (%) and `rated_Pcu` (kW),
  and the capacitor `rated_Q` (Mvar), both at `rated_Ur` (kV):

$$
Z_k = \frac{u_k}{100}\frac{U_r^2}{S_n}, \qquad R = \frac{P_{cu}}{1000}\frac{U_r^2}{S_n^2}, \qquad
X_L = \sqrt{Z_k^2 - R^2}, \qquad X_C = \frac{U_r^2}{Q}
$$

A non-positive L, C, Sn, uk or Q means that element is absent (bypassed); a
negative R is taken as zero. A rated reactor whose Pcu gives R > Zk keeps only
R (X_L = 0) and logs a warning. `apply_layout`, called by
`MultiCircuit.apply_all_branch_types`, when the reactance is added to a grid
and by the GUI after a layout edit, materializes the totals
`layout_R = R/Zbase`, `layout_X = (X_L - X_C)/Zbase` and
`layout_XC = X_C/Zbase` on `Zbase = Vnom_from^2/Sbase` at the grid fBase, like
the line types of `Line.apply_template`. Missing Vnom or Sbase, or a layout
without any element, logs a warning and leaves the layout not materialized.

The materialized totals are None until a successful apply, and every
assignment to a layout input (`layout`, `layout_input`, the physical and the
rated fields) sets them back to None. While a layout is applied, R/X return
the read-only totals; while it is not (never applied, edited since, or
invalid), R/X return the stored values, so a pending layout never gives a
zero-impedance branch. Sequence rule: with an applied layout, R0/X0 and R2/X2
return the layout R/X unless Z0 or Z2 was entered explicitly (|Z| > 1e-10);
otherwise they return the stored values. The power flows, three-phase power
flow, short circuit and RMS read them through the normal getters. The stored
R/X are kept and saved next to the layout fields, so they come back when the
layout returns to None, also after reopening and in copies; `change_base`
scales the stored and the materialized values.

Series resonance: when `X_L = X_C` at fBase the PF sees `X = 0` and only R,
while EMT keeps the exact R-L-C network, whose impedance is resistive only at
fBase and reactive at every other frequency.

In EMT, a constant-impedance `emt_equivalent` (series or parallel, which
give the same series network) builds the exact per-phase series network
between both terminals from the same materialized totals the power flow
used: `R = layout_R`, `X_C = layout_XC` and `X_L = layout_X + layout_XC` in pu
of `Zbase = Vnom^2/Sbase`, with `L = X_L/w` and `C = 1/(w X_C)` at the
current fBase. A grid whose fBase changed after the last apply therefore
starts on its PF phasor. Without a layout it derives R-L for X > 0 and R-C
for X < 0 from R/X. The branch uses the series law above with `v = vf - vt`,
`if = i` and `it = -i`, and starts on the PF or PF3 phasor: the initialized
`if` and `it` equal the analytic branch current `(Vf - Vt)/(R + jX)` and its
negative. Each EMT problem owns its derived series block without replacing
or saving the `SeriesReactance` device's assigned model. To inspect the
block used by a problem, call `problem.get_device_emt_model(reactance)`.
With `Template`, the accessor returns the assigned model. Terminals with
different Vnom, a layout that is not materialized, or a reactance without
any element also use the assigned model and log a warning.

Unbalanced sequence data: PF3 stamps the phase admittance of the reactance
from Z0, Z1 and Z2 through Fortescue, with Z0 or Z2 at or below 1e-10
inheriting Z1. The per-phase series network is diagonal, so it reproduces
PF3 only when the effective Z0 and Z2 equal Z1 (`is_sequence_balanced`).
Otherwise, with or without a layout, EMT keeps the template model and logs
"Series reactance Z0 or Z2 differs from Z1; the per-phase EMT series network
cannot represent it and EMT keeps its template model" with Z0, Z1 and Z2, so
Z0 is never dropped silently. A coupled ABC network (self and mutual
impedances `Zs = (Z0 + 2 Z1)/3`, `Zm = (Z0 - Z1)/3`) is not built: with a
series capacitor the zero-sequence X0 cannot be split into L and C from the
static data.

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
