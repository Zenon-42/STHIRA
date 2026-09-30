# """
# STHIRA — analysis orchestrator.

# One function, one result dict. Runs the complete hydrostatics
# and stability analysis for a hull and returns everything a
# consumer (GUI, script, report generator) needs.

# No display logic. No plotting. Prints may still appear from
# the underlying calculation functions — that's a known
# limitation being deferred.
# """

# import pyvista as pv

# from geometry import (
#     calculate_submerged_volume,
#     calculate_waterplane_area,
#     calculate_kb,
#     calculate_lcb,
#     calculate_tcb,
#     calculate_lcf,
#     calculate_bm_transverse,
#     calculate_bm_longitudinal,
#     calculate_km,
#     calculate_displacement,
# )
# from loading import calculate_center_of_gravity, check_equilibrium
# from stability import (
#     calculate_gm,
#     calculate_kn_curve,
#     calculate_gz_curve,
#     calculate_stability_metrics,
# )


# def run_analysis(
#     mesh_path,
#     water_level,
#     loading_items,
#     water_density=1025.0,
#     heel_angles=None,
# ):
#     """
#     Run the full STHIRA analysis for a hull.

#     Parameters
#     ----------
#     mesh_path : str
#         Path to the STL file.
#     water_level : float
#         Z-coordinate of the waterplane (upright condition).
#     loading_items : list of dict
#         Mass items, each with 'name', 'mass', 'position'.
#     water_density : float
#         kg/m³ (1025 salt water, 1000 fresh water).
#     heel_angles : list of float, optional
#         Heel angles for the KN/GZ sweep. If None, uses
#         0°–105° in 5° steps.

#     Returns
#     -------
#     dict with keys:
#         model_info   — path, n_points, n_cells, bounds, dimensions
#         hydrostatics — volume, displacement, KB, LCB, TCB, LCF,
#                        BMt, BMl, KMt, KMl, waterplane_area
#         loading      — total_mass, KG, LCG, TCG, items
#         equilibrium  — loading_mass, displaced_mass, difference
#         stability    — GMt, GMl
#         kn_curve     — list of dicts
#         gz_curve     — list of dicts
#         metrics      — areas, peak GZ, AVS, etc.
#     """

#     if heel_angles is None:
#         heel_angles = list(range(0, 106, 5))

#     # ---- Load mesh ----
#     mesh = pv.read(mesh_path)

#     # ---- Model info ----
#     x_range = mesh.bounds[0], mesh.bounds[1]
#     y_range = mesh.bounds[2], mesh.bounds[3]
#     z_range = mesh.bounds[4], mesh.bounds[5]

#     model_info = {
#         "path": mesh_path,
#         "n_points": mesh.n_points,
#         "n_cells": mesh.n_cells,
#         "watertight": mesh.is_manifold,
#         "x_range": x_range,
#         "y_range": y_range,
#         "z_range": z_range,
#         "length": x_range[1] - x_range[0],
#         "breadth": y_range[1] - y_range[0],
#         "height": z_range[1] - z_range[0],
#         "center": tuple(mesh.center),
#         "midships_x": (x_range[0] + x_range[1]) / 2,
#         "keel_z": z_range[0],
#     }

#     # ---- Hydrostatics ----
#     volume = calculate_submerged_volume(mesh, water_level)
#     _, displaced_mass = calculate_displacement(
#         mesh, water_level, water_density=water_density
#     )
#     waterplane_area = calculate_waterplane_area(mesh, water_level)

#     kb = calculate_kb(mesh, water_level)
#     lcb = calculate_lcb(mesh, water_level)
#     tcb = calculate_tcb(mesh, water_level)
#     lcf = calculate_lcf(mesh, water_level)

#     bm_t = calculate_bm_transverse(mesh, water_level)
#     bm_l = calculate_bm_longitudinal(mesh, water_level)
#     km_t, km_l = calculate_km(kb, bm_t, bm_l)

#     hydrostatics = {
#         "water_level": water_level,
#         "volume": volume,
#         "displaced_mass": displaced_mass,
#         "displaced_tonnes": displaced_mass / 1000.0,
#         "waterplane_area": waterplane_area,
#         "KB": kb,
#         "LCB": lcb,
#         "TCB": tcb,
#         "LCF": lcf,
#         "BMt": bm_t,
#         "BMl": bm_l,
#         "KMt": km_t,
#         "KMl": km_l,
#     }

