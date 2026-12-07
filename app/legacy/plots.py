"""
STHIRA — plotting utilities.

Currently provides a GZ curve plot. Uses matplotlib with the
'Agg' backend when saving to file (so it doesn't try to open
a window in headless environments).
"""

import os
import numpy as np


def plot_gz_curve(
    gz_curve,
    kn_curve=None,
    kg=None,
    gm_t=None,
    title_extra="",
    save_path=None,
    show=True,
):
    """
    Plot the GZ curve (and optionally the KN curve for reference).

    Parameters
    ----------
    gz_curve : list of dict
        Output of calculate_gz_curve. Each entry must have
        'heel_deg' and 'GZ'.
    kn_curve : list of dict, optional
        Output of calculate_kn_curve. If provided, plotted as
        a dashed reference curve.
    kg : float, optional
        Vertical center of gravity, shown in the title.
    gm_t : float, optional
        Initial metacentric height, shown in the title.
    title_extra : str, optional
        Extra text appended to the title (e.g., model name).
    save_path : str, optional
        If provided, saves the figure to this path.
    show : bool
        If True, calls plt.show() to display interactively.
    """

    import matplotlib
    if save_path and not show:
        matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    # ---- Extract data ----
    valid_gz = [r for r in gz_curve if r["GZ"] is not None]
    heels_gz = [r["heel_deg"] for r in valid_gz]
    gz_vals = [r["GZ"] for r in valid_gz]

    heels_kn = None
    kn_vals = None
    if kn_curve is not None:
        valid_kn = [r for r in kn_curve if r["KN"] is not None]
        heels_kn = [r["heel_deg"] for r in valid_kn]
        kn_vals = [r["KN"] for r in valid_kn]

    # ---- Figure ----
    fig, ax = plt.subplots(figsize=(10, 6))

    # KN curve (dashed, lighter)
    if heels_kn is not None:
        ax.plot(
            heels_kn, kn_vals,
            linestyle="--", linewidth=1.5,
            color="#8888aa",
            label="KN (hull-only righting arm)",
        )

    # GZ curve (solid, prominent)
    ax.plot(
        heels_gz, gz_vals,
        linestyle="-", linewidth=2.5,
        color="#1a4d80",
        label="GZ (righting arm)",
    )

    # Zero line
    ax.axhline(0.0, color="black", linewidth=0.8, alpha=0.5)

    # Reference angles
    for ref_angle, label in [(30, "30°"), (40, "40°")]:
        ax.axvline(
            ref_angle, color="gray",
            linestyle=":", linewidth=0.8, alpha=0.6
        )
        ax.text(
            ref_angle + 1, ax.get_ylim()[0] + 0.002,
            label, fontsize=8, color="gray"
        )

    # Peak GZ marker
    if gz_vals:
        peak_idx = int(np.argmax(gz_vals))
        peak_x = heels_gz[peak_idx]
        peak_y = gz_vals[peak_idx]
        ax.plot(
            [peak_x], [peak_y],
            marker="o", markersize=8,
            color="red", zorder=5,
            label=f"Peak GZ = {peak_y:.4f} m at {peak_x:.0f}°"
        )
        ax.annotate(
            f"{peak_y:.4f} m",
            xy=(peak_x, peak_y),
            xytext=(peak_x + 5, peak_y - 0.005),
            fontsize=9,
            arrowprops=dict(arrowstyle="->", color="red", lw=0.8),
            color="red",
        )

    # ---- Labels ----
    ax.set_xlabel("Heel angle (degrees)", fontsize=11)
    ax.set_ylabel("Righting arm (m)", fontsize=11)

    title = "STHIRA — GZ Curve"
    if title_extra:
        title += f"  ({title_extra})"
    sub = []
    if kg is not None:
        sub.append(f"KG = {kg:.5f} m")
    if gm_t is not None:
        sub.append(f"GMt = {gm_t:.5f} m")
    if sub:
        title += "\n" + "   |   ".join(sub)
    ax.set_title(title, fontsize=12)

    ax.grid(True, alpha=0.3, linestyle="-")
    ax.legend(loc="best", fontsize=9)

    ax.set_xlim(0, max(heels_gz) + 5 if heels_gz else 90)

    fig.tight_layout()

    # ---- Save ----
    if save_path:
        os.makedirs(os.path.dirname(save_path) or ".", exist_ok=True)
        fig.savefig(save_path, dpi=150)
        print(f"\n[plot] Saved GZ curve to {save_path}\n")

    if show:
        plt.show()
    else:
        plt.close(fig)

    return fig