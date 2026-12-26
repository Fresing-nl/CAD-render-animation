#!/bin/bash
# Study 0636: the size table. For one place: 0.25, 1, 4, 25 and 100 km², each on a grid of about a million points.
#   bash measure.sh <place> <cache folder> <out folder> <python with pyarrow/shapely/scipy> <python with bpy>
key=$1; cache=$2; out=$3; py=$4; bpy=$5; here=$(dirname "$0")
for spec in "250 0.5 t15" "500 1 t15" "1000 2 t14" "2500 5 t13" "5000 10 t12"; do
  set -- $spec; half=$1; step=$2; src=$3; tag="_size$half"
  $py $here/peak.py $out/$key$tag.convert.kb $py $here/place.py $key $cache $half $step $src $out/$key$tag.pkl > $out/$key$tag.convert.json
  $bpy $here/scene_real.py $out/$key$tag.pkl $out --shots top --h 700 --samples 12 --no-grass --save --tag $tag > $out/$key$tag.scene.log 2>&1
  ls -l $out/$key$tag.pkl | awk '{print $5}' > $out/$key$tag.pkl.bytes
  rm -f $out/$key$tag.pkl $out/$key$tag.blend
done
