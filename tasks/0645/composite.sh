#!/bin/bash
# task 0645: put the backplate photo behind the render made with --proto backplate (transparent film, shadow catcher)
# usage: composite.sh <backplate.jpg> <render.png> <out.png>
set -e
size=$(identify -format "%wx%h" "$2")
convert "$1" -resize "${size}!" "$2" -composite "$3"
