import numpy as np
from geometry import calculate_volume_centroid
"""
STHIRA — stability.

Consumes KM (hydrostatics) and KG (loading) to produce stability
quantities. Starts with GM_t and GM_l. Will later grow KN and GZ.
"""


def calculate_gm(km, kg):
    """
    Calculate GM: metacentric height.

    GM = KM - KG

    Works for both transverse and longitudinal, depending on
    whether KM is KMt or KMl.

    Parameters
    ----------
    km : float
        Metacentric height (KB + BM), above keel.
    kg : float
        Vertical center of gravity, above keel.

    Returns
    -------
    gm : float, or None if inputs are invalid.
    """

    if km is None or kg is None:
        print("\n[GM] Cannot calculate GM because KM or KG is missing.\n")
        return None

    gm = km - kg

    print("\n===== GM (INITIAL STABILITY) =====")
    print(f"KM   : {km:.6f} m")
    print(f"KG   : {kg:.6f} m")
    print(f"GM   : {gm:.6f} m")
    if gm > 0:
        print("Status: STABLE (positive GM)")
    elif gm == 0:
        print("Status: NEUTRAL (GM = 0)")
    else:
        print("Status: UNSTABLE (negative GM)")
    print("==================================\n")

    return gm

def _rotate_about(mesh, angle_deg, pivot):
    """Rotate mesh about X axis by angle_deg, pivoting about `pivot`."""
    pivot = np.array(pivot, dtype=float)
    translated = mesh.translate(-pivot, inplace=False)
    rotated = translated.rotate_x(angle_deg, inplace=False)
    return rotated.translate(pivot, inplace=False)


def _rotation_matrix_x(angle_rad):
    """Rotation matrix about X axis."""
    c = np.cos(angle_rad)
    s = np.sin(angle_rad)
    return np.array([
        [1, 0,  0],
        [0, c, -s],
        [0, s,  c],
    ])


# def calculate_kn_curve(mesh, water_level_upright, lcf_abs, heel_angles):
#     """
#     Compute KN at a list of heel angles, maintaining constant
#     displacement (submerged volume) at every angle via bisection
#     on the water level.

#     Parameters
#     ----------
#     mesh : pyvista.PolyData
#         Hull surface (triangulated internally).
#     water_level_upright : float
#         The upright water level (draft reference).
#     lcf_abs : float
#         Longitudinal center of flotation, absolute X (model frame).
#         This is the X-coordinate of the heeling pivot.
#     heel_angles : list of float
#         Heel angles in degrees.

#     Returns
#     -------
#     list of dict, one per heel angle, with keys:
#         heel_deg : float
#         water_level : float
#         volume : float
#         KN : float
#         converged : bool
#     """

#     from geometry import calculate_volume_centroid

#     mesh = mesh.triangulate()

#     z_min = mesh.bounds[4]
#     z_max = mesh.bounds[5]

#     pivot = (lcf_abs, 0.0, water_level_upright)

#     # ---- Get target displacement from upright condition ----
#     rotated_up = _rotate_about(mesh, 0.0, pivot)
#     submerged_up = rotated_up.clip_closed_surface(
#         normal=(0, 0, -1),
#         origin=(0, 0, water_level_upright)
#     )

#     if submerged_up.n_points == 0:
#         print("\n[KN] Upright submerged solid is empty.\n")
#         return []

#     target_volume = abs(submerged_up.volume)

#     results = []

#     for heel in heel_angles:

#         # ---- Solve for water level that preserves volume ----
#         low = z_min
#         high = z_max
#         abs_tol = 1e-6 * target_volume
#         wl = water_level_upright
#         converged = False

#         for _ in range(80):
#             mid = (low + high) / 2.0
#             rot = _rotate_about(mesh, heel, pivot)
#             sub = rot.clip_closed_surface(
#                 normal=(0, 0, -1),
#                 origin=(0, 0, mid)
#             )
#             vol = abs(sub.volume) if sub.n_points > 0 else 0.0

#             if abs(vol - target_volume) < abs_tol:
#                 wl = mid
#                 converged = True
#                 break

#             if vol < target_volume:
#                 low = mid
#             else:
#                 high = mid

#         if not converged:
#             wl = (low + high) / 2.0

