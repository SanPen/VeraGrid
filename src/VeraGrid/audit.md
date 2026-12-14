# Audit Report: `src/VeraGrid`

Scope: `/home/santi/Git/eRoots/VeraGrid/src/VeraGrid` (426 authored runtime Python files across `AI/`, `Gui/`, `Session/`, and top-level entry points, excluding `ThirdParty/`, `*_rc.py`, `*_ui.py`, `ui_*.py`, `gui.py`, and `update_gui*` dev scripts).

All findings and counts below were verified directly against the current source files.

---

## 1. Fixed Bugs, Dead Logic & Cleanups

All critical runtime bugs and dead-logic findings from the initial audit have been fixed and compile-verified:

1. **Undefined `info_msg` (`NameError`):** Fixed in [`Gui/Diagrams/SchematicWidget/schematic_widget.py`](file:///home/santi/Git/eRoots/VeraGrid/src/VeraGrid/Gui/Diagrams/SchematicWidget/schematic_widget.py#L80) (imported `info_msg`).
2. **Undefined `palettes` (`NameError`):** Fixed in [`Gui/Main/SubClasses/Model/data_base.py`](file:///home/santi/Git/eRoots/VeraGrid/src/VeraGrid/Gui/Main/SubClasses/Model/data_base.py#L17) (imported `VeraGridEngine.Devices.Diagrams.palettes as palettes`).
3. **Broken `self.ui.diagramsListView` (`AttributeError`):** Fixed in [`Gui/Main/SubClasses/Scripting/scripting.py`](file:///home/santi/Git/eRoots/VeraGrid/src/VeraGrid/Gui/Main/SubClasses/Scripting/scripting.py#L267) (switched to `self.ui.sourceCodeTreeView`).
4. **Dead `type[...]` checks in sequence editor:** Fixed in [`Gui/gui_functions.py`](file:///home/santi/Git/eRoots/VeraGrid/src/VeraGrid/Gui/gui_functions.py#L1733-L1767) and [`L1924-L1938`](file:///home/santi/Git/eRoots/VeraGrid/src/VeraGrid/Gui/gui_functions.py#L1924-L1938) (compare against `V_I_CurveSequenceType`, `WaveformSequenceType`, and `X_Y_SequenceType` directly).
5. **Init kwargs leaked into `dict` storage:** Fixed in [`Gui/Diagrams/MapWidget/Tiles/pycacheback.py`](file:///home/santi/Git/eRoots/VeraGrid/src/VeraGrid/Gui/Diagrams/MapWidget/Tiles/pycacheback.py#L38-L48) (popped `'max_lru'` and `'tiles_dir'` before `super().__init__(*args, **kwargs)`).
6. **Duplicate `elif index.column() == 4:` hiding job progress:** Fixed in [`Session/server_driver.py`](file:///home/santi/Git/eRoots/VeraGrid/src/VeraGrid/Session/server_driver.py#L101-L106) (changed second branch to `index.column() == 5`).
7. **Wrong `super(BaseClass, self)` calls:** Fixed in [`Gui/Diagrams/generic_graphics.py`](file:///home/santi/Git/eRoots/VeraGrid/src/VeraGrid/Gui/Diagrams/generic_graphics.py#L364) (`L364`, `L402`, `L436`, `L482`, `L980` for `Polygon`, `Square`, `Circle`, `Condenser`, and `Line`).
8. **Unreachable `self.get_jobs()` & missing HTTP timeouts:** Fixed in [`Session/server_driver.py`](file:///home/santi/Git/eRoots/VeraGrid/src/VeraGrid/Session/server_driver.py#L519-L585) (removed unreachable calls and added `timeout=30` to `requests.delete`, `requests.get`, and `requests.post`).
9. **Duplicate method definitions:** Removed duplicates in [`Gui/DynamicModelEditor/ModelComparison/dynamic_model_comparison_page.py`](file:///home/santi/Git/eRoots/VeraGrid/src/VeraGrid/Gui/DynamicModelEditor/ModelComparison/dynamic_model_comparison_page.py#L583-L590) (`set_light_mode`) and [`Gui/OperatorsView/operator_schematic.py`](file:///home/santi/Git/eRoots/VeraGrid/src/VeraGrid/Gui/OperatorsView/operator_schematic.py#L365-L371) (`mouseDoubleClickEvent`).
10. **Latent `None == None` diagram-type fallback:** Fixed in [`Gui/Diagrams/diagrams_model.py`](file:///home/santi/Git/eRoots/VeraGrid/src/VeraGrid/Gui/Diagrams/diagrams_model.py#L183-L185) (`isinstance(item, SchematicDiagram)`).
11. **Redundant self-assignments (`x = x`):** Replaced 27 no-ops in [`Gui/Diagrams/SchematicWidget/schematic_auto_layout.py`](file:///home/santi/Git/eRoots/VeraGrid/src/VeraGrid/Gui/Diagrams/SchematicWidget/schematic_auto_layout.py#L45) and 1 in [`Gui/Diagrams/SchematicWidget/schematic_widget.py`](file:///home/santi/Git/eRoots/VeraGrid/src/VeraGrid/Gui/Diagrams/SchematicWidget/schematic_widget.py#L2874) with `pass`.
12. **Rule cleanups completed:**
    - `getattr`/`hasattr`/`setattr`: **107 → 24** (0 remaining in `diagrams.py`, `diagrams_model.py`, `session.py`, `table_models.py`, `associations_model.py`, `profiles_model.py`).
    - `continue` statements: **28 → 0**.
    - Nested functions in runtime code: **3 → 0** (only 1 remaining in dev script `update_translations.py`).
    - Shadowed builtins: **1 → 0**.
    - `DeviceType` `.value` comparisons: **34** converted to direct `Enum` comparisons in `schematic_widget.py`, `grid_map_widget.py`, and `object_plot_analysis.py`.

---

## 2. Remaining High-Priority `TODO`s

1. **Broken/incomplete profile export:** [`Gui/Main/SubClasses/io.py`](file:///home/santi/Git/eRoots/VeraGrid/src/VeraGrid/Gui/Main/SubClasses/io.py#L1548-L1549)
   - `# TODO: correct this function` above `self.circuit.export_profiles(file_name=filename)`.
2. **Hardcoded NTC report limit instead of UI spinbox:** [`Gui/Main/SubClasses/simulations.py`](file:///home/santi/Git/eRoots/VeraGrid/src/VeraGrid/Gui/Main/SubClasses/simulations.py#L2355) and [`L2469`](file:///home/santi/Git/eRoots/VeraGrid/src/VeraGrid/Gui/Main/SubClasses/simulations.py#L2469)
   - `max_report_elements = 5  # TODO: self.ui.ntcReportLimitingElementsSpinBox.value()` (`ntcReportLimitingElementsSpinBox` does not exist in `MainWindow.ui`).
3. **Unimplemented `FluidNodeDevice` map loading:** [`Gui/Diagrams/MapWidget/grid_map_widget.py`](file:///home/santi/Git/eRoots/VeraGrid/src/VeraGrid/Gui/Diagrams/MapWidget/grid_map_widget.py#L1243-L1244)
   - `elif category_enum == DeviceType.FluidNodeDevice: pass  # TODO: implementar`.
4. **Multiverse grid diff incomplete:** [`Gui/GridMerge/grid_diff.py`](file:///home/santi/Git/eRoots/VeraGrid/src/VeraGrid/Gui/GridMerge/grid_diff.py#L158-L161)
   - `# TODO: If we are in a multiverse case, shouldn't we compare all nodes?`.
5. **Unverified merge & time-step active state:** [`Gui/Diagrams/SchematicWidget/schematic_widget.py`](file:///home/santi/Git/eRoots/VeraGrid/src/VeraGrid/Gui/Diagrams/SchematicWidget/schematic_widget.py#L6295) (`# TODO: gather the property at the time step too`) and [`L7401-L7418`](file:///home/santi/Git/eRoots/VeraGrid/src/VeraGrid/Gui/Diagrams/SchematicWidget/schematic_widget.py#L7401-L7418) (`# TODO: Review this merge`).
6. **Hardcoded `delete_connections` default:** [`Gui/Diagrams/MapWidget/Substation/substation_graphic_item.py`](file:///home/santi/Git/eRoots/VeraGrid/src/VeraGrid/Gui/Diagrams/MapWidget/Substation/substation_graphic_item.py#L590) (`delete_connections = True  # TODO: This option was defaulted...`).

*(Resolved during fixes: missing `None` profile guard in [`Gui/profiles_model.py`](file:///home/santi/Git/eRoots/VeraGrid/src/VeraGrid/Gui/profiles_model.py#L540) and `lambda` in [`Gui/Main/SubClasses/Model/diagrams.py`](file:///home/santi/Git/eRoots/VeraGrid/src/VeraGrid/Gui/Main/SubClasses/Model/diagrams.py#L271).)*

---

## 3. Remaining eRoots Engineering Rule Violations (`AGENTS.md` / `GEMINI.md`)

AST scan summary across the 426 authored runtime Python files in `src/VeraGrid`:

| Rule Violation | Count | Notes / Locations |
|---|---:|---|
| **`getattr` / `hasattr` / `setattr`** | 17 / 3 / 4 | Remaining 24 are mostly dynamic reflection (`plugins.py`, `python_console.py`, `roseta_objects_model.py`, `synchronization_driver.py`, `object_proxy_model.py`, CGMES attributes) |
| **Bare `except:`** | 0 | (2 in dev-only `update_gui_common.py`, zero runtime risk) |
| **Silent `except ...: pass`** | 81 | Heavily concentrated in `DynamicModelEditor` signal-disconnect cleanup (`dynamic_editor_workspace_window.py` 15, `dynamic_block_editor.py` 9, `dynamic_model_comparison_page.py` 8) |
| **`global` statements** | 2 | [`Gui/Diagrams/generic_graphics.py`](file:///home/santi/Git/eRoots/VeraGrid/src/VeraGrid/Gui/Diagrams/generic_graphics.py#L63) and [`L74`](file:///home/santi/Git/eRoots/VeraGrid/src/VeraGrid/Gui/Diagrams/generic_graphics.py#L74) (`global CURRENT_THEME_IS_DARK`) |
| **`os.environ` access** | 3 | [`ExecuteVeraGrid.py`](file:///home/santi/Git/eRoots/VeraGrid/src/VeraGrid/ExecuteVeraGrid.py#L31-L48), [`Gui/correct_icons.py`](file:///home/santi/Git/eRoots/VeraGrid/src/VeraGrid/Gui/correct_icons.py#L63) |
| **`@classmethod` / `@staticmethod`** | 1 / 48 | e.g. [`Gui/DynamicModelEditor/Plots/dynamic_plots_handler.py`](file:///home/santi/Git/eRoots/VeraGrid/src/VeraGrid/Gui/DynamicModelEditor/Plots/dynamic_plots_handler.py#L151), [`Gui/Main/SubClasses/io.py`](file:///home/santi/Git/eRoots/VeraGrid/src/VeraGrid/Gui/Main/SubClasses/io.py#L499-L554) |
| **Nested functions** | 1 | Dev script `Gui/update_translations.py` (`0` in runtime code) |
| **`lambda` functions** | 40 | [`Gui/Diagrams/MapWidget/map_widget.py`](file:///home/santi/Git/eRoots/VeraGrid/src/VeraGrid/Gui/Diagrams/MapWidget/map_widget.py#L1337-L1373), [`Gui/AboutDialogue/about_dialogue.py`](file:///home/santi/Git/eRoots/VeraGrid/src/VeraGrid/Gui/AboutDialogue/about_dialogue.py#L473) |
| **`continue` statements** | 0 | Cleared |
| **`.value` comparisons** | 59 | Remaining are mostly JSON/MCP wire strings, `Qt.CheckState.Checked.value`, UI text, or non-Enum `.value` attributes |
| **Imports inside functions** | 17 | Circular-import guards (`object_model.py`, `template_device_editor.py`, `qt_chart_widget.py`, `line_graphics_template.py`), optional `windpowerlib` (`wind_power_wizzard.py`), and `ImportError` version probes (`mcp_server.py`) |
| **Star imports (`from ... import *`)** | 52 | [`Gui/AiAgent/ai_backend.py`](file:///home/santi/Git/eRoots/VeraGrid/src/VeraGrid/Gui/AiAgent/ai_backend.py#L5), [`Gui/AiAgent/backend/orchestration.py`](file:///home/santi/Git/eRoots/VeraGrid/src/VeraGrid/Gui/AiAgent/backend/orchestration.py#L5), and `*_gui.py` resource imports |
| **`**` kwargs unpacking** | 2 | [`Gui/Diagrams/MapWidget/Tiles/pycacheback.py`](file:///home/santi/Git/eRoots/VeraGrid/src/VeraGrid/Gui/Diagrams/MapWidget/Tiles/pycacheback.py#L39), [`Gui/Diagrams/MapWidget/Tiles/tiles_cache.py`](file:///home/santi/Git/eRoots/VeraGrid/src/VeraGrid/Gui/Diagrams/MapWidget/Tiles/tiles_cache.py#L49) |
| **Shadowed builtin names** | 0 | Cleared |
| **`if` without `else`** | 1,975 | Across authored files |
| **Missing type hints** | 1,609 return / 758 arg | Across authored files |
| **Missing function docstrings** | 495 | Across authored files |
| **Non-Qt classes without `__slots__`** | 38 / 191 | Plain classes excluding Qt subclasses, `Enum`, and `Ui_*` |
