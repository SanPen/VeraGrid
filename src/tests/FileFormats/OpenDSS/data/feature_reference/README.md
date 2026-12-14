# OpenDSS feature test references

These are saved OpenDSS-C results for the inputs in
`benchmarks/opendss_comparison/data/feature_benchmarks/`. Tests recalculate
VeraGrid results and compare them with these files without running OpenDSS.

- `harmonic_load/harmonicload_Mon_loadvolt_1.csv` contains the reference
  magnitude and angle columns from the checked-in `harmonics.csv`, reshaped
  into monitor columns for orders 3, 5 and 7.
- `harmonic_load/length_2km_comparison.csv` contains the OpenDSS columns from
  a separate run with the feeder length changed from 1 km to 2 km.
- `protection_sequence/coordination.csv` contains the OpenDSS opening times
  measured with the other relay disabled. The two `opendss_events.csv` files
  are normalized exports of the combined relay and recloser event logs.
- `rms_generator/rmscase_Mon_*_1.csv` are OpenDSS state, voltage and power
  monitor exports for the temporary-fault case.

The saved references describe these exact inputs and settings, including the
OpenDSS time steps; they must be refreshed if those inputs change. The
standalone benchmark can still run OpenDSS to produce fresh comparisons.
