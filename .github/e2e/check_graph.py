"""End-to-end checks of marginal's code graph engines on the e2e_py / e2e_ts fixtures.

Each call in the fixtures carries an `E:<case>` marker. A case says, per engine,
whether that call must be found as a caller of a definition. Usage, from the repo
root, with the indexes the workflow builds:

    python .github/e2e/check_graph.py BASE_SHA

Exits 1 if any case that should work doesn't.
"""

import re
import subprocess
import sys
from pathlib import Path

from marginal.graph import find_out_of_diff_callers
from marginal.graph.build import build_graph
from marginal.graph.languages.python import build_python_graph
from marginal.graph.languages.typescript import build_typescript_graph

ROOT = Path(".")
BASE = sys.argv[1] if len(sys.argv) > 1 else None
MARK = re.compile(r"E:(\w+)")
PY, TS = "e2e_py/money.py", "e2e_ts/src/money.ts"


def markers():
    found = {}
    for path in [*ROOT.glob("e2e_py/**/*.py"), *ROOT.glob("e2e_ts/src/**/*.ts*")]:
        for number, text in enumerate(path.read_text().splitlines(), 1):
            if m := MARK.search(text):
                found[m.group(1)] = (str(path), number)
    return found


def norm(name):
    return "." + re.sub(r"[/#:]", ".", name).replace("()", "")


def definition(graph, file, short):
    hits = [n for n, d in graph.definitions.items() if d.file == file and norm(n).endswith("." + short)]
    return hits[0] if len(hits) == 1 else None


def calls(graph, file, short, marker):
    name = definition(graph, file, short)
    where = MARKS[marker]
    return name is not None and any((s.file, s.line) == where for s in graph.callers.get(name, []))


MARKS = markers()
GRAPHS = {
    "ast": build_python_graph(ROOT),
    "scip-py": build_graph(ROOT, "index.scip"),
    "ts": build_typescript_graph(ROOT),
    "scip-ts": build_graph(ROOT, "ts.scip"),
}

# (case, callee file, callee, marker, {engine: must find it})
PY_CASES = [
    ("P1 plain call", PY, "line_sum", "P1", {"ast": True, "scip-py": True}),
    ("P1c name defined twice in the repo", PY, "total", "P1c", {"ast": False, "scip-py": True}),
    ("P2 aliased import", PY, "total", "P2", {"ast": False, "scip-py": True}),
    ("P3a Order.save", PY, "Order.save", "P3a", {"ast": False, "scip-py": True}),
    ("P3b User.save", PY, "User.save", "P3b", {"ast": False, "scip-py": True}),
    ("P3a not User.save", PY, "User.save", "P3a", {"ast": False, "scip-py": False}),
    ("P3b not Order.save", PY, "Order.save", "P3b", {"ast": False, "scip-py": False}),
    ("P4 passed by reference", PY, "rate", "P4", {"ast": False, "scip-py": True}),
    ("P5 import line isn't a call", PY, "total", "P5", {"ast": False, "scip-py": False}),
    ("P5b aliased import line isn't a call", PY, "total", "P5b", {"ast": False, "scip-py": False}),
    ("P6 decorated function", PY, "decorated", "P6", {"ast": True, "scip-py": True}),
    ("P12 call from a nested function", PY, "total", "P12", {"ast": True, "scip-py": True}),
    ("P13 recursion", PY, "countdown", "P13", {"ast": True, "scip-py": True}),
    ("P14 module-level call", PY, "total", "P14", {"ast": False, "scip-py": True}),
    ("P15 call through the module", PY, "total", "P15", {"ast": False, "scip-py": True}),
    ("N1 call from a file the PR adds", PY, "line_sum", "N1", {"ast": True, "scip-py": True}),
]
TS_CASES = [
    ("T1 plain call", TS, "calcTotal", "T1", {"ts": True, "scip-ts": True}),
    ("T2 aliased import", TS, "calcTotal", "T2", {"ts": False, "scip-ts": True}),
    ("T3a new Order()", TS, "Order", "T3a", {"ts": True, "scip-ts": True}),
    ("T3a Order.save", TS, "Order.save", "T3a", {"ts": False, "scip-ts": True}),
    ("T3b User.save", TS, "User.save", "T3b", {"ts": False, "scip-ts": True}),
    ("T3a not User.save", TS, "User.save", "T3a", {"ts": False, "scip-ts": False}),
    ("T4 arrow-function const", TS, "rate", "T4", {"ts": True, "scip-ts": True}),
    ("T5 default export", TS, "fmt", "T5", {"ts": True, "scip-ts": True}),
    ("T6 JSX component", "e2e_ts/src/badge.tsx", "Badge", "T6", {"ts": True, "scip-ts": True}),
    ("T7 barrel re-export", TS, "calcTotal", "T7", {"ts": False, "scip-ts": True}),
]

