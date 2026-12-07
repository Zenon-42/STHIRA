"""
STHIRA — loading model.

Mass items → total mass → center of gravity → KG / LCG / TCG → GM.

This module is intentionally free of hull geometry. It takes only
a list of mass items and produces mass properties. This keeps
loading independent of the STL and lets us validate it against
hand-computed answers without any mesh involved.
"""


def calculate_center_of_gravity(items, verbose=False):
    """
    Compute the combined center of gravity from a list of mass items.

    Parameters
    ----------
    items : list of dict
        Each item must have:
            "name"     : str
            "mass"     : float, kg
            "position" : (x, y, z) in meters, model coordinates
    verbose : bool
        If True, print the CG diagnostic block.

    Returns
    -------
    dict with keys:
        "total_mass" : float, kg
        "LCG"        : float, m (x of CG, raw model coordinate)
        "TCG"        : float, m (y of CG, raw model coordinate)
        "KG"         : float, m (z of CG, raw model coordinate)
    or None if the input is invalid.
    """

    if not items:
        if verbose:
            print("\n[CG] No mass items provided.\n")
        return None

    total_mass = sum(item["mass"] for item in items)

    if total_mass <= 0:
        if verbose:
            print("\n[CG] Total mass is zero or negative.\n")
        return None

    sum_mx = sum(item["mass"] * item["position"][0] for item in items)
    sum_my = sum(item["mass"] * item["position"][1] for item in items)
    sum_mz = sum(item["mass"] * item["position"][2] for item in items)

    cg_x = sum_mx / total_mass
    cg_y = sum_my / total_mass
    cg_z = sum_mz / total_mass

    if verbose:
        print("\n===== CENTER OF GRAVITY =====")
        print(f"Items             : {len(items)}")
        print(f"Total mass        : {total_mass:.6f} kg")
        print(f"CG X              : {cg_x:.6f} m")
        print(f"CG Y              : {cg_y:.6f} m")
        print(f"CG Z              : {cg_z:.6f} m")
        print("==============================\n")

    return {
        "total_mass": total_mass,
        "LCG": cg_x,
        "TCG": cg_y,
        "KG":  cg_z,
    }


def check_equilibrium(total_mass, displacement_mass, tolerance=0.001,
                      verbose=False):
    """
    Compare total loading mass with displaced water mass.

    If they are approximately equal, the loading condition
    matches the current displacement.
    """

    if total_mass is None or displacement_mass is None:
        if verbose:
            print("\n[Equilibrium] Missing mass information.\n")
        return None

    difference = displacement_mass - total_mass

    if verbose:
        print("\n===== EQUILIBRIUM CHECK =====")
        print(f"Loading mass      : {total_mass:.6f} kg")
        print(f"Displaced mass    : {displacement_mass:.6f} kg")
        print(f"Difference        : {difference:.6f} kg")

        if abs(difference) <= tolerance:
            print("Status            : EQUILIBRIUM")
        elif difference > 0:
            print("Status            : DISPLACEMENT > LOADING MASS")
        else:
            print("Status            : LOADING MASS > DISPLACEMENT")

        print("============================\n")

    return difference