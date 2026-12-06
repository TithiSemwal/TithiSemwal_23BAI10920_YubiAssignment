"""Dependency-free fallback runner: python tests/run_all.py"""
import importlib, os, sys, traceback
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
sys.path.insert(0, os.path.dirname(__file__))
fails = n = 0
for mod in ("test_daycount", "test_pricing"):
    m = importlib.import_module(mod)
    for name in sorted(dir(m)):
        if name.startswith("test_"):
            n += 1
            try:
                getattr(m, name)()
                print("PASS", name)
            except Exception:
                fails += 1
                print("FAIL", name); traceback.print_exc()
print(f"{n - fails}/{n} passed"); sys.exit(1 if fails else 0)
