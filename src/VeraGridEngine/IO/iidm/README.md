# IIDM identities in VeraGrid

IIDM identifiers for imported substations, voltage levels, bus-breaker buses,
lines and other supported equipment are stored in the VeraGrid device's `code`.
Names remain display names and `idtag` is the VeraGrid device identity; neither
should be substituted for an IIDM identifier when resolving external events.

For a node-breaker voltage level, each IIDM `busbarSection` is retained as a
VeraGrid `BusBar`. Its `code` is the original IIDM section ID and its
`voltage_level` references the imported voltage level. The existing
`Bus.bus_bar` reference points from a calculation bus to a physical busbar
when exactly one section maps to that bus. Several calculation buses can point
to the same physical busbar. Connections that would merge distinct sections are
preserved as reducible VeraGrid switches, so numerical topology processing can
combine them without discarding section identity. If the IIDM itself puts
multiple sections on the exact same node, the importer leaves `bus_bar` unset
instead of choosing one section. The voltage level and substation retain their
original IIDM IDs in `code`.

The bus link describes the topology at import time. Non-retained closed
switches and internal connections that do not join distinct sections are still
collapsed, and those switches are not retained as independent devices. The
original node-breaker topology and links after subsequent switching cannot
therefore be reconstructed from these references alone. Preserved IIDM internal
connections are represented by reducible switches without an original IIDM ID.
The native `.veragrid` project format persists the section IDs and bus links;
this does not establish a lossless node-breaker IIDM export. Do not infer a
section's identity from the electrical bus's generated name or code.

## Power-flow conversion

Calculated-bus voltage magnitude and angle from IIDM initialize every retained
node in that electrical bus when the power flow requests stored guesses. Nodes
without an IIDM calculated-bus value retain their default guess. Controlled
bus magnitudes are initialized to their voltage schedules, while their stored
angles are retained: the schedule is a boundary condition, not just a guess.
A remote
regulating terminal may identify a busbar section; its voltage target is in kV
and is converted using the controlled bus's nominal voltage, not the source's.
IIDM batteries with fixed P and Q are imported with fixed-Q control.
Their standard `p0` and `q0` setpoints are read as injections and written
back under the same names; the parser also accepts the older `targetP` and
`targetQ` spelling for compatibility. Solved terminal `p` and `q` are distinct
from these setpoints and do not replace them.
An SVC in `VOLTAGE` mode is voltage-regulating even when the optional
`regulating` attribute is absent; the mode is the normal IIDM indicator.
An explicitly present flag is retained. Other SVC modes require separate
validation, including their reactive-power setpoints.

For two-winding transformers, IIDM impedance is converted on the rated second
winding voltage base. IIDM phase-tap angles have the opposite sign to the
VeraGrid convention and IIDM tap ratios are reciprocals of VeraGrid tap
modules; the exporter applies the inverse conversions. The existing tap-table
representation approximates intermediate positions from the end positions, so
nonlinear multi-position tap tables require separate validation.

IIDM line terminal conductances and susceptances are summed into VeraGrid's
symmetric pi model and exported equally at each end. Consequently asymmetric
terminal shunts do not round-trip exactly and their individual terminal flows
are approximate, even though their total shunt admittance is retained.

Some IIDM generators use floating-point maximum values as effectively
unbounded reactive limits. Their capability ranges cannot safely be subtracted
or summed in ordinary floating-point arithmetic. The power-flow post-processor
therefore uses bounded equal sharing of the residual at affected buses; this
can distribute reactive power differently from capability-range weighting or
another solver, even when the bus-level solution is the same.
