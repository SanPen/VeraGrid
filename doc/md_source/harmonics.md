# 🌊 Three-phase harmonics

## Settings

Open **Settings** and select the corresponding page:

**Harmonics**

![Harmonics settings](figures/settings/vg-setting-harmonics.png)


For a reproducible OpenDSS comparison, see the [harmonic benchmark example](#5-opendss-benchmark-three-phase-load-and-line).

The **Harmonics 3ph** study calculates steady-state voltages and branch currents at selected frequencies using the network's three-phase representation. It first runs a three-phase power flow to establish the fundamental operating point, initializes harmonic current sources from the connected devices' spectra, and solves a separate linear network for each requested order. A previous power-flow result is not required.

This is a frequency-domain harmonic study, not a time-domain waveform simulation. It is useful for investigating the effect of specified harmonic current injections, unbalanced phases, neutral currents, and frequency-dependent network impedances. The results depend on the spectrum, grounding, connections, and impedance data supplied to the model; a converged calculation alone does not validate those inputs.

## 1. Quick start

1. Open or construct a grid with a valid three-phase power-flow model and a slack bus in each energized island. Configure the snapshot and **Settings → Pf** power-flow options. The harmonics study runs this power flow itself.
2. In **Simulations → Add default catalogue**, expand **Harmonic spectra**, select templates and choose **Import models**. Alternatively, create a spectrum in **Model → Database → Templates → Harmonic spectrum**.
3. Select a spectrum in the database and open its editor from the row's context menu. Enter the harmonic order, magnitude relative to the fundamental current, and phase angle for each point. Press **OK** to apply the changes.
4. Select the devices that emit harmonics in the database and assign a spectrum using their `harmonic_spectrum` property. The **Harmonics** property filter brings the relevant properties into view.
5. Under **Settings → Pf → Harmonics**, keep **Use orders from device spectra** enabled, or clear it and select the orders to solve from the list. Individual fractional orders can be added with the numeric control and **+** button.
6. Choose **Harmonics 3ph** from the power-flow toolbar button group, or from **Simulations**. Inspect the log if the study reports an error or warning.
7. Open **Results → Harmonics 3ph**, expand **Bus** or **Branch**, and select a phase-specific result. Plot the displayed table with no cell selection to plot all its columns, or select cells to plot a subset.

### Spectrum catalogue

![The catalogue selection dialog with the harmonic spectra expanded](figures/harmonics/harmonics_catalogue.png)

The catalogue supplies ideal 6-pulse and 12-pulse converter examples and the `default`, `defaultload`, `defaultgen`, `pwm6`, `dc6`, and `linear` examples. Importing a template adds an editable spectrum to the circuit; devices reference that circuit object. A single spectrum can be shared by multiple devices, so editing it changes the inputs used by every device referencing it.

The ideal converter examples use characteristic orders $h=6k\pm1$ or $h=12k\pm1$, $1/h$ magnitudes and zero angles. The other examples are derived from the default spectra in the OpenDSS-C source, with their angles normalized to the fundamental. These are **illustrations, not manufacturer data**. In particular, `linear` contains no harmonic entries. Use measured or equipment-specific spectra whenever possible.

### Spectrum editor

![The harmonic spectrum editor, with orders, magnitudes, angles, and a magnitude plot](figures/harmonics/harmonics_spectrum_editor.png)

Each table row defines one component:

| Column | Meaning |
| --- | --- |
| **Order** | Frequency divided by the fundamental frequency. The value must be finite and greater than 1. Fractional orders represent interharmonics. |
| **Magnitude (pu)** | Non-negative finite magnitude relative to the device's solved fundamental current. For example, `0.20` means 20% of that current. |
| **Angle (degrees)** | Finite phase angle of the complex spectrum multiplier, in degrees relative to its fundamental-current reference. |

Use **+** to add a row and **−** to remove selected rows. Orders must be unique within a spectrum. The plot shows the entered magnitudes; it does not show the network response. **OK** saves the edits to the spectrum object. Closing the editor without accepting leaves it unchanged.

### Assign spectra to devices

![The load database with the Harmonics property filter](figures/harmonics/harmonics_device_assignment.png)

In **Model → Database**, select an injection type and set its `harmonic_spectrum` reference using the cell selector. The current implementation initializes spectra on active, connected loads, current injections, fixed-power static generators, and supported synchronous generators. A spectrum on a load represents current absorbed by the load; a generator spectrum represents current injected into the network. Connection and phase settings affect how those currents enter the network.

The same property is present on other injection devices, but assigning a spectrum to an unsupported active device does **not** make it a supported harmonic source; the study reports an error. A spectrum assigned to a generator at a slack bus is ignored with a warning because the present harmonic slack model is an ideal zero-harmonic-voltage boundary.

### Select orders and run

![Power-flow settings with the Harmonics order selection](figures/harmonics/harmonics_settings.png)

- With **Use orders from device spectra** checked, the study collects the distinct orders from active connected devices with spectra. At least one order must be available.
- With it unchecked, the study solves the checked entries in the list. Use the numeric field and **+** to add another order, including a fractional one; highlight entries and use **−** to remove them. At least one entry must be checked.
- An assigned spectrum contributes zero source current at a selected order it does not contain. Specifying an order alone does not create a harmonic source.

The selected order $h$ corresponds to $f_h=h f_1$, where $f_1$ is the circuit fundamental frequency. For example, order 5 is 250 Hz on a 50 Hz circuit. The fundamental power-flow solver, tolerance and other applicable options are taken from the same **Pf** settings page.

### Results and plots

![Harmonic bus-voltage results grouped by device type](figures/harmonics/harmonics_results.png)

The screenshot shows an illustrative IEEE 9-bus case using example spectra and assumed machine impedances. Its values are not a validated equipment study; unusually large values require checking the inputs and possible resonance.

Results are grouped as follows:

| Group | Available values |
| --- | --- |
| **Bus** | Voltage magnitude and angle for N, A, B and C; voltage THD for A, B and C. |
| **Branch** | From- and to-terminal current magnitude, angle and current THD for N, A, B and C. |

For magnitude and angle, rows are the simulated orders and columns are the matching buses or branches. Voltages and currents are in per unit; angles are in degrees. THD tables have one row and one column per asset, in percent. The voltage reference is the corresponding fundamental phase voltage; current THD uses the matching fundamental terminal current. THD is undefined and displayed as `NaN` when the reference magnitude is effectively zero. Ideal switches eliminated during topology reduction can also have undefined terminal-current results.

The plot button uses all displayed columns and rows when no table cells are selected. Selecting cells restricts the plotted rows and columns. Zero values remain valid plotted values. A table containing only undefined values cannot produce a meaningful curve.

![Plot of phase A bus voltages against harmonic order](figures/harmonics/harmonics_plot.png)

## 2. Model and equations

### 2.1 Fundamental operating point

The study runs `PowerFlowDriver3Ph` on the circuit, including the applicable network and control options. It stops if that solution fails. The converged conductor voltages and device operating currents initialize the harmonic sources; the fundamental itself is not one of the requested harmonic orders.

For a component at order $h$, let $I_1=|I_1|e^{j\theta_1}$ be the appropriate fundamental device current and let the spectrum entry be $m_h e^{j\phi_h}$. The current reference used in the implementation is

$$
I_h = |I_1|\,m_h\,e^{j(h\theta_1+\phi_h)}.
$$

The sign and connection map that branch current into network injections. For delta-connected devices, the spectrum is applied to the AB, BC and CA branch currents before conversion to phase-terminal currents. Explicit-neutral star connections include the corresponding neutral return current. This is a prescribed-current spectrum, not a nonlinear device model that recalculates the spectrum from the distorted waveform.

### 2.2 Frequency-domain network

For each requested order, VeraGrid rebuilds the applicable admittance stamps at $f_h$ and solves the network in conductor coordinates. Conceptually, after applying the fixed boundary voltages and retaining connected conductors,

$$
Y_{uu}(h)V_u(h)=I_u(h)-Y_{uk}(h)V_k(h).
$$

Here $u$ denotes unknown conductors and $k$ prescribed conductors. The current implementation sets the slack harmonic voltage to zero. The phase-domain formulation retains unbalance and the supported neutral, transformer connection and physical tower mutual-coupling models; it is not a positive-sequence-only harmonic solve. Each order is solved independently: harmonic-frequency coupling and nonlinear iteration are not modeled.

### 2.3 Frequency approximations

The frequency models are approximations built from the available fundamental-frequency data:

| Element | Current approximation |
| --- | --- |
| Lines and coupled tower sections | Series resistance stays constant and inductive reactance scales with $h$; shunt susceptance scales with $h$. Mutual terms are rebuilt together before inversion. Lines with earth-return parameters also apply the OpenDSS frequency correction; coupled tower sections use their existing approximation. Skin effect is not modeled. |
| Transformers and windings | Stamps are rebuilt at the requested order using the winding connections and the implemented frequency scaling. The model is not a measured broadband transformer equivalent. |
| Series reactors and non-reduced switches | Inductive reactance scales with $h$; a capacitive series reactance scales as $1/h$. Mixed inductive/capacitive sequence data requiring a more specific model are rejected. |
| Shunts and compiled load admittances | Conductance stays constant. Capacitive susceptance scales with $h$; inductive susceptance scales as $1/h$. Unsupported mixed-sign phase data are rejected. |
| Non-slack synchronous generators | Positive-, negative-, and, when grounded, zero-sequence impedances are included, with resistance held constant and reactance scaled with $h$. |

These assumptions can materially change the predicted impedance and resonance. Validate them, especially at high orders and near resonances, against measurements or suitable frequency-dependent equipment data.

### 2.4 Total harmonic distortion

For a voltage or current component with nonzero fundamental magnitude $X_1$, the displayed THD over the **calculated integer harmonic orders** is

$$
\mathrm{THD}_{X}=100\frac{\sqrt{\sum_{h\in H_\mathrm{integer}}|X_h|^2}}{|X_1|}\;\%.
$$

Only calculated integer orders of at least 2 are included. Interharmonics appear in their own result rows but are excluded from THD. An interharmonic-only study produces undefined THD. Changing the selected harmonic range can change the reported THD; this value is not automatically a compliance assessment.

## 3. Device data and limitations

### Generator impedances and slack sources

Active non-slack synchronous generators require finite, nonzero **positive-sequence** (`R1`, `X1`) and **negative-sequence** (`R2`, `X2`) impedance pairs. A grounded-star machine additionally requires a finite, nonzero **zero-sequence** pair (`R0`, `X0`). An individual resistance may be zero if the pair's reactance is nonzero. These are per-unit network inputs; use data on the correct system base. The very small default placeholders do not constitute usable harmonic impedance data. Generator and connection properties can be inspected with the **Harmonics** filter.

The slack boundary currently has zero harmonic voltage. Spectra assigned to slack-bus generators are ignored with a warning; the solver does not yet recover an individual slack generator's fundamental terminal current or model that source behind a finite harmonic impedance. Removing such a spectrum eliminates the warning, but also means that generator is not represented as a harmonic emitter. An explicit upstream harmonic voltage or a finite source equivalent is not currently provided by this study.

For a voltage-controlled non-slack generator with a spectrum, its individual solved reactive output must be available. Cases where the fundamental solver cannot unambiguously recover that individual output are rejected. Unsupported asynchronous generator models and unsupported injection types with spectra are also rejected rather than silently modeled.

### Other restrictions

- The current source initialization supports grounded-star, explicit-neutral-star and delta load connections; unsupported connections are reported.
- Controlled static-generator models are not yet supported by the harmonic study. The study currently rejects circuits containing DC lines, HVDC, VSC or UPFC branches without harmonic frequency models.
- Every solved island needs an appropriate source boundary. Missing connected phases, invalid source voltages, singular networks and unsupported neutral arrangements can stop the study.
- Impedance frequency dependence is approximate. The study does not model frequency-coupled converters, broadband cable/transformer measurements or skin effect. Earth-return correction requires the line parameters and does not apply to coupled tower sections.
- Spectrum orders and magnitudes must be finite; orders must be greater than one and unique, and magnitudes must be non-negative. Assigning a spectrum is necessary to create its source, but is not a substitute for the fundamental device and network data.

### Troubleshooting

| Message or symptom | What to check |
| --- | --- |
| Fundamental three-phase power flow did not converge | Run and inspect the three-phase power flow, then correct topology, voltages, grounding, device settings or solver options. |
| No harmonic orders are defined | Assign a nonempty spectrum to an active connected device, or select explicit orders in the Harmonics settings. |
| Generator requires finite nonzero positive and negative sequence impedances | Enter valid `R1/X1` and `R2/X2` pairs on the appropriate system base; also check `R0/X0` for a grounded machine. Do not assume the default near-zero placeholders are measured impedances. |
| Spectrum on slack generator ignored | This source is not included as a harmonic emitter under the present ideal slack model. Inspect and remove its assignment only if that is appropriate for the study. |
| THD is `NaN` | Check the fundamental reference magnitude and whether integer harmonic orders were calculated. Neutral current may have a zero fundamental denominator. |
| Large harmonic voltages | Check spectrum units, per-unit bases, sequence impedances and grounding; inspect the frequency response and resonance. A numerically converged solution is not proof of realistic input data. |
| No curve / selected values cannot be plotted | Check that the displayed table contains finite values. Without selected cells the entire displayed table is plotted, including zeros. |

## 4. Python example

The driver accepts the circuit, optional fundamental power-flow options, and an optional NumPy array of explicit orders. The example assumes the project already contains supported spectra and valid three-phase network data:

```python
import numpy as np

from VeraGridEngine.api import open_file
from VeraGridEngine.enumerations import ResultTypes
from VeraGridEngine.Simulations.Harmonics3phase.harmonic_driver import Harmonics3phaseDriver
from VeraGridEngine.Simulations.PowerFlow.power_flow_options import PowerFlowOptions

grid = open_file("my_grid.veragrid")
driver = Harmonics3phaseDriver(
    grid=grid,
    options=PowerFlowOptions(),
    selected_orders=np.array([3.0, 5.0, 7.0, 11.0]),
)
driver.run()

# Inspect warnings as well as errors before interpreting the results.
for entry in driver.logger.entries:
    print(entry.severity, entry.msg, entry.device)

results = driver.results
voltage_a = results.mdl(ResultTypes.HarmonicVoltageMagnitudeA)
print("Orders:", voltage_a.index_c)
print("Buses:", voltage_a.cols_c)
print("Voltage magnitudes (pu):\n", voltage_a.data_c)

current_b = results.mdl(ResultTypes.HarmonicCurrentFromMagnitudeB)
voltage_thd_a = results.mdl(ResultTypes.HarmonicVoltageTHDA)
```

Omit `selected_orders` to use the union of device-spectrum orders. The raw complex arrays are `results.voltage`, `results.current_from` and `results.current_to`, shaped `(number of orders, 4 × number of assets)` with interleaved N, A, B, C conductors. The `fundamental` and `fundamental_current_from/to` arrays retain the references used for THD. `driver.fundamental_results` holds the internally calculated three-phase power-flow result.

## 5. OpenDSS benchmark: three-phase load and line

OpenDSS input: {download}`harmonic_load/master.dss <../../benchmarks/opendss_comparison/data/feature_benchmarks/harmonic_load/master.dss>`. The repository contains the {download}`case runner <../../benchmarks/opendss_comparison/data/feature_benchmarks/harmonic_load/run.py>`, {download}`shared comparison code <../../benchmarks/opendss_comparison/feature_benchmarks.py>` and {download}`comparison table <../../benchmarks/opendss_comparison/data/feature_benchmarks/harmonic_load/harmonics.csv>`. Run the case from the repository root with:

```bash
.venv/bin/python benchmarks/opendss_comparison/data/feature_benchmarks/harmonic_load/run.py
```

The runner expects the neighboring `OpenDSS-C/OpenDSSC` build; it needs the repository layout and installed VeraGrid dependencies. To use another executable, run the full suite with `.venv/bin/python benchmarks/opendss_comparison/benchmark.py --opendss /path/to/OpenDSSC`. `compared` means values were produced, not that an accuracy threshold passed.

The `harmonic_load` case uses a 20 kV, 50 Hz source, a 0.04 + j0.2 Ω three-phase line and a 3 MW + 0.3 MVAr wye load. Its spectrum contains orders 3, 5 and 7. Both solvers first calculate the fundamental operating point. OpenDSS is configured with `neglectloady=yes`; the comparison covers load-bus phase voltages and line terminal currents, including magnitudes and angles. The table below shows phase A magnitudes from the checked-in run; the full CSV contains all phases and angles.

| Order | OpenDSS voltage (V) | VeraGrid voltage (V) | OpenDSS current (A) | VeraGrid current (A) |
| --- | ---: | ---: | ---: | ---: |
| 3 | 1.77596 | 1.77596 | 3.48295 | 3.48295 |
| 5 | 17.4288 | 17.4288 | 17.4148 | 17.4148 |
| 7 | 10.9758 | 10.9758 | 7.83664 | 7.83664 |

![OpenDSS and VeraGrid harmonic voltage magnitudes by phase](figures/opendss_benchmarks/harmonics.png)

The third harmonic is zero sequence in this balanced example and is sensitive to earth return. The importer retains the OpenDSS `Rg`, `Xg` and `rho` values, including line-code values and defaults. VeraGrid applies their frequency correction before inverting the phase impedance matrix. A separate check with `Rg=Xg=0` disables the correction in OpenDSS. The model still does not represent every broadband frequency effect; see the limitations above.
