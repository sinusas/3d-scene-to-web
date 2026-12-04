# 3D Scene to Web

A guide for New Media students: put your Maya scene (as `model.glb`) and your render video on
your web page. Plain HTML, CSS and JavaScript, so you can open the files and see how it's made.

- `index.html`, `style.css`, `script.js`: the guide itself
- `make_glb.sh`: runs both scripts below in one go (`bash make_glb.sh "My Scene.mb"` in Terminal) and makes `model.glb`
- `maya_to_fbx.py`: exports your Maya scene as an FBX (Maya's Script Editor, or `mayapy` in Terminal)
- `blender_to_glb.py`: turns that FBX into `model.glb` (Blender's Scripting tab, or Terminal)
