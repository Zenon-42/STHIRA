import pyvista as pv
from pyvistaqt import BackgroundPlotter
from geometry import (
    calculate_submerged_volume,
    calculate_waterplane_area,
    calculate_kb,
    calculate_lcb,
    calculate_tcb,
    calculate_lcf,
    calculate_bm_transverse,
    calculate_bm_longitudinal,
    calculate_km,
    calculate_displacement
)

from loading import calculate_center_of_gravity, check_equilibrium
from stability import calculate_gm, calculate_kn_curve, calculate_gz_curve, calculate_stability_metrics
from plots import plot_gz_curve

WATER_LEVEL = 0.050 # for ship
# WATER_LEVEL = 1.5 # for box


# LOADING_ITEMS = [
#     {"name": "Box", "mass": 61500.0, "position": (0.0, 0.0, 0.75)},
# ]
LOADING_ITEMS = [
    {"name": "Lightship", "mass": 5.500000, "position": (0.0,  0.0, 0.045)},
    {"name": "Cargo",     "mass": 2.394634, "position": (0.05, 0.0, 0.060)},
]

# LOADING_ITEMS = [
#     {"name": "Lightship", "mass": 5.500000, "position": (0.0, 0.0, 0.045)},
#     {"name": "Cargo",     "mass": 2.500000, "position": (0.05, 0.0, 0.060)},
# ]

def show_model(model_path):
    mesh = pv.read(model_path)

    print("\n===== STHIRA MODEL INFORMATION =====")

    print(f"Number of points : {mesh.n_points}")
    print(f"Number of cells  : {mesh.n_cells}")

    print(f"\nWatertight : {mesh.is_manifold}")

    print(f"\nX range : {mesh.bounds[0]:.3f} to {mesh.bounds[1]:.3f}")
    print(f"Y range : {mesh.bounds[2]:.3f} to {mesh.bounds[3]:.3f}")
    print(f"Z range : {mesh.bounds[4]:.3f} to {mesh.bounds[5]:.3f}")

    length = mesh.bounds[1] - mesh.bounds[0]
    breadth = mesh.bounds[3] - mesh.bounds[2]
    height = mesh.bounds[5] - mesh.bounds[4]

    print("\nDimensions:")
    print(f"X size  : {length:.3f}")
    print(f"Y size  : {breadth:.3f}")
    print(f"Z size  : {height:.3f}")

    print("\nCenter:")
    print(f"X : {mesh.center[0]:.3f}")
    print(f"Y : {mesh.center[1]:.3f}")
    print(f"Z : {mesh.center[2]:.3f}")

    # -----------------------------
    # HYDROSTATICS
    # -----------------------------

    # submerged_depth = WATER_LEVEL - mesh.bounds[4]

    # expected_volume = length * breadth * submerged_depth
    submerged_volume = calculate_submerged_volume(
        mesh,
        WATER_LEVEL
    )

    displacement_volume, displacement_mass = calculate_displacement(
        mesh,
        WATER_LEVEL,
        water_density=1025.0
    )

    waterplane_area = calculate_waterplane_area(
        mesh,
        WATER_LEVEL
    )

    #=====CENTER OF BUOYANCY=================
    kb = calculate_kb(mesh,WATER_LEVEL)
    lcb = calculate_lcb(mesh, WATER_LEVEL)
    tcb = calculate_tcb(mesh, WATER_LEVEL)
    #========================================

    lcf = calculate_lcf(mesh,WATER_LEVEL)

    bm_t = calculate_bm_transverse(mesh, WATER_LEVEL)

    bm_l = calculate_bm_longitudinal(mesh, WATER_LEVEL)

    km_t, km_l = calculate_km(kb, bm_t, bm_l)

    cg = calculate_center_of_gravity(LOADING_ITEMS)
