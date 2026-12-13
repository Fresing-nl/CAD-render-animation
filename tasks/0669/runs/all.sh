#!/bin/bash
# Task 0669: after the imports, everything one at a time.
until [ -f /tmp/w/imports.done ]; do sleep 10; done
bash /home/user/CAD-render-animation/tasks/0669/runs/everyday.sh
bash /home/user/CAD-render-animation/tasks/0669/runs/newfeatures.sh
