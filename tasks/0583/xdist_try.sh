#!/bin/bash
# Task 0583: one pytest group of today's plan, with pytest-xdist (-n 4, --dist loadfile) and then serially, on this machine.
#   bash tasks/0583/xdist_try.sh <group name> <out dir>
set -u
g="$1"; out="$2"; mkdir -p "$out"
cd "$(dirname "$0")/../.."
files=$(~/venv/bin/python -c "
import sys; sys.path.insert(0,'tools'); import ci_groups
print([x for x in ci_groups.matrix_pytest() if x['name']=='$g'][0]['files'])")
echo "group $g: $(echo $files | wc -w) files" | tee "$out/g$g.txt"
for mode in xdist serial; do
  if [ $mode = xdist ]; then extra="-n 4 --dist loadfile"; else extra=""; fi
  t0=$(date +%s)
  ~/venv/bin/python -m pytest $files -q -rfE --disable-warnings -p no:cacheprovider $extra \
    --junitxml="$out/g${g}_$mode.xml" > "$out/g${g}_$mode.log" 2>&1
  rc=$?
  echo "$mode: exit $rc, $(( $(date +%s) - t0 )) s; $(tail -1 "$out/g${g}_$mode.log")" | tee -a "$out/g$g.txt"
done
