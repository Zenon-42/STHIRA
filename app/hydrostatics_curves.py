"""
hydrostatic_curves.py

Generates a hydrostatic-curves-vs-draft plot as a PNG.
Uses the same analysis functions as the GUI.

Run:  python hydrostatic_curves.py
"""

import matplotlib.pyplot as plt
import numpy as np
import pyvista as pv

# ---- import your analysis functions ----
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
)

# ------------------------------------------------------------------
# Config
# ------------------------------------------------------------------

MODEL_PATH = "models/cruise_ship.stl"
N_DRAFTS   = 25          # how many draft levels to sample
OUT_PNG    = "hydrostatic_curves.png"


def compute_hydrostatic_curves(model_path, n_drafts=25):
    mesh = pv.read(model_path).triangulate()

    z_min, z_max = mesh.bounds[4], mesh.bounds[5]
    # Sample from near-keel to near-top (avoid the very top to prevent
    # waterplane degenerating to zero)
    drafts = np.linspace(z_min + 0.05 * (z_max - z_min),
                         z_max - 0.05 * (z_max - z_min),
                         n_drafts)

    data = {
        "draft": [],
        "volume": [],
        "KB": [],
        "LCB": [],
        "LCF": [],
        "BMt": [],
        "BMl": [],
        "KMt": [],
        "KMl": [],
        "Aw": [],
    }

    keel_z = z_min
    midship_x = (mesh.bounds[0] + mesh.bounds[1]) / 2.0

    for i, wl in enumerate(drafts):
        try:
            vol   = calculate_submerged_volume(mesh, wl)
            Aw    = calculate_waterplane_area(mesh, wl)
            kb    = calculate_kb(mesh, wl)
            lcb   = calculate_lcb(mesh, wl)               # usually already offset
            lcf   = calculate_lcf(mesh, wl)
            bm_t  = calculate_bm_transverse(mesh, wl)
            bm_l  = calculate_bm_longitudinal(mesh, wl)
            km_t, km_l = calculate_km(kb, bm_t, bm_l)

            data["draft"].append(wl - keel_z)   # draft = waterline - keel
            data["volume"].append(vol)
            data["KB"].append(kb)
            data["LCB"].append(lcb - midship_x)  # relative to midships
            data["LCF"].append(lcf - midship_x)
            data["BMt"].append(bm_t)
            data["BMl"].append(bm_l)
            data["KMt"].append(km_t)
            data["KMl"].append(km_l)
            data["Aw"].append(Aw)

            print(f"  [{i+1:2d}/{n_drafts}]  WL = {wl:.4f}  OK")

        except Exception as e:
            print(f"  [{i+1:2d}/{n_drafts}]  WL = {wl:.4f}  FAILED: {e}")
            # keep array lengths consistent
            for k in data:
                if k != "draft":
                    data[k].append(np.nan)

    return {k: np.asarray(v) for k, v in data.items()}


def plot_hydrostatic_curves(data, out_png=OUT_PNG):
    fig, axes = plt.subplots(1, 4, figsize=(16, 6), sharey=True)
    d = data["draft"]

    # --- Panel 1: KB, LCB, LCF vs draft ---
    ax = axes[0]
    ax.plot(data["KB"],  d, "-",  color="#1f5c8b", lw=2, label="KB")
    ax.plot(data["LCB"], d, "--", color="#c0504d", lw=2, label="LCB (midships)")
    ax.plot(data["LCF"], d, ":",  color="#4f81bd", lw=2, label="LCF (midships)")
    ax.set_xlabel("Position (m)")
    ax.set_ylabel("Draft (m)")
    ax.set_title("KB, LCB, LCF")
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=9)
    ax.axvline(0, color="black", lw=0.6, alpha=0.4)

    # --- Panel 2: BMt, BMl vs draft ---
    ax = axes[1]
    ax.plot(data["BMt"], d, "-",  color="#1f5c8b", lw=2, label="BMt")
    ax.plot(data["BMl"], d, "--", color="#c0504d", lw=2, label="BMl")
    ax.set_xlabel("BM (m)")
    ax.set_title("BMt, BMl")
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=9)

    # --- Panel 3: KMt, KMl vs draft ---
    ax = axes[2]
    ax.plot(data["KMt"], d, "-",  color="#1f5c8b", lw=2, label="KMt")
    ax.plot(data["KMl"], d, "--", color="#c0504d", lw=2, label="KMl")
    ax.set_xlabel("KM (m)")
    ax.set_title("KMt, KMl")
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=9)

    # --- Panel 4: Volume & waterplane area ---
    ax = axes[3]
    ax.plot(data["volume"], d, "-",  color="#1f5c8b", lw=2, label="∇ (m³)")
    ax.plot(data["Aw"],     d, "--", color="#c0504d", lw=2, label="Aw (m²)")
    ax.set_xlabel("Volume / Area")
    ax.set_title("Displaced Volume, Waterplane Area")
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=9)

    fig.suptitle("Hydrostatic Curves vs Draft", fontsize=14, y=0.99)
    fig.tight_layout()

    fig.savefig(out_png, dpi=200, bbox_inches="tight")
    print(f"\nSaved: {out_png}")
    plt.show()


if __name__ == "__main__":
    print("Computing hydrostatic curves...")
    data = compute_hydrostatic_curves(MODEL_PATH, N_DRAFTS)
    plot_hydrostatic_curves(data)