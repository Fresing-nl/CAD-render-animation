#!/bin/bash
# Task 0504: the page's pictures from the renders (scenes.py's out folder): 2560 px JPG, 100 % crops (PNG, from each
# json's "crop" box), a contact sheet, and the node pictures for the mock. Run from the repo root:
#   bash tasks/0504/pictures.sh <renders folder>
set -e
IN=$1; OUT=tasks/0504_page/img
mkdir -p $OUT
for f in $IN/*.png; do
  n=$(basename $f .png)
  [ -f $IN/$n.json ] || continue
  convert $f -quality 88 $OUT/$n.jpg
  read x y w h < <(python3 -c "import json;c=json.load(open('$IN/$n.json'))['crop'];print(*[int(v) for v in c])")
  convert $f -crop ${w}x${h}+${x}+${y} +repage $OUT/${n}_100.png
done
cd $OUT
montage a_basket.jpg b_choke.jpg c_double_basket.jpg d_web_choke_beam.jpg e_chain_choke.jpg f_spool_two_chokes.jpg \
  -tile 3x2 -geometry 840x473+6+6 -quality 85 contact_sheet.jpg
