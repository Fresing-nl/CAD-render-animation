#!/bin/bash
# 0668 B+C: tools/guide_carry.py on a synthetic branch made before the split (v0.2.515), merged with v0.2.523.
# Runs in a private clone in the scratchpad (never in the shared tree).   bash tasks/0668/BC_guide_colours/guide_carry_case.sh
set -e
SP=${SP:-/tmp/claude-0/s/457734046528/scratchpad}; rm -rf $SP/gc
git clone -q --shared --no-checkout /home/user/CAD-render-animation $SP/gc && cd $SP/gc
git checkout -q -b carrytest v0.2.515
python3 - <<'PY'
p="docs/USER-GUIDE.md"; t=open(p,encoding="utf-8").read()
t=t.replace("A hydraulic cylinder or an electric linear actuator hangs","CARRYTEST-1 A hydraulic cylinder or an electric linear actuator hangs",1)
t=t.replace("1. Unzip the installer folder","1. CARRYTEST-2 Unzip the installer folder",1)
t=t.replace('<a id="web3d"></a>','<a id="carry-new"></a>\n### Carry new section\n\nCARRYTEST-3 a section the branch added.\n\n<a id="web3d"></a>',1)
t=t.replace("- **Height** (scissor lift): the platform's pin","- **Height** (scissor lift): CARRYTEST-4 the platform's pin",1)  # main changed this line too
t=t.replace("Who reads it: Sebastian (the owner)","Who reads it: CARRYTEST-5 Sebastian (the owner)",1)          # the notes
i=t.index('<a id="image-size"></a>'); j=t.index('<a id="',i+5); t=t[:i]+t[j:]                                       # a section out
open(p,"w",encoding="utf-8").write(t)
PY
git -c user.email=a@b -c user.name=t commit -qam "carry test"
git -c user.email=a@b -c user.name=t merge v0.2.523 >/dev/null 2>&1 || true
python3 tools/guide_carry.py || echo "guide_carry exit $?"
grep -rn "CARRYTEST" docs/guide | cut -c1-110
ls docs/guide/100-scene | grep -c image-size || true
