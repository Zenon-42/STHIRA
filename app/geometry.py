import pyvista as pv
import numpy as np

from shapely.geometry import LineString
from shapely.ops import polygonize


def calculate_submerged_volume(mesh, water_level):
    """
    Calculate the submerged volume below the waterplane.
    """

    mesh = mesh.triangulate()

    submerged = mesh.clip_closed_surface(
        normal=(0, 0, -1),
        origin=(0, 0, water_level)
    )

    print("\n===== SUBMERGED SOLID =====")
    print(f"Points   : {submerged.n_points}")
    print(f"Cells    : {submerged.n_cells}")
    print(f"Manifold : {submerged.is_manifold}")
    print(f"Volume   : {submerged.volume}")
    print("===========================\n")

    return abs(submerged.volume)


def calculate_waterplane_area(mesh, water_level):
    """
    Calculate waterplane area from the actual hull-waterline
    intersection.

    Uses shapely.polygonize, which assembles the intersection
    lines into closed polygons and sums their areas. Handles
    concave shapes, multiple disjoint waterplane regions, and
    self-intersecting boundaries correctly.
    """

    section = mesh.slice(
        normal=(0, 0, 1),
        origin=(0, 0, water_level)
    )

    if section.n_points == 0:
        print("\nWaterplane section is empty.\n")
        return 0.0

    lines = section.lines
    points = section.points

    line_strings = []

    i = 0

    while i < len(lines):

        n = lines[i]

        ids = lines[i + 1:i + 1 + n]

        coords = [
            (points[index][0], points[index][1])
            for index in ids
        ]

        line_strings.append(
            LineString(coords)
        )

        i += n + 1

    polygons = list(
        polygonize(line_strings)
    )

    area = sum(
        polygon.area
        for polygon in polygons
    )

    # ----- diagnostics / safety checks -----

    invalid_count = sum(
        1 for polygon in polygons
        if not polygon.is_valid
    )

    geom_types = sorted({
        polygon.geom_type
        for polygon in polygons
    })

    print("\n===== WATERPLANE =====")
    print(f"Slice points   : {section.n_points}")
    print(f"Slice lines    : {section.n_lines}")
    print(f"LineStrings    : {len(line_strings)}")
    print(f"Polygons       : {len(polygons)}")
    print(f"Geom types     : {geom_types}")
    print(f"Invalid polys  : {invalid_count}")
    print(f"Area           : {area:.6f} m²")
    print("======================\n")

    # ----- warnings for suspicious cases -----

    if len(polygons) == 0:
        print(
            "[warning] polygonize produced no polygons. "
            "The slice may not form a closed loop.\n"
        )

    if invalid_count > 0:
        print(
            f"[warning] {invalid_count} polygon(s) failed shapely's "
            "validity check. Area may be wrong.\n"
        )

    return area


def calculate_volume_centroid(mesh):
    """
    Calculate the volume centroid of a closed triangulated surface.
    """

    points = mesh.points
    faces = mesh.faces.reshape(-1, 4)[:, 1:4]

    volume = 0.0
    centroid = np.zeros(3)

    for face in faces:
        p1 = points[face[0]]
        p2 = points[face[1]]
        p3 = points[face[2]]

        tetra_volume = np.dot(
            p1,
            np.cross(p2, p3)
        ) / 6.0

        tetra_centroid = (
            p1 + p2 + p3
        ) / 4.0

        volume += tetra_volume
        centroid += tetra_volume * tetra_centroid

    centroid /= volume

    return centroid

def calculate_center_of_buoyancy(mesh, water_level):
    """
    Calculate the 3D center of buoyancy of the submerged volume.
    """

    mesh = mesh.triangulate()

    submerged = mesh.clip_closed_surface(
        normal=(0, 0, -1),
        origin=(0, 0, water_level)
    )

    if submerged.n_points == 0:
        print("\n[CB] Submerged solid is empty.\n")
        return None

    cb = calculate_volume_centroid(submerged)

    print("\n===== CENTER OF BUOYANCY =====")
    print(f"CB X : {cb[0]:.6f} m")
    print(f"CB Y : {cb[1]:.6f} m")
    print(f"CB Z : {cb[2]:.6f} m")
    print("==============================\n")

    return cb