#         # ---- Final submerged solid at converged WL ----
#         rot = _rotate_about(mesh, heel, pivot)
#         sub = rot.clip_closed_surface(
#             normal=(0, 0, -1),
#             origin=(0, 0, wl)
#         )

#         if sub.n_points == 0:
#             results.append({
#                 "heel_deg": heel,
#                 "water_level": wl,
#                 "volume": 0.0,
#                 "KN": None,
#                 "converged": False,
#             })
#             continue

#         volume = abs(sub.volume)
#         cb_global = calculate_volume_centroid(sub)

#         # Un-rotate CB back to the ship frame
#         cb_rel = cb_global - np.array(pivot)
#         R_inv = _rotation_matrix_x(np.radians(-heel))
#         cb_ship = R_inv @ cb_rel + np.array(pivot)

#         kn = abs(cb_ship[1])

#         results.append({
#             "heel_deg": heel,
#             "water_level": wl,
#             "volume": volume,
#             "KN": kn,
#             "converged": converged,
#         })

#     # ---- Print summary ----
#     print("\n===== KN CURVE =====")
#     print(f"{'heel':>6}  {'WL':>12}  {'volume':>14}  {'KN':>12}  {'conv':>5}")
#     print("-" * 56)
#     for r in results:
#         kn_str = f"{r['KN']:.6f}" if r["KN"] is not None else "None"
#         print(
#             f"{r['heel_deg']:>6}  {r['water_level']:>12.6f}  "
#             f"{r['volume']:>14.10f}  {kn_str:>12}  {str(r['converged']):>5}"
#         )
#     print("====================\n")

#     return results

def calculate_kn_curve(mesh, water_level_upright, lcf_abs, heel_angles):
    """
    Compute KN at a list of heel angles, maintaining constant
    displacement (submerged volume) at every angle via bisection
    on the water level.

    KN is the perpendicular distance from the keel reference K
    to the line of action of buoyancy, measured in the ship's
    transverse plane:

        KN(φ) = |CB_y|·cos(φ) + (CB_z − keel_z)·sin(φ)

    where CB_y and CB_z are the ship-frame coordinates of the
    center of buoyancy.

    Parameters
    ----------
    mesh : pyvista.PolyData
        Hull surface (triangulated internally).
    water_level_upright : float
        The upright water level (draft reference).
    lcf_abs : float
        Longitudinal center of flotation, absolute X (model frame).
    heel_angles : list of float
        Heel angles in degrees.

    Returns
    -------
    list of dict, one per heel angle, with keys:
        heel_deg, water_level, volume, KN, converged
    """

    from geometry import calculate_volume_centroid

    mesh = mesh.triangulate()

    z_min = mesh.bounds[4]
    z_max = mesh.bounds[5]
    keel_z = mesh.bounds[4]

    pivot = (lcf_abs, 0.0, water_level_upright)

    # ---- Target volume from upright condition ----
    rotated_up = _rotate_about(mesh, 0.0, pivot)
    submerged_up = rotated_up.clip_closed_surface(
        normal=(0, 0, -1),
        origin=(0, 0, water_level_upright)
    )

    if submerged_up.n_points == 0:
        print("\n[KN] Upright submerged solid is empty.\n")
        return []

    target_volume = abs(submerged_up.volume)

    results = []

    for heel in heel_angles:

        # ---- Bisection on water level ----
        low = z_min
        high = z_max
        abs_tol = 1e-6 * target_volume
        wl = water_level_upright
        converged = False

        for _ in range(80):
            mid = (low + high) / 2.0
            rot = _rotate_about(mesh, heel, pivot)
            sub = rot.clip_closed_surface(
                normal=(0, 0, -1),
                origin=(0, 0, mid)
            )
            vol = abs(sub.volume) if sub.n_points > 0 else 0.0

            if abs(vol - target_volume) < abs_tol:
                wl = mid
                converged = True
                break

            if vol < target_volume:
                low = mid
            else:
                high = mid

        if not converged:
            wl = (low + high) / 2.0

        # ---- Final submerged solid at converged WL ----
        rot = _rotate_about(mesh, heel, pivot)
        sub = rot.clip_closed_surface(
            normal=(0, 0, -1),
            origin=(0, 0, wl)
        )

        if sub.n_points == 0:
            results.append({
                "heel_deg": heel,
                "water_level": wl,
                "volume": 0.0,
                "KN": None,
                "converged": False,
            })
            continue

        volume = abs(sub.volume)
        cb_global = calculate_volume_centroid(sub)

        # Un-rotate CB back to the ship's frame
        cb_rel = cb_global - np.array(pivot)
        R_inv = _rotation_matrix_x(np.radians(-heel))
        cb_ship = R_inv @ cb_rel + np.array(pivot)

        cb_y = abs(cb_ship[1])
        cb_z_above_keel = cb_ship[2] - keel_z

        # Corrected KN formula
        phi_rad = np.radians(heel)
        kn = cb_y * np.cos(phi_rad) + cb_z_above_keel * np.sin(phi_rad)

        results.append({
            "heel_deg": heel,
            "water_level": wl,
            "volume": volume,
            "KN": kn,
            "converged": converged,
        })

    # ---- Print summary ----
    print("\n===== KN CURVE =====")
    print(f"{'heel':>6}  {'WL':>12}  {'volume':>14}  {'KN':>12}  {'conv':>5}")
    print("-" * 56)
    for r in results:
        kn_str = f"{r['KN']:.6f}" if r["KN"] is not None else "None"
        print(
            f"{r['heel_deg']:>6}  {r['water_level']:>12.6f}  "
            f"{r['volume']:>14.10f}  {kn_str:>12}  {str(r['converged']):>5}"
        )
    print("====================\n")

    return results

