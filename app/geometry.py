import pyvista as pv
import numpy as np

from shapely.geometry import LineString
from shapely.ops import polygonize


def calculate_submerged_volume(mesh, water_level, verbose=False):
    mesh = mesh.triangulate()

    submerged = mesh.clip_closed_surface(
        normal=(0, 0, -1),
        origin=(0, 0, water_level)
    )

    if verbose:
        print("\n===== SUBMERGED SOLID =====")
        print(f"Points   : {submerged.n_points}")
        print(f"Cells    : {submerged.n_cells}")
        print(f"Manifold : {submerged.is_manifold}")
        print(f"Volume   : {submerged.volume}")
        print("===========================\n")

    return abs(submerged.volume)


def calculate_waterplane_area(mesh, water_level, verbose=False):
    section = mesh.slice(
        normal=(0, 0, 1),
        origin=(0, 0, water_level)
    )

    if section.n_points == 0:
        if verbose:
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
        line_strings.append(LineString(coords))
        i += n + 1

    polygons = list(polygonize(line_strings))
    area = sum(polygon.area for polygon in polygons)

    if verbose:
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
    No verbose flag — this is a low-level helper.
    """
    points = mesh.points
    faces = mesh.faces.reshape(-1, 4)[:, 1:4]

    volume = 0.0
    centroid = np.zeros(3)

    for face in faces:
        p1 = points[face[0]]
        p2 = points[face[1]]
        p3 = points[face[2]]

        tetra_volume = np.dot(p1, np.cross(p2, p3)) / 6.0
        tetra_centroid = (p1 + p2 + p3) / 4.0

        volume += tetra_volume
        centroid += tetra_volume * tetra_centroid

    centroid /= volume

    return centroid


def calculate_center_of_buoyancy(mesh, water_level, verbose=False):
    mesh = mesh.triangulate()

    submerged = mesh.clip_closed_surface(
        normal=(0, 0, -1),
        origin=(0, 0, water_level)
    )

    if submerged.n_points == 0:
        if verbose:
            print("\n[CB] Submerged solid is empty.\n")
        return None

    cb = calculate_volume_centroid(submerged)

    if verbose:
        print("\n===== CENTER OF BUOYANCY =====")
        print(f"CB X : {cb[0]:.6f} m")
        print(f"CB Y : {cb[1]:.6f} m")
        print(f"CB Z : {cb[2]:.6f} m")
        print("==============================\n")

    return cb


def calculate_kb(mesh, water_level, verbose=False):
    cb = calculate_center_of_buoyancy(mesh, water_level, verbose=verbose)

    if cb is None:
        return None

    keel_z = mesh.bounds[4]
    draft = water_level - keel_z
    kb = cb[2] - keel_z

    if verbose:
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


def calculate_lcb(mesh, water_level, verbose=False):
    cb = calculate_center_of_buoyancy(mesh, water_level, verbose=verbose)

    if cb is None:
        return None

    midships_x = (mesh.bounds[0] + mesh.bounds[1]) / 2
    lcb = cb[0] - midships_x

    if verbose:
        print("\n===== LCB =====")
        print(f"Midships X : {midships_x:.6f} m")
        print(f"CB X       : {cb[0]:.6f} m")
        print(f"LCB        : {lcb:.6f} m")
        print("==============\n")

    return lcb


def calculate_tcb(mesh, water_level, verbose=False):
    cb = calculate_center_of_buoyancy(mesh, water_level, verbose=verbose)

    if cb is None:
        return None

    tcb = cb[1]

    if verbose:
        print("\n===== TCB =====")
        print(f"CB Y  : {cb[1]:.6f} m")
        print(f"TCB   : {tcb:.6f} m")
        print("==============\n")

    return tcb


def calculate_lcf(mesh, water_level, verbose=False):
    section = mesh.slice(
        normal=(0, 0, 1),
        origin=(0, 0, water_level)
    )

    if section.n_points == 0:
        if verbose:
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
        if verbose:
            print("\n[LCF] No waterplane polygon found.\n")
        return None

    total_area = sum(p.area for p in polygons)

    if total_area == 0:
        if verbose:
            print("\n[LCF] Waterplane polygons have zero total area.\n")
        return None

    centroid_x = sum(p.area * p.centroid.x for p in polygons) / total_area

    midships_x = (mesh.bounds[0] + mesh.bounds[1]) / 2
    lcf = centroid_x - midships_x

    if verbose:
        print("\n===== LCF =====")
        print(f"Polygons              : {len(polygons)}")
        print(f"Total area            : {total_area:.6f} m²")
        print(f"Waterplane centroid X : {centroid_x:.6f} m")
        print(f"Midships X            : {midships_x:.6f} m")
        print(f"LCF                   : {lcf:.6f} m")
        print("==============\n")

    return lcf


def calculate_bm_transverse(mesh, water_level, verbose=False):
    mesh_tri = mesh.triangulate()

    submerged = mesh_tri.clip_closed_surface(
        normal=(0, 0, -1),
        origin=(0, 0, water_level)
    )

    if submerged.n_points == 0:
        if verbose:
            print("\n[BMt] Submerged solid is empty.\n")
        return None

    volume = abs(submerged.volume)

    if volume <= 0:
        if verbose:
            print("\n[BMt] Submerged volume is zero.\n")
        return None

    section = mesh.slice(
        normal=(0, 0, 1),
        origin=(0, 0, water_level)
    )

    if section.n_points == 0:
        if verbose:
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
        if verbose:
            print("\n[BMt] No waterplane polygon found.\n")
        return None

    total_area = 0.0
    first_moment_y = 0.0
    inertia_origin = 0.0

    for polygon in polygons:
        area = polygon.area
        centroid = polygon.centroid

        total_area += area
        first_moment_y += area * centroid.y

        coords = list(polygon.exterior.coords)
        polygon_inertia = 0.0
        for k in range(len(coords) - 1):
            x1, y1 = coords[k]
            x2, y2 = coords[k + 1]
            cross = x1 * y2 - x2 * y1
            polygon_inertia += (y1**2 + y1 * y2 + y2**2) * cross
        polygon_inertia /= 12.0
        inertia_origin += abs(polygon_inertia)

        for interior in polygon.interiors:
            coords = list(interior.coords)
            hole_inertia = 0.0
            for k in range(len(coords) - 1):
                x1, y1 = coords[k]
                x2, y2 = coords[k + 1]
                cross = x1 * y2 - x2 * y1
                hole_inertia += (y1**2 + y1 * y2 + y2**2) * cross
            hole_inertia /= 12.0
            inertia_origin -= abs(hole_inertia)

    if total_area <= 0:
        if verbose:
            print("\n[BMt] Waterplane area is zero.\n")
        return None

    tcf = first_moment_y / total_area
    inertia_centroid = inertia_origin - total_area * tcf**2

    if inertia_centroid <= 0:
        if verbose:
            print("\n[BMt] Waterplane inertia is zero or invalid.\n")
        return None

    bm_t = inertia_centroid / volume

    if verbose:
        print("\n===== BMt =====")
        print(f"Waterplane area      : {total_area:.6f} m²")
        print(f"TCF                  : {tcf:.6f} m")
        print(f"I about origin       : {inertia_origin:.6f} m⁴")
        print(f"I about centroid     : {inertia_centroid:.6f} m⁴")
        print(f"Submerged volume     : {volume:.6f} m³")
        print(f"BMt                  : {bm_t:.6f} m")
        print("===============\n")

    return bm_t


def calculate_bm_longitudinal(mesh, water_level, verbose=False):
    mesh_tri = mesh.triangulate()

    submerged = mesh_tri.clip_closed_surface(
        normal=(0, 0, -1),
        origin=(0, 0, water_level)
    )

    if submerged.n_points == 0:
        if verbose:
            print("\n[BMl] Submerged solid is empty.\n")
        return None

    volume = abs(submerged.volume)

    if volume <= 0:
        if verbose:
            print("\n[BMl] Submerged volume is zero.\n")
        return None

    section = mesh.slice(
        normal=(0, 0, 1),
        origin=(0, 0, water_level)
    )

    if section.n_points == 0:
        if verbose:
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
        if verbose:
            print("\n[BMl] No waterplane polygon found.\n")
        return None

    total_area = 0.0
    first_moment_x = 0.0
    inertia_origin = 0.0

    for polygon in polygons:
        area = polygon.area
        centroid = polygon.centroid

        total_area += area
        first_moment_x += area * centroid.x

        coords = list(polygon.exterior.coords)
        polygon_inertia = 0.0
        for k in range(len(coords) - 1):
            x1, y1 = coords[k]
            x2, y2 = coords[k + 1]
            cross = x1 * y2 - x2 * y1
            polygon_inertia += (x1**2 + x1 * x2 + x2**2) * cross
        polygon_inertia /= 12.0
        inertia_origin += abs(polygon_inertia)

        for interior in polygon.interiors:
            coords = list(interior.coords)
            hole_inertia = 0.0
            for k in range(len(coords) - 1):
                x1, y1 = coords[k]
                x2, y2 = coords[k + 1]
                cross = x1 * y2 - x2 * y1
                hole_inertia += (x1**2 + x1 * x2 + x2**2) * cross
            hole_inertia /= 12.0
            inertia_origin -= abs(hole_inertia)

    if total_area <= 0:
        if verbose:
            print("\n[BMl] Waterplane area is zero.\n")
        return None

    lcf_absolute = first_moment_x / total_area
    inertia_centroid = inertia_origin - total_area * lcf_absolute**2

    if inertia_centroid <= 0:
        if verbose:
            print("\n[BMl] Waterplane inertia is zero or invalid.\n")
        return None

    bm_l = inertia_centroid / volume

    if verbose:
        print("\n===== BMl =====")
        print(f"Waterplane area      : {total_area:.6f} m²")
        print(f"LCF absolute X       : {lcf_absolute:.6f} m")
        print(f"I about origin       : {inertia_origin:.6f} m⁴")
        print(f"I about centroid     : {inertia_centroid:.6f} m⁴")
        print(f"Submerged volume     : {volume:.6f} m³")
        print(f"BMl                  : {bm_l:.6f} m")
        print("===============\n")

    return bm_l


def calculate_km(kb, bm_t, bm_l, verbose=False):
    if kb is None or bm_t is None or bm_l is None:
        if verbose:
            print("\n[KM] Cannot calculate KM because KB/BM is missing.\n")
        return None, None

    km_t = kb + bm_t
    km_l = kb + bm_l

    if verbose:
        print("\n===== KM =====")
        print(f"KB       : {kb:.6f} m")
        print(f"BMt      : {bm_t:.6f} m")
        print(f"BMl      : {bm_l:.6f} m")
        print(f"KMt      : {km_t:.6f} m")
        print(f"KMl      : {km_l:.6f} m")
        print("================\n")

    return km_t, km_l


def calculate_displacement(mesh, water_level, water_density=1025.0,
                            verbose=False):
    mesh_tri = mesh.triangulate()

    submerged = mesh_tri.clip_closed_surface(
        normal=(0, 0, -1),
        origin=(0, 0, water_level)
    )

    if submerged.n_points == 0:
        if verbose:
            print("\n[Displacement] Submerged solid is empty.\n")
        return 0.0, 0.0

    volume = abs(submerged.volume)
    mass = volume * water_density

    if verbose:
        print("\n===== DISPLACEMENT =====")
        print(f"Water density     : {water_density:.2f} kg/m³")
        print(f"Submerged volume  : {volume:.6f} m³")
        print(f"Displaced mass    : {mass:.6f} kg")
        print(f"Displacement      : {mass / 1000.0:.6f} t")
        print("========================\n")

    return volume, mass