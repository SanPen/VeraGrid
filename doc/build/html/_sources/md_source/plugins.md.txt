# 🧩 Plugins

You can write your own Plugin for VeraGrid, and it will create an entry in the plugins menu with
your custom icon if you desire so.

## 0. Zero-to-Hero Guide: Writing & Installing Plugins

This guide explains how VeraGrid's plugin system works and walks you through installing `.vgplugin` packages or building your own custom plugin from scratch.

### 0.1 Conceptual & Technical Foundations

#### Level 1 — Why Plugins? (Extending VeraGrid Without Modifying Core)
Plugins allow you to add custom menu actions, grid inspections, circuit modifications, or custom investment logic directly into VeraGrid's **plugins** drop-down menu—complete with your own icon—without forking or modifying VeraGrid's core source code.

#### Level 2 — Core Architecture: The 3-File Plugin Bundle
Every unpacked plugin lives inside `.VeraGrid/plugins` (within your VeraGrid user folder) and consists of three files:
1. **`plugins.plugin.json`**: The declarative JSON manifest specifying:
   - `name`: Plugin identifier displayed and referred to by VeraGrid.
   - `path`: Path to the Python module relative to `.VeraGrid/plugins` (e.g., `plugin1.py`).
   - `icon_path`: Path to an `.svg` icon (leave blank to use VeraGrid's internal icon).
   - `main_fcn`: Object with `name` and `alias` declaring the entry-point function exposed in the `plugins` menu.
   - `investments_fcn` *(optional)*: Object with `name` and `alias` declaring a custom investments hook.
2. **Python module** (e.g., `plugin1.py`): Implements `main_fcn` (and optionally `investments_fcn`).
3. **SVG icon** (e.g., `icon1.svg`, optional): Custom vector icon (e.g., created with InkScape) shown in the `plugins` drop-down menu.

| File / Field | Required | Role |
| :--- | :--- | :--- |
| `plugins.plugin.json` | Yes | Manifest registering `name`, `path`, `icon_path`, `main_fcn`, and optional `investments_fcn` |
| `plugin1.py` (or custom `.py`) | Yes | Python module implementing `main(gui_instance: MainGUI)` and optional `investments(...)` |
| `icon1.svg` | No | Vector icon displayed in the `plugins` drop-down menu (internal icon used if blank) |
| `.vgplugin` archive | For distribution | Packaged plugin installed by dragging & dropping onto the VeraGrid UI |

#### Level 3 — VeraGrid Execution & Lifecycle (`MainGUI` & `InvestmentsEvaluationDriver`)
When you select a plugin entry from the **plugins** menu in the UI, VeraGrid loads the module declared in `plugins.plugin.json` and calls your `main_fcn` with **exactly one argument**: the live `MainGUI` instance (`gui_instance: MainGUI`). Because `MainGUI` gives your code direct access to `gui_instance.circuit` (the active `MultiCircuit`) and the rest of the GUI, your plugin has full control over the open grid and interface. When `investments_fcn` is declared and invoked, VeraGrid passes the `InvestmentsEvaluationDriver` instance (`driver: InvestmentsEvaluationDriver`) to that function.

#### Level 4 — Pitfalls & Best Practices
- **Exact `main_fcn` signature**: The function referenced by `main_fcn` must accept only one argument of type `MainGUI`. Extra required parameters will cause invocation to fail.
- **Relative `path` in `plugins.plugin.json`**: Ensure `path` is relative to `.VeraGrid/plugins` and matches the Python filename.
- **Icon fallback**: If you do not have an SVG icon ready, leave `icon_path` blank so VeraGrid falls back to its built-in icon instead of failing on a missing file.
- **Handle `MainGUI` with care**: Because `gui_instance` grants full access to the live circuit and UI ("with great power comes great responsibility"), test destructive grid edits on a backup `.veragrid` file first.

---

### 0.2 Step-by-Step Practical Guide

#### Prerequisites Checklist
1. A working VeraGrid desktop installation.
2. Your VeraGrid user folder path—found by running `user_folder()` in VeraGrid's scripting console (typically `.VeraGrid` in your home directory, containing `plugins/`).
3. *(Optional)* An SVG editor such as InkScape if you want a custom menu icon.

#### Path A: Installing & Running a Packaged Plugin (`.vgplugin` / GUI)
1. **Install a `.vgplugin` file**: Drag and drop the `.vgplugin` archive directly onto the VeraGrid user interface.
2. **Verify registration**: Open the **plugins** drop-down menu in the UI and confirm your plugin's alias and icon appear.
3. **Run**: Click the menu entry to execute `main_fcn` against the currently open grid.

#### Path B: Writing a Custom Plugin from Scratch (JSON + Python)
1. **Locate `.VeraGrid/plugins`**: Run `user_folder()` in VeraGrid's scripting console and open the `plugins` subdirectory.
2. **Create `plugins.plugin.json`**:
   ```json
   {
       "name": "my_plugin1",
       "path": "plugin1.py",
       "icon_path": "icon1.svg",
       "main_fcn": {
           "name": "main",
           "alias": "my function 1"
       },
       "investments_fcn": {
           "name": "investments",
           "alias": "investments function 1"
       }
   }
   ```
3. **Create `plugin1.py`**:
   ```python
   from VeraGrid.Gui.Main.VeraGridMain import MainGUI
   from VeraGridEngine.api import InvestmentsEvaluationDriver


   def main(gui_instance: MainGUI):
       """
       Initial plugin function.
       :param gui_instance: Instance of the VeraGrid GUI object
       """
       print("Hello from plugin1!")
       grid = gui_instance.circuit
       for bus in grid.buses:
           print(bus.name)


   def investments(driver: InvestmentsEvaluationDriver):
       """
       Implement the logic that launches for my custom investment.
       """
       print("Investments driver name: " + driver.name)
   ```
4. **Add `icon1.svg` (optional)**: Place your SVG file in `.VeraGrid/plugins` or leave `"icon_path": ""` to use the internal icon.

#### Verification & Next Steps
- Load a grid in VeraGrid, click **my function 1** in the **plugins** drop-down menu, and confirm the bus names print in the console.
- Package your tested plugin files as a `.vgplugin` archive so others can install it via drag-and-drop onto the VeraGrid UI.

---

First navigate to the VeraGrid user folder. If you don't know where that is, type `user_folder()`
on VeraGrid's scripting console. Usually it is located in a folder called `.VeraGrid` on your user folder.

Inside the `.VeraGrid` folder you will find a folder called `plugins`.
For each plugin that we want to have, need three files in there to declare our plugin. 
The files are:

- `plugins.plugin.json`: This is the plugin declaration file. It is a JSON file where you add your plugin information.
- `plugin1.py`: This is where you write your plugin.
- `icon1.svg`: This is your icon to display in the plugins drop-down menu. You can create it with a design program such as InkScape.


The content of `plugins.plugin.json` is:

```json

    {
        "name": "my_plugin1",
        "path": "plugin1.py",
        "icon_path": "icon1.svg",
        "main_fcn": {
                        "name": "main",
                        "alias": "my function 1"
                    },
        "investments_fcn": {
                        "name": "investments",
                        "alias": "investments function 1"
                    }
    }
```

The four parameters that we must specify are:

- `name`: Name of the plugin to be displayed and referred to by VeraGrid.
- `path`: Path of the plugin file relative to the base folder `.VeraGrid/plugins`.
- `icon_path`: Path of the SVG icon that you want to use. you can leave the field blank and VeraGrid will use an internal icon.
- `main_fcn`: Entry to declare the main function of the plugin accessible from the `plugins`menu in the user interface.
- `investments_fcn`: (optional) this is a custom function to be called with the investments.


The content of `plugin1.py` is:

```python
    from VeraGrid.Gui.Main.VeraGridMain import MainGUI
from VeraGridEngine.api import InvestmentsEvaluationDriver


def main(gui_instance: MainGUI):
    """
    Initial plugin function
    :param gui_instance: Instance of the VeraGrid GUI object
    """
    print("Hello from plugin1!")

    grid = gui_instance.circuit

    for bus in grid.buses:
        print(bus.name)


def investments(driver: InvestmentsEvaluationDriver):
    """
    Implement the logic that launches for my custom investment
    """
    print("Investments driver name: " + driver.name)
```


This is a very simple example. However, the function that you set as the starting 
point of your plugin must accept only one argument of type `MainGUI`. 
See the function `main` in the code above. This is because VeraGrid will pass "itself"
into the plugin so that you can acquire total control and access to do whatever 
you want to do from the plugin. Of course, with great power comes great responsibility.


## Installation of a plugin

A VeraGrid plugin ends with `.vgplugin`. 
You just need to drag & drop that plugin file into the user interface. 