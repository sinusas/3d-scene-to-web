"""maya_to_fbx.py - export a Maya scene as an FBX ready to turn into a web .glb.

IN MAYA (menus): save your scene, open Windows > General Editors > Script Editor,
  click a Python tab, paste this whole file, press Cmd+Return.
  It writes  <your-scene-name>.fbx  next to your .mb, then reopens your saved scene.

IN THE TERMINAL:
  mayapy maya_to_fbx.py "My Scene.mb"            -> my-scene.fbx in the same folder
  mayapy maya_to_fbx.py "My Scene.mb" out.fbx

What it does: finds the character's texture images if they moved. Blender can't read standardSurface / openPBR / Arnold materials from an
FBX, so it copies each one's color onto a plain Lambert and saves its roughness and
metalness in a note that blender_to_glb.py puts back. It also bakes the timeline's
animation and leaves out cameras, lights and anything you hid (unless its hiding is keyframed).
"""
import json, os, re, sys
import maya.cmds as mc
if not hasattr(mc, "file"):                       # terminal (mayapy): start Maya without a window
    import maya.standalone
    maya.standalone.initialize(name="python")
    import maya.cmds as mc
import maya.mel as mel

def web_name(path):
    base = os.path.splitext(os.path.basename(path))[0]
    base = re.sub(r"[^a-z0-9_]+", "-", base.lower()).strip("-")
    return os.path.join(os.path.dirname(path), (base or "scene") + ".fbx")

def find_textures(scene_path):
    """The Mr. Sinusas character's images (Sinusas_Body_Color.jpg and friends): if Maya
    can't find one where the scene says it is, look for it in nearby sourceimages folders."""
    here = os.path.dirname(scene_path)
    places = [here, os.path.join(here, "sourceimages"),
              os.path.join(os.path.dirname(here), "sourceimages"),
              os.path.join(mc.workspace(q=True, rootDirectory=True), "sourceimages")]
    home = os.path.expanduser("~")
    for top in (os.path.dirname(here), os.path.join(home, "Downloads"),
                os.path.join(home, "Desktop"), os.path.join(home, "Documents")):
        for root, dirs, files in os.walk(top):
            if root.count(os.sep) - top.count(os.sep) >= 3:
                dirs[:] = []                        # don't dig too deep
            if os.path.basename(root) == "sourceimages":
                places.append(root)
    fixed, missing = 0, []
    for node in mc.ls(type="file"):
        path = mc.getAttr(node + ".fileTextureName") or ""
        if not path or os.path.exists(mc.workspace(expandName=path)):
            continue
        name = os.path.basename(path.replace("\\", "/"))
        for place in places:
            if os.path.exists(os.path.join(place, name)):
                mc.setAttr(node + ".fileTextureName", os.path.join(place, name), type="string")
                fixed += 1
                break
        else:                                       # only color images matter on the web
            used = mc.listConnections(node + ".outColor", source=False, destination=True, plugs=True) or []
            if any(u.endswith((".baseColor", ".color")) for u in used):
                missing.append(name)
    print("Textures: %d found in another folder, %d missing %s" % (fixed, len(missing), sorted(set(missing))))
    return sorted(set(missing))

def lambert_everything():
    """Give FBX a color it understands (Lambert) and keep the standardSurface / openPBR
    roughness and metalness in a note that blender_to_glb.py puts back."""
    extra = {}
    for se in mc.ls(type="shadingEngine"):
        sh = (mc.listConnections(se + ".surfaceShader") or [None])[0]
        if not sh or mc.nodeType(sh) in ("lambert", "blinn", "phong", "phongE"):
            continue
        def get(*attrs, default=None):
            for attr in attrs:
                if mc.objExists(sh + "." + attr):
                    v = mc.getAttr(sh + "." + attr)
                    return v[0] if isinstance(v, list) else v
            return default
        col = get("baseColor", "color", default=(0.6, 0.6, 0.6))
        tex = None                                  # an image texture plugged into the color
        for a in ("baseColor", "color"):
            if mc.objExists(sh + "." + a):
                src = mc.listConnections(sh + "." + a, source=True, destination=False, plugs=True)
                if src:
                    tex, col = src[0], (1, 1, 1)
                    break
        weight = get("baseWeight", "base", default=1.0)
        glass = get("transmissionWeight", "transmission", default=0.0)
        glow = get("emissionWeight", "emission", default=0.0)
        if not glow and (get("emissionLuminance", default=0.0) or 0) > 0:
            glow = 1.0
        glow_col = get("emissionColor", default=(1, 1, 1))
        lam = mc.shadingNode("lambert", asShader=True, name=sh + "_web")
        mc.setAttr(lam + ".color", *[max(0, min(1, c * weight)) for c in col], type="double3")
        if tex:
            try:
                mc.connectAttr(tex, lam + ".color", force=True)
            except Exception:                       # not a color output: neutral gray instead
                mc.setAttr(lam + ".color", 0.62, 0.6, 0.57, type="double3")
        if glass:
            mc.setAttr(lam + ".transparency", *[min(0.85, glass)] * 3, type="double3")
        if glow:
            mc.setAttr(lam + ".incandescence", *[min(1, c * glow) for c in glow_col], type="double3")
        mc.connectAttr(lam + ".outColor", se + ".surfaceShader", force=True)
        extra[lam] = {"roughness": round(get("specularRoughness", default=0.5), 3),
                      "metal": round(get("baseMetalness", "metalness", default=0.0), 3)}
    if extra:                                       # rides along in the FBX as an empty
        note = mc.createNode("transform", name="web_material_info")
        mc.addAttr(note, longName="webmat", dataType="string")
        mc.setAttr(note + ".webmat", json.dumps(extra), type="string")
    for t in mc.ls("*DO_NOT_DELETE*", "*:*DO_NOT_DELETE*", type="transform") or []:
        try:                                        # character rig's hidden sculpt targets
            mc.setAttr(t + ".visibility", 0)
        except Exception:
            pass

