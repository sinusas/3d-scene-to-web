#!/bin/bash
# make_glb.sh: turn your Maya scene into model.glb for your web page, in one go.
#
#   bash make_glb.sh "My Scene.mb"
#
# What it does:
#   1. Maya (without opening its window) saves your scene as an FBX file, using maya_to_fbx.py.
#   2. Blender (also without a window) turns the FBX into model.glb, using blender_to_glb.py.
# model.glb ends up in the same folder as your .mb. The FBX stays there too.
#
# A line starting with # is a comment: a note for people. The computer skips it.

# Where the guide lives on the web. ${SITE:-...} means "use SITE if it's already set, otherwise this".
SITE="${SITE:-https://sinusas.github.io/3d-scene-to-web}"

# $1 is the first thing you typed after the script's name: your .mb file's name
scene="$1"

# -z means "is empty": you didn't type a name
if [ -z "$scene" ]; then
  echo 'Type your .mb file name after the command, in quotes:  bash make_glb.sh "My Scene.mb"'
  exit 1         # stop here. 1 means "something went wrong"
fi

# ! -f means "is not a file": there's no file with that name here
if [ ! -f "$scene" ]; then
  echo "Can't find \"$scene\" in this folder. These are the .mb files here:"
  ls *.mb 2>/dev/null || echo "  (none: are you in Downloads? Type  cd ~/Downloads  first)"
  exit 1
fi

# The names of the files it will make. $( ... ) runs a command and uses what it prints.
folder=$(cd "$(dirname "$scene")" && pwd)       # the folder your .mb is in
fbx="$folder/$(basename "${scene%.*}").fbx"     # ${scene%.*} is the name without ".mb": My Scene.fbx
glb="$folder/model.glb"
log="$folder/make_glb.log"
here=$(cd "$(dirname "$0")" && pwd)             # the folder this script is in

# Download the two scripts this one runs, every time, so you always have the newest
# (an old copy may have a bug that's fixed). If you're offline, use the copies already here.
for f in maya_to_fbx.py blender_to_glb.py; do
  if ! curl -sf -o "$here/$f.new" "$SITE/$f"; then
    rm -f "$here/$f.new"
    [ -f "$here/$f" ] || { echo "Couldn't download $f. Are you online?"; exit 1; }
  else
    mv "$here/$f.new" "$here/$f"
  fi
done

# Where Maya and Blender are installed (the newest Maya, if there are several)
MAYAPY="${MAYAPY:-$(ls -d /Applications/Autodesk/maya20*/Maya.app/Contents/bin/mayapy 2>/dev/null | tail -1)}"
BLENDER="${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}"
if [ -z "$MAYAPY" ]; then echo "Can't find Maya in /Applications/Autodesk. Ask Mr. Sinusas."; exit 1; fi
if [ ! -x "$BLENDER" ]; then echo "Can't find Blender in /Applications. Ask Mr. Sinusas."; exit 1; fi

# Maya and Blender print a lot. >> "$log" 2>&1 sends all of it to make_glb.log instead of
# the screen, and only the important lines show here. ": >" starts the log empty.
: > "$log"

echo "1 of 2: Maya is exporting your scene (a minute or two)..."
rm -f "$fbx"                                    # remove an old FBX, so we know a new one was made
"$MAYAPY" "$here/maya_to_fbx.py" "$scene" "$fbx" >> "$log" 2>&1
grep -E "^(Textures|Left out|Material)" "$log" | sed 's/^/   /'   # show what it found
if [ ! -s "$fbx" ]; then                        # -s means "exists and isn't empty"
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

# du -k gives the size in KB; the math turns it into MB with one decimal
size=$(du -k "$glb" | cut -f1)
echo "Done! model.glb ($((size / 1024)).$((size % 1024 * 10 / 1024)) MB) is in $(basename "$folder")."
echo "Now drag it onto the viewer: $SITE/view.html"

# On a Mac (uname says "Darwin"): show the file and open the viewer
if [ "$(uname)" = "Darwin" ] && [ -z "$NO_OPEN" ]; then
  open -R "$glb"               # a Finder window with model.glb selected, ready to drag
  open "$SITE/view.html"       # and the viewer, in your browser
fi
