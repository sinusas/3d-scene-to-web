#!/bin/bash
# make_glb.sh: turn your Maya scene into model.glb for your web page.
#
#   bash make_glb.sh "My Scene.mb"
#
# 1. Maya saves your scene as an FBX file (using maya_to_fbx.py).
# 2. Blender turns the FBX into model.glb (using blender_to_glb.py).
# Both run without opening their windows. Everything happens in this folder.
#
# A line starting with # is a comment: a note for people. The computer skips it.

SITE="https://sinusas.github.io/3d-scene-to-web"

# $1 is the first thing you typed after "bash make_glb.sh": your .mb file's name
scene="$1"
fbx="${scene%.mb}.fbx"        # the same name, with .fbx instead of .mb

# Did you type a name? (-z means "is empty")
if [ -z "$scene" ]; then
  echo 'Type your .mb file name after the command, in quotes:  bash make_glb.sh "My Scene.mb"'
  exit 1                      # stop here
fi

# Is there a file with that name here? (! -f means "is not a file")
if [ ! -f "$scene" ]; then
  echo "Can't find \"$scene\" here. Check the spelling. The .mb files in this folder are:"
  ls *.mb 2>/dev/null         # 2>/dev/null hides the error if there are none
  echo "(None listed? Type  cd ~/Downloads  first.)"
  exit 1
fi

# Get the newest copies of the two scripts this one runs (curl downloads a file)
curl -s -O "$SITE/maya_to_fbx.py"
curl -s -O "$SITE/blender_to_glb.py"

# Where Maya and Blender are. ls lists every Maya installed; tail -1 keeps the newest.
MAYAPY=$(ls /Applications/Autodesk/maya20*/Maya.app/Contents/bin/mayapy | tail -1)
BLENDER=/Applications/Blender.app/Contents/MacOS/Blender

# Maya and Blender print a lot. > make_glb.log 2>&1 puts all of it in the file make_glb.log
# instead of on your screen (>> adds to the end of the file instead of starting it over).

echo "1 of 2: Maya is exporting your scene (a minute or two)..."
rm -f "$fbx"                  # remove an old FBX first, so we can tell if a new one was made
"$MAYAPY" maya_to_fbx.py "$scene" "$fbx" > make_glb.log 2>&1
grep -E "^(Textures|Left out)" make_glb.log     # show the lines about textures and hidden things
if [ ! -f "$fbx" ]; then
  echo "Maya couldn't export it. Show Mr. Sinusas the end of make_glb.log."
  exit 1
fi

echo "2 of 2: Blender is making model.glb..."
rm -f model.glb
"$BLENDER" -b --python blender_to_glb.py -- "$fbx" model.glb >> make_glb.log 2>&1
if [ ! -f model.glb ]; then
  echo "Blender couldn't make model.glb. Show Mr. Sinusas the end of make_glb.log."
  exit 1
fi

echo "Done! Drag model.glb onto the viewer: $SITE/view.html"
open -R model.glb             # a Finder window with model.glb selected, ready to drag
open "$SITE/view.html"        # and the viewer, in your browser
