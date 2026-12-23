#!/bin/bash
# Task 0815: the before / after sheets, with task 0638's script from the same cameras.
#   bash tasks/0815/pictures.sh <worktree of main before 0815> <work folder>
# Each sheet: before on the left, after on the right.
set -u
base=$1; work=$2; here=$(cd "$(dirname "$0")/../.." && pwd); py=${PY:-$HOME/venv/bin/python}
mkdir -p "$work"
SHIP="-13,-4,2.4,-28,15,4.5,25"            # the ship alone, from about 20 m, "Things around" at 0
shot() { "$py" "$here/tasks/0638/shots.py" --repo "$1" --model "$3" --kind "$4" --view="$5" --size 960x540 $([[ $2 == *ship* ]] && echo "--set env_things=0") \
         --out "$work/$2.png" 2>/dev/null | grep RESULT | sed "s/^/$2 /"; }
while read -r name model kind view; do
  [ -n "${ONLY:-}" ] && [[ ! $name =~ $ONLY ]] && continue
  shot "$base" "b_$name" "$model" "$kind" "$view" &
  shot "$here" "a_$name" "$model" "$kind" "$view" &
  wait
  convert "$work/b_$name.png" "$work/a_$name.png" +append -quality 86 "$here/tasks/0815/$name.jpg"
done <<LIST
quay_crane_eye crane QUAY eye
quay_crane_from_crane crane QUAY crane
quay_crane_wide crane QUAY wide
quay_at100_eye at QUAY eye
quay_at100_from_crane at QUAY crane
quay_at100_wide at QUAY wide
deck_crane_wide crane DECK wide
deck_at100_wide at DECK wide
ship_from_20m crane QUAY $SHIP
LIST
