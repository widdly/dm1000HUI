#!/bin/bash
# golden.sh save|check [script folder, default dm1000]
#   save : run every harness test and store its output in harness/golden/<test>.txt
#   check: run them again and fail (exit 1) on any test whose output differs from the stored one
# The stored outputs are the reviewed, expected behaviour: a difference is either a bug or a
# change to review (then save again). Memory addresses are ignored.
S=$(cd "$(dirname "$0")/.." && pwd)
cd "$S"; DIR=${2:-src}; mkdir -p harness/golden; bad=0
for f in harness/t*.py; do
  n=$(basename $f .py)
  out=$(timeout 60 python3 $f $DIR 2>&1 | sed 's/0x[0-9a-f]\{8,\}//g')
  if [ "$1" = save ]; then echo "$out" > harness/golden/$n.txt
  elif ! diff -q <(echo "$out") harness/golden/$n.txt >/dev/null; then
    echo "FAIL $n"; diff <(echo "$out") harness/golden/$n.txt | head -6; bad=1
  fi
done
[ "$1" = check ] && { [ $bad = 0 ] && echo "golden: all $(ls harness/t*.py | wc -l) tests pass" || { echo "golden: FAILED"; exit 1; }; }
exit 0