def calculate_gz_curve(kn_curve, kg_above_keel):
    """
    GZ(φ) = KN(φ) − KG·sin(φ)

    Parameters
    ----------
    kn_curve : list of dict
        Output of calculate_kn_curve. Each entry must have
        'heel_deg' and 'KN'.
    kg_above_keel : float
        Vertical center of gravity, above keel.

    Returns
    -------
    list of dict, each with 'heel_deg', 'KN', 'GZ'.
    """

    if kg_above_keel is None:
        print("\n[GZ] Cannot compute GZ — KG is missing.\n")
        return []

    results = []

    for r in kn_curve:
        if r["KN"] is None:
            results.append({
                "heel_deg": r["heel_deg"],
                "KN": None,
                "GZ": None,
            })
            continue

        phi = np.radians(r["heel_deg"])
        gz = r["KN"] - kg_above_keel * np.sin(phi)

        results.append({
            "heel_deg": r["heel_deg"],
            "KN": r["KN"],
            "GZ": gz,
        })

    print("\n===== GZ CURVE =====")
    print(f"KG : {kg_above_keel:.6f} m")
    print(f"{'heel':>6}  {'KN':>12}  {'KG·sin':>12}  {'GZ':>12}")
    print("-" * 48)
    for r in results:
        if r["GZ"] is None:
            print(f"{r['heel_deg']:>6}  {'None':>12}  {'None':>12}  {'None':>12}")
            continue
        phi = np.radians(r["heel_deg"])
        ksin = kg_above_keel * np.sin(phi)
        print(
            f"{r['heel_deg']:>6}  {r['KN']:>12.6f}  "
            f"{ksin:>12.6f}  {r['GZ']:>12.6f}"
        )
    print("====================\n")

    return results

