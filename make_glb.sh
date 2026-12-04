#!/bin/bash
# make_glb.sh: turn your Maya scene into model.glb for your web page, in one go.
#
#   bash make_glb.sh "My Scene.mb"
#
# 1. Maya (without opening its window) exports an FBX, with the script maya_to_fbx.py.
# 2. Blender (also without a window) turns the FBX into model.glb, with blender_to_glb.py.
# model.glb goes in the same folder as your .mb. The FBX stays there too, in case you need it.
# It downloads the two .py scripts next to itself each time, so they're always the newest.

SITE="${SITE:-https://sinusas.github.io/3d-scene-to-web}"

scene="$1"
if [ -z "$scene" ]; then
  echo 'Type your .mb file name after the command, in quotes:  bash make_glb.sh "My Scene.mb"'
  exit 1
fi
if [ ! -f "$scene" ]; then
  echo "Can't find \"$scene\" in this folder. These are the .mb files here:"
  ls *.mb 2>/dev/null || echo "  (none: are you in Downloads? Type  cd ~/Downloads  first)"
  exit 1
fi

folder=$(cd "$(dirname "$scene")" && pwd)
fbx="$folder/$(basename "${scene%.*}").fbx"
glb="$folder/model.glb"
log="$folder/make_glb.log"
here=$(cd "$(dirname "$0")" && pwd)

# The two scripts this one runs: always get the newest copies (an old one may have a bug that's fixed),
# and only use what's already here if the download fails
for f in maya_to_fbx.py blender_to_glb.py; do
  if ! curl -sf -o "$here/$f.new" "$SITE/$f"; then
    rm -f "$here/$f.new"
    [ -f "$here/$f" ] || { echo "Couldn't download $f. Are you online?"; exit 1; }
  else
    mv "$here/$f.new" "$here/$f"
  fi
done

# Where Maya and Blender are (the newest Maya, if there are several)
MAYAPY="${MAYAPY:-$(ls -d /Applications/Autodesk/maya20*/Maya.app/Contents/bin/mayapy 2>/dev/null | tail -1)}"
BLENDER="${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}"
if [ -z "$MAYAPY" ]; then echo "Can't find Maya in /Applications/Autodesk. Ask Mr. Sinusas."; exit 1; fi
if [ ! -x "$BLENDER" ]; then echo "Can't find Blender in /Applications. Ask Mr. Sinusas."; exit 1; fi

: > "$log"     # Maya and Blender print a lot: it goes in make_glb.log, and only the main lines show here

echo "1 of 2: Maya is exporting your scene (a minute or two)..."
rm -f "$fbx"
"$MAYAPY" "$here/maya_to_fbx.py" "$scene" "$fbx" >> "$log" 2>&1
grep -E "^(Textures|Left out|Material)" "$log" | sed 's/^/   /'
if [ ! -s "$fbx" ]; then
  echo "Maya couldn't export it. Show Mr. Sinusas the end of make_glb.log (in the same folder)."
  exit 1
fi

echo "2 of 2: Blender is making model.glb..."
rm -f "$glb"
"$BLENDER" -b --python "$here/blender_to_glb.py" -- "$fbx" "$glb" >> "$log" 2>&1
if [ ! -s "$glb" ]; then
  echo "Blender couldn't make model.glb. Show Mr. Sinusas the end of make_glb.log (in the same folder)."
  exit 1
fi

size=$(du -k "$glb" | cut -f1)
echo "Done! model.glb ($((size / 1024)).$((size % 1024 * 10 / 1024)) MB) is in $(basename "$folder")."
echo "Now drag it onto the viewer: $SITE/view.html"

if [ "$(uname)" = "Darwin" ] && [ -z "$NO_OPEN" ]; then
  open -R "$glb"               # a Finder window with model.glb selected, ready to drag
  open "$SITE/view.html"       # and the viewer, in your browser
fi
