"""
Standalone test of analysis.run_analysis().

Compares the returned dict against the values we've been
seeing from viewer.py on the ship.

Run with:  python app/test_analysis.py
"""

from analysis import run_analysis


SHIP_PATH = "models/cruise_ship.stl"
SHIP_WATER_LEVEL = 0.05
SHIP_LOADING = [
    {"name": "Lightship", "mass": 5.500000, "position": (0.0,  0.0, 0.045)},
    {"name": "Cargo",     "mass": 2.394634, "position": (0.05, 0.0, 0.060)},
]


def check(label, got, expected, tol=1e-6):
    if got is None or expected is None:
        ok = got == expected
    else:
        ok = abs(got - expected) < tol
    mark = "PASS" if ok else "FAIL"
    got_s = f"{got:.6f}" if isinstance(got, float) else str(got)
    exp_s = f"{expected:.6f}" if isinstance(expected, float) else str(expected)
    print(f"  [{mark}] {label}: got {got_s}, expected {exp_s}")
    return ok


def main():
    print("\n########## ANALYSIS TEST — SHIP ##########\n")

    result = run_analysis(
        SHIP_PATH,
        SHIP_WATER_LEVEL,
        SHIP_LOADING,
    )

    print("\n########## CHECKING VALUES ##########\n")

    hs = result["hydrostatics"]
    ld = result["loading"]
    st = result["stability"]

    all_ok = True

    print("--- Hydrostatics ---")
    all_ok &= check("Volume", hs["volume"], 0.0077020822424081585, tol=1e-10)
    all_ok &= check("Waterplane area", hs["waterplane_area"], 0.191746, tol=1e-4)
    all_ok &= check("KB", hs["KB"], 0.028580, tol=1e-5)
    all_ok &= check("LCB", hs["LCB"], 0.063338, tol=1e-5)
    all_ok &= check("TCB", hs["TCB"], 0.000237, tol=1e-5)
    all_ok &= check("LCF", hs["LCF"], 0.048812, tol=1e-5)
    all_ok &= check("BMt", hs["BMt"], 0.064772, tol=1e-5)
    all_ok &= check("BMl", hs["BMl"], 2.295567, tol=1e-5)
    all_ok &= check("KMt", hs["KMt"], 0.093352, tol=1e-5)
    all_ok &= check("KMl", hs["KMl"], 2.324147, tol=1e-5)

    print("\n--- Loading ---")
    all_ok &= check("Total mass", ld["total_mass"], 7.894634, tol=1e-5)
    all_ok &= check("KG", ld["KG"], 0.049539, tol=1e-5)

    print("\n--- Stability ---")
    all_ok &= check("GMt", st["GMt"], 0.043813, tol=1e-5)
    all_ok &= check("GMl", st["GMl"], 2.274608, tol=1e-5)

    print("\n--- KN Curve ---")
    kn30 = [r for r in result["kn_curve"] if r["heel_deg"] == 30][0]
    all_ok &= check("KN @ 30°", kn30["KN"], 0.048420, tol=1e-5)

    print("\n--- GZ Curve ---")
    gz75 = [r for r in result["gz_curve"] if r["heel_deg"] == 75][0]
    all_ok &= check("GZ @ 75°", gz75["GZ"], 0.040199, tol=1e-5)

    print("\n--- Metrics ---")
    m = result["metrics"]
    all_ok &= check("Area 0-30", m["area_0_30"], 0.006264, tol=1e-5)
    all_ok &= check("Peak GZ", m["peak_gz"], 0.040199, tol=1e-5)
    all_ok &= check("Peak GZ angle", m["peak_gz_angle"], 75.0, tol=1e-3)

    print("\n########## SUMMARY ##########")
    print(f"  Overall: {'ALL PASS' if all_ok else 'SOME FAILED'}\n")


if __name__ == "__main__":
    main()