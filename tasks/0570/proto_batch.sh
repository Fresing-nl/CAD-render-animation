#!/bin/bash
# task 0570: the prototype pictures and the crane clip, one at a time (4 cores); RESULT lines -> out/proto.jsonl
cd "$(dirname "$0")/../.."
P=tasks/0570/out/proto
run() { ~/venv/bin/python tasks/0570/proto_render.py "$@" 2>&1 | grep "^RESULT" | sed 's/^RESULT //' >> tasks/0570/out/proto.jsonl; }
[ -f $P/workshop_hero.png ] || run --proto workshop --model crane --size 1280x720 --quality preview --cam=15,-8.5,2.6 --look=-6,2.5,4.6 --lens 16 --pose=-4,-3.5,2.8 --out $P/workshop_hero.png
[ -f $P/drydock_deck.png ] || run --proto drydock --variant deck --model crane --size 1280x720 --quality preview --cam=-34,-25,11 --look=-6,0,-6 --lens 18 --out $P/drydock_deck.png
[ -f $P/drydock_floor.png ] || run --proto drydock --variant floor --model crane --size 960x540 --quality preview --samples 48 --cam=14,-11,12 --look=-8,0,0 --lens 18 --out $P/drydock_floor.png
[ -f $P/drydock_floating.png ] || run --proto drydock --variant floating --model crane --size 960x540 --quality preview --samples 48 --cam=-55,-50,26 --look=-8,0,-3 --lens 22 --out $P/drydock_floating.png
[ -f $P/site_at100.png ] || run --proto site --model at100 --size 1280x720 --quality preview --view wide --out $P/site_at100.png
[ -f $P/site_crane.png ] || run --proto site --model crane --size 1280x720 --quality preview --view wide --out $P/site_crane.png
[ -f $P/yard_crane.png ] || run --proto yard --model crane --size 1280x720 --quality preview --view wide --out $P/yard_crane.png
[ -f $P/yard_at100.png ] || run --proto yard --model at100 --size 1280x720 --quality preview --view wide --out $P/yard_at100.png
[ -f $P/clip/workshop_clip_048.png ] || { mkdir -p $P/clip; run --proto workshop --model crane --size 640x360 --quality preview --samples 16 --cam=15,-8.5,2.6 --look=-6,2.5,4.6 --lens 16 --clip 48 --out $P/clip/workshop_clip.png; }
echo done > tasks/0570/out/proto.done