#     # ---- Loading model ----
#     cg = calculate_center_of_gravity(loading_items)

#     if cg is None:
#         loading = None
#         equilibrium = None
#         kg_above_keel = None
#         gm_t = None
#         gm_l = None
#     else:
#         kg_above_keel = cg["KG"] - model_info["keel_z"]
#         lcg_above_midships = cg["LCG"] - model_info["midships_x"]

#         loading = {
#             "items": loading_items,
#             "total_mass": cg["total_mass"],
#             "KG": kg_above_keel,
#             "LCG": lcg_above_midships,
#             "TCG": cg["TCG"],
#         }

#         eq_diff = check_equilibrium(cg["total_mass"], displaced_mass)
#         equilibrium = {
#             "loading_mass": cg["total_mass"],
#             "displaced_mass": displaced_mass,
#             "difference": eq_diff,
#         }

#         gm_t = calculate_gm(km_t, kg_above_keel)
#         gm_l = calculate_gm(km_l, kg_above_keel)

#     stability = {
#         "GMt": gm_t,
#         "GMl": gm_l,
#     }

#     # ---- KN curve ----
#     # lcf_abs = LCF relative to midships + midships offset
#     lcf_abs = None
#     if lcf is not None:
#         lcf_abs = lcf + model_info["midships_x"]

#     kn_curve = calculate_kn_curve(
#         mesh,
#         water_level_upright=water_level,
#         lcf_abs=lcf_abs if lcf_abs is not None else 0.0,
#         heel_angles=heel_angles,
#     )

#     # ---- GZ curve ----
#     if kg_above_keel is not None:
#         gz_curve = calculate_gz_curve(kn_curve, kg_above_keel)
#     else:
#         gz_curve = []

#     # ---- Stability metrics ----
#     if gz_curve:
#         metrics = calculate_stability_metrics(gz_curve, gm_t=gm_t)
#     else:
#         metrics = None

#     return {
#         "model_info": model_info,
#         "hydrostatics": hydrostatics,
#         "loading": loading,
#         "equilibrium": equilibrium,
#         "stability": stability,
#         "kn_curve": kn_curve,
#         "gz_curve": gz_curve,
#         "metrics": metrics,
#     }



"""
STHIRA — analysis orchestrator.

Three functions:
    compute_kn_only      — the slow hull-only KN sweep (cacheable)
    assemble_analysis    — everything else, given a KN curve
    run_analysis         — convenience wrapper (compute + assemble)

Splitting these lets the GUI compute KN once and reuse it across
loading-condition edits. KN depends only on the hull and water
level, not on the loading items.
"""

import pyvista as pv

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
    calculate_displacement,
)
from loading import calculate_center_of_gravity, check_equilibrium
from stability import (
    calculate_gm,
    calculate_kn_curve,
    calculate_gz_curve,
    calculate_stability_metrics,
)


# ------------------------------------------------------------------
# Hull-only KN sweep (cache this; doesn't depend on loading)
# ------------------------------------------------------------------

def compute_kn_only(mesh_path, water_level, heel_angles=None):
    """
    Compute the KN curve for a hull at a given water level.

    This is the slow part — 10+ heel angles, each requiring
    a bisection with ~80 clip operations. Does NOT depend on
    the loading condition, so it can be cached and reused.

    Returns
    -------
    list of dict — the KN curve (same format as before)
    """

    if heel_angles is None:
        heel_angles = list(range(0, 106, 5))

    mesh = pv.read(mesh_path)

    # LCF is needed for the pivot X coordinate
    lcf = calculate_lcf(mesh, water_level)
    midships_x = (mesh.bounds[0] + mesh.bounds[1]) / 2
    lcf_abs = (lcf + midships_x) if lcf is not None else 0.0

    kn_curve = calculate_kn_curve(
        mesh,
        water_level_upright=water_level,
        lcf_abs=lcf_abs,
        heel_angles=heel_angles,
    )

    return kn_curve


# ------------------------------------------------------------------
# Everything else, given a pre-computed KN curve
# ------------------------------------------------------------------

