"""maya_to_fbx.py - export a Maya scene as an FBX ready to turn into a web .glb.

IN MAYA (menus): save your scene, open Windows > General Editors > Script Editor,
  click a Python tab, paste this whole file, press Cmd+Return.
  It writes  <your-scene-name>.fbx  next to your .mb, then reopens your saved scene.

IN THE TERMINAL:
  mayapy maya_to_fbx.py "My Scene.mb"            -> my-scene.fbx in the same folder
  mayapy maya_to_fbx.py "My Scene.mb" out.fbx

What it does: finds the character's texture images if they moved. Blender can't read most Maya
materials from an FBX (standardSurface, openPBR, Arnold, ramps, procedural textures), so it copies
each one's color onto a plain Lambert and saves its roughness and metalness in a note that
blender_to_glb.py puts back. It also bakes the timeline's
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

def num3(plug):
    """A color attribute's value as (r, g, b), or None if it isn't one."""
    try:
        v = mc.getAttr(plug)
        v = v[0] if isinstance(v, list) else v
        if isinstance(v, tuple) and len(v) == 3 and all(isinstance(c, (int, float)) for c in v):
            return v
    except Exception:
        pass
    return None

def num1(plug, default):
    try:
        v = mc.getAttr(plug)
        return float(v[0] if isinstance(v, list) else v)
    except Exception:
        return default

def average(colors):
    return tuple(sum(c[i] for c in colors) / len(colors) for i in range(3)) if colors else None

def sample(node):
    """The average color of a procedural texture (ramp, checker, noise...), which FBX can't carry."""
    try:
        pts = [(u / 4.0 + 0.125, v / 4.0 + 0.125) for u in range(4) for v in range(4)]
        got = [tuple(mc.colorAtPoint(node, o="RGB", u=u, v=v)) for u, v in pts]
        return average(got)
    except Exception:
        return None

def ramp_colors(sh):
    """A rampShader's color is a list of color stops: use their average."""
    got = []
    try:
        for i in mc.getAttr(sh + ".color", multiIndices=True) or []:
            c = num3("%s.color[%d].color_Color" % (sh, i))
            if c:
                got.append(c)
    except Exception:
        pass
    return average(got)

def web_color(sh):
    """(color, texture plug or None) for any kind of material."""
    if mc.nodeType(sh) == "rampShader":
        return ramp_colors(sh) or (0.6, 0.6, 0.6), None
    for a in ("baseColor", "color", "outColor"):
        if not mc.objExists(sh + "." + a):
            continue
        src = mc.listConnections(sh + "." + a, source=True, destination=False, plugs=True) or []
        if src:
            node = src[0].split(".")[0]
            if mc.nodeType(node) == "file" and src[0].endswith(".outColor"):
                return (1, 1, 1), src[0]            # an image: keep it
            return sample(node) or num3(sh + "." + a) or (0.6, 0.6, 0.6), None
        c = num3(sh + "." + a)
        if c:
            return c, None
    return (0.6, 0.6, 0.6), None

def lambert_everything():
    """Give FBX a material it understands (Lambert) for every kind of Maya material, and keep
    the roughness and metalness in a note that blender_to_glb.py puts back."""
    extra = {}
    for se in mc.ls(type="shadingEngine"):
        sh = (mc.listConnections(se + ".surfaceShader") or [None])[0]
        if not sh:
            continue
        kind = mc.nodeType(sh)
        try:
            col, tex = web_color(sh)
            weight = num1(sh + ".baseWeight", num1(sh + ".base", 1.0))
            glass = num1(sh + ".transmissionWeight", num1(sh + ".transmission", 0.0))
            see = num3(sh + ".transparency")        # Lambert, Blinn, Phong, ramp...
            if see and not glass:
                glass = sum(see) / 3.0
            glow = num1(sh + ".emissionWeight", num1(sh + ".emission", 0.0))
            if not glow and num1(sh + ".emissionLuminance", 0.0) > 0:
                glow = 1.0
            glow_col = num3(sh + ".emissionColor") or (1, 1, 1)
            if not glow and num3(sh + ".incandescence") and max(num3(sh + ".incandescence")) > 0:
                glow, glow_col = 1.0, num3(sh + ".incandescence")
            if kind == "blinn":
                rough = num1(sh + ".eccentricity", 0.3)
            elif kind in ("phong", "phongE"):
                rough = min(1.0, (2.0 / (num1(sh + ".cosinePower", 20.0) + 2.0)) ** 0.5)
            elif kind in ("lambert", "surfaceShader", "aiFlat", "rampShader", "shadingMap"):
                rough = 0.9
            else:
                rough = num1(sh + ".specularRoughness", 0.5)
            metal = num1(sh + ".baseMetalness", num1(sh + ".metalness", 0.0))
        except Exception as e:                      # anything odd: plain gray, never stop the export
            print("Material %s (%s): used gray (%s)" % (sh, kind, e))
            col, tex, weight, glass, glow, glow_col, rough, metal = (0.6, 0.6, 0.6), None, 1.0, 0, 0, (1, 1, 1), 0.5, 0.0
        lam = mc.shadingNode("lambert", asShader=True, name=sh + "_web")
        mc.setAttr(lam + ".color", *[max(0, min(1, c * weight)) for c in col], type="double3")
        if tex:
            try:
                mc.connectAttr(tex, lam + ".color", force=True)
            except Exception:
                pass
        if glass:
            mc.setAttr(lam + ".transparency", *[min(0.85, glass)] * 3, type="double3")
        if glow:
            mc.setAttr(lam + ".incandescence", *[max(0, min(1, c * glow)) for c in glow_col], type="double3")
        mc.connectAttr(lam + ".outColor", se + ".surfaceShader", force=True)
        extra[lam] = {"roughness": round(rough, 3), "metal": round(metal, 3)}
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
        if not mc.objExists(m):                     # went with a boolean's history, below
            continue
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
            # Another mesh is made from this one. A boolean's hidden starting shapes: freeze the
            # result (delete its history) so this one can go. The character rig's hidden heads
            # feed a deformer instead (blendShape, skin): those stay, Blender removes them.
            try:
                made = [r for r in mc.ls(mc.listHistory(m, future=True) or [], type="mesh", long=True) if r != m]
                if not made or any(mc.ls(mc.listHistory(r) or [], type="geometryFilter") for r in made):
                    continue
            except Exception:
                continue
            for r in made:
                try:
                    mc.delete(mc.listRelatives(r, parent=True, fullPath=True) or r, constructionHistory=True)
                except Exception:
                    pass
            if not mc.objExists(m):
                gone.append(path[1].split("|")[-1] if len(path) > 1 else m)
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
