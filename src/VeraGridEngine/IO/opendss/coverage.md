# Native OpenDSS import coverage

`opendss_to_veragrid(path, logger)` reads the master file using VeraGrid's
native interpreter. `FileOpen(path).open()` uses the same importer. The
importer does not depend on OpenDSSDirect and does not execute OpenDSS solves
or controls. Inspect the supplied logger for unsupported commands, devices,
and conversion approximations.

The interpreter follows `Redirect` and `Compile` in script order and supports
named properties, selected positional properties, `New`, `Edit`, `Like`,
continuations, `Set`, `Select`, `Enable`, `Disable`, and simple implicit edits.
Abbreviated properties, variable substitution and many commands are incomplete.

The converter supports circuit sources, loads, sequence and matrix line codes,
lines, reduced overhead wire geometries including LineSpacing definitions, two-winding transformers and capacitors. It retains selected phase data,
source impedance, line sequence impedance, transformer winding connections,
constant-power, constant-current and constant-impedance load components, and
exponential voltage dependence for load models 3 and 4 within their normal
voltage range.
Other device types, detailed winding grounding, and regulator and capacitor
controls are not fully represented. Voltage bases are inferred approximately.
Unsupported features are reported in the logger; results need independent
validation before use.

Inline and file-backed harmonic spectra and the built-in OpenDSS spectra are
imported as reusable VeraGrid spectra and attached to loads. Explicit fuse
time-current curves and settings are imported when their curve data is available.
Reclosers retain their fast and delayed curves, pickup settings and reclose
intervals; voltage and current relays retain their respective curves. Unresolved monitored
branches, switched elements and unavailable curves are reported. Other relay
types and some built-in protection curves are not yet converted. These mappings
have not established equivalent harmonic or protection simulation results.
Protection devices can trip the imported line or transformer directly when the
OpenDSS switched element is not a separate switch. Individual fuse poles still
require a switch with per-phase state.

The benchmark runner under `benchmarks/opendss_comparison/benchmark.py` compares
available local OpenDSS-C examples, records partial cases and errors, and writes
CSV results. The IEEE 13-node fixed-tap comparison is within 0.01 pu at the
reported nodes. The benchmark uses three-phase power-flow results and the
phase-domain short-circuit method; a balanced reference case matches the
OpenDSS fault-study currents within 0.02%. The IEEE 37-bus fixed-tap case
currently differs by up to 0.016 pu, while the controlled case differs more.
These checks do not establish full OpenDSS compatibility.

The reduced overhead geometry mapping uses VeraGrid’s Carson model. The IEEE
four-bus Y-Y case has voltage magnitudes within 0.0002 pu of OpenDSS-C;
fault-study results still differ and are reported by the benchmark.
