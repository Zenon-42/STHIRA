import numpy as np


# -----------------------------
# Test KN values from KN validation
# -----------------------------
HEEL_ANGLES = [0, 5, 10, 20, 30, 45, 60]

KN_VALUES = [
    0.000237,
    0.007929,
    0.016199,
    0.033406,
    0.048420,
    0.065885,
    0.080111,
]


# -----------------------------
# Test loading condition
# -----------------------------
KG = 0.08  # metres


# -----------------------------
# Calculate GZ
# -----------------------------
print("===== GZ VALIDATION =====")

for angle, kn in zip(HEEL_ANGLES, KN_VALUES):

    heel_rad = np.radians(angle)

    gz = kn - KG * np.sin(heel_rad)

    print(
        f"Heel: {angle:>2}° | "
        f"KN: {kn:.6f} m | "
        f"GZ: {gz:.6f} m"
    )