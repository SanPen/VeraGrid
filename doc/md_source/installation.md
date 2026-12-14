# 💽 Installation

VeraGrid is a software made in the Python programming language.
Therefore, it needs a Python interpreter installed in your operative system.
Once [python](https://www.python.org/) is installed in the system, 
you only need to install the VeraGrid package and the others will be installed as dependencies.

```bash
pip install veragrid
```

---

## 0. Zero-to-Hero Guide: Installing & Maintaining VeraGrid

This section takes you from choosing the right installation path for your operating system and workflow to running, updating, and troubleshooting VeraGrid cleanly.

### 0.1 Conceptual & Architectural Foundations

#### Level 1 — Why Installation Choices Matter
VeraGrid is written in Python and relies on compiled scientific libraries (such as NumPy) and a Qt-based desktop interface. Unlike a single static executable, Python applications share an interpreter and package environment. Installing VeraGrid into an isolated environment—or choosing the standalone Windows installer—prevents dependency version conflicts with other Python projects on your machine while keeping upgrades predictable.

#### Level 2 — Core Package Architecture (`VeraGrid` vs. `VeraGridEngine`)
VeraGrid is split into two main PyPI packages with distinct roles:

| Package | What It Includes | Primary Use Case |
| :--- | :--- | :--- |
| **`VeraGrid`** | Full Qt graphical user interface + `VeraGridEngine` | Interactive desktop modeling, schematic/map editing, and visual inspection. |
| **`VeraGridEngine`** | Headless data model (`MultiCircuit`, `NumericalCircuit`) + simulation drivers | Automated Python scripts, batch calculations, server backends, and AI training. |
| **Windows Standalone Setup** | Bundled Windows installer (`https://eroots.tech/veragrid-form`) | Windows users who want a standard desktop installer without managing Python. |

#### Level 3 — How VeraGrid Implements Launch, Updates & Optional Add-ons
- **Isolated Virtual Environments**: Creating a dedicated `venv` (`python3 -m venv vg5venv`) isolates `VeraGrid` and its dependencies from your global Python installation and registers the `veragrid` console launcher script inside the environment's `bin/` (or `Scripts\`) directory.
- **Direct Python Entry Point**: If `veragrid` is not on your shell `PATH`, the GUI can always be launched directly from Python via `from VeraGrid.ExecuteVeraGrid import runVeraGrid; runVeraGrid()` (which you can also save in a desktop shortcut).
- **In-App Updater**: Inside the GUI, **Help** $\rightarrow$ **About** opens the built-in update dialog to upgrade VeraGrid and its key dependencies without manually running `pip` commands.
- **Optional Local AI (`llama-cpp-python`)**: Local AI features on Ubuntu Linux with NVIDIA GPUs use a CUDA-enabled build of `llama-cpp-python==0.3.23` compiled with `nvidia-cuda-toolkit` and `CMAKE_ARGS="-DGGML_CUDA=on -DGGML_CUDA_FORCE_CUBLAS=on -DLLAVA_BUILD=off -DCMAKE_CUDA_ARCHITECTURES=native"`.

#### Level 4 — Common Pitfalls & Best Practices
- **Global `pip install` pollution**: Avoid installing `VeraGrid` into your system Python; always activate a dedicated `venv` first so system tools and other projects remain unaffected.
- **`pip` vs. `pip3` on Linux/macOS**: On systems where Python 2/3 aliases coexist or `pip` is unmapped, use `pip3` (or `python3 -m pip`) inside your activated `venv`.
- **Silent crashes on ARM-based macOS (Apple Silicon)**: Standard PyPI `numpy` wheels compiled against OpenBLAS can conflict with macOS Accelerate and cause sudden crashes. Rebuilding NumPy from source (`python -m pip install -U --no-binary :all: numpy` with Xcode installed) resolves this.
- **Installing the wrong package**: Installing `VeraGridEngine` alone does **not** include the Qt GUI; if you want the desktop application, install `VeraGrid`.

---

### 0.2 Step-by-Step Practical Guide

#### Step 1 — Prerequisites Checklist
Before installing, verify:
1. **Operating System & Path Choice**: Decide between the **Windows standalone installer** (no Python setup needed) or a **Python virtual environment** (Windows, Linux, or macOS).
2. **Python Interpreter**: For Python-based installs, ensure Python 3 is installed (`python3 --version`).
3. **Optional Tooling**:
   - On **ARM macOS**, ensure `xcode` command-line tools are available if you need to rebuild `numpy` from source.
   - On **Ubuntu Linux with NVIDIA GPU** (only if using local AI), ensure `nvidia-cuda-toolkit` is available.

#### Step 2 — Path A: Windows Standalone Installer (No Python Required)
1. Download the Windows installer from [eroots.tech/veragrid-form](https://eroots.tech/veragrid-form).
2. Run the installer as a standard Windows program (see the [setup tutorial video](https://youtu.be/SY66WgLGo54) if you need visual guidance).
3. Launch VeraGrid from the Windows Start Menu or desktop shortcut.
4. To update later, open **Help** $\rightarrow$ **About** inside the GUI and trigger the built-in updater.

#### Step 3 — Path B: Python Virtual Environment (GUI or Headless Engine)
Run the following commands in your terminal (Linux/macOS shown; on Windows PowerShell/CMD activate with `vg5venv\Scripts\activate`):

```bash
# 1. Create and activate a clean virtual environment
python3 -m venv vg5venv
source vg5venv/bin/activate

# 2. Install either the full GUI (+ engine) or the headless engine only
pip install VeraGrid          # Full Qt GUI + VeraGridEngine
# OR, for scripts/servers without a GUI:
# pip install VeraGridEngine  # Headless engine only

# 3. Launch the VeraGrid GUI (if VeraGrid was installed)
veragrid
```

If `veragrid` is not recognized on your `PATH`, launch the GUI directly via Python:

```bash
python -c "from VeraGrid.ExecuteVeraGrid import runVeraGrid; runVeraGrid()"
```

*(Optional — Local AI on Ubuntu CUDA)*: Uninstall any CPU-only `llama-cpp-python` and build `llama-cpp-python==0.3.23` with `CMAKE_ARGS` and `FORCE_CMAKE=1` as shown in the **Additional packages for local AI** section below.

#### Step 4 — Verification & Troubleshooting
| Check / Symptom | Verification Command or Action | Resolution |
| :--- | :--- | :--- |
| **Verify engine import** | `python -c "import VeraGridEngine as vg; print(vg.__file__)"` | Confirm your `vg5venv` is activated before running `python`. |
| **Verify GUI launch** | Run `veragrid` in the activated `venv` | Use `python -c "from VeraGrid.ExecuteVeraGrid import runVeraGrid; runVeraGrid()"`. |
| **Keep VeraGrid updated** | GUI: **Help** $\rightarrow$ **About** | Click update in the About dialog, or run `pip install -U VeraGrid` in `vg5venv`. |
| **Clean crash on ARM macOS** | Reproduces when running linear algebra / power flow | Run `python -m pip uninstall numpy` then `python -m pip install -U --no-binary :all: numpy` (requires `xcode`). |

---

## Standalone setup

If you don't know what is this Python thing, we offer a windows' installation:

[💻 Windows setup](https://eroots.tech/veragrid-form)

This will install VeraGrid as a normal windows program, and you don't need to worry
about any of the previous instructions. Still, if you need some guidance, the
following video might be of assistance: 

[📺 Setup tutorial (video)](https://youtu.be/SY66WgLGo54).

## Package installation

We recommend to install the latest version of [Python](www.python.org) and then,
install VeraGrid with the following terminal command:

```
pip install VeraGrid
```

You may need to use `pip3` if you are under Linux or MacOS, both of which
come with Python pre-installed already.

## Install into an environment

```bash
python3 -m venv vg5venv
source vg5venv/bin/activate
pip install VeraGrid
veragrid
```

## Run the graphical user interface

Once you install VeraGrid in your local Python distribution, you can run the
graphical user interface with the following terminal command:

```bash
veragrid
```

If this doesn't work, try:

```bash
python -c "from VeraGrid.ExecuteVeraGrid import runVeraGrid; runVeraGrid()"
```

You may save this command in a shortcut for easy future access.

## Update the package from the GUI

If you want to update VeraGrid and its key dependencies from the GUI, you can do this in the About section of the Help bar. The following screen will appear allowing you to easily update to the most recent software version. 

![Update VeraGrid](https://raw.githubusercontent.com/SanPen/VeraGrid/master/doc/md_source/figures/Update_VG.png)

## Install only the engine

Some of you may only need VeraGrid as a library for some other purpose
like batch calculations, AI training or simple scripting. Whatever it may be,
you can get the VeraGrid engine with the following terminal command:

```bash
pip install VeraGridEngine
```

This will install the `VeraGridEngine` package that is a dependency of `VeraGrid`.

Again, you may need to use `pip3` if you are under Linux or MacOS.


## Additional packages for local AI

To install llama-cpp on ubuntu linux:

```bash
sudo apt-get install nvidia-cuda-toolkit
python -m pip uninstall -y llama-cpp-python
set CMAKE_ARGS="-DGGML_CUDA=on -DGGML_CUDA_FORCE_CUBLAS=on -DLLAVA_BUILD=off -DCMAKE_CUDA_ARCHITECTURES=native"
set FORCE_CMAKE=1
python -m pip install --require-hashes --no-cache-dir \
  "llama-cpp-python==0.3.23" \
  --hash=sha256:85493cd887b543588941e8704640fef6a54c057443292e527559c30728375ffd
```


## Troubleshooting

This section includes known issues and their solutions.

### Clean crashes on ARM-based MacOS

You may find VeraGrid crashing without any explanation on MacOS. 
A reason we've found is that the standard Numpy package is compiled 
against OpenBlas and not Apple's native Accelerate framework for linear algebra.
To fix this, you'll need to compile numpy from source:

- uninstall your numpy: `[python folder]/python -m pip uninstall numpy`
- install from source: `[python folder]/python -m pip install -U --no-binary :all: numpy`

You may need to install `xcode` for this to work

Here `[python folder]/python` is the complete path to the python binary executable 
file that you're using to run VeraGrid.