def calculate_kb(mesh, water_level):
    """
    Calculate KB from the Z coordinate of the
    center of buoyancy.
    """

    cb = calculate_center_of_buoyancy(mesh, water_level)

    if cb is None:
        return None

    keel_z = mesh.bounds[4]
    draft = water_level - keel_z

    kb = cb[2] - keel_z

    print("\n===== KB (CENTER OF BUOYANCY) =====")
    print(f"Keel Z         : {keel_z:.6f} m")
    print(f"Water level    : {water_level:.6f} m")
    print(f"Draft T        : {draft:.6f} m")
    print(f"CB Z           : {cb[2]:.6f} m")
    print(f"KB             : {kb:.6f} m")
    print(f"T / 2          : {draft / 2:.6f} m")
    print(f"KB / T         : {kb / draft:.4f}")
    print("===================================\n")

    return kb

def calculate_lcb(mesh, water_level):
    """
    Calculate LCB from the X coordinate of the
    center of buoyancy.
    """

    cb = calculate_center_of_buoyancy(mesh, water_level)

    if cb is None:
        return None

    # Model midships
    midships_x = (mesh.bounds[0] + mesh.bounds[1]) / 2

    lcb = cb[0] - midships_x

    print("\n===== LCB =====")
    print(f"Midships X : {midships_x:.6f} m")
    print(f"CB X       : {cb[0]:.6f} m")
    print(f"LCB        : {lcb:.6f} m")
    print("==============\n")

    return lcb

def calculate_tcb(mesh, water_level):
    """
    Calculate TCB from the Y coordinate of the
    center of buoyancy.
    """

    cb = calculate_center_of_buoyancy(mesh, water_level)

    if cb is None:
        return None

    tcb = cb[1]

    print("\n===== TCB =====")
    print(f"CB Y  : {cb[1]:.6f} m")
    print(f"TCB   : {tcb:.6f} m")
    print("==============\n")

    return tcb

def calculate_lcf(mesh, water_level):
    """
    Calculate LCF: longitudinal center of flotation.

    LCF is the X coordinate of the area-weighted centroid
    of the waterplane polygons, measured from model midships.
    """

    section = mesh.slice(
        normal=(0, 0, 1),
        origin=(0, 0, water_level)
    )

    if section.n_points == 0:
        print("\n[LCF] Waterplane section is empty.\n")
        return None

    lines = section.lines
    points = section.points

    line_strings = []
    i = 0

    while i < len(lines):
        n = lines[i]
        ids = lines[i + 1:i + 1 + n]
        coords = [
            (points[index][0], points[index][1])
            for index in ids
        ]
        line_strings.append(LineString(coords))
        i += n + 1

    polygons = list(polygonize(line_strings))

    if len(polygons) == 0:
        print("\n[LCF] No waterplane polygon found.\n")
        return None

    total_area = sum(p.area for p in polygons)

    if total_area == 0:
        print("\n[LCF] Waterplane polygons have zero total area.\n")
        return None

    centroid_x = sum(p.area * p.centroid.x for p in polygons) / total_area

    midships_x = (mesh.bounds[0] + mesh.bounds[1]) / 2
    lcf = centroid_x - midships_x

    print("\n===== LCF =====")
    print(f"Polygons              : {len(polygons)}")
    print(f"Total area            : {total_area:.6f} m²")
    print(f"Waterplane centroid X : {centroid_x:.6f} m")
    print(f"Midships X            : {midships_x:.6f} m")
    print(f"LCF                   : {lcf:.6f} m")
    print("==============\n")

    return lcf

