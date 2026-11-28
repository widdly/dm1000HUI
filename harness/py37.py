# Live 12.0 runs remote scripts on Python 3.7 (12.0.10 logs "Python 3.7"); the harness runs a newer Python,
# so syntax from 3.8+ (walrus :=, positional-only "/", f"{x=}", match, except*) would pass the tests and
# fail in Live. Parse every script file with the 3.7 grammar.
# usage: python3 harness/py37.py src/DM1000HUI
import ast, glob, os, sys
bad = 0
for f in sorted(glob.glob(os.path.join(sys.argv[1], "*.py"))):
    try:
        ast.parse(open(f).read(), f, feature_version=(3, 7))
    except SyntaxError as e:
        print("%s:%s: %s" % (f, e.lineno, e.msg)); bad += 1
print("py3.7 syntax check: %d problem(s)" % bad)
sys.exit(1 if bad else 0)
