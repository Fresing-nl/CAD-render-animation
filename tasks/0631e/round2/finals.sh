# Round 2's pictures, one at a time on a quiet machine (the times are the measurement): finals.sh <out folder>
O=$1; P=~/venv/bin/python
for v in fall foot weir; do for r in none r1 r2; do
  [ -f $O/${r}_$v.jpg ] || $P render2.py $r CYCLES $v 1600x900 40 40 $O/${r}_$v.jpg 2>/dev/null | grep RESULT | tee -a $O/times.txt
done; done