def calculate_bm_transverse(mesh, water_level):
    """
    Calculate BMt: transverse metacentric radius.

    BMt = I / V

    I is the second moment of the waterplane
    about the longitudinal axis passing through
    the waterplane centroid.
    """

    # -----------------------------
    # SUBMERGED VOLUME
    # -----------------------------

    mesh_tri = mesh.triangulate()

    submerged = mesh_tri.clip_closed_surface(
        normal=(0, 0, -1),
        origin=(0, 0, water_level)
    )

    if submerged.n_points == 0:
        print("\n[BMt] Submerged solid is empty.\n")
        return None

    volume = abs(submerged.volume)

    if volume <= 0:
        print("\n[BMt] Submerged volume is zero.\n")
        return None

    # -----------------------------
    # WATERPLANE
    # -----------------------------

    section = mesh.slice(
        normal=(0, 0, 1),
        origin=(0, 0, water_level)
    )

    if section.n_points == 0:
        print("\n[BMt] Waterplane section is empty.\n")
        return None

    lines = section.lines
    points = section.points

    line_strings = []

    i = 0

    while i < len(lines):

        n = lines[i]

        ids = lines[i + 1:i + 1 + n]

        coords = [
            (points[index][0], points[index][1])
            for index in ids
        ]

        line_strings.append(LineString(coords))

        i += n + 1

    polygons = list(polygonize(line_strings))

    if len(polygons) == 0:
        print("\n[BMt] No waterplane polygon found.\n")
        return None

    # -----------------------------
    # WATERPLANE PROPERTIES
    # -----------------------------

    total_area = 0.0
    first_moment_y = 0.0
    inertia_origin = 0.0

    for polygon in polygons:

        area = polygon.area
        centroid = polygon.centroid

        total_area += area
        first_moment_y += area * centroid.y

        # Exterior boundary
        coords = list(polygon.exterior.coords)

        polygon_inertia = 0.0

        for k in range(len(coords) - 1):

            x1, y1 = coords[k]
            x2, y2 = coords[k + 1]

            cross = x1 * y2 - x2 * y1

            polygon_inertia += (
                y1**2
                + y1 * y2
                + y2**2
            ) * cross

        polygon_inertia /= 12.0

        inertia_origin += abs(polygon_inertia)

        # Interior holes
        for interior in polygon.interiors:

            coords = list(interior.coords)

            hole_inertia = 0.0

            for k in range(len(coords) - 1):

                x1, y1 = coords[k]
                x2, y2 = coords[k + 1]

                cross = x1 * y2 - x2 * y1

                hole_inertia += (
                    y1**2
                    + y1 * y2
                    + y2**2
                ) * cross

            hole_inertia /= 12.0

            inertia_origin -= abs(hole_inertia)

    if total_area <= 0:
        print("\n[BMt] Waterplane area is zero.\n")
        return None

    # -----------------------------
    # WATERPLANE CENTROID
    # -----------------------------

    tcf = first_moment_y / total_area

    # -----------------------------
    # PARALLEL AXIS THEOREM
    # -----------------------------

    inertia_centroid = (
        inertia_origin
        - total_area * tcf**2
    )

    if inertia_centroid <= 0:
        print("\n[BMt] Waterplane inertia is zero or invalid.\n")
        return None

    # -----------------------------
    # BMt
    # -----------------------------

    bm_t = inertia_centroid / volume

    print("\n===== BMt =====")
    print(f"Waterplane area      : {total_area:.6f} m²")
    print(f"TCF                  : {tcf:.6f} m")
    print(f"I about origin       : {inertia_origin:.6f} m⁴")
    print(f"I about centroid     : {inertia_centroid:.6f} m⁴")
    print(f"Submerged volume     : {volume:.6f} m³")
    print(f"BMt                  : {bm_t:.6f} m")
    print("===============\n")

    return bm_t

