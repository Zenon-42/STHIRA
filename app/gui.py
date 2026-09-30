# """
# STHIRA — GUI.

# Three-panel layout:
#     - Left  : 3D hull viewer (PyVista embedded in Qt)
#     - Top-R : hydrostatics table
#     - Bot-R : GZ curve plot (matplotlib embedded in Qt)

# Session 3: heel slider. Drag to rotate the hull and mark
# the current heel on the GZ curve.
# """

# from PySide6.QtCore import Qt
# from PySide6.QtGui import QAction
# from PySide6.QtWidgets import (
#     QMainWindow, QWidget, QGridLayout, QLabel,
#     QTableWidget, QTableWidgetItem, QFrame,
#     QSizePolicy, QVBoxLayout, QSlider, QHBoxLayout,
#     QPushButton, QFileDialog, QInputDialog, QMessageBox
# )

# from pyvistaqt import QtInteractor

# from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
# from matplotlib.figure import Figure

# import pyvista as pv

# from analysis import run_analysis
# from loading_dialog import LoadingDialog


# # ------------------------------------------------------------------
# # Configuration
# # ------------------------------------------------------------------

# MODEL_PATH = "models/cruise_ship.stl"
# WATER_LEVEL = 0.05
# LOADING_ITEMS = [
#     {"name": "Lightship", "mass": 5.500000, "position": (0.0,  0.0, 0.045)},
#     {"name": "Cargo",     "mass": 2.394634, "position": (0.05, 0.0, 0.060)},
# ]
# HEEL_ANGLES = list(range(0, 91, 10))

# HEEL_MIN = 0
# HEEL_MAX = 90


# class SthiraMainWindow(QMainWindow):

#     def __init__(self):
#         super().__init__()

#         self.setWindowTitle("STHIRA — Hydrostatics & Stability")
#         self.resize(1400, 900)

#         # Analysis result stored after startup; used by slider handler
#         self.result = None
#         self.mesh = None   # original upright hull, unrotated
#         self.kn_curve_cache = None   # cached hull-only KN curve

#         # ---- Central widget + layout ----
#         central = QWidget()
#         self.setCentralWidget(central)

#         layout = QGridLayout(central)
#         layout.setContentsMargins(8, 8, 8, 8)
#         layout.setSpacing(8)

#         # ---- Panel 1: 3D viewer + slider ----
#         self.viewer_frame = self._make_frame("3D Hull Viewer")

#         self.plotter = QtInteractor(self.viewer_frame)
#         self.viewer_frame.layout().addWidget(self.plotter.interactor)

#         # Slider row: [label "Heel"] [slider] [value label]
#         slider_row = QWidget()
#         slider_layout = QHBoxLayout(slider_row)
#         slider_layout.setContentsMargins(0, 4, 0, 0)
#         slider_layout.addWidget(QLabel("Heel:"))

#         self.heel_slider = QSlider(Qt.Horizontal)
#         self.heel_slider.setMinimum(HEEL_MIN)
#         self.heel_slider.setMaximum(HEEL_MAX)
#         self.heel_slider.setValue(0)
#         self.heel_slider.setTickInterval(10)
#         self.heel_slider.setTickPosition(QSlider.TicksBelow)
#         self.heel_slider.valueChanged.connect(self._on_heel_changed)
#         slider_layout.addWidget(self.heel_slider, stretch=1)

#         self.heel_value_label = QLabel("0°   GZ = —")
#         self.heel_value_label.setMinimumWidth(140)
#         slider_layout.addWidget(self.heel_value_label)

#         self.viewer_frame.layout().addWidget(slider_row)

#         layout.addWidget(self.viewer_frame, 0, 0, 2, 1)

#         # ---- Panel 2: hydrostatics table ----
#         self.table_frame = self._make_frame("Hydrostatics")
#         self.table = QTableWidget()
#         self.table.setColumnCount(2)
#         self.table.setHorizontalHeaderLabels(["Quantity", "Value"])
#         self.table.horizontalHeader().setFixedHeight(28)
#         self.table.verticalHeader().setVisible(False)
#         self.table.setEditTriggers(QTableWidget.NoEditTriggers)
#         self.table_frame.layout().addWidget(self.table)

#         # "Edit Loading" button below the table
#         self.edit_loading_btn = QPushButton("Edit Loading Condition…")
#         self.edit_loading_btn.clicked.connect(self._open_loading_dialog)
#         self.table_frame.layout().addWidget(self.edit_loading_btn)

#         layout.addWidget(self.table_frame, 0, 1)

#         # ---- Panel 3: GZ plot ----
#         self.plot_frame = self._make_frame("GZ Curve")
#         self.figure = Figure(figsize=(6, 4), dpi=100)
#         self.canvas = FigureCanvasQTAgg(self.figure)
#         self.canvas.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
#         self.plot_frame.layout().addWidget(self.canvas)
#         layout.addWidget(self.plot_frame, 1, 1)

#         # ---- Stretch ----
#         layout.setColumnStretch(0, 3)
#         layout.setColumnStretch(1, 2)
#         layout.setRowStretch(0, 1)
#         layout.setRowStretch(1, 1)

