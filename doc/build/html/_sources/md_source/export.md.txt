# 📤 Exporting data

Open **File → Export** and select an output in the tree. Set the options on the selected page, choose **Export**, and provide the destination when prompted. Keep a native VeraGrid project as the working copy and review conversion logs when exchanging models with another format.

![VeraGrid export window with the CGMES page selected](figures/export-window.png)

## Grid formats

The grid-format pages are **CGMES**, **UCTE**, **CIM**, **PSS/e (RAW / RAWX)**, **PowerFactory (DGS)**, **MATPOWER**, and **Power Grid Models**. CIM and Power Grid Models provide destination selection and export; the other pages expose the options below.

### Time-series export

CGMES, PSS/e, DGS, MATPOWER and UCTE offer **Export mode**:

- **Single file** exports the snapshot or the selected time slot. Use the **Time slot** slider when profile data is available.
- **Batch zip package** exports a ZIP containing one file per time-series point. This mode requires time-series data.

### CGMES

- **Boundary set** selects the CGMES boundary ZIP used in the export.
- **Export version** chooses the CGMES schema version; **Profiles to export** selects the profiles to write.
- **One file per profile** controls whether profiles are written separately.
- **Treat DC equipment as HvdcLines** controls simplified HVDC mapping.
- **Map regions like raw files** maps areas and zones to geographical regions and subregions; otherwise countries and communities are used.
- **Export mode** and **Time slot** choose snapshot or time-series output as described above.

### PSS/e

Choose **File format** (RAW or RAWX), **Export version**, and **Topology mapping**. **Map substations to PSS/e nodes** enables node/breaker mapping for supported version 34 and later. Select the export mode and time slot when applicable.

### DGS, MATPOWER and UCTE

Each page offers the export mode and time-slot controls described above. Choose the output path after selecting **Export**.

## VeraGrid formats

**JSON (ejson3)**, **HDF5 (gch5)**, **Microsoft Excel**, and **SQLite** export the active circuit in the selected format. **VeraGrid Scenario** exports the selected stochastic scenario as a standalone `.veragrid` file. Select a destination with **Browse** and choose **Export**.

## Data and results

- **Simulation Results (ZIP)** exports available simulation results into a ZIP archive.
- **Device Profiles (Excel)** exports device time-series profiles to a workbook.
- **Contingencies (JSON)** exports contingencies and groups.
- **Custom Catalogue** saves the circuit's equipment catalogue for reuse.

See [File loading and saving](file_operations.md) for compatibility information and Python examples.
