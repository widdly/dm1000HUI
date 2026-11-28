#!/bin/bash
# mkbuild.sh VERSION (e.g. 1.0): stamps VERSION, checks, zips the three script folders (+ notes/VERSION/*.md if present)
S=$(cd "$(dirname "$0")" && pwd)
cd "$S"
sed -i "s/^VERSION = \"[^\"]*\"/VERSION = \"$1\"/" src/DM1000HUI/settings.py
grep -q '^DEBUG = False' src/DM1000HUI/settings.py || { echo DEBUG on; exit 1; }
for d in src/DM1000HUI src/DM1000HUI_2 src/DM1000HUI_3; do python3 harness/py37.py $d || exit 1; done
python3 harness/undef.py src/DM1000HUI | tail -5
rm -rf pkg && mkdir pkg && cp -r src/DM1000HUI src/DM1000HUI_2 src/DM1000HUI_3 pkg/ && find pkg -name __pycache__ -prune -exec rm -rf {} \; ; find pkg -name "*.pyc" -delete
[ -d notes/$1 ] && cp notes/$1/*.md pkg/
mkdir -p "$S/builds"; Z="$S/builds/DM1000HUI_$1.zip"; rm -f "$Z"
if command -v zip >/dev/null; then (cd pkg && zip -qr "$Z" .)
else (cd pkg && python3 -c "import sys,os,zipfile
z=zipfile.ZipFile(sys.argv[1],'w',zipfile.ZIP_DEFLATED)
for d,_,fs in sorted(os.walk('.')):
    for f in sorted(fs): z.write(os.path.join(d,f), os.path.relpath(os.path.join(d,f)))
z.close()" "$Z"); fi
unzip -l "$Z" | tail -3
