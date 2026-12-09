# -*- coding: utf-8 -*-
"""Export the apartment to GLB for the web walkthrough.
Run inside Blender (after build_apartment.py). Doors are exported CLOSED; the open angle of every
door leaf is stored as custom property `open_delta_rad` (rotation about the hinge)."""
import bpy, math, re, os

def _project_root():
    env = os.environ.get("HOME_TOUR_ROOT")
    if env:
        return env.replace("\\", "/")
    try:
        return os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace("\\", "/")
    except NameError:
        return os.path.dirname(os.path.dirname(bpy.data.filepath)).replace("\\", "/")


OUT = _project_root() + "/web-walkthrough/models/regissorgatan11.glb"
os.makedirs(os.path.dirname(OUT), exist_ok=True)

leaf_re = re.compile(r"^DOOR_.*_Leaf\d$")
saved = {}
for ob in bpy.data.objects:
    if leaf_re.match(ob.name):
        closed = ob["closed_angle_rad"]
        diff = (ob.rotation_euler.z - closed + math.pi) % (2 * math.pi) - math.pi
        ob["open_delta_rad"] = diff
        saved[ob.name] = ob.rotation_euler.z
        ob.rotation_euler.z = closed

# make sure hidden (ceiling) collection is exported too
lc = bpy.context.view_layer.layer_collection.children["01_STRUCTURE"].children["03_Ceiling_Slab"]
was_hidden = lc.hide_viewport
lc.hide_viewport = False
bpy.context.view_layer.update()

bpy.ops.export_scene.gltf(
    filepath=OUT, export_format='GLB', export_extras=True, export_cameras=False, export_lights=False,
    export_apply=True, export_yup=True, use_visible=False, use_renderable=False,
    export_materials='EXPORT', export_image_format='AUTO')

lc.hide_viewport = was_hidden
for n, z in saved.items():
    bpy.data.objects[n].rotation_euler.z = z
print("exported", OUT, os.path.getsize(OUT))
