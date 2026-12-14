# Dynamic workspace and editors

The dynamic workspace brings model construction, scenario definition, model comparison, and plot preparation into one window. It contains separate RMS and EMT pages, but both domains follow the same save and navigation principles.

## Workspace structure

The device tree identifies the grid object whose dynamic model is being edited. The workspace toolbar opens these pages:

| Page | Purpose |
|---|---|
| RMS Editor | Build and validate the RMS block model of one device |
| EMT Editor | Build and validate the EMT block model of one device |
| RMS Events | Create RMS event groups, steps, and ramps |
| EMT Events | Create EMT event groups, steps, and ramps |
| RMS Compare | Compare parameters in compatible saved RMS models |
| EMT Compare | Compare parameters in compatible saved EMT models |
| RMS Plots | Prepare persistent RMS plot groups |
| EMT Plots | Prepare persistent EMT plot groups |

Pages open as tabs inside the workspace and can be detached and reattached. An editor tab with unsaved changes is marked as dirty. Other pages use the last model saved to the circuit, not an unsaved working copy.

## RMS and EMT model editors

The model editor contains a block canvas and a library pane. When a device is opened, VeraGrid supplies the grid connection blocks required by that device. Add functional blocks from the library and connect compatible output and input ports.

![RMS editor with grid connection blocks](figures/dynamics/rms_editor_initial_blocks.png)

The EMT editor uses the same workspace and exposes phase-domain terminals where required.

![EMT editor with grid connection blocks](figures/dynamics/emt_editor_initial_blocks.png)

### Editor toolbar

![Dynamic editor toolbar](figures/dynamics/editor_toolbar.png)