def calculate_stability_metrics(gz_curve, gm_t=None):
    """
    Compute standard stability metrics from the GZ curve.

    Metrics:
        area_0_30        — area under GZ from 0° to 30°  [m·rad]
        area_0_40        — area under GZ from 0° to 40°  [m·rad]
        area_30_40       — area under GZ from 30° to 40° [m·rad]
        gz_at_30         — GZ at 30° heel [m]
        peak_gz          — maximum GZ value [m]
        peak_gz_angle    — heel angle at which GZ is maximum [deg]
        avs_angle        — angle of vanishing stability [deg], or None
        gm_t             — initial metacentric height [m] (passed in)

    Integration uses the trapezoidal rule on the supplied GZ curve.
    Angles in the curve are assumed to be in degrees.

    Note: IMO IS Code 2008 thresholds are for full-scale vessels
    and are NOT applied here. This function reports raw metrics.

    Parameters
    ----------
    gz_curve : list of dict
        Output of calculate_gz_curve. Each entry must have
        'heel_deg' and 'GZ'.
    gm_t : float or None
        Initial metacentric height. If None, not reported.

    Returns
    -------
    dict with the metric names above, or None if the curve is empty.
    """

    if not gz_curve:
        print("\n[Stability Metrics] Empty GZ curve.\n")
        return None

    # Filter to entries with a valid GZ
    valid = [r for r in gz_curve if r["GZ"] is not None]

    if len(valid) < 2:
        print("\n[Stability Metrics] Not enough valid GZ points.\n")
        return None

    # ---- Areas via trapezoidal rule (in degrees → rad) ----
    def trap_area(entries, low, high):
        """Area under GZ between low and high degrees (inclusive)."""
        pts = [
            (r["heel_deg"], r["GZ"])
            for r in entries
            if low <= r["heel_deg"] <= high
        ]
        if len(pts) < 2:
            return 0.0
        area = 0.0
        for i in range(len(pts) - 1):
            h1, g1 = pts[i]
            h2, g2 = pts[i + 1]
            dh = np.radians(h2 - h1)
            area += 0.5 * (g1 + g2) * dh
        return area

    area_0_30 = trap_area(valid, 0, 30)
    area_0_40 = trap_area(valid, 0, 40)
    area_30_40 = trap_area(valid, 30, 40)

    # ---- GZ at 30° (interpolate if not exactly present) ----
    gz_at_30 = None
    for i in range(len(valid) - 1):
        h1 = valid[i]["heel_deg"]
        h2 = valid[i + 1]["heel_deg"]
        if h1 <= 30 <= h2:
            if h1 == 30:
                gz_at_30 = valid[i]["GZ"]
            elif h2 == 30:
                gz_at_30 = valid[i + 1]["GZ"]
            else:
                # Linear interpolation
                t = (30 - h1) / (h2 - h1)
                gz_at_30 = valid[i]["GZ"] + t * (valid[i + 1]["GZ"] - valid[i]["GZ"])
            break

    # ---- Peak GZ ----
    peak = max(valid, key=lambda r: r["GZ"])
    peak_gz = peak["GZ"]
    peak_gz_angle = peak["heel_deg"]

    # ---- Angle of Vanishing Stability (AVS) ----
    # First downward crossing of GZ = 0 after the peak.
    avs_angle = None
    for i in range(len(valid) - 1):
        r1 = valid[i]
        r2 = valid[i + 1]
        if r1["heel_deg"] >= peak_gz_angle and r1["GZ"] > 0 and r2["GZ"] <= 0:
            # Linear interpolation for exact crossing
            h1, g1 = r1["heel_deg"], r1["GZ"]
            h2, g2 = r2["heel_deg"], r2["GZ"]
            t = g1 / (g1 - g2)
            avs_angle = h1 + t * (h2 - h1)
            break

    # ---- Print ----
    print("\n===== STABILITY METRICS =====")
    print(f"Initial GMt             : {gm_t:.6f} m" if gm_t is not None else "Initial GMt             : (not provided)")
    print(f"Area 0° → 30°           : {area_0_30:.6f} m·rad")
    print(f"Area 0° → 40°           : {area_0_40:.6f} m·rad")
    print(f"Area 30° → 40°          : {area_30_40:.6f} m·rad")
    print(f"GZ at 30°               : {gz_at_30:.6f} m" if gz_at_30 is not None else "GZ at 30°               : (not available)")
    print(f"Peak GZ                 : {peak_gz:.6f} m")
    print(f"Peak GZ at heel angle   : {peak_gz_angle:.1f}°")
    print(f"Angle of vanishing stab.: {avs_angle:.1f}°" if avs_angle is not None else "Angle of vanishing stab.: (not reached within supplied range)")
    print("=============================\n")

    return {
        "area_0_30": area_0_30,
        "area_0_40": area_0_40,
        "area_30_40": area_30_40,
        "gz_at_30": gz_at_30,
        "peak_gz": peak_gz,
        "peak_gz_angle": peak_gz_angle,
        "avs_angle": avs_angle,
        "gm_t": gm_t,
    }
