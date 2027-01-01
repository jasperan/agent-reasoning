#!/usr/bin/env bash
# Turn the terminal recording into the page's two videos and their posters.
# Usage: interactive/scripts/build_terminal.sh [recording.gif]   (needs ffmpeg)
#
# Wide: the whole screen. Narrow: the main pane above the question and clock lines,
# so the text stays readable on a phone. Both get a strip at the bottom for the
# player's buttons, which would otherwise cover the clock.
# The crops fit the 1200x902 recording made from assets/tui-tree.json.
set -euo pipefail

root="$(cd "$(dirname "$0")/../.." && pwd)"
gif="${1:-$root/assets/tui-tree.gif}"
out="$root/interactive/public/media"
bg=0x0e0f13

wide="[0:v]crop=1184:886:8:8,pad=1184:972:0:0:$bg[v]"
narrow="[0:v]split[a][b];[a]crop=880:728:298:76[pane];[b]crop=880:78:22:808[foot];[pane][foot]vstack,pad=896:992:8:16:$bg[v]"

mkdir -p "$out"
for size in wide narrow; do
  video="$out/tui-$size.mp4"
  ffmpeg -v error -y -i "$gif" -filter_complex "${!size}" -map "[v]" \
    -c:v libx264 -crf 20 -preset veryslow -pix_fmt yuv420p -movflags +faststart "$video"
  ffmpeg -v error -y -sseof -0.2 -i "$video" -update 1 -frames:v 1 -vf "split[a][b];[a]palettegen=128[p];[b][p]paletteuse=dither=none" "$out/tui-$size.png"
done