| Action | Purpose |
|---|---|
| **Delete all** | Removes every block of the current diagram after confirmation. The grid connection blocks are kept. |
| **Save** (Ctrl+S) | Applies the working copy to the device model. |
| **Export selected models** | Exports the selected blocks as a reusable `.vgblock` template. See [Reusable user templates](#reusable-user-templates-vgblock). |
| **Center** | Fits the view to the blocks on the canvas. |
| **Zoom out** / **Zoom in** | Changes the canvas zoom. The mouse wheel has the same effect. |
| **Validate** | Opens the model consistency report: equation counts, repeated variable names, static parameter mappings, and variable initialization. Selecting an issue highlights the affected block on the canvas. |
| **Inspect model** | Opens a read-only summary of all variables, parameters, and equations of the model being edited. |

The validation report is informative: it does not prevent saving. Even so, resolve the reported issues before running a simulation.

### Library

The library pane lists everything that can be placed on the canvas. Its main branches are:

| Branch | Content |
|---|---|
| **Basic** | Mathematical primitives: constants, gains, sums, products, integrators, derivatives, functions, limiters, and similar blocks. |
| **Faults** | EMT fault blocks (EMT editor only). |
| **Devices** | Complete device models, such as machines, converters, lines, and loads. |
| **Controls** | Controllers grouped by function: governors, exciters, stabilizers, limiters, renewable controls, protection, and so on. |
| **Procedural logic** | Sampled, delayed, and stateful operations evaluated between simulation steps. |
| **Tools** | Editor elements used to organize a model: signal pairs, measurements, generic blocks, and interconnections. See [Tools](#tools). |
| **Templates** | Templates stored in the project. **Available** lists the regular templates and **User templates** the templates imported by the user. This branch appears only when the project contains templates. |

In the RMS editor, the **Controls** categories distinguish **Native** models from **International standards** models. The latter implement well-known standard models, such as IEEE PSS1A stabilizers, IEEE excitation systems, GGOV1 or HYGOV governors, and WECC renewable controls. Standard machine and load models, such as GENROU, GENSAL, or CIM5, are listed under **Controls → Machines and loads**. Complete standard models of renewable and storage plants, such as WT4 wind turbines and PV or battery current sources, appear under **Devices**.

To add an element, drag it onto the canvas or double-click it; a double-click places it in the centre of the visible area. Use the search field at the top of the pane, or press **Ctrl+F**, to filter the library by name or description. Hover over an item to read its description.

### Working on the canvas

- **Connect blocks** by dragging from an output port to a compatible input port.
- **Add an input while connecting**: release a wire on the left half of a Generic device or of another composite block. A new input is added to the block and the wire is connected to it.
- **Select several blocks** by holding **Ctrl** and dragging a selection rectangle from an empty area of the canvas.
- **Copy and paste** selected blocks with **Ctrl+C** and **Ctrl+V**, or with **Copy** and **Paste** in the context menu. Right-click an empty area of the canvas to paste there. Pasted blocks are independent copies; wires are not copied.
- **Delete** selected blocks or wires with the **Delete** key, or one element with **Remove** in its context menu.
- **Move the view** by dragging an empty area of the canvas, or by dragging with the middle mouse button.
- **Zoom** with the mouse wheel.

Right-click an element to open its context menu:

| Element | Available actions |
|---|---|
| Block | **Properties**, **Open internals**, **Block info**, **Copy**, **Paste**, **Remove**, **Change Color**, **Change Name** |
| Measurements | **Edit**, **Remove**, **Change Color** |
| Interconnection out | **Edit**, **Copy**, **Paste**, **Remove**, **Change Color** |
| Signal pair tag | **Remove**, **Duplicate** (To tag only), **Change Color** |
| Wire | **Add to plot...**, **Remove**, **Change Color** |
| Grid connection variable | **Change Variable Name** |
| Port of the opened block | **Copy**, **Paste**, **Remove**, **Change Color**, **Change Name** |

**Block info** opens the online reference page of the block, when one exists. **Add to plot...** adds the signal carried by the wire to a plot group of the **Plots** page.

![Block context menu](figures/dynamics/editor_block_context_menu.png)

### Navigating composite blocks

Many blocks contain other blocks. To open the internal diagram of a block, **Ctrl+click** it, or right-click it and choose **Open internals**. A breadcrumb at the top of the editor shows the current position in the hierarchy; click any of its levels to go back.

Some blocks are defined only by equations and have no internal diagram. When one of these blocks is opened, VeraGrid asks for confirmation before generating a diagram of elementary operation blocks from its equations. The behaviour of the model does not change, but the original organization and formatting of the equations are lost, and the operation cannot be undone in the current editing session.

![Confirmation before generating an internal diagram](figures/dynamics/editor_generate_internal_diagram.png)

#### Ports of the opened block

Inside a composite block, every public input and output of that block is drawn as a capsule. A capsule is not a block with equations: it is the point where a signal enters or leaves the block. The number below the capsule is the position of the port on the block, as seen from the parent diagram. Inputs are numbered from top to bottom on the left side of the block, and outputs on the right side.

The interface of a Generic device, or of any other composite block, can be edited from inside:

- **Add a port**: drag **Input port** or **Output port** from **Tools** onto the canvas, or copy an existing capsule and paste it. Each new port receives the next free name (`input2`, `output1`, and so on) and is added after the existing ports of the same side.
- **Rename a port**: double-click the capsule and write the new name. The new name is used both inside the block and in the parent diagram.
- **Remove a port**: select the capsule and press **Delete**, or choose **Remove** in its context menu. The wire connected to that port in the parent diagram is removed, and the following ports of the same side move up one position, keeping their wires.

Some ports cannot be changed from the canvas:

- A port used by the equations of the block cannot be removed. Remove it from the equations in the block properties first.
- Blocks whose ports are bound to network terminals keep the interface defined by those terminals.
- Blocks defined only by equations keep a fixed interface. Their inputs and outputs are changed from the block properties.

New ports always receive a name that is not used by any other variable of the block. When a wire is connected to an input, the input takes the name of the incoming signal.

### Tools

The **Tools** branch of the library contains elements that help organize and connect a model rather than describe a physical or control function.

#### Signal pair

A signal pair consists of two tags: a **From** tag and a **To** tag. Connect a signal to the From tag, and it becomes available at the To tag without drawing a wire across the diagram. This keeps large diagrams readable.

When a signal pair is added, both tags are placed on the canvas with the same number. To use the same signal in several places, right-click the To tag and choose **Duplicate**: every copy of the To tag delivers the signal of the same From tag.

![Signal pair with a duplicated To tag](figures/dynamics/editor_signal_pair.png)

#### Measurements

A Measurements block makes network quantities available inside the model, for example the voltage magnitude and angle of a bus or the active and reactive power injected by the device.

Double-click the block, or choose **Edit** in its context menu, to configure it:

1. Select the bus to measure.
2. Tick the quantities to expose. The dialog shows whether each quantity is an input or an output of the block and describes it.
3. Accept the dialog.

The block shows the name of the measured bus, so it is always clear where each signal comes from. To change the configuration of a block that is already connected, remove its wires first.

![Measurements configuration dialog](figures/dynamics/editor_measurements_dialog.png)

#### Generic device

A Generic device is an empty block with a configurable number of inputs and outputs. Use it to write a custom model directly in equations, or as a container in which to build a sub-diagram.

Open its properties to set the number of inputs and outputs and the block name, and then write its equations in the **DAE model** page. To build its content graphically instead, open its internal diagram with **Ctrl+click**.

Inputs can also be added directly on the canvas, by releasing a wire on the left half of the block, and ports can be added, renamed, and removed from inside the block. See [Ports of the opened block](#ports-of-the-opened-block).

#### Input port and Output port

These entries are available only inside a block. Each one adds a new public input or output to the block being edited. See [Ports of the opened block](#ports-of-the-opened-block).

#### Interconnection in and Interconnection out

Interconnections allow one device's model to use signals produced in another device's model, for example to send a reference from a plant controller to several converters. They are available in the RMS editor.

- **Interconnection in** publishes signals. Place it in the model that produces the signals and connect them to its inputs. The number of inputs can be changed in the block properties.
- **Interconnection out** receives signals. Place it in the model that needs them, double-click it, choose the source device with **Select source device…**, and tick the published signals to use. Each selected signal becomes an output of the block.

Only devices with an RMS model, other than the device being edited, can be selected as a source. To change the configuration of an Interconnection out block that is already connected, remove its wires first.

![Interconnection out configuration](figures/dynamics/editor_interconnection_out.png)

### Block properties

Double-click a block, or choose **Properties** in its context menu, to inspect or edit these areas:

- **General options**: identity, ports, variables, parameters, and operating-point bindings.
- **DAE model**: state, algebraic, and derivative variables; state and algebraic equations; initialization equations; and equation ownership.
- **Runtime logic**: procedural entries, retained modes, limits, and switching behaviour.
- **Special settings**: block-specific configuration when the model requires it.

The DAE model can also be rendered as code, LaTeX, or PDF for inspection. The current authoring fields are `state_vars`, `algebraic_vars`, `diff_vars`, `state_eqs`, `algebraic_eqs`, `init_eqs`, and `diff_init_eqs`.

Blocks from the **Basic** branch and **Procedural logic** blocks have predefined behaviour. Their equations are shown in grey in the **DAE model** page and can be inspected but not edited, because changing them would alter the meaning of the block. Their parameters and structural settings, such as the number of inputs of a sum, remain editable in **General options**. The tags of signal pairs and the grid connection blocks are managed by the editor and have no editable equations either.

![Read-only DAE model of a basic block](figures/dynamics/editor_basic_block_read_only.png)

### Apply and save

The editor works on an isolated copy so partially edited equations do not immediately alter the circuit model. Use **Validate** first, review the reported diagnostics, and then press **Save** to apply the model to the device. When a tab with unapplied changes is closed, VeraGrid asks for confirmation before discarding the working copy.

After saving a model, refresh the Events, Comparison, or Plots page if it was already open. Those pages resolve variables and parameters from the saved circuit model.

## Reusable user templates (`.vgblock`)

Part of a model built in the editor can be exported as a reusable **user template** and imported later into any project. A typical use is to build a controller, a measurement chain, or a complete device model once and reuse it across several devices or projects instead of rebuilding it block by block.

A user template is a regular RMS or EMT model template marked as user defined. It is stored in a `.vgblock` file: a VeraGrid archive that contains a single template and no network. The file keeps everything needed to reuse the model: blocks, parameters, equations, initialization, runtime logic, and diagram layout.

### Exporting a template from the editor

1. Open the RMS or EMT editor that contains the blocks to reuse.
2. Select the blocks on the canvas. Click a block, or hold **Ctrl** and drag a selection rectangle from an empty part of the canvas to select several. (Ctrl+click on a block opens it instead of selecting it.)
3. Press **Export selected models** in the editor toolbar.
4. In the **Export Symbolic Template** dialog, choose the **Device type** and optionally write a **Comment** describing the model, then press **Export**.
5. Choose the destination file. The file name, without the `.vgblock` extension, becomes the template name shown in the library.

![Export Symbolic Template dialog](figures/dynamics/vgblock_export_dialog.png)

The exported template belongs to the domain of the editor it was exported from: an RMS editor produces an RMS template and an EMT editor produces an EMT template.

#### What is included

The selected blocks are placed inside one new composite parent block, which is the template root. VeraGrid applies these rules:

- Every selected block is exported with its complete child hierarchy, parameters, equations, initialization, runtime logic, and internal diagram.
- Wires between two selected blocks are kept as internal connections. Wires to blocks outside the selection are dropped.
- **Signal pairs** (From/To tags) are completed automatically. If a selected block feeds a From tag, or a To tag feeds a selected block, the tags needed by that pair are exported as well.
- The device's grid connection blocks, **Measurements** blocks, and **Interconnection** blocks cannot be exported as blocks; they are part of the device or network context, not of the reusable model. Arrows and tags selected on their own are ignored.
- The canvas positions are exported as they appear on screen, so the template keeps its layout when opened again.

#### How the template interface is built

The ports of the exported parent are derived from the selection:

- **Generic selection** (any nested editor, or a root editor without grid connection blocks): every input port that is not wired inside the selection becomes a template input, and every output port that is not wired inside the selection becomes a template output.
- **Device-level selection** (the top level of a device model that contains grid connection or measurement blocks): the template keeps the inputs of the device and its links to the network quantities, so it can later be assigned to a device of the same kind. Every free output of the selection is exposed, including controller signals that were not connected to the device output block.

A signal routed through a signal pair appears only once in the template, as the output of its To tag.

#### Device type

The **Device type** list depends on the interface of the exported block:

- If the template has no physical network boundary (no power-flow mappings and no ports referencing network quantities), only **Non-device** is offered. This is the normal case for controllers and other computational components.
- If the template exposes a network boundary, a compatible device family (load, generator, line, VSC, and so on) can also be chosen. The editor's current device family is pre-selected when it is valid.

A **Non-device** template is available only from the dynamic library. A template with a device type is also offered when choosing the RMS or EMT template of a compatible device.

### Importing templates

Templates are imported into the open project from the main window:

1. Go to **File → Import data → Symbolic blocks...**.
2. Press **Browse...** and select a source file:
   - a `.vgblock` archive, which must contain exactly one template; or
   - a `.veragrid` project, whose RMS and EMT templates are all listed for import.
3. Review the table. Each row is one template and can be edited before import:

   | Column | Meaning |
   |---|---|
   | Domain | RMS or EMT template classification |
   | Name | Name shown in the dynamic library; it cannot be empty |
   | Device type | **Non-device** or the compatible device family |
   | Comment | Free description stored with the template |

4. Check the summary of RMS and EMT templates to be imported and press **Import**.

![Symbolic Block Template Editor with templates ready to import](figures/dynamics/vgblock_import_dialog.png)

Nothing is added to the project until **Import** is pressed, so the dialog can be cancelled safely at any time. Each imported template is an independent copy: later changes to the source file do not affect the project. Imported templates are always marked as user defined, including templates taken from a `.veragrid` project.

A `.vgblock` file is rejected if it contains more or fewer than one template, any network device, or any network diagram. Problems found while reading the file are shown in a log dialog.

#### Changing the domain

The **Domain** column can switch a template between RMS and EMT. VeraGrid asks for confirmation because this changes only the template classification: the equations, variables, and network interface are **not** adapted. RMS phasor connections are not equivalent to EMT instantaneous three-phase ABC connections, so use this conversion only for domain-independent blocks such as controllers, filters, or limiters.

![Confirmation before changing the template domain](figures/dynamics/vgblock_domain_change.png)

### Using user templates

After an import, the library of every open editor of the project is refreshed. User templates appear under **Templates → User templates**, separated from the other project templates listed under **Templates → Available**. RMS templates appear in RMS editors and EMT templates in EMT editors.

![User templates in the editor library](figures/dynamics/vgblock_user_templates_library.png)

Drag a user template onto the canvas to insert it. Every insertion is an independent copy of the template, so editing it does not change the template or other copies. The inserted block is a composite block: **Ctrl+click** it to open its internal diagram, then connect its ports to the surrounding model as with any other block.

Imported templates belong to the circuit and are saved with the `.veragrid` project. They can therefore be exported again from another project through a `.veragrid` import.

### Exporting and importing from scripts

The same functions are used by the GUI and are available from Python:

```python
from VeraGridEngine.Devices.Dynamic.emt_template import EmtModelTemplate
from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.enumerations import DeviceType, DynamicSimulationMode
from VeraGridEngine.IO.veragrid.user_symbolic_block_io import (
    convert_symbolic_template_domain,
    export_user_symbolic_template,
    import_symbolic_templates_from_circuit,
    open_user_symbolic_template_archive,
)
from VeraGridEngine.Templates.Rms.load_characteristics.load1_rms_template import get_load1_rms_template

# 1. Build a template in a source circuit and export it.
source_circuit: MultiCircuit = MultiCircuit(name="Template source")
template: RmsModelTemplate = get_load1_rms_template(
    var_factory=source_circuit.var_factory,
    name="Reusable load model",
)
template.tpe = DeviceType.LoadDevice
template.comment = "Voltage-dependent load model"
source_circuit.add_rms_model(obj=template)

export_user_symbolic_template(
    file_name="reusable_load_model.vgblock",
    template=template,
    source_var_factory=source_circuit.var_factory,
)

# 2. Open the archive and import its template into another circuit.
archive_circuit: MultiCircuit | None
archive_logger: Logger
archive_circuit, archive_logger = open_user_symbolic_template_archive(
    file_name="reusable_load_model.vgblock",
)
if archive_logger.has_logs():
    print(archive_logger)

target_circuit: MultiCircuit = MultiCircuit()
if archive_circuit is not None:
    imported: list[RmsModelTemplate | EmtModelTemplate] = import_symbolic_templates_from_circuit(
        source_circuit=archive_circuit,
        target_circuit=target_circuit,
    )

# 3. Copy templates from a loaded circuit, optionally changing their domain.
emt_wrapper: RmsModelTemplate | EmtModelTemplate = convert_symbolic_template_domain(
    template=template,
    target_mode=DynamicSimulationMode.EMT,
)
emt_wrapper.name = "Reusable EMT controller"
copied: list[RmsModelTemplate | EmtModelTemplate] = import_symbolic_templates_from_circuit(
    source_circuit=source_circuit,
    target_circuit=target_circuit,
    source_templates=list((emt_wrapper,)),
)
```

`export_user_symbolic_template` copies the block into the archive, so the source model is not modified. `open_user_symbolic_template_archive` records problems in the returned logger instead of raising exceptions, and returns `None` instead of a circuit when the archive is not valid. `import_symbolic_templates_from_circuit` copies each block into the target circuit; if `source_templates` is omitted, it copies every RMS and EMT template of the source circuit. As in the GUI, `convert_symbolic_template_domain` changes only the template wrapper and does not adapt the equations.

### Limitations

- The `.vgblock` extension is not a project format. Use **File → Import data → Symbolic blocks...**, not **Open**, to load it.
- The graphical importer accepts one template per `.vgblock` file. To transfer several templates at once, import them from a `.veragrid` project.
- FMU templates are not exported or imported through `.vgblock`. Use the [FMU](fmu.md) workflow instead.

## Importing dynamic models from other sources

Besides user templates, the **File → Import data** menu accepts two kinds of externally supplied dynamic models. Both are added to the project as RMS or EMT templates and appear in the editor library, so they are used like any other template.

| Menu entry | Source | Result |
|---|---|---|
| **Symbolic blocks...** | `.vgblock` or `.veragrid` file | User templates. See [Reusable user templates](#reusable-user-templates-vgblock). |
| **FMU** | `.fmu` archive | One FMU template |
| **Native library (IEEE/CIGRE or IEC ESE)...** | Manufacturer `.dll` or `.so` library | One or more RMS and EMT templates linked to the library |

### FMU

**File → Import data → FMU** opens the **FMU Template Editor**:

1. Press **Browse...** and select the `.fmu` archive. The **Metadata** area shows the content of the FMU, and the **Name** is filled in from the model name.
2. Choose the **Device type** to which the model can be assigned.
3. Choose the **Domain**, RMS or EMT.
4. Choose the FMI **Mode**: **CoSimulation** or **ModelExchange**.
5. Press **OK**.

The template is created only when the configuration is valid; cancelling the dialog leaves the project unchanged. For creating, validating, and attaching FMUs from Python, see [Functional Mock-up Units](fmu.md).

### Manufacturer native libraries

Manufacturers often deliver their dynamic models as compiled libraries that follow the IEEE/CIGRE or IEC ESE interface. **File → Import data → Native library (IEEE/CIGRE or IEC ESE)...** opens the **Import manufacturer native model** dialog:

1. In **Manufacturer binary**, press **Browse...** and select the library supplied by the manufacturer.
2. Select the **Manufacturer interface**:
   - **IEEE/CIGRE 1.1.0.0**;
   - **IEEE/CIGRE 1.0.0.0 (legacy)**;
   - **IEC ESE (internal solver)**.
3. Select the **Platform variant** of the library: **Windows x64 (.dll)**, **Windows x86 (.dll)**, or **Linux x64 (.so)**.
4. Tick the manufacturer declarations. They are part of the manufacturer's delivery and must be confirmed before the library can be qualified:
   - the library performs no late native loading (required for every interface);
   - all mutable model state is owned by each instance (required for IEEE/CIGRE 1.1.0.0 only).
5. Press **Inspect and import**.

VeraGrid checks the library in an isolated process before adding anything to the project, so a faulty library cannot affect the open session. The status area reports the progress and any problem found. When the check succeeds, a summary lists the RMS and EMT templates that have been created.

The first time a Windows x64 or Linux library is imported, VeraGrid may ask for the folder of a local LLVM installation (and, on Windows, for the MinGW/UCRT support folder). This choice is remembered for later imports.

## Events page

The Events page edits all scenarios for the selected domain.

- The source tree lists devices and model parameters that can receive an event.
- The scenario tree lists event groups and their step or ramp events.
- Search fields filter both sides of the page.
- Dragging an eligible parameter into an event group creates an event for that parameter.

An event group represents one complete simulation scenario. A group with no events is a valid base case. A step has one activation time and a target value. A ramp has start and end times and interpolates toward the configured value.

Event-page changes are stored directly in the circuit. Before running, check that every event refers to a parameter in the current saved model and that at least one event group exists.

## Comparison page

The Comparison page groups devices whose saved RMS or EMT models are structurally compatible. It presents their parameters in a spreadsheet-like view so values can be reviewed side by side.

Use it to:

- identify inconsistent parameterization across equivalent devices;
- copy or fill a value across a selected model group;
- stage several edits before saving them together.

The page compares saved models. Changes still open in a model-editor working copy do not appear until that model is applied.

## Plots page

The Plots page defines persistent plot groups before a simulation is run. The source tree is built from the variables and parameters in the saved dynamic models.

Two plot forms are available:

- **Time series**, where one or more signals are plotted against simulation time.
- **X-Y plot**, where one selected signal is plotted against another.

Create a plot group, choose its form, and drag variables or parameters from the source tree into it. Plot definitions belong to the circuit and are reused when new results are produced. The Results view and the Plots page therefore show the same persistent plot groups.

## Results view

After a simulation, open **Results → RMS Dynamic** or **Results → EMT Dynamic**. The view contains:

- a device-and-variable result tree;
- the persistent dynamic plot groups;
- the numerical data table for the current selection.

Double-click a result variable to plot it directly. To combine signals, drag them into a plot group and open the group. Use the scenario selector to choose the event group whose trajectory is displayed. An unavailable group or variable normally means that the scenario did not produce results or that the saved model changed after the result set was created.

![EMT dynamic results and persistent plots](figures/dynamics/emt_dynamic_results.png)

## Recommended editor workflow

1. Open the RMS or EMT editor for the target device.
2. Build, connect, parameterize, and validate the block model.
3. Apply the model to the circuit.
4. Open the Events page and create a base case or disturbed scenarios.
5. Use Comparison when equivalent devices should share selected parameters.
6. Prepare time-series or X-Y groups in Plots.
7. Run the formulation-specific simulation.
8. Inspect status, individual trajectories, and persistent plot groups in Results.

For equation-level authoring, see [Writing DAE models in VeraGrid](dae_block_authoring.md). For complete simulation settings and API examples, see [RMS simulations](rms_simulations.md) or [EMT simulations](emt_simulations.md).