def drop_hidden():
    """Leave out meshes hidden in Maya (Display > Hide, or a hidden layer): the web viewer would
    show them, and zoom out to fit them. Kept: anything whose visibility is keyframed, and any
    mesh another node reads (like the character rig's)."""
    gone = []
    for m in mc.ls(type="mesh", long=True) or []:
        if mc.getAttr(m + ".intermediateObject") or mc.ls(m, visible=True):
            continue
        path = [m] + (mc.listRelatives(m, allParents=True, fullPath=True) or [])
        while True:                                 # the mesh and everything above it
            up = mc.listRelatives(path[-1], parent=True, fullPath=True)
            if not up:
                break
            path.append(up[0])
        if any(mc.listConnections(n + ".visibility", s=True, d=False) for n in path):
            continue                                # keyframed: it appears at some point
        if mc.listConnections(m + ".worldMesh", s=False, d=True) or \
           mc.listConnections(m + ".outMesh", s=False, d=True):
            continue
        try:
            mc.delete(m)
            gone.append(path[1].split("|")[-1] if len(path) > 1 else m)
        except Exception:
            pass
    if gone:
        print("Left out (hidden): " + ", ".join(sorted(set(gone))))

def export(out):
    start = mc.playbackOptions(q=True, min=True)
    end = mc.playbackOptions(q=True, max=True)
    mel.eval("FBXResetExport")
    mel.eval("FBXExportBakeComplexAnimation -v true")
    mel.eval("FBXExportBakeComplexStart -v %d" % start)
    mel.eval("FBXExportBakeComplexEnd -v %d" % end)
    mel.eval("FBXExportCameras -v false")
    mel.eval("FBXExportLights -v false")
    mel.eval("FBXExportEmbeddedTextures -v true")
    mel.eval('FBXExport -f "%s"' % out.replace("\\", "/"))
    print("Wrote %s (frames %d-%d)" % (out, start, end))

try:
    mc.loadPlugin("fbxmaya", quiet=True)
except Exception:
    pass

if mc.about(batch=True):                            # terminal
    args = [a for a in sys.argv[1:] if a]
    if not args:
        print("usage: mayapy maya_to_fbx.py scene.mb [out.fbx]")
    else:
        src = os.path.abspath(args[0])
        mc.file(src, open=True, force=True, ignoreVersion=True, prompt=False)
        find_textures(src)
        drop_hidden()
        lambert_everything()
        export(os.path.abspath(args[1]) if len(args) > 1 else web_name(src))
    sys.stdout.flush()
    os._exit(0)
else:                                               # Script Editor
    scene = mc.file(q=True, sceneName=True)
    if not scene or mc.file(q=True, modified=True):
        mc.confirmDialog(title="Save first", message="Save your scene (File > Save Scene), then run this again.")
    else:
        missing = find_textures(scene)
        drop_hidden()
        lambert_everything()
        out = web_name(scene)
        export(out)
        mc.file(scene, open=True, force=True)      # put your real materials back
        msg = "Saved " + os.path.basename(out) + "\nnext to your scene."
        if missing:
            msg += "\n\nThese texture images weren't found, so those parts will be white:\n" + \
                   "\n".join(missing) + "\n\nSee 'Fix the character's textures' in the guide."
        mc.confirmDialog(title="Done", message=msg)
