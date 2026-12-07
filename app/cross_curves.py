"""
cross_curves.py

Generates a cross-curves of stability plot (KN vs heel, one line per draft)
as a PNG.

Run:  python cross_curves.py
"""

import matplotlib.pyplot as plt
import numpy as np
import pyvista as pv

from analysis import compute_kn_only   # uses your existing KN solver


MODEL_PATH = "models/cruise_ship.stl"
OUT_PNG    = "cross_curves.png"

HEEL_ANGLES = list(range(0, 91, 5))   # finer than GUI for a smooth plot
N_DRAFTS    = 6                        # how many draft levels


def compute_cross_curves(model_path, drafts, heel_angles):
    mesh = pv.read(model_path).triangulate()
    z_min, z_max = mesh.bounds[4], mesh.bounds[5]

    if drafts is None:
        drafts = np.linspace(
            z_min + 0.05 * (z_max - z_min),
            z_max - 0.05 * (z_max - z_min),
            N_DRAFTS,
        )

    curves = {}   # draft -> list of {heel, KN}

    for wl in drafts:
        print(f"  Computing KN at WL = {wl:.4f} ...")
        kn = compute_kn_only(model_path, wl, heel_angles)
        curves[wl] = kn

    return curves, drafts


def plot_cross_curves(curves, drafts, out_png=OUT_PNG):
    fig, ax = plt.subplots(figsize=(9, 6))

    # Color ramp across drafts (light → dark blue)
    cmap = plt.cm.Blues
    colors = [cmap(0.35 + 0.55 * i / max(1, len(drafts) - 1))
              for i in range(len(drafts))]

    for wl, color in zip(drafts, colors):
        kn_list = curves[wl]
        heels = [r["heel_deg"] for r in kn_list if r["KN"] is not None]
        kns   = [r["KN"]       for r in kn_list if r["KN"] is not None]
        if heels:
            ax.plot(heels, kns, "-", color=color, lw=2,
                    label=f"WL = {wl:.3f} m")

    ax.set_xlabel("Heel angle (degrees)")
    ax.set_ylabel("KN (m)")
    ax.set_title("Cross-Curves of Stability (KN vs Heel, per Waterline)")
    ax.grid(True, alpha=0.3)
    ax.legend(loc="upper left", fontsize=9, title="Waterline")
    ax.set_xlim(0, max(HEEL_ANGLES))

    fig.tight_layout()
    fig.savefig(out_png, dpi=200, bbox_inches="tight")
    print(f"\nSaved: {out_png}")
    plt.show()


if __name__ == "__main__":
    print("Computing cross-curves...")
    curves, drafts = compute_cross_curves(
        MODEL_PATH, drafts=None, heel_angles=HEEL_ANGLES
    )
    plot_cross_curves(curves, drafts)