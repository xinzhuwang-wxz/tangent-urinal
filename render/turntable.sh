#!/bin/sh
set -eu
# 65 rendered frames, plus their reverse for a seamless loop.
ffmpeg -loglevel error -y -framerate 18 -i "$1/arc-assembly%03d.png" \
 -filter_complex '[0:v]split[a][b];[b]reverse[c];[a][c]concat=n=2:v=1:a=0,format=yuv420p' \
 -threads 4 -c:v libx264 -crf 17 -movflags +faststart figures/arc-assembly.mp4
ffmpeg -loglevel error -y -i figures/arc-assembly.mp4 -filter_complex \
 'fps=12,scale=720:-2:flags=lanczos,split[a][b];[a]palettegen=max_colors=192[p];[b][p]paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle' -loop 0 figures/arc-assembly.gif
