#!/bin/bash
# The bogies from the pit (task 0905h), from tasks/0905/h/pit.txt: bash tasks/0905/pit_pictures.sh [name …]   GREY=1: without colour. WIDTH, SAMPLES, OUT.
cd "$(dirname "$0")/../.."
OUT=${OUT:-tasks/0905_page/h/img}; T=$(mktemp -d)
grep -v '^#' tasks/0905/h/pit.txt | while IFS='|' read -r name rest; do
  [ $# -gt 0 ] && ! grep -qw -- "$name" <<<"$*" && continue
  eval "~/venv/bin/python tools/coach_sheet.py $rest --dirt .15 --out $T --tag $name --width ${WIDTH:-1400} --samples ${SAMPLES:-48} ${GREY:+--grey}" </dev/null >"$T/log" 2>&1
  f=$(ls "$T/$name"*.jpg | head -1); [ -n "$f" ] && mv "$f" "$OUT/$name${GREY:+_grey}.jpg" && echo "$name" || { echo "FAILED $name"; tail -3 "$T/log"; }
done
