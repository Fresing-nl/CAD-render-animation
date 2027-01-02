#!/usr/bin/env bash
# After film.py WORK SHOT all, run bash encode.sh WORK SHOT [SHOT ...].
set -eu
cd "$1"
shift
for shot in "$@"; do
    if [ "$shot" = quay ]; then
        ffmpeg -y -loglevel error -framerate 24 -i "$shot%03d.jpg" -vf "hqdn3d=3:2:4:3" \
            -c:v libx264 -preset fast -crf 16 -pix_fmt yuv420p -movflags +faststart "$shot.mp4"
    else
        y=0
        if [ "$shot" = yard ]; then y=270; fi
        ffmpeg -y -loglevel error -loop 1 -framerate 24 -i "$shot-base.jpg" -framerate 24 -i "$shot%03d.png" \
            -filter_complex "[0][1]overlay=0:$y:shortest=1:format=auto,format=yuv420p" \
            -c:v libx264 -crf 15 -preset fast -movflags +faststart "$shot.mp4"
    fi
    ffprobe -v error -show_entries stream=duration,nb_frames -of csv=p=0 "$shot.mp4"
done
