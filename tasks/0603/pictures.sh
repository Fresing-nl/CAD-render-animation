#!/bin/bash
# Task 0603: the pictures for the owner's OK, from the renders of scenes.py (its out folder; the EEVEE renders in
# <renders>/eevee when there). Writes tasks/0603/img/: every scene as a 2560 px JPG, each 100 % crop (cut from the
# 2560 px picture at the json's crop boxes), the close-ups, a "study | now" pair per scene and the sheets.
# Run from the repo root:   bash tasks/0603/pictures.sh <renders folder>
set -e
IN=$1; OUT=tasks/0603/img; OLD=tasks/0504_page/img
mkdir -p $OUT
for f in $IN/*.json; do
  n=$(basename $f .json)
  [ -f $IN/$n.png ] || continue
  convert $IN/$n.png -quality 88 $OUT/$n.jpg
  python3 - "$f" <<'EOF' | while read cn x y w h; do
import json, sys
for c in json.load(open(sys.argv[1]))["crops"]:
    print(c["name"].replace(" ", "_"), *[int(v) for v in c["box"]])
EOF
    convert $IN/$n.png -crop ${w}x${h}+${x}+${y} +repage -quality 92 $OUT/${n}_100_${cn}.jpg
    [ -f $IN/${n}_close_${cn}.png ] && convert $IN/${n}_close_${cn}.png -resize 1280x -quality 84 $OUT/${n}_close_${cn}.jpg
  done
  # the study's picture beside the new one (the same camera)
  if [ -f $OLD/$n.jpg ]; then
    montage -label "study 0504" $OLD/$n.jpg -label "task 0603" $OUT/$n.jpg -tile 2x1 -geometry 1280x720+4+4 \
      -pointsize 22 -quality 88 $OUT/${n}_pair.jpg
    if [ -f $OLD/${n}_100.png ]; then
      first=$(ls $OUT/${n}_100_*choke*.jpg $OUT/${n}_100_under.jpg 2>/dev/null | head -1)
      [ -n "$first" ] && montage -label "study 0504, 100 %" $OLD/${n}_100.png -label "task 0603, 100 %" $first \
        -tile 2x1 -geometry 1000x640+4+4 -pointsize 22 -quality 90 $OUT/${n}_pair_100.jpg
    fi
  fi
done
cd $OUT
montage a_basket.jpg b_choke.jpg c_double_basket.jpg d_web_choke_beam.jpg e_chain_choke.jpg f_spool_two_chokes.jpg \
  -tile 3x2 -geometry 840x473+6+6 -quality 85 contact_sheet.jpg
ls *_close_*.jpg > /dev/null 2>&1 && montage *_close_*.jpg -tile 4x -geometry 640x420+4+4 -quality 84 close_sheet.jpg
cd - > /dev/null
if [ -d $IN/eevee ]; then
  montage $IN/eevee/b_choke_eevee.png $IN/eevee/d_web_choke_beam_eevee.png $IN/eevee/f_spool_two_chokes_eevee.png \
    $IN/eevee/*_close_*_eevee.png -tile 3x -geometry 960x540+4+4 -quality 86 $OUT/eevee_sheet.jpg
fi
du -sh $OUT
