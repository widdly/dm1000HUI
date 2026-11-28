# Undefined-name check: pyflakes, with names from "from .x import *" resolved against module x.
import ast, glob, os, re, subprocess, sys
folder = sys.argv[1]
def top(f):
    names = set()
    for n in ast.parse(open(f).read()).body:
        if isinstance(n, (ast.FunctionDef, ast.ClassDef)): names.add(n.name)
        elif isinstance(n, ast.Assign):
            for t in n.targets: names.update(x.id for x in ast.walk(t) if isinstance(x, ast.Name))
        elif isinstance(n, ast.ImportFrom):
            if n.names[0].name == "*": names |= top(os.path.join(folder, n.module + ".py"))
            else: names.update(a.asname or a.name for a in n.names)
        elif isinstance(n, ast.Import): names.update((a.asname or a.name).split(".")[0] for a in n.names)
    return names
bad = 0
for f in sorted(glob.glob(os.path.join(folder, "*.py"))):
    stars = [n.module for n in ast.parse(open(f).read()).body if isinstance(n, ast.ImportFrom) and n.names[0].name == "*"]
    avail = set()
    for m in stars: avail |= set(x for x in top(os.path.join(folder, m + ".py")) if not x.startswith("_"))
    out = subprocess.run([sys.executable, "-m", "pyflakes", f], capture_output=True, text=True).stdout
    for line in out.splitlines():
        m = re.search(r"'(\w+)' may be undefined, or defined from star imports", line)
        if m and m.group(1) in avail | {"basestring", "unicode", "xrange", "long", "unichr"}: continue
        if "import *' used" in line or "imported but unused" in line or "unable to detect undefined names" in line: continue
        if "redefinition of unused" in line or "is assigned to but never used" in line: continue
        print(line); bad += 1
print("undef check: %d problem(s)" % bad)
