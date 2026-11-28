#!/bin/bash
# usage: regress.sh BASEDIR NEWDIR : runs every harness test against both script folders and
# prints the tests whose output differs (memory addresses ignored).
S=$(cd "$(dirname "$0")" && pwd)
cd "$S"
for side in A B; do
  dir=$([ $side = A ] && echo $1 || echo $2)
  rm -rf _run$side; mkdir -p _run$side/harness
  for f in harness/*.py; do sed "s#\"dm1000\"#\"$S/$dir\"#g; s#'dm1000'#'$S/$dir'#g" $f > _run$side/$f; done
done
for f in harness/t*.py; do
  a=$(cd _runA && timeout 60 python3 $f "$S/$1" 2>&1 | sed 's/0x[0-9a-f]\{8,\}//g')
  b=$(cd _runB && timeout 60 python3 $f "$S/$2" 2>&1 | sed 's/0x[0-9a-f]\{8,\}//g')
  if [ "$a" != "$b" ]; then echo "== DIFF $f"; diff <(echo "$a") <(echo "$b") | head -${3:-8}; fi
done
for sc in idle busy audio; do
  a=$(python3 harness/sim.py $1 $sc | sed -n 2,3p); b=$(python3 harness/sim.py $2 $sc | sed -n 2,3p)
  [ "$a" != "$b" ] && { echo "== sim $sc"; diff <(echo "$a") <(echo "$b"); }
done
rm -rf _runA _runB
echo regress-done