#         # ---- Configure 3D viewer ----
#         self.plotter.set_background("white")
#         self.plotter.add_axes()

#         # ---- Mutable config (changeable at runtime) ----
#         self.model_path = MODEL_PATH
#         self.water_level = WATER_LEVEL

#         # ---- Loading condition (editable) ----
#         self.loading_items = list(LOADING_ITEMS)   # mutable copy

#         # ---- Menu bar ----
#         menu = self.menuBar()
#         file_menu = menu.addMenu("&File")

#         open_action = QAction("&Open STL…", self)
#         open_action.setShortcut("Ctrl+O")
#         open_action.triggered.connect(self._open_stl)
#         file_menu.addAction(open_action)

#         file_menu.addSeparator()

#         quit_action = QAction("&Quit", self)
#         quit_action.setShortcut("Ctrl+Q")
#         quit_action.triggered.connect(self.close)
#         file_menu.addAction(quit_action)

#         # ---- Table rows (values filled after analysis) ----
#         self._init_table_rows()

#         # ---- Run analysis ----
#         self._run_and_populate()

#     # ------------------------------------------------------------------
#     # Layout helpers
#     # ------------------------------------------------------------------

#     @staticmethod
#     def _make_frame(title):
#         frame = QFrame()
#         frame.setFrameShape(QFrame.StyledPanel)
#         frame.setFrameShadow(QFrame.Raised)

#         vbox = QVBoxLayout(frame)
#         vbox.setContentsMargins(6, 6, 6, 6)
#         vbox.setSpacing(4)

#         label = QLabel(f"<b>{title}</b>")
#         vbox.addWidget(label)

#         return frame

#     # ------------------------------------------------------------------
#     # Table rows
#     # ------------------------------------------------------------------

#     ROWS = [
#         ("Water level",       "hydrostatics", "water_level",     "{:.4f} m"),
#         ("Submerged volume",  "hydrostatics", "volume",          "{:.6f} m³"),
#         ("Displacement",      "hydrostatics", "displaced_tonnes","{:.6f} t"),
#         ("Waterplane area",   "hydrostatics", "waterplane_area", "{:.6f} m²"),
#         ("KB",                "hydrostatics", "KB",              "{:.6f} m"),
#         ("LCB",               "hydrostatics", "LCB",             "{:.6f} m"),
#         ("TCB",               "hydrostatics", "TCB",             "{:.6f} m"),
#         ("LCF",               "hydrostatics", "LCF",             "{:.6f} m"),
#         ("BMt",               "hydrostatics", "BMt",             "{:.6f} m"),
#         ("BMl",               "hydrostatics", "BMl",             "{:.6f} m"),
#         ("KMt",               "hydrostatics", "KMt",             "{:.6f} m"),
#         ("KMl",               "hydrostatics", "KMl",             "{:.6f} m"),
#         ("KG",                "loading",      "KG",              "{:.6f} m"),
#         ("GMt",               "stability",    "GMt",             "{:.6f} m"),
#         ("GMl",               "stability",    "GMl",             "{:.6f} m"),
#     ]

#     def _init_table_rows(self):
#         self.table.setRowCount(len(self.ROWS))
#         for i, (label, _, _, _) in enumerate(self.ROWS):
#             self.table.setItem(i, 0, QTableWidgetItem(label))
#             self.table.setItem(i, 1, QTableWidgetItem("—"))
#             self.table.setRowHeight(i, 22)
#         self.table.resizeColumnsToContents()

#     # ------------------------------------------------------------------
#     # Analysis and population
#     # ------------------------------------------------------------------

#     def _run_and_populate(self):
#         from analysis import compute_kn_only, assemble_analysis

#         # ---- KN curve: compute once, reuse across loading edits ----
#         if self.kn_curve_cache is None:
#             print("\n[gui] Computing KN curve (hull-only, first time)...")
#             self.kn_curve_cache = compute_kn_only(
#                 self.model_path, self.water_level, HEEL_ANGLES
#             )
#             print("[gui] KN curve cached.\n")
#         else:
#             print("\n[gui] Reusing cached KN curve.\n")

#         # ---- Assemble everything else (fast) ----
#         print("[gui] Assembling analysis...")
#         self.result = assemble_analysis(
#             self.model_path,
#             self.water_level,
#             self.loading_items,
#             self.kn_curve_cache,
#         )
#         print("[gui] Analysis complete. Populating panels.\n")

#         self._populate_table(self.result)
#         self._draw_gz_curve(self.result)
#         self._load_hull(self.result)
#         self._on_heel_changed(self.heel_slider.value())


#     def _populate_table(self, result):
#         for i, (_, group, key, fmt) in enumerate(self.ROWS):
#             try:
#                 value = result[group][key]
#                 text = "—" if value is None else fmt.format(value)
#             except (KeyError, TypeError):
#                 text = "—"
#             self.table.setItem(i, 1, QTableWidgetItem(text))
#         self.table.resizeColumnsToContents()

#     def _draw_gz_curve(self, result):
#         ax = self.figure.add_subplot(111)
#         ax.clear()

