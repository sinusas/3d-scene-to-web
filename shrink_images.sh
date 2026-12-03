#!/bin/bash
# shrink_images.sh: make the pictures in a folder smaller, keeping their names and types,
# so your HTML doesn't change. Each original is moved into an "originals" folder first.
#
#   bash shrink_images.sh media
#
# Uses sips, the image tool built into every Mac. Run it again any time: a picture whose
# original is already in "originals" is skipped, so nothing gets shrunk twice.

MAX=1600       # the longest side, in pixels: plenty for a web page
QUALITY=70     # JPEG quality out of 100: looks the same on screen, much smaller file

FOLDER="${1:-.}"                 # the folder you named, or the one you're in
cd "$FOLDER" || exit 1
shopt -s nullglob nocaseglob     # no pictures of a type? skip it. .JPG counts as .jpg
mkdir -p originals

for f in *.jpg *.jpeg *.png; do
  if [ -e "originals/$f" ]; then
    echo "skip    $f (already shrunk)"
    continue
  fi

  mv "$f" "originals/$f"

  # How big is it? sips prints "pixelWidth: 4032"; awk keeps just the number.
  w=$(sips -g pixelWidth "originals/$f" | awk '/pixelWidth/ {print $2}')
  h=$(sips -g pixelHeight "originals/$f" | awk '/pixelHeight/ {print $2}')

  options=()
  if [ -n "$w" ] && { [ "$w" -gt "$MAX" ] || [ "$h" -gt "$MAX" ]; }; then
    options+=(-Z "$MAX")                       # shrink so the longest side is MAX
  fi
  case "$f" in
    *.png|*.PNG) ;;                            # PNG has no quality setting
    *) options+=(-s formatOptions "$QUALITY") ;;
  esac

  if [ -z "$w" ] || ! sips "${options[@]}" "originals/$f" --out "$f" > /dev/null; then
    cp "originals/$f" "$f"                     # sips couldn't read it: put it back as it was
    echo "error   $f (left as it was)"
    continue
  fi

  before=$(wc -c < "originals/$f")
  after=$(wc -c < "$f")
  if [ "$after" -ge "$before" ]; then
    cp "originals/$f" "$f"                     # no smaller? keep the original
    echo "kept    $f ($((before / 1024)) KB, already small)"
  else
    echo "shrunk  $f: $((before / 1024)) KB -> $((after / 1024)) KB"
  fi
done

echo "Done. The originals are in $FOLDER/originals"
