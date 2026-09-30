prototype that is tested on a rectangular box and cruise ship 3d model.

✓ STL loading
✓ 3D visualization
✓ Geometry inspection
✓ Watertight check
✓ Waterplane visualization
✓ Closed submerged geometry
✓ General submerged-volume calculation
✓ Volume validation
✓ WATERPLANE AREA  
✓ KB
✓ LCB
✓ LCF
✓ BM
✓ KM ← CURRENT
→ Displacement  ← CURRENT
→ Equilibrium
→ GM
→ KN
→ GZ
→ Loading conditions
→ Tanks/free-surface correction
→ Stability criteria
→ Multi-view GUI
→ Reports


STL Loading
    ↓
Geometry Validation
    ↓
Define Water Level / Draft
    ↓
┌───────────────────────────────┐
│        HYDROSTATICS           │
│                               │
│ Submerged Volume              │
│ Waterplane Area               │
│ CB → KB, LCB, TCB             │
│ LCF                           │
│ BMt, BMl                      │
│ KMt, KMl                      │
│ Displacement                  │
└───────────────┬───────────────┘
                ↓
        ┌─────────────────┐
        │ LOADING MODEL   │
        │                 │
        │ Mass items      │
        │ Positions       │
        │ Weights         │
        └────────┬────────┘
                 ↓
          KG, LCG, TCG
                 ↓
        ┌─────────────────┐
        │    STABILITY    │
        │                 │
        │ GMt, GMl        │
        │ KN curve        │
        │ GZ curve        │
        │ Criteria        │
        └────────┬────────┘
                 ↓
      Tanks / Free Surface
                 ↓
          Stability Results
                 ↓
          STHIRA GUI
                 ↓
            Reports

HYDROSTATICS (hull-only, depends on mesh + water level)
  ✓ volume, waterplane area, KB, LCB, TCB, LCF, BMt, BMl, KMt, KMl
  ✓ Displacement = volume × water_density    ← trivial, still hydrostatic

───── THE BRIDGE ─────
  → Loading model           ← NEW: mass items, their positions, weights
  → KG, LCG, TCG            ← from the loading model

STABILITY (depends on both hull and mass)
  → GM_t = KM_t − KG
  → GM_l = KM_l − KG
  → KN curve                ← hull-only, could come earlier
  → GZ curve                ← GM + KN + heeling
  → Stability criteria
  → Tanks / free-surface correction   ← refines the loading model
  → Multi-view GUI
  → Reports

✓ STL loading
✓ 3D visualization
✓ Geometry inspection
✓ Watertight check
✓ Waterplane visualization
✓ Closed submerged geometry
✓ Submerged volume
✓ Waterplane area
✓ KB, LCB, TCB, LCF
✓ BMt, BMl
✓ KMt, KMl
→ Displacement          ← trivial: ∇ × ρ
→ Loading model         ← the bridge (design first)
→ KG, LCG, TCG          ← outputs of the loading model
   ────────────────
   STABILITY BEGINS
   ────────────────
→ GMt, GMl
→ KN curve
→ GZ curve
→ Tanks / free-surface correction
→ Stability criteria
→ Multi-view GUI
→ Reports


Geometry Validation
        ↓
Define Water Level / Draft
        ↓
    ┌───┴───┐
Submerged   Waterplane
    │           │
  Volume    Waterline
            Waterplane Area
    │           │
  CB (KB)       │
    └─────┬─────┘
          ↓
    Hydrostatics
    (Displacement, KB, LCB, BM, KM)
          ↓
    Loading Model          ← MOVED UP
    (mass items, positions)  ← NEW BOX
          ↓
    KG, LCG, TCG           ← NEW BOX
          ↓
    Stability
    (GM, KN, GZ, curves)
          ↓
    Tanks / Free-surface
          ↓
    Sthira GUI

    

Session 1 — Skeleton.

New app/gui.py with a PySide6 QMainWindow.

Layout: three-panel — 3D viewer left, hydrostatics table top-right, GZ plot bottom-right.

PyVista viewer embedded via pyvistaqt.QtInteractor.

Matplotlib figure embedded via matplotlib.backends.backend_qtagg.FigureCanvas.

Empty table with row labels, blank plot.

Goal: window opens, panels show, no crash. No functionality yet.


Session 2 — Wire the data.

Extract the calculation workflow out of viewer.py into a new analysis.py (or similar) that takes (mesh, water_level, loading_items) and returns a single AnalysisResult dict with everything: hydrostatics, CB, GM, KN, GZ, metrics.

GUI calls that one function, populates the table and plot.

3D viewer shows the hull.


Session 3 — Heel slider.

Add a slider that recomputes KN/GZ at the new angle in real-time (or on release).

3D hull rotates with the slider.

Table updates.


Session 4 — Loading editor.

Add/edit/remove mass items from the GUI.

Recompute on change.


Session 5 — Tanks.

Add tank items with geometry and fill level.

FSC applied to KG.

Everything updates.

That's roughly 4–5 sessions. Each is standalone and testable.