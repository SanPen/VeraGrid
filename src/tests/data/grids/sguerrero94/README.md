# Santiago Guerrero power-system laboratory fixtures

These seven `.veragrid` networks are copied from
[Sguerrero94/veragrid-sistemas-potencia](https://github.com/Sguerrero94/veragrid-sistemas-potencia),
commit `9647f42a22c4166db727cf90bd19a3904984a0a1`, `redes/`. Their electrical
data and expected values come from the corresponding laboratory notebooks and
the repository's saved comparison spreadsheets. Original author: Santiago
Guerrero Hernández. The source repository did not declare a license at the
commit inspected; do not infer one from VeraGrid's license.

`test_sguerrero_laboratory.py` runs them offline with VeraGrid and hard-coded
reference numbers; no notebook, spreadsheet, pandapower or OpenDSS is imported.
It covers AC/DC power flow, generator limits, compensation, transformer taps,
balanced and unbalanced feeders, the listed single and grouped transfers,
bus and line-fault relay operation, and load/motor harmonic distortion with
and without filters. The IEEE 9-bus short-circuit exercise is reconstructed
separately in `test_opendss_sequence_benchmark.py`.

Run the cases from the repository root with:

```text
python -m pytest -q src/tests/PowerFlow/test_sguerrero_laboratory.py src/tests/ShortCircuit/test_opendss_sequence_benchmark.py
```

The saved harmonic models lack the notebook's unregistered harmonic spectra;
the tests recreate the documented spectra and deactivate disconnected filter
buses in the unfiltered case. The short-circuit practice scales the linear
prefault solution to 1.1 p.u. and uses the exercise's impedance corrections;
this is not a full IEC 60909 implementation. The author states that some
missing parameters were fitted to reference results, so those comparisons are
regression evidence rather than fully independent validation. The filtered
motor test checks the saved comparison spreadsheet, which differs from some
rounded values in the report's plots.