# 
    if cg is not None:
        equilibrium_difference = check_equilibrium(
            cg["total_mass"],
            displacement_mass
        )
    else:
        equilibrium_difference = None

    if cg is not None:
        keel_z = mesh.bounds[4]
        kg_above_keel = cg["KG"] - keel_z

        lcg_above_midships = cg["LCG"] - (mesh.bounds[0] + mesh.bounds[1]) / 2

        gm_t = calculate_gm(km_t, kg_above_keel)
        gm_l = calculate_gm(km_l, kg_above_keel)   # same formula, longitudinal
    else:
        kg_above_keel = None
        lcg_above_midships = None
        gm_t = None
        gm_l = None

    midships_x = (mesh.bounds[0] + mesh.bounds[1]) / 2
    lcf_abs = lcf + midships_x
    kn_curve = calculate_kn_curve(
        mesh,
        water_level_upright=WATER_LEVEL,
        lcf_abs=lcf_abs,
        heel_angles=list(range(0, 106, 5))
    )

    # Calculate GZ curve
    if kg_above_keel is not None:
        gz_curve = calculate_gz_curve(kn_curve, kg_above_keel)
    else:
        gz_curve = []

    # Calculate stability metrics
    if gz_curve:
        stability_metrics = calculate_stability_metrics(
            gz_curve,
            gm_t=gm_t
        )
    else:
        stability_metrics = None

    if gz_curve:
        plot_gz_curve(
            gz_curve,
            kn_curve=kn_curve,
            kg=kg_above_keel,
            gm_t=gm_t,
            title_extra=f"model = {model_path.split('/')[-1]}",
            save_path="plots/gz_curve.png",
            show=True,
        )


    section = mesh.slice(
        normal=(0, 0, 1),
        origin=(0, 0, WATER_LEVEL)
    )

    waterplane_surface = section.delaunay_2d()

    print("\n===== HYDROSTATICS ===========")
    print(f"Water level       : {WATER_LEVEL:.3f} m")
    print(f"Submerged volume  : {submerged_volume:.6f} m³")
    print(f"Displacement      : {displacement_mass / 1000.0:.6f} t")
    print(f"Waterplane area   : {waterplane_area:.6f} m²")
    print(f"KB                : {kb:.6f} m")
    print(f"LCB               : {lcb:.6f} m")
    print(f"TCB               : {tcb:.6f} m")
    print(f"LCF               : {lcf:.6f} m")
    print(f"BMt               : {bm_t:.6f} m")
    print(f"BMl               : {bm_l:.6f} m")
    print(f"KMt               : {km_t:.6f} m")
    print(f"KMl               : {km_l:.6f} m")
    print("==============================\n")

    print("\n===== LOADING CONDITION =====")
    if cg is not None:
        print(f"Items             : {len(LOADING_ITEMS)}")
        print(f"Total mass        : {cg['total_mass']:.6f} kg")
        print(f"LCG               : {lcg_above_midships:.6f} m")
        print(f"TCG               : {cg['TCG']:.6f} m")
        print(f"KG                : {kg_above_keel:.6f} m")
    else:
        print("(no loading condition defined)")
    print("=============================\n")

    print("\n===== STABILITY =====")
    if gm_t is not None:
        print(f"KMt               : {km_t:.6f} m")
        print(f"GMt               : {gm_t:.6f} m")
        print(f"KMl               : {km_l:.6f} m")
        print(f"GMl               : {gm_l:.6f} m")
    else:
        print("(cannot compute — missing loading condition)")
    print("=====================\n")

    #================kn curve summary========================

    # print("\n===== KN CURVE SUMMARY =====")
    # print(f"{'heel':>6}  {'KN':>12}  {'WL':>12}")
    # print("-" * 34)
    # for r in kn_curve:
    #     kn_str = f"{r['KN']:.6f}" if r["KN"] is not None else "None"
    #     print(f"{r['heel_deg']:>6}  {kn_str:>12}  {r['water_level']:>12.6f}")
    # print("============================\n")

    # -----------------------------
    # CREATE WATERPLANE
    # -----------------------------

    waterplane = pv.Plane(
        center=(
            mesh.center[0],
            mesh.center[1],
            WATER_LEVEL
        ),
        direction=(0, 0, 1),
        i_size=length,
        j_size=breadth
    )

    # -----------------------------
    # CREATE VISUAL SUBMERGED PART
    # -----------------------------

    submerged = mesh.clip(
        normal=(0, 0, 1),
        origin=(0, 0, WATER_LEVEL)
    )

    # -----------------------------
    # DISPLAY
    # -----------------------------

    plotter = BackgroundPlotter()

    # Full hull
    plotter.add_mesh(
        mesh,
        show_edges=True,
        opacity=0.35
    )

    # Submerged portion
    # plotter.add_mesh(
    #     submerged,
    #     show_edges=True,
    #     opacity=0.8
    # )

        # Submerged portion
    if submerged.n_points > 0:
        plotter.add_mesh(
            submerged,
            show_edges=True,
            opacity=0.8
        )
    else:
        print("\n[viewer] Submerged clip is empty — skipping display.\n")

    # Water surface
    plotter.add_mesh(
        waterplane,
        opacity=0.35
    )

    plotter.add_mesh(
        section,
        color="red", #for easy visualization of the waterplane intersection
        line_width=4
    )
    plotter.add_mesh(
        waterplane_surface,
        color="blue", #for easy visualization of the waterplane surface
        show_edges=True,
        opacity=0.8
    )

    plotter.add_axes()
    plotter.show_grid()

    plotter.set_background("white")

    return plotter
