"""Harness dung chung cho cac test_*.py — thay the cho main()+check()+sys.exit
mua lap trong tung file. Gioi han: chi toc do viec bao cao ket qua, KHONG thay
doi logic test.

Dung:
    from test_harness import Harness
    h = Harness("ten test")
    h.check("ten check", cond, detail="...")
    h.finish()          # in summary + sys.exit(0/1)
"""
import sys


class Harness:
    def __init__(self, name):
        self.name = name
        self.passed = 0
        self.failed = []
        print(f"=== {name} ===")

    def check(self, name, cond, detail=""):
        ok = bool(cond)
        print(f"  [{'PASS' if ok else 'FAIL'}] {name} {detail}")
        if ok:
            self.passed += 1
        else:
            self.failed.append(name)
        return ok

    def info(self, msg):
        print(f"  [INFO] {msg}")

    def finish(self):
        total = self.passed + len(self.failed)
        print(f"--- {self.name}: {self.passed}/{total} PASS ---")
        if self.failed:
            print("FAILURES:")
            for f in self.failed:
                print(f"  - {f}")
            sys.exit(1)
        sys.exit(0)
