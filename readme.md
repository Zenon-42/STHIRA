# STHIRA -- Ship Hydrostatics & Stability Analysis

STHIRA is a desktop prototype for exploring hydrostatics and intact stability of a hull from an STL mesh. It combines PyVista geometry calculations with a PySide6 interface for viewing the hull, entering a simple loading condition, and inspecting hydrostatic and stability results.

> **Important:** STHIRA is an experimental analysis tool, not a certified naval-architecture or regulatory-compliance application. Results have not been independently validated for design or operational decisions.

## What it currently does

- Loads an STL hull and displays it in an interactive 3D viewer.
- Lets the user set a water level and an initial total loading mass.
- Calculates submerged volume, displaced mass, waterplane area, KB, LCB, TCB, LCF, BMt/BMl, and KMt/KMl.
- Provides a loading editor for named mass items and their model-coordinate positions, and calculates the combined center of gravity.
- Calculates GM, a constant-displacement KN curve, a GZ curve, and raw curve metrics including peak GZ and areas under the curve.
- Displays the hydrostatics in a table and KN/GZ curves in a plot; a heel slider updates the displayed hull orientation and the GZ marker.
- Includes separate scripts for hydrostatic curves versus draft and cross-curves of stability.

The desktop application uses `models/cruise_ship.stl` as its initial example. Other included meshes are in `models/`.

## Requirements and installation

Python dependency versions and supported Python versions are not currently pinned in a project dependency manifest. Install Python and pip, then from the repository root create and activate a virtual environment and install the application dependencies:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install numpy pyvista shapely matplotlib PySide6 pyvistaqt
```

If PowerShell prevents virtual-environment activation, use the environment's Python executable directly, for example:

```powershell
.\.venv\Scripts\python.exe -m pip install numpy pyvista shapely matplotlib PySide6 pyvistaqt
```

The 3D viewer requires a working graphics/OpenGL environment.

## Run the application

Run commands from the repository root so the relative `models/` paths resolve:

```powershell
python app\gui_main.py
```

Use **File → Open STL…** to select a hull. The application asks for a water level and an initial total mass, then creates a single initial mass item. Use **Edit Loading Condition…** to add, edit, or remove mass items. Positions are entered in the STL model's coordinate system.

The GUI's default example uses a water density of 1025 kg/m³ and heel samples from 0° to 90° in 10° increments. These are implementation defaults, not user-configurable analysis settings in the GUI.

## Other scripts

Run these from the repository root:

```powershell
python app\test_loading.py
python app\test_analysis.py
python app\hydrostatics_curves.py
python app\cross_curves.py
```

The first two are standalone, print-based validation scripts; they are not a complete automated test suite. The analysis and curve-generation scripts can take a while because KN calculation repeatedly clips the hull mesh. The curve scripts save PNGs in the repository root and may also open a plot window.

## Input assumptions and current limitations

- STL files do not contain reliable unit metadata. STHIRA labels lengths as metres and masses as kilograms, so the model and entered positions must use a consistent metre-based coordinate system.
- The calculations assume Z is vertical and use the mesh bounds to define the keel reference and midships. There is no model alignment, scale calibration, or general geometry-repair workflow.
- A usable, closed hull surface is important for volume and centroid calculations. The current mesh checks are limited and should not be treated as proof that an arbitrary STL is watertight or suitable.
- The user selects a water level; the application does not solve for the water level that balances the entered loading mass. Although the analysis computes the difference between loading mass and displaced mass, the GUI does not currently present this equilibrium result clearly.
- The current GZ calculation uses KN and KG; it does not account for transverse or longitudinal CG offsets or solve for an equilibrium heel. Treat GZ results as preliminary, especially for asymmetric loading.
- The GUI runs the expensive KN calculation synchronously, so large or difficult meshes may make the application unresponsive while results are being calculated.
- Loading conditions and analysis results are not saved as projects, and there is no report/export workflow.
- Stability metrics are reported as raw values. Applicable stability criteria are not evaluated. Tanks, free-surface corrections, and regulatory checks are not implemented.
- The hydrostatic-curves script currently subtracts the midships coordinate again from LCB and LCF values that are already relative to midships. Do not rely on those plotted LCB/LCF positions until this is corrected.

## MVP priorities

Before relying on results, the project needs:

1. Explicit input conventions and robust validation for mesh closure, orientation, scale, and coordinate axes.
2. A defined equilibrium workflow, with visible warnings when loading mass and displacement do not match.
3. Stability calculations that handle off-centre CG and clearly define heel direction and reference conventions.
4. Automated tests against analytic hulls and independently checked reference results, including invalid-mesh and asymmetric-loading cases.
5. Responsive analysis execution with progress, cancellation, and user-facing error reporting.
6. Save/reopen support for analysis conditions and a basic results export.
7. Pinned dependencies, documented supported Python versions, and a repeatable installation/test process.

Tanks and free-surface effects, broader stability criteria, and additional mesh formats can follow a basic exploratory MVP. If STHIRA is intended for engineering or compliance decisions, independent validation and applicable regulatory checks must be addressed before use.
