"""
Standalone validation of the loading model.

Run with:  python app/test_loading.py

No mesh involved. Hand-computed expected values.
"""

from loading import calculate_center_of_gravity


def check(label, got, expected, tol=1e-9):
    ok = abs(got - expected) < tol
    mark = "PASS" if ok else "FAIL"
    print(f"  [{mark}] {label}: got {got:.6f}, expected {expected:.6f}")
    return ok


def run_case_1():
    print("\n=== CASE 1: single mass ===")
    items = [{"name": "M1", "mass": 1000.0, "position": (0.0, 0.0, 0.10)}]
    cg = calculate_center_of_gravity(items)
    ok = True
    ok &= check("total_mass", cg["total_mass"], 1000.0)
    ok &= check("LCG", cg["LCG"], 0.0)
    ok &= check("TCG", cg["TCG"], 0.0)
    ok &= check("KG",  cg["KG"],  0.10)
    return ok


def run_case_2():
    print("\n=== CASE 2: two equal masses, same Z ===")
    items = [
        {"name": "M1", "mass": 500.0, "position": (0.0, 0.0, 0.10)},
        {"name": "M2", "mass": 500.0, "position": (0.5, 0.0, 0.10)},
    ]
    cg = calculate_center_of_gravity(items)
    ok = True
    ok &= check("total_mass", cg["total_mass"], 1000.0)
    ok &= check("LCG", cg["LCG"], 0.25)
    ok &= check("TCG", cg["TCG"], 0.0)
    ok &= check("KG",  cg["KG"],  0.10)
    return ok


def run_case_3():
    print("\n=== CASE 3: two equal masses, different Z ===")
    items = [
        {"name": "M1", "mass": 500.0, "position": (0.0, 0.0, 0.05)},
        {"name": "M2", "mass": 500.0, "position": (0.0, 0.0, 0.15)},
    ]
    cg = calculate_center_of_gravity(items)
    ok = True
    ok &= check("total_mass", cg["total_mass"], 1000.0)
    ok &= check("LCG", cg["LCG"], 0.0)
    ok &= check("TCG", cg["TCG"], 0.0)
    ok &= check("KG",  cg["KG"],  0.10)
    return ok



if __name__ == "__main__":
    print("\n########## STHIRA LOADING MODEL VALIDATION ##########")
    results = [
        ("Case 1", run_case_1()),
        ("Case 2", run_case_2()),
        ("Case 3", run_case_3()),
    ]
    print("\n########## SUMMARY ##########")
    for name, ok in results:
        print(f"  {name}: {'PASS' if ok else 'FAIL'}")
    all_ok = all(ok for _, ok in results)
    print(f"\n  Overall: {'ALL PASS' if all_ok else 'SOME FAILED'}\n")