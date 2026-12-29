"""Chay ca suite test_*.py trong 1 lenh, in bang tong ket.

    python run_all_tests.py            # test nhanh (pure math/logic/UDP)
    python run_all_tests.py --slow     # + test nang (YOLO, HUD subprocess)
    python run_all_tests.py --only geolocation link_loss

Exit 0 = het PASS, 1 = co FAIL.
"""
import argparse
import subprocess
import sys
import time

FAST = ["test_geolocation", "test_radar_blips", "test_link_loss",
        "test_telemetry_chain", "test_esp32_udp", "test_soldier_gps_serial"]
SLOW = ["test_tracking", "test_360p_precision", "test_degradation_modes"]


def run_one(name):
    t0 = time.time()
    r = subprocess.run([sys.executable, "-m", f"tests.{name}"],
                       capture_output=True, text=True)
    tail = (r.stdout + r.stderr).strip().splitlines()[-1] if (r.stdout + r.stderr).strip() else "(no output)"
    return r.returncode == 0, time.time() - t0, tail


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--slow", action="store_true", help="bao gom test nang (YOLO/subprocess)")
    ap.add_argument("--only", nargs="*", help="chi chay cac test nay (ten khong .py)")
    args = ap.parse_args()

    tests = list(FAST) + (list(SLOW) if args.slow else [])
    if args.only:
        tests = [t for t in tests if t in args.only]

    print(f"=== run_all_tests ({len(tests)} test) ===")
    results = []
    for t in tests:
        ok, dt, tail = run_one(t)
        results.append((t, ok, dt, tail))
        print(f"[{'PASS' if ok else 'FAIL'}] {t} ({dt:.1f}s) — {tail}")

    passed = sum(1 for _, ok, _, _ in results if ok)
    print(f"\n=== KET QUA: {passed}/{len(results)} test PASS ===")
    sys.exit(0 if passed == len(results) else 1)


if __name__ == "__main__":
    main()