#         valid_gz = [r for r in result["gz_curve"] if r["GZ"] is not None]
#         heels_gz = [r["heel_deg"] for r in valid_gz]
#         gz_vals = [r["GZ"] for r in valid_gz]

#         valid_kn = [r for r in result["kn_curve"] if r["KN"] is not None]
#         heels_kn = [r["heel_deg"] for r in valid_kn]
#         kn_vals = [r["KN"] for r in valid_kn]

#         if heels_kn:
#             ax.plot(heels_kn, kn_vals, "--", color="#8888aa",
#                     linewidth=1.5, label="KN")
#         if heels_gz:
#             ax.plot(heels_gz, gz_vals, "-", color="#1a4d80",
#                     linewidth=2.2, label="GZ")

#         ax.axhline(0.0, color="black", linewidth=0.7, alpha=0.4)
#         for ref in (30, 40):
#             ax.axvline(ref, color="gray", linestyle=":",
#                        linewidth=0.7, alpha=0.5)

#         # Slider position marker (initially at 0)
#         self.heel_marker_line = ax.axvline(
#             0.0, color="red", linewidth=1.6, alpha=0.9
#         )
#         self.heel_marker_dot, = ax.plot(
#             [0.0], [0.0], "o", color="red", markersize=7, zorder=5
#         )

#         ax.set_xlabel("Heel angle (degrees)")
#         ax.set_ylabel("Righting arm (m)")
#         ax.set_title("GZ Curve")
#         ax.grid(True, alpha=0.3)
#         ax.legend(loc="best", fontsize=9)
#         ax.set_xlim(0, max(heels_gz) if heels_gz else 90)

#         self.figure.tight_layout()
#         self.canvas.draw()

#     def _load_hull(self, result):
#         self.mesh = pv.read(result["model_info"]["path"]).triangulate()

#         self.plotter.clear()
#         self.plotter.set_background("white")
#         self.plotter.add_axes()

#         # Full hull
#         self.plotter.add_mesh(
#             self.mesh,
#             color="lightgray",
#             opacity=0.55,
#             show_edges=True,
#             name="hull",
#         )

#         # Waterplane (fixed at upright level)
#         b = self.mesh.bounds
#         wp_size = 1.5 * max(b[1] - b[0], b[3] - b[2])
#         wp = pv.Plane(
#             center=(0.0, 0.0, self.water_level),
#             direction=(0, 0, 1),
#             i_size=wp_size,
#             j_size=wp_size,
#         )
#         self.plotter.add_mesh(wp, color="cyan", opacity=0.15, name="waterplane")

#         self.plotter.camera_position = "iso"
#         self.plotter.reset_camera()

#     # ------------------------------------------------------------------
#     # Heel slider handler
#     # ------------------------------------------------------------------
#     def _open_loading_dialog(self):
#         dialog = LoadingDialog(self.loading_items, parent=self)

#         if dialog.exec() == LoadingDialog.Accepted:
#             new_items = dialog.get_items()
#             if new_items:
#                 self.loading_items = new_items
#                 self._run_and_populate()

#     def _on_heel_changed(self, heel_deg):
#         """
#         Called whenever the slider value changes. Rotates the
#         3D hull, moves the GZ marker, and updates the label.
#         """

#         if self.result is None or self.mesh is None:
#             return

#         # ---- Rotate the hull for display ----
#         pivot = (0.0, 0.0, self.water_level)

#         # Remove the old hull, add the rotated one
#         self.plotter.remove_actor("hull")

#         rotated = self.mesh.rotate_x(
#             heel_deg,
#             point=pivot,
#             inplace=False,
#         )
#         self.plotter.add_mesh(
#             rotated,
#             color="lightgray",
#             opacity=0.55,
#             show_edges=True,
#             name="hull",
#         )
#         self.plotter.render()

#         # ---- Interpolate GZ at current heel ----
#         gz_at_heel = self._interpolate_gz(self.result["gz_curve"], heel_deg)

#         # ---- Move the marker on the plot ----
#         if hasattr(self, "heel_marker_line"):
#             self.heel_marker_line.set_xdata([heel_deg, heel_deg])
#             if gz_at_heel is not None:
#                 self.heel_marker_dot.set_data([heel_deg], [gz_at_heel])
#             self.canvas.draw_idle()

#         # ---- Update label ----
#         gz_text = f"{gz_at_heel:.5f} m" if gz_at_heel is not None else "—"
#         self.heel_value_label.setText(f"{heel_deg}°   GZ = {gz_text}")

#     def _open_stl(self):
#         """
#         Open a new STL file, prompt for water level and an
#         initial single-mass loading condition, then re-run the
#         full analysis.
#         """

#         # ---- 1. Pick the file ----
#         path, _ = QFileDialog.getOpenFileName(
#             self,
#             "Open STL model",
#             "models",
#             "STL files (*.stl);;All files (*)",
#         )

#         if not path:
#             return   # user cancelled

#         # ---- 2. Load and inspect ----
#         try:
#             mesh = pv.read(path)
#         except Exception as e:
#             QMessageBox.critical(
#                 self, "Load error",
#                 f"Could not read file:\n{e}"
#             )
#             return