def assemble_analysis(
    mesh_path,
    water_level,
    loading_items,
    kn_curve,
    water_density=1025.0,
):
    """
    Compute hydrostatics + loading + GM + GZ + metrics.

    Takes a pre-computed KN curve as input (fast path). The KN
    curve itself is not recomputed here.

    Returns
    -------
    dict — the full analysis result (same shape as run_analysis)
    """

    # ---- Load mesh ----
    mesh = pv.read(mesh_path)

    # ---- Model info ----
    x_range = mesh.bounds[0], mesh.bounds[1]
    y_range = mesh.bounds[2], mesh.bounds[3]
    z_range = mesh.bounds[4], mesh.bounds[5]

    model_info = {
        "path": mesh_path,
        "n_points": mesh.n_points,
        "n_cells": mesh.n_cells,
        "watertight": mesh.is_manifold,
        "x_range": x_range,
        "y_range": y_range,
        "z_range": z_range,
        "length": x_range[1] - x_range[0],
        "breadth": y_range[1] - y_range[0],
        "height": z_range[1] - z_range[0],
        "center": tuple(mesh.center),
        "midships_x": (x_range[0] + x_range[1]) / 2,
        "keel_z": z_range[0],
    }

    # ---- Hydrostatics ----
    volume = calculate_submerged_volume(mesh, water_level)
    _, displaced_mass = calculate_displacement(
        mesh, water_level, water_density=water_density
    )
    waterplane_area = calculate_waterplane_area(mesh, water_level)

    kb = calculate_kb(mesh, water_level)
    lcb = calculate_lcb(mesh, water_level)
    tcb = calculate_tcb(mesh, water_level)
    lcf = calculate_lcf(mesh, water_level)

    bm_t = calculate_bm_transverse(mesh, water_level)
    bm_l = calculate_bm_longitudinal(mesh, water_level)
    km_t, km_l = calculate_km(kb, bm_t, bm_l)

    hydrostatics = {
        "water_level": water_level,
        "volume": volume,
        "displaced_mass": displaced_mass,
        "displaced_tonnes": displaced_mass / 1000.0,
        "waterplane_area": waterplane_area,
        "KB": kb,
        "LCB": lcb,
        "TCB": tcb,
        "LCF": lcf,
        "BMt": bm_t,
        "BMl": bm_l,
        "KMt": km_t,
        "KMl": km_l,
    }

    # ---- Loading model ----
    cg = calculate_center_of_gravity(loading_items)

    if cg is None:
        loading = None
        equilibrium = None
        kg_above_keel = None
        gm_t = None
        gm_l = None
    else:
        kg_above_keel = cg["KG"] - model_info["keel_z"]
        lcg_above_midships = cg["LCG"] - model_info["midships_x"]

        loading = {
            "items": loading_items,
            "total_mass": cg["total_mass"],
            "KG": kg_above_keel,
            "LCG": lcg_above_midships,
            "TCG": cg["TCG"],
        }

        eq_diff = check_equilibrium(cg["total_mass"], displaced_mass)
        equilibrium = {
            "loading_mass": cg["total_mass"],
            "displaced_mass": displaced_mass,
            "difference": eq_diff,
        }

        gm_t = calculate_gm(km_t, kg_above_keel)
        gm_l = calculate_gm(km_l, kg_above_keel)

    stability = {
        "GMt": gm_t,
        "GMl": gm_l,
    }

    # ---- GZ curve (fast: just arithmetic on KN) ----
    if kg_above_keel is not None:
        gz_curve = calculate_gz_curve(kn_curve, kg_above_keel)
    else:
        gz_curve = []

    # ---- Stability metrics ----
    if gz_curve:
        metrics = calculate_stability_metrics(gz_curve, gm_t=gm_t)
    else:
        metrics = None

    return {
        "model_info": model_info,
        "hydrostatics": hydrostatics,
        "loading": loading,
        "equilibrium": equilibrium,
        "stability": stability,
        "kn_curve": kn_curve,
        "gz_curve": gz_curve,
        "metrics": metrics,
    }


# ------------------------------------------------------------------
# Convenience wrapper (compute + assemble)
# ------------------------------------------------------------------

def run_analysis(
    mesh_path,
    water_level,
    loading_items,
    water_density=1025.0,
    heel_angles=None,
):
    """
    Full pipeline: compute KN, then assemble everything else.

    If you're going to call this multiple times with the same
    hull and water level (e.g., from a GUI that lets the user
    edit the loading), prefer calling compute_kn_only() once
    and then assemble_analysis() for each edit.
    """

    kn_curve = compute_kn_only(mesh_path, water_level, heel_angles)

    return assemble_analysis(
        mesh_path,
        water_level,
        loading_items,
        kn_curve,
        water_density=water_density,
    )