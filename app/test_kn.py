"""
STHIRA — KN curve with constant-displacement solver.

Computes KN at each heel angle, adjusting the water level so
that the submerged volume stays constant (= upright displacement).

Run with:  python app/test_kn.py
"""

import pyvista as pv
import numpy as np

from geometry import calculate_volume_centroid


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

MODEL_PATH = "models/cruise_ship.stl"   # change to ship when ready
WATER_LEVEL_UPRIGHT = 0.05                    # 1.5 for box, 0.05 for ship
LCF_ABS = 0.011082                                # 0.0 for box, 0.011082 for ship
KEEL_Z = 0.0

HEEL_ANGLES = [0, 5, 10, 20, 30]


# --------------------------------------------------
# ROTATION HELPERS
# --------------------------------------------------

def rotate_about(mesh, angle_deg, pivot):
    """
    Rotate mesh about X axis by angle_deg, pivoting about `pivot`.
    """
    pivot = np.array(pivot, dtype=float)
    translated = mesh.translate(-pivot, inplace=False)
    rotated = translated.rotate_x(angle_deg, inplace=False)
    return rotated.translate(pivot, inplace=False)


def rotation_matrix_x(angle_rad):
    """Standard rotation about X axis."""
    c = np.cos(angle_rad)
    s = np.sin(angle_rad)
    return np.array([
        [1, 0,  0],
        [0, c, -s],
        [0, s,  c],
    ])


# --------------------------------------------------
# SUBMERGED SOLID AND VOLUME
# --------------------------------------------------

def get_submerged(mesh, heel_deg, water_level, pivot):
    """
    Rotate hull about pivot, clip at water_level, return submerged solid.
    """
    rotated = rotate_about(mesh, heel_deg, pivot)

    submerged = rotated.clip_closed_surface(
        normal=(0, 0, -1),
        origin=(0, 0, water_level)
    )

    if submerged.n_points == 0:
        return None

    return submerged


def get_volume(mesh, heel_deg, water_level, pivot):
    submerged = get_submerged(mesh, heel_deg, water_level, pivot)
    if submerged is None:
        return 0.0
    return abs(submerged.volume)


# --------------------------------------------------
# SOLVER: FIND WATER LEVEL FOR TARGET VOLUME
# --------------------------------------------------

def find_water_level(mesh, heel_deg, pivot, target_volume,
                     z_min, z_max,
                     rel_tolerance=1e-6, max_iter=80):
    """
    Bisection on water_level until volume == target_volume.

    Uses a *relative* tolerance so it works for both
    box-scale (60 m³) and ship-scale (0.0077 m³) targets.

    Returns (water_level, converged_flag).
    """

    low = z_min
    high = z_max

    abs_tol = rel_tolerance * target_volume

    for _ in range(max_iter):
        mid = (low + high) / 2.0
        vol = get_volume(mesh, heel_deg, mid, pivot)

        if abs(vol - target_volume) < abs_tol:
            return mid, True

        if vol < target_volume:
            low = mid
        else:
            high = mid

    return (low + high) / 2.0, False


# --------------------------------------------------
# KN FROM SUBMERGED SOLID
# --------------------------------------------------

def kn_from_submerged(submerged, heel_deg, pivot):
    """
    Un-rotate CB back to the ship's frame and extract KN.
    """

    cb_global = calculate_volume_centroid(submerged)

    # Translate relative to pivot, un-rotate, translate back
    cb_rel = cb_global - np.array(pivot)
    R_inv = rotation_matrix_x(np.radians(-heel_deg))
    cb_ship = R_inv @ cb_rel + np.array(pivot)

    kn = abs(cb_ship[1])

    return kn, cb_global, cb_ship


# --------------------------------------------------
# MAIN TEST
# --------------------------------------------------

if __name__ == "__main__":

    mesh = pv.read(MODEL_PATH).triangulate()

    z_min = mesh.bounds[4]
    z_max = mesh.bounds[5]

    # Upright pivot: fixed at the upright water level,
    # at the LCF, on the centerline.
    pivot = (LCF_ABS, 0.0, WATER_LEVEL_UPRIGHT)

    # Upright case: compute target volume directly
    submerged_upright = get_submerged(
        mesh, 0.0, WATER_LEVEL_UPRIGHT, pivot
    )

    if submerged_upright is None:
        print("\n[ERROR] Upright submerged solid is empty.")
        print("Check WATER_LEVEL_UPRIGHT.")
        raise SystemExit(1)

    target_volume = abs(submerged_upright.volume)

    print("\n===== KN CURVE TEST =====")
    print(f"Model          : {MODEL_PATH}")
    print(f"Upright WL     : {WATER_LEVEL_UPRIGHT:.6f} m")
    print(f"Target volume  : {target_volume:.10f} m³")
    print(f"Pivot          : ({pivot[0]:.6f}, {pivot[1]:.6f}, {pivot[2]:.6f})")
    print()
    print(f"{'heel':>6}  {'WL':>12}  {'volume':>14}  {'CB_y_ship':>12}  {'KN':>12}  {'conv':>5}")
    print("-" * 72)

    for heel in HEEL_ANGLES:

        wl, converged = find_water_level(
            mesh, heel, pivot, target_volume, z_min, z_max
        )

        submerged = get_submerged(mesh, heel, wl, pivot)

        if submerged is None:
            print(f"{heel:>6}  [empty submerged solid]")
            continue

        volume = abs(submerged.volume)
        kn, cb_global, cb_ship = kn_from_submerged(submerged, heel, pivot)

        print(
            f"{heel:>6}  {wl:>12.6f}  {volume:>14.10f}  "
            f"{cb_ship[1]:>12.6f}  {kn:>12.6f}  {str(converged):>5}"
        )

    print("========================\n")