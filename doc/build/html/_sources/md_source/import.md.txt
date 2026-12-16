# 📥 Importing data

Open **File → Import** and choose a page in the tree. Select the input file, review the page's options, and choose **Import**. Importing a grid can replace the current circuit; where offered, select **Merge into current circuit instead of replacing it** to add it to the open model. Review the import log for conversion issues.

![VeraGrid import window with the CGMES page selected](figures/import-window.png)

## Grid formats

The tree provides **CGMES**, **UCTE**, **CIM**, **PSS/e (RAW / RAWX)**, **PowerFactory (DGS)**, **MATPOWER**, **IIDM (PowSyBl)**, **Pandapower**, **Power Grid Models**, **PyPSA**, **OpenDSS**, **Eurostag**, **DPX**, **ANAREDE PWF**, **GE PSLF EPC**, and **PLEXOS**. Most pages provide a file selector and an import button; some also offer merging. Select the page matching the source, rather than relying on a filename extension alone. Pandapower and PyPSA imports require their respective optional Python packages.

### CGMES

- **Add files** adds XML or ZIP input files; **Clear** empties the selection. Use multiple files when the model is split across profiles or contains a boundary set.
- **CGMES Version** selects the source schema version.
- **Topology Mode** selects automatic detection, connectivity-node topology, or topological-node topology.
- **Recovery Mode** selects strict, automatic, or recovery handling when reading the data.
- **Map areas like RAW** maps geographical regions to VeraGrid areas and subregions to zones.
- **Try mapping DC network to HVDC line devices** attempts to represent DC equipment as simplified HVDC lines.
- **Create one busbar section per connectivity node** adds a busbar section for each connectivity node.
- **View** reads the selected files into the CGMES explorer for inspection; **Import** converts the model into VeraGrid.

### PSS/e

Choose the RAW or RAWX grid file and, when needed, the accompanying **CON** contingency and **DYR** dynamic-data files. **Use short branch names** uses shorter bus and circuit identifiers. **Adjust taps to integer positions** adjusts transformer taps to discrete positions. **Flatten virtual taps** aligns transformer nominal voltages with their buses to emulate PSS/e handling.

### PowerFactory DGS

Choose the DGS file. **Use VSC model for controllable injections** uses VSC representations for applicable injections. **Use dynamic information** enables available dynamic data; select **RMS** or **EMT** as the dynamic simulation mode when enabled.

### Eurostag, PLEXOS and OpenDSS

- **Eurostag** requires both the network `.ech` file and the dynamic-data `.dta` file.
- **PLEXOS** accepts an XML, ZIP or Excel project and an optional results folder. If supplied, the folder must contain the interval generator and node-load CSV files.
- **OpenDSS** uses the master file and its referenced files; keep the referenced files available at their expected paths.

## VeraGrid formats

Choose **JSON (ejson3)**, **VeraGrid Differential**, **VeraGrid Project**, **HDF5 (gch5)**, **Microsoft Excel**, or **SQLite**, select the corresponding file, and import it. A differential file describes changes rather than an independent full grid; use it with its intended base model.

## Data, catalogues and dynamic models

- **Bus Coordinates** loads a file and matches entries by **Name** or **Code**. Choose the target and the coordinate fields to assign: x, y, latitude and longitude. The option to update associated buses also propagates latitude and longitude. Use **Match** to inspect associations before **Import**.
- **Contingencies** imports contingency definitions and groups from JSON.
- **Component Catalogue** imports a custom equipment catalogue from Excel.
- **Symbolic Blocks**, **FMU Model**, and **IEEE / CIGRE DLL** import reusable dynamic model resources. See [Importing dynamic models](dynamic_editor.md#importing-dynamic-models-from-other-sources) for the corresponding workflow.

For format compatibility and Python examples, see [File loading and saving](file_operations.md).
