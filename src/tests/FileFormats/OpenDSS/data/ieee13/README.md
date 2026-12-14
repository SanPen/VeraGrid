IEEE 13-node feeder from the OpenDSS distribution. The counts and loads CSV
files were exported by OpenDSS-C 10.0.0.1 after compiling IEEE13Nodeckt.dss.
The 650632 series-admittance assertion comes from the OpenDSS Yprims export.

`fixed_taps_voltages.csv` was produced after compiling the feeder, setting
controlmode=off, setting winding 2 of Reg1, Reg2 and Reg3 to tap 1, solving,
and exporting voltages. This matches the native import's fixed taps.