#         b = mesh.bounds
#         z_min, z_max = b[4], b[5]
#         height = z_max - z_min

#         if height <= 0:
#             QMessageBox.critical(
#                 self, "Invalid model",
#                 "Model has zero height in Z."
#             )
#             return

#         # ---- 3. Ask for water level ----
#         suggested_wl = z_min + 0.3 * height

#         wl, ok = QInputDialog.getDouble(
#             self,
#             "Water level",
#             (
#                 f"Model bounds: Z = {z_min:.4f} to {z_max:.4f}\n"
#                 f"Suggested water level: {suggested_wl:.4f}\n\n"
#                 "Enter water level (Z coordinate):"
#             ),
#             suggested_wl,
#             decimals=6,
#         )

#         if not ok:
#             return

#         # ---- 4. Ask for an initial single-mass loading condition ----
#         mass, ok = QInputDialog.getDouble(
#             self,
#             "Initial loading mass",
#             (
#                 "Enter the initial total mass (kg) for the\n"
#                 "loading condition. This will be a single item\n"
#                 "placed near the waterline. Edit it later via\n"
#                 "'Edit Loading Condition…'.\n\n"
#                 "Total mass (kg):"
#             ),
#             1000.0,
#             decimals=3,
#         )

#         if not ok:
#             return

#         # ---- 5. Update config and reset cache ----
#         self.model_path = path
#         self.water_level = wl
#         self.loading_items = [
#             {
#                 "name": "Initial",
#                 "mass": mass,
#                 "position": (0.0, 0.0, wl),
#             }
#         ]

#         # A new hull means the KN cache is invalid
#         self.kn_curve_cache = None

#         # ---- 6. Re-run ----
#         self._run_and_populate()
#     @staticmethod
#     def _interpolate_gz(gz_curve, heel_deg):
#         """
#         Linear interpolation of GZ at an arbitrary heel angle.
#         Returns None if the curve is empty or the angle is out
#         of range.
#         """
#         valid = [r for r in gz_curve if r["GZ"] is not None]
#         if not valid:
#             return None

#         if heel_deg <= valid[0]["heel_deg"]:
#             return valid[0]["GZ"]
#         if heel_deg >= valid[-1]["heel_deg"]:
#             return valid[-1]["GZ"]

#         for i in range(len(valid) - 1):
#             h1 = valid[i]["heel_deg"]
#             h2 = valid[i + 1]["heel_deg"]
#             if h1 <= heel_deg <= h2:
#                 g1 = valid[i]["GZ"]
#                 g2 = valid[i + 1]["GZ"]
#                 t = (heel_deg - h1) / (h2 - h1) if h2 != h1 else 0.0
#                 return g1 + t * (g2 - g1)

#         return None


"""
STHIRA — GUI.

Three-panel layout:
    - Left  : 3D hull viewer (PyVista embedded in Qt)
    - Top-R : hydrostatics table
    - Bot-R : GZ curve plot (matplotlib embedded in Qt)

Session 5: camera-view buttons (Iso, Front, Back, Left, Right, Top, Bottom).
"""

from PySide6.QtCore import Qt
from PySide6.QtGui import QAction
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QGridLayout, QLabel,
    QTableWidget, QTableWidgetItem, QFrame,
    QSizePolicy, QVBoxLayout, QHBoxLayout, QSlider,
    QPushButton, QFileDialog, QInputDialog, QMessageBox,
    QButtonGroup
)

from pyvistaqt import QtInteractor

from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure

import numpy as np
import pyvista as pv

from analysis import run_analysis
from loading_dialog import LoadingDialog


# ------------------------------------------------------------------
# Configuration
# ------------------------------------------------------------------

MODEL_PATH = "models/cruise_ship.stl"
WATER_LEVEL = 0.05
LOADING_ITEMS = [
    {"name": "Lightship", "mass": 5.500000, "position": (0.0,  0.0, 0.045)},
    {"name": "Cargo",     "mass": 2.394634, "position": (0.05, 0.0, 0.060)},
]
HEEL_ANGLES = list(range(0, 91, 10))

HEEL_MIN = 0
HEEL_MAX = 90

SCENE_SIZE_MULT = 1.30

EDGE_HULL_COLOR       = "lightgray"
SOLID_ABOVE_COLOR     = "lightgray"
SOLID_SUBMERGED_COLOR = "#1f5c8b"


