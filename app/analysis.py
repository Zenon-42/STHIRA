"""
STHIRA — analysis orchestrator.

Three functions:
    compute_kn_only      — the slow hull-only KN sweep (cacheable)
    assemble_analysis    — everything else, given a KN curve
    run_analysis         — convenience wrapper (compute + assemble)

Splitting these lets the GUI compute KN once and reuse it across
loading-condition edits. KN depends only on the hull and water
level, not on the loading items.

All functions accept a `verbose` flag. When False (default),
the underlying calculation functions are silent. Set True to
see the full diagnostic output.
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

def compute_kn_only(mesh_path, water_level, heel_angles=None,
                     verbose=False):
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

    lcf = calculate_lcf(mesh, water_level, verbose=verbose)
    midships_x = (mesh.bounds[0] + mesh.bounds[1]) / 2
    lcf_abs = (lcf + midships_x) if lcf is not None else 0.0

    kn_curve = calculate_kn_curve(
        mesh,
        water_level_upright=water_level,
        lcf_abs=lcf_abs,
        heel_angles=heel_angles,
        verbose=verbose,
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
    verbose=False,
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
    volume = calculate_submerged_volume(mesh, water_level, verbose=verbose)
    _, displaced_mass = calculate_displacement(
        mesh, water_level, water_density=water_density, verbose=verbose
    )
    waterplane_area = calculate_waterplane_area(
        mesh, water_level, verbose=verbose
    )

    kb = calculate_kb(mesh, water_level, verbose=verbose)
    lcb = calculate_lcb(mesh, water_level, verbose=verbose)
    tcb = calculate_tcb(mesh, water_level, verbose=verbose)
    lcf = calculate_lcf(mesh, water_level, verbose=verbose)

    bm_t = calculate_bm_transverse(mesh, water_level, verbose=verbose)
    bm_l = calculate_bm_longitudinal(mesh, water_level, verbose=verbose)
    km_t, km_l = calculate_km(kb, bm_t, bm_l, verbose=verbose)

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
    cg = calculate_center_of_gravity(loading_items, verbose=verbose)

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

        eq_diff = check_equilibrium(
            cg["total_mass"], displaced_mass, verbose=verbose
        )
        equilibrium = {
            "loading_mass": cg["total_mass"],
            "displaced_mass": displaced_mass,
            "difference": eq_diff,
        }

        gm_t = calculate_gm(km_t, kg_above_keel, verbose=verbose)
        gm_l = calculate_gm(km_l, kg_above_keel, verbose=verbose)

    stability = {
        "GMt": gm_t,
        "GMl": gm_l,
    }

    # ---- GZ curve (fast: just arithmetic on KN) ----
    if kg_above_keel is not None:
        gz_curve = calculate_gz_curve(
            kn_curve, kg_above_keel, verbose=verbose
        )
    else:
        gz_curve = []

    # ---- Stability metrics ----
    if gz_curve:
        metrics = calculate_stability_metrics(
            gz_curve, gm_t=gm_t, verbose=verbose
        )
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
    verbose=False,
):
    """
    Full pipeline: compute KN, then assemble everything else.

    If you're going to call this multiple times with the same
    hull and water level (e.g., from a GUI that lets the user
    edit the loading), prefer calling compute_kn_only() once
    and then assemble_analysis() for each edit.
    """

    kn_curve = compute_kn_only(
        mesh_path, water_level, heel_angles, verbose=verbose
    )

    return assemble_analysis(
        mesh_path,
        water_level,
        loading_items,
        kn_curve,
        water_density=water_density,
        verbose=verbose,
    )