failures = []


def report(status, label, detail=""):
    print(f"{status:<7} {label}{'  ' + detail if detail else ''}")
    if status == "FAIL":
        failures.append(label)


for label, file, short, marker, expected in PY_CASES + TS_CASES:
    for engine, want in expected.items():
        got = calls(GRAPHS[engine], file, short, marker)
        report("PASS" if got == want else "FAIL", f"[{engine}] {label}", f"want={want} got={got}")

# Untracked leftovers (P9 / T12) and file choice (T8 / T9): no definition from them.
for engine, graph in GRAPHS.items():
    leaked = sorted({d.file for d in graph.definitions.values() if d.file.startswith(("build/", "e2e_ts/dist/"))})
    report("PASS" if not leaked else "FAIL", f"[{engine}] P9/T12 untracked build/ and dist/ copies stay out", str(leaked or ""))
ts = GRAPHS["ts"]
report("PASS" if not any(d.file.endswith(".d.ts") for d in ts.definitions.values()) else "FAIL", "[ts] T8 .d.ts files skipped")
js = definition(ts, "e2e_ts/src/money.js", "calcTotal")
report("PASS" if js is None or not ts.callers.get(js) else "FAIL", "[ts] T9 calls go to money.ts, not the compiled money.js")

# The review's own path: the PR's changed definitions and their callers, with a fresh index.
diff = subprocess.run(["git", "diff", "-U3", BASE, "HEAD", "--", PY], capture_output=True, text=True, check=True).stdout if BASE else ""
patch = diff[diff.find("@@"):] if "@@" in diff else ""
files = [{"filename": PY, "patch": patch}]


def changed(graph):
    return {norm(c.definition.qualified_name).split(".")[-1]: {(s.file, s.line) for s in c.callers} for c in find_out_of_diff_callers(graph, files)}


if patch:
    fresh = changed(GRAPHS["scip-py"])
    ok = "line_sum" in fresh and {MARKS["P1"], MARKS["N1"]} <= fresh["line_sum"]
    report("PASS" if ok else "FAIL", "[scip-py] review path: PR's change to line_sum -> its callers P1 + N1", str(fresh.get("line_sum")))

    near = sorted(set(fresh) - {"line_sum"})
    report("PASS" if not near else "FAIL", "[diff] context lines don't count: only line_sum is changed (#402)", str(near))
    for index in ("stale.scip", "stale-nocommit.scip"):
        graph = build_graph(ROOT, index)
        stale = changed(graph)
        report("PASS" if stale == fresh else "FAIL", f"[{index}] base-built index gives the same changed definitions and callers as a fresh one (#389)",
               f"only stale={ {k: sorted(v - fresh.get(k, set())) for k, v in stale.items() if v - fresh.get(k, set())} } only fresh={ {k: sorted(v - stale.get(k, set())) for k, v in fresh.items() if v - stale.get(k, set())} }")
        report("PASS" if calls(graph, PY, "line_sum", "N1") else "FAIL", f"[{index}] call from a file the PR adds is found (#389)")
        for case, short, marker in (("P2 alias", "total", "P2"), ("P3a Order.save", "Order.save", "P3a")):
            report("PASS" if calls(graph, PY, short, marker) else "FAIL", f"[{index}] precise {case} caller into the changed file is kept (#389)")

sub = build_graph(ROOT, "ts-sub.scip")
for label, file, short, marker, expected in TS_CASES:
    got = calls(sub, file, short, marker)
    report("PASS" if got == expected["scip-ts"] else "FAIL", f"[ts-sub.scip] {label}: index built inside e2e_ts/ is read (#403)", f"want={expected['scip-ts']} got={got}")

print(f"\n{len(failures)} failure(s)")
sys.exit(1 if failures else 0)
