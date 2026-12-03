"""blender_to_glb.py - turn the FBX from maya_to_fbx.py into a .glb for a web page or Merge.

IN THE TERMINAL:
  blender -b --python blender_to_glb.py -- my-scene.fbx            -> my-scene.glb
  blender -b --python blender_to_glb.py -- my-scene.fbx media/my-scene.glb

IN BLENDER (menus): File > Import > FBX first. Then open the Scripting tab, click New,
  paste this whole file and click Run Script (the play button). The export window opens
  with the settings already chosen: pick your media folder, name the file, click Export.

It puts back each material's roughness and metalness (saved by maya_to_fbx.py), removes
cameras and lights, merges all animation into one clip and compresses the meshes.
It also writes model-merge.glb: the same model without compression, to upload to MERGE.
"""
import json, os, sys
import bpy

SETTINGS = dict(export_format="GLB",
                export_animations=True, export_animation_mode="ACTIVE_ACTIONS",  # one clip
                export_cameras=False, export_lights=False,
                export_draco_mesh_compression_enable=True,                       # smaller file
                export_yup=True)

def rig_leftover(o):
    while o:
        if "DO_NOT_DELETE" in o.name or "blendShapeSculptTargets" in o.name:
            return True
        o = o.parent
    return False

def tidy_scene():
    restored = 0
    for o in list(bpy.data.objects):
        note = o.get("webmat")
        if note:
            for name, v in json.loads(note).items():
                m = bpy.data.materials.get(name)
                node = m.node_tree.nodes.get("Principled BSDF") if m and m.node_tree else None
                if node:
                    node.inputs["Roughness"].default_value = v.get("roughness", 0.5)
                    node.inputs["Metallic"].default_value = v.get("metal", 0.0)
                    restored += 1
        if note or o.type in ("CAMERA", "LIGHT") or rig_leftover(o):
            bpy.data.objects.remove(o, do_unlink=True)
    print("Restored roughness and metalness on %d material(s)" % restored)

args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
if bpy.app.background:                              # terminal
    if not args:
        sys.exit("usage: blender -b --python blender_to_glb.py -- scene.fbx [out.glb]")
    src = os.path.abspath(args[0])
    out = os.path.abspath(args[1]) if len(args) > 1 else os.path.splitext(src)[0] + ".glb"
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=src, use_anim=True)
    tidy_scene()
    bpy.ops.export_scene.gltf(filepath=out, **SETTINGS)
    mb = os.path.getsize(out) / 1e6
    print("Wrote %s (%.1f MB)%s" % (out, mb, "  <- big: see the guide" if mb > 20 else ""))
    merge = os.path.join(os.path.dirname(out), "model-merge.glb")      # for MERGE: no compression
    bpy.ops.export_scene.gltf(filepath=merge, **dict(SETTINGS, export_draco_mesh_compression_enable=False))
    print("Wrote %s (%.1f MB) for MERGE" % (merge, os.path.getsize(merge) / 1e6))
else:                                               # Blender window, Scripting tab
    tidy_scene()
    merge = os.path.join(os.path.expanduser("~/Downloads"), "model-merge.glb")   # for MERGE
    bpy.ops.export_scene.gltf(filepath=merge, **dict(SETTINGS, export_draco_mesh_compression_enable=False))
    print("Wrote " + merge + " for MERGE")
    bpy.ops.export_scene.gltf("INVOKE_DEFAULT", **SETTINGS)
