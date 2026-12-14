# Native ElmValve and ElmStactrl options

PowerFactory 2024 job `60ac812cd75c4067a1bf2cb427c9acfa` exported this DGS from an isolated copy of `VeraGrid Native HVDC_Offshore_Wind 20261`. Load flow and export both returned code 0. The file contains two ElmValve devices and four ElmStactrl objects with their native option columns. `manifest.json` records each device's attributes, including valve blocking, gate, snubber, and station-control mode. `export_native.py` is the exact export procedure.

This is configuration and load-flow evidence. No RMS time series was obtained for this larger offshore network. The export extends the existing offshore DGS fixture with fields omitted by its earlier export profile.
