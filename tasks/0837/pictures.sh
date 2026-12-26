#!/bin/bash
# Task 0837b: the pictures of the ship's paint and set-ups. bash tasks/0837/pictures.sh <work folder> [a|b]
set -u
W=$1; here=$(cd "$(dirname "$0")/../.." && pwd); py=${PY:-$HOME/venv/bin/python}; mkdir -p "$W"
V='52,15,1.12,32,0.5'
a() { "$py" "$here/tasks/0837/ships.py" --out "$W" --size 1200x675 --quality draft \
 "s0:DECK:$V:{}" "s1:DECK:$V:"'{"scheme":"RED"}' "s2:DECK:$V:"'{"scheme":"RED_CREAM"}' "s3:DECK:$V:"'{"scheme":"ORANGE"}' \
 "s4:DECK:$V:"'{"scheme":"GREEN"}' "s5:DECK:$V:"'{"scheme":"BLACK"}' "s6:DECK:$V:"'{"scheme":"WHITE"}' "s7:DECK:$V:"'{"scheme":"SKY_BLUE"}'; }
b() { "$py" "$here/tasks/0837/ships.py" --out "$W" --size 1200x675 --quality draft --logo own --things 60 \
 "c1:DECK:$V:"'{"company":["16263A","FFFFFF"],"name":"OLVANDRIS","crane_n":"ONE"}' \
 'c2:DECK:118,10,0.95,32,0.42:{"company":["0E6E6E","E88B1A"],"name":"BRELLMARIN","house_at":"AFT","crane_n":"ONE"}' \
 'd1:DECK:140,22,0.8,32,0.35:{"scheme":"ORANGE","house_at":"AFT","length":90,"crane_n":"TWO","boats":"FREEFALL","edge":"BULWARK"}' \
 'd2:DECK:40,26,1.0,32,0.55:{"scheme":"GREEN","length":110,"helideck":true,"crane_n":"TWO","cargo_rail":true,"funnels":"RAKED"}' \
 'd3:DECK:60,9,1.2,32,0.5:{"scheme":"WHITE","length":45,"boats":"RESCUE","funnels":"SINGLE","crane_n":"ONE"}' \
 'd4:DECK:60,30,1.0,32,0.5:{"scheme":"BLACK","length":155,"house_at":"AFT","helideck":true,"crane_n":"TWO","funnels":"SLIM"}' \
 'q1:QUAY:42,16,1.1,32,0.5:{"scheme":"SKY_BLUE","length":95,"helideck":true}' \
 'q2:QUAY:-120,14,1.0,32,0.4:{"scheme":"RED_CREAM","house_at":"AFT","crane_n":"ONE","boats":"FREEFALL","edge":"BULWARK"}'; }
case "${2:-all}" in a) a;; b) b;; *) a; b;; esac
exit 0