class SthiraMainWindow(QMainWindow):

    def __init__(self):
        super().__init__()

        self.setWindowTitle("STHIRA — Hydrostatics & Stability")
        self.resize(1400, 900)

        self.result = None
        self.mesh = None
        self.kn_curve_cache = None
        self.scene_size = None

        # ---- View mode ----
        self.solid_view = False

        # Cached meshes for solid view
        self._solid_above = None
        self._solid_below = None

        # ---- Central widget + layout ----
        central = QWidget()
        self.setCentralWidget(central)

        layout = QGridLayout(central)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(8)

        # ---- Panel 1: 3D viewer + camera buttons + slider + toggle ----
        self.viewer_frame = self._make_frame("3D Hull Viewer")

        self.plotter = QtInteractor(self.viewer_frame)
        self.viewer_frame.layout().addWidget(self.plotter.interactor)

        # --- Camera view button row ---
        cam_row = QWidget()
        cam_layout = QHBoxLayout(cam_row)
        cam_layout.setContentsMargins(0, 4, 0, 0)
        cam_layout.setSpacing(4)
        cam_layout.addWidget(QLabel("View:"))

        self.camera_buttons = {}
        for label, key in [
            ("Iso",    "iso"),
            ("Front",  "front"),
            ("Back",   "back"),
            ("Left",   "left"),
            ("Right",  "right"),
            ("Top",    "top"),
            ("Bottom", "bottom"),
        ]:
            btn = QPushButton(label)
            btn.setFixedWidth(60)
            btn.setCheckable(True)
            btn.clicked.connect(
                lambda checked=False, k=key: self._set_camera_view(k)
            )
            cam_layout.addWidget(btn)
            self.camera_buttons[key] = btn

        # Default highlight: Iso
        self.camera_buttons["iso"].setChecked(True)

        cam_layout.addStretch(1)
        self.viewer_frame.layout().addWidget(cam_row)

        # --- Slider row ---
        slider_row = QWidget()
        slider_layout = QHBoxLayout(slider_row)
        slider_layout.setContentsMargins(0, 4, 0, 0)
        slider_layout.addWidget(QLabel("Heel:"))

        self.heel_slider = QSlider(Qt.Horizontal)
        self.heel_slider.setMinimum(HEEL_MIN)
        self.heel_slider.setMaximum(HEEL_MAX)
        self.heel_slider.setValue(0)
        self.heel_slider.setTickInterval(10)
        self.heel_slider.setTickPosition(QSlider.TicksBelow)
        self.heel_slider.valueChanged.connect(self._on_heel_changed)
        slider_layout.addWidget(self.heel_slider, stretch=1)

        self.heel_value_label = QLabel("0°   GZ = —")
        self.heel_value_label.setMinimumWidth(140)
        slider_layout.addWidget(self.heel_value_label)

        self.view_toggle_btn = QPushButton("View: Edges")
        self.view_toggle_btn.setCheckable(True)
        self.view_toggle_btn.setFixedWidth(140)
        self.view_toggle_btn.clicked.connect(self._toggle_view_mode)
        slider_layout.addWidget(self.view_toggle_btn)

        self.viewer_frame.layout().addWidget(slider_row)

        layout.addWidget(self.viewer_frame, 0, 0, 2, 1)

        # ---- Panel 2: hydrostatics table ----
        self.table_frame = self._make_frame("Hydrostatics")
        self.table = QTableWidget()
        self.table.setColumnCount(2)
        self.table.setHorizontalHeaderLabels(["Quantity", "Value"])
        self.table.horizontalHeader().setFixedHeight(28)
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table_frame.layout().addWidget(self.table)

        self.edit_loading_btn = QPushButton("Edit Loading Condition…")
        self.edit_loading_btn.clicked.connect(self._open_loading_dialog)
        self.table_frame.layout().addWidget(self.edit_loading_btn)

        layout.addWidget(self.table_frame, 0, 1)

        # ---- Panel 3: GZ plot ----
        self.plot_frame = self._make_frame("GZ Curve")
        self.figure = Figure(figsize=(6, 4), dpi=100)
        self.canvas = FigureCanvasQTAgg(self.figure)
        self.canvas.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.plot_frame.layout().addWidget(self.canvas)
        layout.addWidget(self.plot_frame, 1, 1)

        # ---- Stretch ----
        layout.setColumnStretch(0, 3)
        layout.setColumnStretch(1, 2)
        layout.setRowStretch(0, 1)
        layout.setRowStretch(1, 1)

        # ---- Configure 3D viewer ----
        self.plotter.set_background("white")
        self.plotter.add_axes()

        # ---- Mutable config ----
        self.model_path = MODEL_PATH
        self.water_level = WATER_LEVEL
        self.loading_items = list(LOADING_ITEMS)

        # ---- Menu bar ----
        menu = self.menuBar()
        file_menu = menu.addMenu("&File")

        open_action = QAction("&Open STL…", self)
        open_action.setShortcut("Ctrl+O")
        open_action.triggered.connect(self._open_stl)
        file_menu.addAction(open_action)

        file_menu.addSeparator()

        quit_action = QAction("&Quit", self)
        quit_action.setShortcut("Ctrl+Q")
        quit_action.triggered.connect(self.close)
        file_menu.addAction(quit_action)

        # ---- Table rows ----
        self._init_table_rows()

        # ---- Run analysis ----
        self._run_and_populate()

    # ------------------------------------------------------------------
    # Layout helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _make_frame(title):
        frame = QFrame()
        frame.setFrameShape(QFrame.StyledPanel)
        frame.setFrameShadow(QFrame.Raised)

        vbox = QVBoxLayout(frame)
        vbox.setContentsMargins(6, 6, 6, 6)
        vbox.setSpacing(4)

        label = QLabel(f"<b>{title}</b>")
        vbox.addWidget(label)

        return frame

    # ------------------------------------------------------------------
    # Table rows
    # ------------------------------------------------------------------

    ROWS = [
        ("Water level",       "hydrostatics", "water_level",     "{:.4f} m"),
        ("Submerged volume",  "hydrostatics", "volume",          "{:.6f} m³"),
        ("Displacement",      "hydrostatics", "displaced_tonnes","{:.6f} t"),
        ("Waterplane area",   "hydrostatics", "waterplane_area", "{:.6f} m²"),
        ("KB",                "hydrostatics", "KB",              "{:.6f} m"),
        ("LCB",               "hydrostatics", "LCB",             "{:.6f} m"),
        ("TCB",               "hydrostatics", "TCB",             "{:.6f} m"),
        ("LCF",               "hydrostatics", "LCF",             "{:.6f} m"),
        ("BMt",               "hydrostatics", "BMt",             "{:.6f} m"),
        ("BMl",               "hydrostatics", "BMl",             "{:.6f} m"),
        ("KMt",               "hydrostatics", "KMt",             "{:.6f} m"),
        ("KMl",               "hydrostatics", "KMl",             "{:.6f} m"),
        ("KG",                "loading",      "KG",              "{:.6f} m"),
        ("GMt",               "stability",    "GMt",             "{:.6f} m"),
        ("GMl",               "stability",    "GMl",             "{:.6f} m"),
    ]

    def _init_table_rows(self):
        self.table.setRowCount(len(self.ROWS))
        for i, (label, _, _, _) in enumerate(self.ROWS):
            self.table.setItem(i, 0, QTableWidgetItem(label))
            self.table.setItem(i, 1, QTableWidgetItem("—"))
            self.table.setRowHeight(i, 22)
        self.table.resizeColumnsToContents()

    # ------------------------------------------------------------------
    # Analysis and population
    # ------------------------------------------------------------------

    def _run_and_populate(self):
        from analysis import compute_kn_only, assemble_analysis

        if self.kn_curve_cache is None:
            print("\n[gui] Computing KN curve (hull-only, first time)...")
            self.kn_curve_cache = compute_kn_only(
                self.model_path, self.water_level, HEEL_ANGLES
            )
            print("[gui] KN curve cached.\n")
        else:
            print("\n[gui] Reusing cached KN curve.\n")

        print("[gui] Assembling analysis...")
        self.result = assemble_analysis(
            self.model_path,
            self.water_level,
            self.loading_items,
            self.kn_curve_cache,
        )
        print("[gui] Analysis complete. Populating panels.\n")

        self._populate_table(self.result)
        self._draw_gz_curve(self.result)
        self._load_hull(self.result)
        self._on_heel_changed(self.heel_slider.value())

    def _populate_table(self, result):
        for i, (_, group, key, fmt) in enumerate(self.ROWS):
            try:
                value = result[group][key]
                text = "—" if value is None else fmt.format(value)
            except (KeyError, TypeError):
                text = "—"
            self.table.setItem(i, 1, QTableWidgetItem(text))
        self.table.resizeColumnsToContents()

    def _draw_gz_curve(self, result):
        ax = self.figure.add_subplot(111)
        ax.clear()

        valid_gz = [r for r in result["gz_curve"] if r["GZ"] is not None]
        heels_gz = [r["heel_deg"] for r in valid_gz]
        gz_vals = [r["GZ"] for r in valid_gz]

        valid_kn = [r for r in result["kn_curve"] if r["KN"] is not None]
        heels_kn = [r["heel_deg"] for r in valid_kn]
        kn_vals = [r["KN"] for r in valid_kn]

        if heels_kn:
            ax.plot(heels_kn, kn_vals, "--", color="#8888aa",
                    linewidth=1.5, label="KN")
        if heels_gz:
            ax.plot(heels_gz, gz_vals, "-", color="#1a4d80",
                    linewidth=2.2, label="GZ")

        ax.axhline(0.0, color="black", linewidth=0.7, alpha=0.4)
        for ref in (30, 40):
            ax.axvline(ref, color="gray", linestyle=":",
                       linewidth=0.7, alpha=0.5)

        self.heel_marker_line = ax.axvline(
            0.0, color="red", linewidth=1.6, alpha=0.9
        )
        self.heel_marker_dot, = ax.plot(
            [0.0], [0.0], "o", color="red", markersize=7, zorder=5
        )

        ax.set_xlabel("Heel angle (degrees)")
        ax.set_ylabel("Righting arm (m)")
        ax.set_title("GZ Curve")
        ax.grid(True, alpha=0.3)
        ax.legend(loc="best", fontsize=9)
        ax.set_xlim(0, max(heels_gz) if heels_gz else 90)

        self.figure.tight_layout()
        self.canvas.draw()

    # ------------------------------------------------------------------
    # Hull / scene building
    # ------------------------------------------------------------------

    def _load_hull(self, result):
        self.mesh = pv.read(result["model_info"]["path"]).triangulate()

        self.plotter.clear()
        self.plotter.set_background("white")
        self.plotter.add_axes()

        b = self.mesh.bounds
        self.scene_size = SCENE_SIZE_MULT * max(
            b[1] - b[0], b[3] - b[2]
        )

        self._build_solid_meshes()
        self._add_hull_actors()
        self._add_grid_floor()

        wp = pv.Plane(
            center=(0.0, 0.0, self.water_level),
            direction=(0, 0, 1),
            i_size=self.scene_size,
            j_size=self.scene_size,
        )
        self.plotter.add_mesh(
            wp, color="cyan", opacity=0.15, name="waterplane"
        )

        # ---- Apply camera based on currently checked button ----
        self._apply_current_camera()

    def _build_solid_meshes(self):
        try:
            below = self.mesh.clip(
                normal=(0, 0, 1),
                origin=(0, 0, self.water_level),
                invert=True,
                crinkle=False,
            )
            above = self.mesh.clip(
                normal=(0, 0, 1),
                origin=(0, 0, self.water_level),
                invert=False,
                crinkle=False,
            )
        except Exception as e:
            print(f"[gui] Solid-view clip failed: {e}. Falling back to edges.")
            self._solid_below = None
            self._solid_above = None
            return

        self._solid_below = below if below.n_points > 0 else None
        self._solid_above = above if above.n_points > 0 else None

    def _add_hull_actors(self, heel_deg=0.0):
        pivot = (0.0, 0.0, self.water_level)

        if not self.solid_view or (
            self._solid_above is None and self._solid_below is None
        ):
            rotated = self.mesh.rotate_x(heel_deg, point=pivot, inplace=False)
            self.plotter.add_mesh(
                rotated,
                color=EDGE_HULL_COLOR,
                opacity=0.55,
                show_edges=True,
                name="hull",
            )
            return

        if self._solid_below is not None:
            rot_below = self._solid_below.rotate_x(
                heel_deg, point=pivot, inplace=False
            )
            self.plotter.add_mesh(
                rot_below,
                color=SOLID_SUBMERGED_COLOR,
                opacity=1.0,
                show_edges=False,
                name="hull_below",
                smooth_shading=True,
            )

        if self._solid_above is not None:
            rot_above = self._solid_above.rotate_x(
                heel_deg, point=pivot, inplace=False
            )
            self.plotter.add_mesh(
                rot_above,
                color=SOLID_ABOVE_COLOR,
                opacity=0.95,
                show_edges=False,
                name="hull_above",
                smooth_shading=True,
            )

    def _add_grid_floor(self):
        b = self.mesh.bounds
        z_floor = b[4] - 0.01 * (b[5] - b[4])

        half = self.scene_size / 2.0
        x0, x1 = -half, half
        y0, y1 = -half, half
        sx, sy = self.scene_size, self.scene_size

        grid_step = max(sx, sy) / 20.0

        points = []
        lines = []
        idx = 0

        n_x = int(sx / grid_step) + 1
        for i in range(n_x + 1):
            x = x0 + i * grid_step
            if x > x1 + 1e-9:
                break
            points.extend([(x, y0, z_floor), (x, y1, z_floor)])
            lines.append([2, idx, idx + 1])
            idx += 2

        n_y = int(sy / grid_step) + 1
        for j in range(n_y + 1):
            y = y0 + j * grid_step
            if y > y1 + 1e-9:
                break
            points.extend([(x0, y, z_floor), (x1, y, z_floor)])
            lines.append([2, idx, idx + 1])
            idx += 2

        if points:
            grid_mesh = pv.PolyData()
            grid_mesh.points = np.asarray(points, dtype=float)
            grid_mesh.lines = np.hstack(lines).astype(np.int64)
            self.plotter.add_mesh(
                grid_mesh,
                color="#9aa0b0",
                line_width=1.2,
                lighting=False,
                name="grid_lines",
            )

        centerlines = pv.MultiBlock([
            pv.Line((0.0, y0, z_floor), (0.0, y1, z_floor)),
            pv.Line((x0, 0.0, z_floor), (x1, 0.0, z_floor)),
        ])
        self.plotter.add_mesh(
            centerlines,
            color="#6a7080",
            line_width=2,
            lighting=False,
            name="grid_centerlines",
        )

        corners = [
            (x0, y0, z_floor), (x1, y0, z_floor),
            (x1, y1, z_floor), (x0, y1, z_floor),
        ]
        frame_lines = []
        fpts = []
        fidx = 0
        for k in range(4):
            fpts.extend([corners[k], corners[(k + 1) % 4]])
            frame_lines.append([2, fidx, fidx + 1])
            fidx += 2

        frame_mesh = pv.PolyData()
        frame_mesh.points = np.asarray(fpts, dtype=float)
        frame_mesh.lines = np.hstack(frame_lines).astype(np.int64)
        self.plotter.add_mesh(
            frame_mesh,
            color="#556070",
            line_width=2,
            lighting=False,
            name="grid_edge_frame",
        )

    # ------------------------------------------------------------------
    # Camera views
    # ------------------------------------------------------------------

    def _set_camera_view(self, key):
        """
        Set camera to a standard view and update button highlight.

        Uses only stable PyVista API (view_* methods + reset_camera).
        """
        # Uncheck all, check the selected one
        for k, btn in self.camera_buttons.items():
            btn.setChecked(k == key)

        # Apply the view
        if key == "iso":
            self.plotter.view_isometric()
        elif key == "front":
            self.plotter.view_yz()          # looks down -X toward origin
        elif key == "back":
            self.plotter.view_yz(negative=True)
        elif key == "left":
            self.plotter.view_xz()
        elif key == "right":
            self.plotter.view_xz(negative=True)
        elif key == "top":
            self.plotter.view_xy()
        elif key == "bottom":
            self.plotter.view_xy(negative=True)

        self.plotter.reset_camera()
        self.plotter.render()

    def _apply_current_camera(self):
        """
        Re-apply whichever camera view button is currently checked.
        Called after loading a new model so the view stays consistent.
        """
        for key, btn in self.camera_buttons.items():
            if btn.isChecked():
                self._set_camera_view(key)
                return
        # Default fallback
        self._set_camera_view("iso")

    # ------------------------------------------------------------------
    # View-mode toggle
    # ------------------------------------------------------------------

    def _toggle_view_mode(self):
        self.solid_view = self.view_toggle_btn.isChecked()
        self.view_toggle_btn.setText(
            "View: Solid" if self.solid_view else "View: Edges"
        )

        for name in ("hull", "hull_below", "hull_above"):
            self.plotter.remove_actor(name)

        self._add_hull_actors(self.heel_slider.value())
        self.plotter.render()

    # ------------------------------------------------------------------
    # Heel slider handler
    # ------------------------------------------------------------------

    def _open_loading_dialog(self):
        dialog = LoadingDialog(self.loading_items, parent=self)

        if dialog.exec() == LoadingDialog.Accepted:
            new_items = dialog.get_items()
            if new_items:
                self.loading_items = new_items
                self._run_and_populate()

    def _on_heel_changed(self, heel_deg):
        if self.result is None or self.mesh is None:
            return

        for name in ("hull", "hull_below", "hull_above"):
            self.plotter.remove_actor(name)

        self._add_hull_actors(heel_deg)
        self.plotter.render()

        gz_at_heel = self._interpolate_gz(self.result["gz_curve"], heel_deg)

        if hasattr(self, "heel_marker_line"):
            self.heel_marker_line.set_xdata([heel_deg, heel_deg])
            if gz_at_heel is not None:
                self.heel_marker_dot.set_data([heel_deg], [gz_at_heel])
            self.canvas.draw_idle()

        gz_text = f"{gz_at_heel:.5f} m" if gz_at_heel is not None else "—"
        self.heel_value_label.setText(f"{heel_deg}°   GZ = {gz_text}")

    # ------------------------------------------------------------------
    # Open STL
    # ------------------------------------------------------------------

    def _open_stl(self):
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Open STL model",
            "models",
            "STL files (*.stl);;All files (*)",
        )

        if not path:
            return

        try:
            mesh = pv.read(path)
        except Exception as e:
            QMessageBox.critical(
                self, "Load error",
                f"Could not read file:\n{e}"
            )
            return

        b = mesh.bounds
        z_min, z_max = b[4], b[5]
        height = z_max - z_min

        if height <= 0:
            QMessageBox.critical(
                self, "Invalid model",
                "Model has zero height in Z."
            )
            return

        suggested_wl = z_min + 0.3 * height

        wl, ok = QInputDialog.getDouble(
            self,
            "Water level",
            (
                f"Model bounds: Z = {z_min:.4f} to {z_max:.4f}\n"
                f"Suggested water level: {suggested_wl:.4f}\n\n"
                "Enter water level (Z coordinate):"
            ),
            suggested_wl,
            decimals=6,
        )

        if not ok:
            return

        mass, ok = QInputDialog.getDouble(
            self,
            "Initial loading mass",
            (
                "Enter the initial total mass (kg) for the\n"
                "loading condition. This will be a single item\n"
                "placed near the waterline. Edit it later via\n"
                "'Edit Loading Condition…'.\n\n"
                "Total mass (kg):"
            ),
            1000.0,
            decimals=3,
        )

        if not ok:
            return

        self.model_path = path
        self.water_level = wl
        self.loading_items = [
            {
                "name": "Initial",
                "mass": mass,
                "position": (0.0, 0.0, wl),
            }
        ]

        self.kn_curve_cache = None
        self._run_and_populate()

    @staticmethod
    def _interpolate_gz(gz_curve, heel_deg):
        valid = [r for r in gz_curve if r["GZ"] is not None]
        if not valid:
            return None

        if heel_deg <= valid[0]["heel_deg"]:
            return valid[0]["GZ"]
        if heel_deg >= valid[-1]["heel_deg"]:
            return valid[-1]["GZ"]

        for i in range(len(valid) - 1):
            h1 = valid[i]["heel_deg"]
            h2 = valid[i + 1]["heel_deg"]
            if h1 <= heel_deg <= h2:
                g1 = valid[i]["GZ"]
                g2 = valid[i + 1]["GZ"]
                t = (heel_deg - h1) / (h2 - h1) if h2 != h1 else 0.0
                return g1 + t * (g2 - g1)

        return None