def calculate_bm_longitudinal(mesh, water_level):
    """
    Calculate BMl: longitudinal metacentric radius.

    BMl = I_L / V

    I_L is the second moment of the waterplane
    about the transverse axis passing through
    the waterplane centroid.
    """

    # -----------------------------
    # SUBMERGED VOLUME
    # -----------------------------

    mesh_tri = mesh.triangulate()

    submerged = mesh_tri.clip_closed_surface(
        normal=(0, 0, -1),
        origin=(0, 0, water_level)
    )

    if submerged.n_points == 0:
        print("\n[BMl] Submerged solid is empty.\n")
        return None

    volume = abs(submerged.volume)

    if volume <= 0:
        print("\n[BMl] Submerged volume is zero.\n")
        return None

    # -----------------------------
    # WATERPLANE
    # -----------------------------

    section = mesh.slice(
        normal=(0, 0, 1),
        origin=(0, 0, water_level)
    )

    if section.n_points == 0:
        print("\n[BMl] Waterplane section is empty.\n")
        return None

    lines = section.lines
    points = section.points

    line_strings = []

    i = 0

    while i < len(lines):

        n = lines[i]

        ids = lines[i + 1:i + 1 + n]

        coords = [
            (points[index][0], points[index][1])
            for index in ids
        ]

        line_strings.append(LineString(coords))

        i += n + 1

    polygons = list(polygonize(line_strings))

    if len(polygons) == 0:
        print("\n[BMl] No waterplane polygon found.\n")
        return None

    # -----------------------------
    # WATERPLANE PROPERTIES
    # -----------------------------

    total_area = 0.0
    first_moment_x = 0.0
    inertia_origin = 0.0

    for polygon in polygons:

        area = polygon.area
        centroid = polygon.centroid

        total_area += area
        first_moment_x += area * centroid.x

        # Exterior boundary
        coords = list(polygon.exterior.coords)

        polygon_inertia = 0.0

        for k in range(len(coords) - 1):

            x1, y1 = coords[k]
            x2, y2 = coords[k + 1]

            cross = x1 * y2 - x2 * y1

            polygon_inertia += (
                x1**2
                + x1 * x2
                + x2**2
            ) * cross

        polygon_inertia /= 12.0

        inertia_origin += abs(polygon_inertia)

        # Interior holes
        for interior in polygon.interiors:

            coords = list(interior.coords)

            hole_inertia = 0.0

            for k in range(len(coords) - 1):

                x1, y1 = coords[k]
                x2, y2 = coords[k + 1]

                cross = x1 * y2 - x2 * y1

                hole_inertia += (
                    x1**2
                    + x1 * x2
                    + x2**2
                ) * cross

            hole_inertia /= 12.0

            inertia_origin -= abs(hole_inertia)

    if total_area <= 0:
        print("\n[BMl] Waterplane area is zero.\n")
        return None

    # -----------------------------
    # WATERPLANE CENTROID
    # -----------------------------

    lcf_absolute = first_moment_x / total_area

    # -----------------------------
    # PARALLEL AXIS THEOREM
    # -----------------------------

    inertia_centroid = (
        inertia_origin
        - total_area * lcf_absolute**2
    )

    if inertia_centroid <= 0:
        print("\n[BMl] Waterplane inertia is zero or invalid.\n")
        return None

    # -----------------------------
    # BMl
    # -----------------------------

    bm_l = inertia_centroid / volume

    print("\n===== BMl =====")
    print(f"Waterplane area      : {total_area:.6f} m²")
    print(f"LCF absolute X       : {lcf_absolute:.6f} m")
    print(f"I about origin       : {inertia_origin:.6f} m⁴")
    print(f"I about centroid     : {inertia_centroid:.6f} m⁴")
    print(f"Submerged volume     : {volume:.6f} m³")
    print(f"BMl                  : {bm_l:.6f} m")
    print("===============\n")

    return bm_l

def calculate_km(kb, bm_t, bm_l):
    """
    Calculate transverse and longitudinal metacentric heights.

    KMt = KB + BMt
    KMl = KB + BMl

    KB  : height of center of buoyancy above keel
    BMt : transverse metacentric radius
    BMl : longitudinal metacentric radius
    """

    if kb is None or bm_t is None or bm_l is None:
        print("\n[KM] Cannot calculate KM because KB/BM is missing.\n")
        return None, None

    km_t = kb + bm_t
    km_l = kb + bm_l

    print("\n===== KM =====")
    print(f"KB       : {kb:.6f} m")
    print(f"BMt      : {bm_t:.6f} m")
    print(f"BMl      : {bm_l:.6f} m")
    print(f"KMt      : {km_t:.6f} m")
    print(f"KMl      : {km_l:.6f} m")
    print("================\n")

    return km_t, km_l


def calculate_displacement(mesh, water_level, water_density=1025.0):
    """
    Calculate the displaced mass of water from the submerged hull.

    Parameters
    ----------
    mesh : pyvista.PolyData
        Hull surface.
    water_level : float
        Z coordinate of the waterplane.
    water_density : float
        Water density in kg/m³.
        Salt water: 1025.0 (default)
        Fresh water: 1000.0

    Returns
    -------
    volume : float
        Submerged volume in m³.
    mass : float
        Displaced mass in kg.
    """

    mesh_tri = mesh.triangulate()

    submerged = mesh_tri.clip_closed_surface(
        normal=(0, 0, -1),
        origin=(0, 0, water_level)
    )

    if submerged.n_points == 0:
        print("\n[Displacement] Submerged solid is empty.\n")
        return 0.0, 0.0

    volume = abs(submerged.volume)
    mass = volume * water_density

    print("\n===== DISPLACEMENT =====")
    print(f"Water density     : {water_density:.2f} kg/m³")
    print(f"Submerged volume  : {volume:.6f} m³")
    print(f"Displaced mass    : {mass:.6f} kg")
    print(f"Displacement      : {mass / 1000.0:.6f} t")
    print("========================\n")

    return volume, mass