# -*- coding: utf-8 -*-
"""
Home Tour - furnished apartment (78.5 m2) - Blender build script.
All plan coordinates are in cm, X = east, Y = SOUTH (as on the floor plan), origin = interior
north-west corner of Bedroom 1.  Blender coords: X = x*0.01, Y = -y*0.01, Z = z*0.01  (metres).
Re-runnable: it wipes everything it created before and rebuilds.
"""
import bpy, bmesh, math, os
from mathutils import Vector

def _project_root():
    """repo root: $HOME_TOUR_ROOT, else next to this script, else the folder above the saved .blend."""
    env = os.environ.get("HOME_TOUR_ROOT")
    if env:
        return env.replace("\\", "/")
    try:
        return os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace("\\", "/")
    except NameError:
        if bpy.data.filepath:
            return os.path.dirname(os.path.dirname(bpy.data.filepath)).replace("\\", "/")
        raise RuntimeError("Save the .blend inside <repo>/blender/ or set HOME_TOUR_ROOT")


PROJECT = _project_root()
BLEND = PROJECT + "/blender/Home_Tour_Apartment.blend"
M = 0.01

# ---------------------------------------------------------------- parameters (cm)
H = 245            # ceiling height            (given by owner: 245 cm)
T_EXT = 23         # exterior / bearing wall   (measured from plan drawing)
T_INT = 10         # interior partition        (plan: 280+10+260)
SLAB = 23          # floor slab / ceiling slab thickness
WIN_SILL, WIN_HEAD = 90, 215      # ASSUMPTION
DOOR_H = 206       # door opening height       # ASSUMPTION
SKIRT_H, SKIRT_T = 9, 1.3

# ---------------------------------------------------------------- scene cleanup
scn = bpy.context.scene
scn.unit_settings.system = 'METRIC'
scn.unit_settings.scale_length = 1.0
scn.unit_settings.length_unit = 'METERS'

for ob in list(bpy.data.objects):
    bpy.data.objects.remove(ob, do_unlink=True)
for c in list(bpy.data.collections):
    bpy.data.collections.remove(c)
for blk in (bpy.data.meshes, bpy.data.materials, bpy.data.cameras, bpy.data.lights, bpy.data.images):
    for d in list(blk):
        blk.remove(d)


def coll(name, parent=None):
    c = bpy.data.collections.new(name)
    (parent or scn.collection).children.link(c)
    return c


# ---------------------------------------------------------------- materials
def mat(name, color, rough=0.6, metal=0.0, glass=False, alpha=1.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    m.diffuse_color = (*color, alpha)
    if glass:
        for k, v in (("Transmission Weight", 1.0), ("IOR", 1.45), ("Roughness", 0.02)):
            if k in b.inputs:
                b.inputs[k].default_value = v
        m.diffuse_color = (0.7, 0.85, 0.95, 0.25)
        try:
            m.surface_render_method = 'BLENDED'
        except Exception:
            pass
    return m


MAT = {
    "wall": mat("MAT_Wall_Paint_White", (0.90, 0.90, 0.88), 0.85),
    "ceiling": mat("MAT_Ceiling_White", (0.97, 0.97, 0.98), 0.9),
    "concrete": mat("MAT_Concrete_Grey", (0.45, 0.45, 0.46), 0.9),
    "oak": mat("MAT_Floor_Laminate_Oak", (0.50, 0.40, 0.30), 0.45),
    "tile": mat("MAT_Tile_Stone_Beige", (0.62, 0.58, 0.51), 0.35),
    "trim": mat("MAT_Trim_White", (0.95, 0.95, 0.94), 0.5),
    "door": mat("MAT_Door_White", (0.94, 0.94, 0.93), 0.45),
    "frame": mat("MAT_Window_Frame_Black", (0.03, 0.03, 0.03), 0.45),
    "glass": mat("MAT_Glass_Clear", (0.8, 0.9, 1.0), 0.02, glass=True),
    "rad": mat("MAT_Radiator_White", (0.96, 0.96, 0.96), 0.35),
    "cab": mat("MAT_Cabinet_White", (0.93, 0.93, 0.92), 0.4),
    "ward": mat("MAT_Wardrobe_Greige", (0.84, 0.82, 0.78), 0.5),
    "steel": mat("MAT_Steel_Brushed", (0.65, 0.66, 0.68), 0.35, metal=1.0),
    "worktop": mat("MAT_Worktop_Stone_Grey", (0.60, 0.58, 0.55), 0.4),
    "ceramic": mat("MAT_Ceramic_White", (0.98, 0.98, 0.98), 0.12),
    "appl": mat("MAT_Appliance_Steel", (0.72, 0.73, 0.75), 0.3, metal=0.8),
    "sillstone": mat("MAT_Sill_Stone_DarkGrey", (0.20, 0.21, 0.22), 0.35),
    "brass": mat("MAT_Handle_Brass", (0.75, 0.58, 0.28), 0.3, metal=1.0),
    "black": mat("MAT_Black_Matte", (0.02, 0.02, 0.02), 0.4),
    "wood_dark": mat("MAT_Wood_Walnut_Dark", (0.17, 0.09, 0.055), 0.45),
    "upper": mat("MAT_Cabinet_Upper_Beige", (0.74, 0.70, 0.60), 0.5),
    "smoke": mat("MAT_Glass_Smoked", (0.15, 0.15, 0.16), 0.02, glass=True),
    "bfloor": mat("MAT_Balcony_Floor_Oak", (0.55, 0.40, 0.28), 0.5),
    "redcap": mat("MAT_Balcony_Cap_Red", (0.48, 0.20, 0.20), 0.5),
    "awning": mat("MAT_Awning_Cream", (0.9, 0.88, 0.8), 0.7),
    "bframe": mat("MAT_Balcony_Frame_Graphite", (0.10, 0.11, 0.12), 0.4, metal=0.5),
    "frosted": mat("MAT_Glass_Frosted_Milky", (0.88, 0.9, 0.9), 0.55),
    "kit_tile": mat("MAT_Kitchen_Tile_Stone_LightGrey", (0.80, 0.78, 0.74), 0.45),
    "grout": mat("MAT_Tile_Grout_Beige", (0.66, 0.62, 0.55), 0.8),
    "rail": mat("MAT_Balcony_Rail_Dark", (0.12, 0.12, 0.13), 0.4, metal=0.6),
}

# per-room wall paint so rooms can be told apart (faces get the colour of the room they face)
PAINT = {
    "Bedroom1": mat("MAT_Paint_Bedroom1_Sage", (0.90, 0.90, 0.88), 0.85),
    "Bedroom2": mat("MAT_Paint_Bedroom2_BlueGrey", (0.90, 0.90, 0.88), 0.85),
    "LivingRoom": mat("MAT_Paint_Living_Cream", (0.90, 0.90, 0.88), 0.85),
    "Dining": mat("MAT_Paint_Dining_Peach", (0.90, 0.90, 0.88), 0.85),
    "Kitchen": mat("MAT_Paint_Kitchen_Stone", (0.90, 0.90, 0.88), 0.85),
    "Hall": mat("MAT_Paint_Hall_Greige", (0.90, 0.90, 0.88), 0.85),
    "Bathroom": mat("MAT_Paint_Bathroom_Sand", (0.90, 0.90, 0.88), 0.85),
    "WC": mat("MAT_Paint_WC_Sand", (0.90, 0.90, 0.88), 0.85),
}

# ---------------------------------------------------------------- collections
C_STR = coll("01_STRUCTURE")
C_WALL = coll("01_Walls", C_STR)
C_FLOOR = coll("02_Floors", C_STR)
C_CEIL = coll("03_Ceiling_Slab", C_STR)
C_BALC = coll("04_Balcony", C_STR)
C_OPEN = coll("02_OPENINGS")
C_WIN = coll("01_Windows", C_OPEN)
C_DOOR = coll("02_Doors", C_OPEN)
C_TRIM = coll("03_TRIM")
C_SKIRT = coll("01_Baseboards", C_TRIM)
C_CASE = coll("02_Casings_Sills", C_TRIM)
C_FIX = coll("04_FIXED_INSTALLATIONS")
C_RAD = coll("01_Radiators", C_FIX)
C_WARD = coll("02_Wardrobes_BuiltIn", C_FIX)
C_KIT = coll("03_Kitchen_Fixed", C_FIX)
C_SAN = coll("04_Sanitary", C_FIX)
C_TV = coll("05_TV_Wall", C_FIX)
C_ANN = coll("05_ANNOTATION")
C_CAM = coll("06_CAMERAS_LIGHTS")


# ---------------------------------------------------------------- geometry helpers
def box(bm, x0, x1, y0, y1, z0, z1):
    """axis-aligned box in plan cm (y = plan y, flipped to Blender -Y)."""
    xs = (x0 * M, x1 * M)
    ys = (-y1 * M, -y0 * M)
    zs = (z0 * M, z1 * M)
    v = [bm.verts.new((xs[i], ys[j], zs[k])) for i in (0, 1) for j in (0, 1) for k in (0, 1)]
    for a, b, c, d in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
        bm.faces.new((v[a], v[b], v[c], v[d]))


def rbox(bm, axis, r0, r1, f0, f1, z0, z1):
    """box where r = run coordinate along `axis`, f = fixed (thickness) coordinate."""
    if axis == 'x':
        box(bm, r0, r1, f0, f1, z0, z1)
    else:
        box(bm, f0, f1, r0, r1, z0, z1)


def finish(name, bm, col, material=None, parent=None):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    col.objects.link(ob)
    if material:
        me.materials.append(material)
    if parent:
        ob.parent = parent
    return ob


from mathutils import Matrix


def disc(bm, cx, cy, cz, r, depth, axis='x', seg=64):
    """cylinder (round mirror / vent) centered at plan (cx,cy), height cz; axis of the disc normal."""
    rot = Matrix.Rotation(math.radians(90), 4, 'Y') if axis == 'x' else (
        Matrix.Rotation(math.radians(90), 4, 'X') if axis == 'y' else Matrix.Identity(4))
    mtx = Matrix.Translation((cx * M, -cy * M, cz * M)) @ rot
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r * M, radius2=r * M, depth=depth * M, matrix=mtx)


def mat_emit(name, color, strength):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Emission Color"].default_value = (*color, 1)
    b.inputs["Emission Strength"].default_value = strength
    m.diffuse_color = (*color, 1)
    return m


try:
    _b = MAT["frosted"].node_tree.nodes.get("Principled BSDF")
    _b.inputs["Transmission Weight"].default_value = 0.65
    _b.inputs["IOR"].default_value = 1.45
    MAT["frosted"].diffuse_color = (0.9, 0.92, 0.92, 0.55)
    MAT["frosted"].surface_render_method = 'BLENDED'
except Exception:
    pass
MAT["led"] = mat_emit("MAT_Mirror_LED_Ring", (1.0, 0.85, 0.62), 6.0)
MAT["mirror"] = mat("MAT_Mirror", (0.85, 0.88, 0.9), 0.02, metal=1.0)
MAT["firebox"] = mat("MAT_ElectricFireplace_Glass_Black", (0.05, 0.035, 0.03), 0.15)

# ---------------------------------------------------------------- floor plan data (cm)
WALLS = {  # name: (x0, x1, y0, y1)
    "Ext_North": (-T_EXT, 1031, -T_EXT, 0),
    "Ext_East": (1008, 1031, 0, 993),
    "Ext_South": (460, 1008, 970, 993),
    "Ext_West": (-T_EXT, 0, 0, 573),
    "Bearing_Bedroom2_South": (0, 437, 550, 573),
    "Bearing_Hall_West": (437, 460, 550, 993),
    "Part_Bedrooms": (0, 450, 280, 290),
    "Part_Bedrooms_Living": (450, 460, 0, 550),
    "Part_Living_Dining": (460, 1008, 408, 418),
    "Wet_West": (626, 636, 640, 970),
    "Wet_North": (636, 806, 640, 650),
    "Wet_East": (796, 806, 650, 970),
    "Wet_Divider": (636, 796, 822, 832),
}

# openings: wall, id, kind, run0, run1, z0, z1, extra
OPENINGS = [
    dict(id="Living", wall="Ext_East", kind="win", r0=62, r1=297, inner=1008, s=-1),
    dict(id="Dining", wall="Ext_East", kind="win", r0=461, r1=608, inner=1008, s=-1),
    dict(id="Kitchen", wall="Ext_East", kind="win", r0=763, r1=873, inner=1008, s=-1),
    dict(id="Bedroom1", wall="Ext_West", kind="win", r0=145, r1=235, inner=0, s=+1),
    dict(id="Bedroom2", wall="Ext_West", kind="win", r0=338, r1=488, inner=0, s=+1),
    dict(id="Balcony", wall="Ext_West", kind="door", r0=55, r1=135, leaves=[(55, (-1, 0))], frame=2),   # hinged on the RIGHT (seen from the room), opens OUTWARDS onto the balcony
    dict(id="Bedroom1_Living", wall="Part_Bedrooms_Living", kind="door", r0=80, r1=240, glazed=True,
         leaves=[(80, (1, 0)), (240, (1, 0))], frame=2),
    dict(id="Bedroom2_Hall", wall="Part_Bedrooms_Living", kind="door", r0=460, r1=540, leaves=[(540, (-1, 0))], frame=2),
    dict(id="Living_Hall", wall="Part_Living_Dining", kind="door", r0=505, r1=605, leaves=[(595, (0, -1))], frame=10),
    dict(id="Bathroom", wall="Wet_West", kind="door", r0=718, r1=798, leaves=[(798, (-1, 0))], frame=2),
    dict(id="WC", wall="Wet_West", kind="door", r0=872, r1=952, leaves=[(952, (-1, 0))], frame=2),
    dict(id="Entrance", wall="Ext_South", kind="door", r0=525, r1=615, leaves=[(615, (0, -1))], frame=2),
]
for o in OPENINGS:
    if o["kind"] == "win":
        o["z0"], o["z1"] = WIN_SILL, WIN_HEAD
    else:
        o["z0"], o["z1"] = 0, DOOR_H


def axis_of(rect):
    x0, x1, y0, y1 = rect
    return 'x' if (x1 - x0) > (y1 - y0) else 'y'


# ---------------------------------------------------------------- walls
def build_wall(name, rect):
    x0, x1, y0, y1 = rect
    ax = axis_of(rect)
    r0, r1, f0, f1 = (x0, x1, y0, y1) if ax == 'x' else (y0, y1, x0, x1)
    ops = sorted([o for o in OPENINGS if o["wall"] == name], key=lambda o: o["r0"])
    bm = bmesh.new()
    cur = r0
    for o in ops:
        if o["r0"] > cur:
            rbox(bm, ax, cur, o["r0"], f0, f1, -2, H)
        if o["z0"] > 0:
            rbox(bm, ax, o["r0"], o["r1"], f0, f1, -2, o["z0"])
        if o["z1"] < H:
            rbox(bm, ax, o["r0"], o["r1"], f0, f1, o["z1"], H)
        cur = o["r1"]
    if cur < r1:
        rbox(bm, ax, cur, r1, f0, f1, -2, H)
    return finish("WALL_" + name, bm, C_WALL, MAT["wall"])


def room_at(px, py):
    for rn, (a, b, c, d) in ROOMS_PAINT.items():
        if a - 0.5 <= px <= b + 0.5 and c - 0.5 <= py <= d + 0.5:
            return rn
    return None


ROOMS_PAINT = {"Bedroom1": (0, 450, 0, 280), "Bedroom2": (0, 450, 290, 550), "LivingRoom": (460, 1008, 0, 408),
               "Dining": (626, 1008, 418, 640), "Kitchen": (806, 1008, 640, 970), "Hall": (460, 626, 418, 970),
               "Bathroom": (636, 796, 650, 822), "WC": (636, 796, 832, 970)}


def paint_faces(ob):
    me = ob.data
    idx = {}
    for rn, m in PAINT.items():
        me.materials.append(m)
        idx[rn] = len(me.materials) - 1
    for p in me.polygons:
        c, n = p.center, p.normal
        if abs(n.z) > 0.5:
            continue
        px, py = (c.x + n.x * 0.04) / M, -(c.y + n.y * 0.04) / M
        rn = room_at(px, py)
        if rn:
            p.material_index = idx[rn]


for n, r in WALLS.items():
    paint_faces(build_wall(n, r))

# ---------------------------------------------------------------- slab, floors, ceiling
bm = bmesh.new()
box(bm, -T_EXT, 1031, -T_EXT, 573, -SLAB - 2, -2)
box(bm, 437, 1031, 573, 993, -SLAB - 2, -2)
finish("SLAB_Floor_Concrete", bm, C_FLOOR, MAT["concrete"])

ROOMS = {
    "Bedroom1": (0, 450, 0, 280),
    "Bedroom2": (0, 450, 290, 550),
    "LivingRoom": (460, 1008, 0, 408),
    "Dining": (626, 1008, 418, 640),
    "Kitchen": (806, 1008, 640, 970),
    "Hall": (460, 626, 418, 970),
    "Bathroom": (636, 796, 650, 822),
    "WC": (636, 796, 832, 970),
}
for n, (x0, x1, y0, y1) in ROOMS.items():
    bm = bmesh.new()
    box(bm, x0, x1, y0, y1, -2, 0)
    finish("FLOOR_" + n, bm, C_FLOOR, MAT["tile"] if n in ("Bathroom", "WC") else MAT["oak"])

bm = bmesh.new()
box(bm, -T_EXT, 1031, -T_EXT, 573, H, H + SLAB)
box(bm, 437, 1031, 573, 993, H, H + SLAB)
ceil = finish("CEIL_Slab", bm, C_CEIL, MAT["ceiling"])

# ---------------------------------------------------------------- balcony: ENCLOSED / glazed (photos IMG_1909-1912, 2498)
BX0, BX1, BY0, BY1 = -223, -T_EXT, -T_EXT, 568
bm = bmesh.new()
box(bm, BX0, BX1, BY0, BY1, -SLAB, -2)
finish("BALC_Slab", bm, C_BALC, MAT["concrete"])
bm = bmesh.new()
box(bm, BX0, BX1, BY0, BY1, -2, 0)
finish("BALC_Floor", bm, C_BALC, MAT["bfloor"])
bm = bmesh.new()                                   # ceiling
box(bm, BX0 - 4, BX1, BY0, BY1, H, H + 12)
finish("CEIL_Balcony", bm, C_CEIL, MAT["ceiling"])
bm = bmesh.new()                                   # solid white end walls (north / south)
box(bm, BX0, BX1, BY0, BY0 + 6, 0, H)
box(bm, BX0, BX1, BY1 - 6, BY1, 0, H)
finish("BALC_Wall_Ends", bm, C_BALC, MAT["wall"])
# sliding-glass wall above the parapet: graphite frames, 4 panels, mid rail
gy0, gy1 = BY0 + 6, BY1 - 6
gx0, gx1 = BX0 + 1, BX0 + 7
zb, zt = 104, H - 18
bm = bmesh.new()
gb = bmesh.new()
box(bm, gx0, gx1, gy0, gy1, zb, zb + 5)
box(bm, gx0, gx1, gy0, gy1, zt - 5, zt)
box(bm, gx0, gx1, gy0, gy1, 175, 180)
npan = 4
pw = (gy1 - gy0) / npan
for k in range(npan + 1):
    ya = gy0 + k * pw
    box(bm, gx0, gx1, ya - 2.5 if 0 < k < npan else (ya if k == 0 else ya - 5), ya + 2.5 if 0 < k < npan else (ya + 5 if k == 0 else ya), zb, zt)
for k in range(npan):
    ya, yb = gy0 + k * pw + 5, gy0 + (k + 1) * pw - 5
    box(gb, gx0 + 2, gx0 + 2.8, ya, yb, zb + 5, 175)
    box(gb, gx0 + 2, gx0 + 2.8, ya, yb, 180, zt - 5)
finish("BALC_Glazing_Frame", bm, C_BALC, MAT["bframe"])
finish("BALC_Glazing_Glass", gb, C_BALC, MAT["glass"])
# frosted (milky) glass parapet below the sliding glazing - photos IMG_1909-1912, 2498
bm = bmesh.new()
fg = bmesh.new()
px0, px1 = BX0 + 1, BX0 + 7
box(bm, px0, px1, gy0, gy1, 0, 6)                              # bottom rail
for k in range(npan + 1):
    ya = gy0 + k * pw
    box(bm, px0, px1, ya - 2.5 if 0 < k < npan else (ya if k == 0 else ya - 5),
        ya + 2.5 if 0 < k < npan else (ya + 5 if k == 0 else ya), 0, 98)
for k in range(npan):
    ya, yb = gy0 + k * pw + 5, gy0 + (k + 1) * pw - 5
    box(fg, px0 + 2, px0 + 3.2, ya, yb, 6, 98)
finish("BALC_Parapet_Frame", bm, C_BALC, MAT["bframe"])
finish("BALC_Parapet_FrostedGlass", fg, C_BALC, MAT["frosted"])
bm = bmesh.new()
box(bm, px0 - 1, px1 + 1, gy0, gy1, 98, 104)                  # red-brown cap rail
finish("BALC_Parapet_Cap", bm, C_BALC, MAT["redcap"])
bm = bmesh.new()                                   # awning cassette at the top
box(bm, BX0 + 2, BX0 + 22, gy0, gy1, H - 18, H)
finish("BALC_Awning_Cassette", bm, C_BALC, MAT["awning"])

# ---------------------------------------------------------------- windows (+ sills, radiators)
for o in [x for x in OPENINGS if x["kind"] == "win"]:
    wall = WALLS[o["wall"]]
    f0, f1 = wall[0], wall[1]
    c = (f0 + f1) / 2
    r0, r1, z0, z1 = o["r0"], o["r1"], o["z0"], o["z1"]
    fr = 6
    bm = bmesh.new()
    rbox(bm, 'y', r0, r0 + fr, c - 4, c + 4, z0, z1)
    rbox(bm, 'y', r1 - fr, r1, c - 4, c + 4, z0, z1)
    rbox(bm, 'y', r0, r1, c - 4, c + 4, z0, z0 + fr)
    rbox(bm, 'y', r0, r1, c - 4, c + 4, z1 - fr, z1)
    panes = [(r0 + fr, r1 - fr)]
    if r1 - r0 >= 100:
        rm = (r0 + r1) / 2
        rbox(bm, 'y', rm - 3, rm + 3, c - 4, c + 4, z0, z1)
        panes = [(r0 + fr, rm - 3), (rm + 3, r1 - fr)]
    finish("WIN_%s_Frame" % o["id"], bm, C_WIN, MAT["frame"])
    bm = bmesh.new()
    for a, b in panes:
        rbox(bm, 'y', a, b, c - 0.4, c + 0.4, z0 + fr, z1 - fr)
    finish("WIN_%s_Glass" % o["id"], bm, C_WIN, MAT["glass"])
    # interior window sill board
    s, fi = o["s"], o["inner"]
    sa, sb = sorted((c, fi + s * 9))
    bm = bmesh.new()
    rbox(bm, 'y', r0 - 4, r1 + 4, sa, sb, z0 - 3, z0)
    finish("TRIM_Sill_%s" % o["id"], bm, C_CASE, MAT["sillstone"])
    # panel radiator under window: back plate, vertical ribs, top grille, end caps, thermostat valve, pipes, brackets
    w = (r1 - r0) * 0.70
    rm = (r0 + r1) / 2
    xa, xb = rm - w / 2, rm + w / 2

    def dd(p, q):
        return sorted((fi + s * p, fi + s * q))
    bm = bmesh.new()
    n0, n1 = dd(3, 4.6)
    rbox(bm, 'y', xa, xb, n0, n1, 20, 76)                         # back plate
    n0, n1 = dd(4.6, 11)
    k = xa + 1.2
    while k + 1.4 < xb - 1.0:
        rbox(bm, 'y', k, k + 1.4, n0, n1, 21, 75)                # vertical ribs (convector fins)
        k += 2.6
    n0, n1 = dd(3, 12)
    rbox(bm, 'y', xa, xb, n0, n1, 76, 78)                         # top grille
    rbox(bm, 'y', xa, xa + 1.2, n0, n1, 19, 78)                   # end caps
    rbox(bm, 'y', xb - 1.2, xb, n0, n1, 19, 78)
    rbox(bm, 'y', xa, xb, n0, n1, 18, 20)                         # bottom bar
    finish("RAD_%s" % o["id"], bm, C_RAD, MAT["rad"])
    bm = bmesh.new()
    n0, n1 = dd(3, 8)
    rbox(bm, 'y', xa - 6, xa, n0, n1, 24, 29)                     # thermostat valve head
    n0, n1 = dd(4.5, 6.5)
    rbox(bm, 'y', xa - 4.2, xa - 2.2, n0, n1, 0, 24)              # supply pipe up from the floor
    rbox(bm, 'y', xb + 1.0, xb + 3.0, n0, n1, 0, 24)              # return pipe
    for bx in (xa + w * 0.2, xb - w * 0.2):
        n0, n1 = dd(0.5, 3)
        rbox(bm, 'y', bx - 1.5, bx + 1.5, n0, n1, 30, 34)         # wall brackets
        rbox(bm, 'y', bx - 1.5, bx + 1.5, n0, n1, 60, 64)
    finish("RAD_%s_Valve_Pipes" % o["id"], bm, C_RAD, MAT["steel"])

# ---------------------------------------------------------------- doors (casings + leaves)
def casing(o):
    wall = WALLS[o["wall"]]
    ax = axis_of(wall)
    f0, f1 = (wall[2], wall[3]) if ax == 'x' else (wall[0], wall[1])
    cw = 6
    bm = bmesh.new()
    for (a, b) in ((f0 - 1.5, f0), (f1, f1 + 1.5)):
        rbox(bm, ax, o["r0"] - cw, o["r0"], a, b, 0, o["z1"] + cw)
        rbox(bm, ax, o["r1"], o["r1"] + cw, a, b, 0, o["z1"] + cw)
        rbox(bm, ax, o["r0"], o["r1"], a, b, o["z1"], o["z1"] + cw)
    finish("TRIM_Casing_%s" % o["id"], bm, C_CASE, MAT["trim"])


def leaf(o, idx, hinge, odir, w):
    wall = WALLS[o["wall"]]
    ax = axis_of(wall)
    cx = (wall[0] + wall[1]) / 2 if ax == 'y' else None
    cy = (wall[2] + wall[3]) / 2 if ax == 'x' else None
    hx, hy = (hinge, cy) if ax == 'x' else (cx, hinge)
    toward_pos = hinge <= (o["r0"] + o["r1"]) / 2
    cd = (1 if toward_pos else -1)
    cdir = (cd, 0) if ax == 'x' else (0, cd)
    ang_c = math.atan2(-cdir[1], cdir[0])
    ang_o = math.atan2(-odir[1], odir[0])
    diff = (ang_o - ang_c + math.pi) % (2 * math.pi) - math.pi
    nm = "DOOR_%s_Leaf%d" % (o["id"], idx + 1)
    h = DOOR_H - 0.5
    style = o.get("style", "panel")
    bm = bmesh.new()
    gbm = None
    hbm = bmesh.new()
    if style in ("glazed", "balcony"):
        st = 9 if style == "glazed" else 10
        gz0 = 48 if style == "glazed" else 85
        gz1 = h - 10
        box(bm, 0, st, -2, 2, 0, h)
        box(bm, w - st, w, -2, 2, 0, h)
        box(bm, st, w - st, -2, 2, 0, gz0)
        box(bm, st, w - st, -2, 2, gz1, h)
        box(bm, st, w - st, 2, 2.6, 6, gz0 - 6)            # raised lower panel
        box(bm, st, w - st, -2.6, -2, 6, gz0 - 6)
        gbm = bmesh.new()
        box(gbm, st, w - st, -0.4, 0.4, gz0, gz1)
        if style == "glazed":
            gw = w - 2 * st
            box(bm, st + gw / 2 - 1.2, st + gw / 2 + 1.2, -1.5, 1.5, gz0, gz1)
            for k in range(1, 5):
                zz = gz0 + (gz1 - gz0) * k / 5
                box(bm, st, w - st, -1.5, 1.5, zz - 1.2, zz + 1.2)
    elif style == "flat":
        box(bm, 0, w, -2, 2, 0, h)
    else:
        box(bm, 0, w, -2, 2, 0, h)
        for xa, xb in ((12, w / 2 - 3), (w / 2 + 3, w - 12)):
            for za, zb2 in ((118, 192), (14, 108)):
                box(bm, xa, xb, 2, 2.6, za, zb2)
                box(bm, xa, xb, -2.6, -2, za, zb2)
    # lever handle both sides (black; chrome-ish on the entrance door)
    hx_ = w - 6
    box(hbm, hx_ - 1.5, hx_ + 1.5, 2, 3, 98, 108)
    box(hbm, hx_ - 11, hx_ + 1.5, 3, 4.2, 102, 104.5)
    box(hbm, hx_ - 1.5, hx_ + 1.5, -3, -2, 98, 108)
    box(hbm, hx_ - 11, hx_ + 1.5, -4.2, -3, 102, 104.5)
    ob = finish(nm, bm, C_DOOR, MAT["wood_dark"] if style == "balcony" else MAT["door"])
    ob.location = (hx * M, -hy * M, 0)
    ob.rotation_euler = (0, 0, ang_c + diff)
    ob["swing_open_deg"] = 90
    ob["closed_angle_rad"] = ang_c
    if gbm is not None:
        finish(nm + "_Glass", gbm, C_DOOR, MAT["glass"], parent=ob)
    finish(nm + "_Handle", hbm, C_DOOR, MAT["steel"] if style == "flat" else MAT["black"], parent=ob)


for o in OPENINGS:
    if o["id"] == "Entrance":
        o["style"] = "flat"
    elif o["id"] == "Balcony":
        o["style"] = "balcony"
    elif o.get("glazed"):
        o["style"] = "glazed"

for o in [x for x in OPENINGS if x["kind"] == "door"]:
    casing(o)
    fr = o.get("frame", 2)
    n = len(o["leaves"])
    fr_leaf = fr if fr >= 10 else 0.4          # door leaves fill the opening: only 0.4 cm clearance (no visible gap)
    for i, (hinge, odir) in enumerate(o["leaves"]):
        w = (o["r1"] - o["r0"]) - 2 * fr_leaf if n == 1 else (o["r1"] - o["r0"]) / 2 - fr_leaf
        hinge_in = hinge
        if n == 1 and o["id"] != "Living_Hall":
            hinge_in = hinge + (-fr_leaf if hinge == o["r1"] else fr_leaf)
        if o["id"] != "Living_Hall":          # living-room entrance: casing/frame only, NO door leaf
            leaf(o, i, hinge_in, odir, w)
    wall = WALLS[o["wall"]]
    ax = axis_of(wall)
    f0, f1 = (wall[2], wall[3]) if ax == 'x' else (wall[0], wall[1])
    if fr >= 10:
        bm = bmesh.new()
        rbox(bm, ax, o["r0"], o["r0"] + fr, f0, f1, 0, o["z1"])
        rbox(bm, ax, o["r1"] - fr, o["r1"], f0, f1, 0, o["z1"])
        rbox(bm, ax, o["r0"], o["r1"], f0, f1, o["z1"] - fr, o["z1"])
        finish("DOOR_%s_Frame" % o["id"], bm, C_DOOR, MAT["trim"])
    # threshold strip (oak transition strip; balcony = raised brown sill)
    if o["id"] in ("Bedroom1_Living", "Bedroom2_Hall", "Living_Hall", "Balcony"):
        bm = bmesh.new()
        hh = 8 if o["id"] == "Balcony" else 0.6
        rbox(bm, ax, o["r0"], o["r1"], (f0 + f1) / 2 - 3, (f0 + f1) / 2 + 3, 0, hh)
        finish("TRIM_Threshold_%s" % o["id"], bm, C_CASE, MAT["wood_dark"] if o["id"] == "Balcony" else MAT["bfloor"])

# ---------------------------------------------------------------- baseboards (skip door openings, wet rooms)
all_walls = list(WALLS.values())


def in_wall(px, py):
    return any(x0 <= px <= x1 and y0 <= py <= y1 for (x0, x1, y0, y1) in all_walls)


door_ops = [o for o in OPENINGS if o["kind"] == "door"]
for rn, (x0, x1, y0, y1) in ROOMS.items():
    if rn in ("Bathroom", "WC"):
        continue
    bm = bmesh.new()
    edges = (('x', y0, x0, x1, -1), ('x', y1, x0, x1, +1), ('y', x0, y0, y1, -1), ('y', x1, y0, y1, +1))
    for ax, c, a0, a1, out in edges:
        pts = [a0 + i + 0.5 for i in range(int(a1 - a0))]
        ok = [in_wall(p, c + out) if ax == 'x' else in_wall(c + out, p) for p in pts]
        cuts = []
        for o in door_ops:
            wall = WALLS[o["wall"]]
            if axis_of(wall) != ax:
                continue
            f0, f1 = (wall[2], wall[3]) if ax == 'x' else (wall[0], wall[1])
            if f0 - 0.01 <= c <= f1 + 0.01:
                cuts.append((o["r0"] - 6, o["r1"] + 6))
        run = None
        segs = []
        for p, k in zip(pts, ok):
            k = k and not any(a <= p <= b for a, b in cuts)
            if k and run is None:
                run = p
            if not k and run is not None:
                segs.append((run - 0.5, p - 0.5))
                run = None
        if run is not None:
            segs.append((run - 0.5, pts[-1] + 0.5))
        for a, b in segs:
            fa, fb = (c, c + SKIRT_T) if out == -1 else (c - SKIRT_T, c)
            rbox(bm, ax, a, b, fa, fb, 0, SKIRT_H)
    finish("TRIM_Baseboard_" + rn, bm, C_SKIRT, MAT["trim"])

# ---------------------------------------------------------------- TV wall block (180 x 25, niche 130 x 78 x 25)
NICHE_BOTTOM = 83     # from photos IMG_2515/2521: niche bottom ~83 cm
bm = bmesh.new()
bx0, bx1, by0, by1 = 711, 891, 383, 408
nx0, nx1 = (bx0 + bx1) / 2 - 65, (bx0 + bx1) / 2 + 65
box(bm, bx0, nx0, by0, by1, 0, H)
box(bm, nx1, bx1, by0, by1, 0, H)
box(bm, nx0, nx1, by0, by1, 0, NICHE_BOTTOM)
box(bm, nx0, nx1, by0, by1, NICHE_BOTTOM + 78, H)
tv = finish("FIX_TVWall_Block", bm, C_TV, PAINT["LivingRoom"])
tv["niche_cm"] = "130 x 78 x 25 deep"
tv["niche_bottom_cm"] = NICHE_BOTTOM
# electric fireplace (photos IMG_2515/2521/1925): dark glass front with 3 vent slots, below the niche
fx0, fx1 = (bx0 + bx1) / 2 - 51, (bx0 + bx1) / 2 + 51
bm = bmesh.new()
box(bm, fx0 - 1.2, fx1 + 1.2, by0 - 1.5, by0 + 0.5, 12, 61)           # frame (dark wood)
finish("FIX_ElectricFireplace_Frame", bm, C_TV, MAT["wood_dark"])
bm = bmesh.new()
box(bm, fx0, fx1, by0 - 1.7, by0 - 1.5, 15, 58)                         # black glass front
finish("FIX_ElectricFireplace_Glass", bm, C_TV, MAT["firebox"])
bm = bmesh.new()
for k in range(3):
    a = fx0 + 6 + k * 31
    box(bm, a, a + 25, by0 - 1.9, by0 - 1.7, 53, 56)                    # vent slots
finish("FIX_ElectricFireplace_Vents", bm, C_TV, MAT["black"])

# ---------------------------------------------------------------- built-in wardrobes (4 x W) - shaker/raised-panel doors, brass handles
mod = 58.75
WY0 = 550                      # starts directly at the Bedroom 2 doorway wall - no gap
bm = bmesh.new()
box(bm, 460, 519, WY0, WY0 + 4 * mod, 0, 8)                       # recessed plinth
box(bm, 460, 519, WY0, WY0 + 4 * mod, 244, H)                     # top filler
finish("FIX_Wardrobe_Plinth_TopFiller", bm, C_WARD, MAT["trim"])
bm = bmesh.new()
box(bm, 460, 512, WY0, WY0 + 4 * mod, 8, 244)                     # carcass
finish("FIX_Wardrobe_Carcass", bm, C_WARD, MAT["ward"])
for i in range(4):
    ya, yb = WY0 + i * mod + 0.4, WY0 + (i + 1) * mod - 0.4
    x0f, x1f = 512, 518                                           # door thickness 2 cm + panel moulding
    bm = bmesh.new()
    box(bm, 512, 516, ya, yb, 8, 244)                             # door slab
    st = 6.5                                                      # shaker frame: stiles + 4 cross rails => 4 recessed panels
    box(bm, 516, 516.7, ya, ya + st, 8, 244)
    box(bm, 516, 516.7, yb - st, yb, 8, 244)
    for za, zb in ((8, 16), (72, 78), (126, 132), (186, 192), (238, 244)):
        box(bm, 516, 516.7, ya + st, yb - st, za, zb)
    finish("FIX_Wardrobe_Door_%02d" % (i + 1), bm, C_WARD, MAT["ward"])
    hb = bmesh.new()
    yh = (yb - 3.5) if i % 2 == 0 else (ya + 3.5)                  # handles side by side in pairs
    box(hb, 517.8, 519.6, yh - 0.5, yh + 0.5, 95, 115)
    finish("FIX_Wardrobe_Handle_%02d" % (i + 1), hb, C_WARD, MAT["brass"])

# ---------------------------------------------------------------- hall: pilaster + walnut open shelf unit after the last wardrobe (photo IMG_1975/1977, user photo 11)
WEND = WY0 + 4 * mod                                        # end of wardrobe row (y = 868)
bm = bmesh.new()                                            # greige pilaster = full wardrobe depth (59 cm), 12 cm wide, floor to ceiling
box(bm, 460, 519, WEND, WEND + 12, 0, H)
finish("FIX_HallPilaster", bm, C_WARD, MAT["ward"])
SY0, SY1 = WEND + 12, WEND + 12 + 38                        # shelf unit: 38 wide
SD = 28                                                     # 28 deep
bm = bmesh.new()
box(bm, 460, 462, SY0, SY1, 8, H)                           # back panel
box(bm, 460, 460 + SD, SY0, SY0 + 2, 8, H)                  # side panels
box(bm, 460, 460 + SD, SY1 - 2, SY1, 8, H)
for z in (8, 50, 90, 128, 163, 197, 229, 248):              # shelves (fixed heights read from the photo)
    box(bm, 460, 459 + SD, SY0 + 2, SY1 - 2, z, z + 1.8)
finish("FIX_HallShelfUnit_Walnut", bm, C_WARD, MAT["wood_dark"])
bm = bmesh.new()                                            # white plinth under the unit
box(bm, 460, 462 + SD - 4, SY0, SY1, 0, 8)
finish("FIX_HallShelfUnit_Plinth", bm, C_WARD, MAT["trim"])

# ---------------------------------------------------------------- fuse / electrical cabinet by the entrance (photos IMG_1977/2485)
EY0, EY1 = 932, 960
bm = bmesh.new()
box(bm, 460, 468, EY0, EY1, 196, 232)                       # white metal box
finish("FIX_ElectricalCabinet_Body", bm, C_FIX, MAT["trim"])
bm = bmesh.new()
box(bm, 459.5, 469, EY0 - 1, EY1 + 1, 232, 236)             # red cap
finish("FIX_ElectricalCabinet_RedCap", bm, C_FIX, mat("MAT_Electrical_Red", (0.65, 0.08, 0.08), 0.45))
bm = bmesh.new()
box(bm, 468, 468.4, EY0 + 2, EY1 - 2, 199, 229)             # inner panel
for k in range(6):                                          # breaker row
    box(bm, 468.4, 469.6, EY0 + 3 + k * 3.6, EY0 + 5.6 + k * 3.6, 214, 224)
finish("FIX_ElectricalCabinet_Breakers", bm, C_FIX, MAT["steel"])
bm = bmesh.new()                                            # cover door, hinged and slightly open (as photographed)
box(bm, 0, 1.2, 0, 28, 196, 232)
dr = finish("FIX_ElectricalCabinet_Door", bm, C_FIX, MAT["trim"])
dr.location = (468 * M, -EY0 * M, 0)
dr.rotation_euler = (0, 0, math.radians(-75))

# ---------------------------------------------------------------- kitchen (fixed units; photos IMG_2487-2490)
def kdoor(bm, x0, x1, y0, y1, z0, z1, face_y):
    box(bm, x0 + 0.2, x1 - 0.2, face_y - 1.8, face_y, z0, z1)


bm = bmesh.new()
box(bm, 806, 866, 640, 700, 0, H)        # fridge/freezer tower: ONE single full-height cabinet front (no separate top cabinet / seam)
finish("FIX_Kitchen_FridgeFreezer", bm, C_KIT, MAT["cab"])
bm = bmesh.new()                          # two tall doors (lower freezer door + upper fridge door) with 0.8 cm gap
box(bm, 866, 867.8, 641, 699, 4, 98)
box(bm, 866, 867.8, 641, 699, 99, H - 2)
finish("FIX_Kitchen_Fridge_Doors", bm, C_KIT, MAT["cab"])
bm = bmesh.new()                          # two long vertical black bar handles (as in the photo)
for (z0h, z1h) in ((45, 95), (118, 168)):          # each handle ~50 cm, level with the drawers / the oven (photo)
    box(bm, 867.8, 871, 690, 692, z0h, z0h + 1.5)
    box(bm, 867.8, 871, 690, 692, z1h - 1.5, z1h)
    box(bm, 871, 872.6, 690, 692, z0h, z1h)
finish("FIX_Kitchen_Fridge_Handles", bm, C_KIT, MAT["black"])
bm = bmesh.new()
box(bm, 806, 866, 700, 760, 0, H)        # oven tower up to the ceiling
finish("FIX_Kitchen_OvenTower", bm, C_KIT, MAT["cab"])
bm = bmesh.new()                          # built-in black oven (glass door, handle, 3 knobs) + drawers under + cupboard above
box(bm, 866, 868, 705, 755, 116, 170)                          # oven front incl. the control strip on top
box(bm, 868, 870, 708, 752, 149, 151)
finish("FIX_Kitchen_Oven", bm, C_KIT, MAT["black"])
bm = bmesh.new()
for ky in (718, 730, 742):
    disc(bm, 869, ky, 164, 1.7, 2, 'x', 20)                  # knobs sit ON the oven control strip
finish("FIX_Kitchen_Oven_Knobs", bm, C_KIT, MAT["steel"])
bm = bmesh.new()
box(bm, 866, 867.8, 701, 759, 5, 55)
box(bm, 866, 867.8, 701, 759, 57, 113)
box(bm, 866, 867.8, 701, 759, 172, H - 2)                       # ONE single cupboard above the oven
finish("FIX_Kitchen_OvenTower_Fronts", bm, C_KIT, MAT["cab"])
bm = bmesh.new()                          # black knobs on the drawers + long vertical bar handle on the cupboard above the oven
for kz in (47, 105):
    box(bm, 866, 869, 729, 731, kz, kz + 2)
box(bm, 866, 869.5, 753.5, 755.5, 178, 232)
finish("FIX_Kitchen_OvenTower_Handles", bm, C_KIT, MAT["black"])
bm = bmesh.new()
box(bm, 806, 866, 800, 860, 0, 88)       # base cabinet under the hob (the former 'column' block was removed)
finish("FIX_Kitchen_HobBase", bm, C_KIT, MAT["cab"])
bm = bmesh.new()
for (ya, yb) in ((760, 800), (800, 860), (860, 910)):
    box(bm, 866, 867.8, ya + 0.3, yb - 0.3, 4, 87)
finish("FIX_Kitchen_WestRun_Fronts", bm, C_KIT, MAT["cab"])
bm = bmesh.new()
for ky in (780, 830, 885):
    disc(bm, 869, ky, 80, 1.1, 2, 'x', 16)
finish("FIX_Kitchen_WestRun_Knobs", bm, C_KIT, MAT["black"])
bm = bmesh.new()                          # base carcasses
box(bm, 806, 866, 760, 800, 0, 88)
box(bm, 806, 866, 860, 910, 0, 88)
box(bm, 806, 1008, 910, 968, 0, 88)
finish("FIX_Kitchen_BaseCarcass", bm, C_KIT, MAT["cab"])
bm = bmesh.new()                          # white front doors/drawers
# photo: left unit = 1 shallow drawer on top (long black bar handle) + 2 big drawers; middle unit = 2 drawers with knobs
for (za, zb) in ((4, 29), (31, 58), (60, 87)):
    box(bm, 866.2, 906.8, 908.2, 910, za, zb)
for (za, zb) in ((4, 43), (45, 87)):
    box(bm, 907.2, 947.8, 908.2, 910, za, zb)
box(bm, 806.2, 865.8, 858.2, 860, 4, 87)
finish("FIX_Kitchen_BaseFronts", bm, C_KIT, MAT["cab"])
bm = bmesh.new()                          # dishwasher front
box(bm, 949, 1007, 908.2, 910, 4, 87)
finish("FIX_Kitchen_Dishwasher_Front", bm, C_KIT, MAT["appl"])
hb = bmesh.new()                          # black knobs / handles (photo)
box(hb, 876, 898, 906.6, 908.2, 83, 84.6)                 # long bar handle on the top drawer of the left unit
for (kx, kz) in ((886.5, 54), (886.5, 27), (927.5, 82), (927.5, 41)):
    box(hb, kx - 1, kx + 1, 906.8, 908.2, kz, kz + 2)
finish("FIX_Kitchen_Knobs", hb, C_KIT, MAT["black"])
bm = bmesh.new()                          # stone-look worktop (3 cm) with sink cut-out
sx0, sx1, sy0, sy1 = 880, 935, 922, 960
zt0, zt1 = 88, 91
box(bm, 806, 866, 760, 910, zt0, zt1)
box(bm, 806, sx0, 910, 970, zt0, zt1)
box(bm, sx1, 1008, 910, 970, zt0, zt1)
box(bm, sx0, sx1, 910, sy0, zt0, zt1)
box(bm, sx0, sx1, sy1, 970, zt0, zt1)
finish("FIX_Kitchen_Worktop", bm, C_KIT, MAT["worktop"])
bm = bmesh.new()                          # black composite sink + tap
box(bm, sx0, sx1, sy0, sy1, 70, 72)
box(bm, sx0, sx1, sy0, sy0 + 1.2, 70, 90)
box(bm, sx0, sx1, sy1 - 1.2, sy1, 70, 90)
box(bm, sx0, sx0 + 1.2, sy0, sy1, 70, 90)
box(bm, sx1 - 1.2, sx1, sy0, sy1, 70, 90)
box(bm, 906, 909, 962, 965, 91, 120)      # tap column
box(bm, 906, 909, 950, 965, 117, 120)     # spout
finish("FIX_Kitchen_Sink_Tap", bm, C_KIT, MAT["black"])
bm = bmesh.new()                          # stone tile backsplash behind the south run
box(bm, 806, 1008, 968.8, 970, 91, 145)                       # whole south wall incl. behind the sink and the corner
box(bm, 806, 807.2, 910, 968.8, 91, 145)                      # corner return on the west wall (same height as behind the sink)
finish("FIX_Kitchen_Backsplash", bm, C_KIT, MAT["kit_tile"])
bm = bmesh.new()                                              # grout lines of the large stone tiles (60 cm grid) on both walls
for xg in range(836, 1008, 60):
    box(bm, xg - 0.25, xg + 0.25, 968.5, 968.8, 91, 145)
for zg in (121,):
    box(bm, 806, 1008, 968.5, 968.8, zg - 0.25, zg + 0.25) if zg < 145 else None
    box(bm, 806.0, 806.3, 760, 968.8, zg - 0.25, zg + 0.25)
for yg in range(790, 968, 60):
    box(bm, 806.0, 806.3, yg - 0.25, yg + 0.25, 91, 145)
finish("FIX_Kitchen_Backsplash_Grout", bm, C_KIT, MAT["grout"])
bm = bmesh.new()                          # upper cabinets (matt beige) - 3 doors
UCOL = [(806, 866), (866, 913.3), (913.3, 960.7), (960.7, 1008)]     # south run: 4 columns x 2 stacked doors
for (xa, xb) in UCOL:
    box(bm, xa + 0.2, xb - 0.2, 935, 968.8, 145, 183)
    box(bm, xa + 0.2, xb - 0.2, 935, 968.8, 185, 225)
finish("FIX_Kitchen_UpperCabinets", bm, C_KIT, MAT["upper"])
hb = bmesh.new()
for (xa, xb) in UCOL:
    box(hb, xb - 8, xb - 6, 933.8, 935, 150, 152)
    box(hb, xb - 8, xb - 6, 933.8, 935, 187, 189)
finish("FIX_Kitchen_UpperKnobs", hb, C_KIT, MAT["black"])

# hob + slanted cooker hood + tiled wall behind it (photo: Bosch ceramic hob, black angled glass hood, large stone tiles)
bm = bmesh.new()
box(bm, 811, 862, 807, 859, 91, 91.7)                       # black glass-ceramic hob
finish("FIX_Kitchen_Hob_Glass", bm, C_KIT, MAT["firebox"])
bm = bmesh.new()
for (hx, hy, hr) in ((826, 819, 8), (826, 847, 6), (848, 819, 6.5), (848, 847, 9)):
    disc(bm, hx, hy, 91.8, hr, 0.1, 'z', 40)
finish("FIX_Kitchen_Hob_Zones", bm, C_KIT, MAT["black"])
bm = bmesh.new()                                            # tile wall behind hob run (west wall)
box(bm, 806, 807.2, 760, 910, 91, 145)                       # same 54 cm height as behind the sink, also behind hob/hood
finish("FIX_Kitchen_Backsplash_Hob", bm, C_KIT, MAT["kit_tile"])
bm = bmesh.new()                                            # angled black glass hood
prof = [(807, 207), (807, 176), (842, 163), (842, 168)]
for yy in (810, 856):
    pass
v0 = [bm.verts.new((px * M, -810 * M, pz * M)) for px, pz in prof]
v1 = [bm.verts.new((px * M, -856 * M, pz * M)) for px, pz in prof]
bm.faces.new(v0); bm.faces.new(v1[::-1])
for i in range(4):
    j = (i + 1) % 4
    bm.faces.new((v0[i], v0[j], v1[j], v1[i]))
finish("FIX_Kitchen_Hood", bm, C_KIT, MAT["black"])
bm = bmesh.new()
for hy in (824, 842):
    disc(bm, 830, hy, 163.5, 2, 0.4, 'z', 16)
finish("FIX_Kitchen_Hood_Lights", bm, C_KIT, MAT["led"])

# ---------------------------------------------------------------- wet rooms (photos IMG_1871-1874, 1939-1997)
def clad(name, rect, door_gap=None, thick=1.0):
    """stone-look wall cladding on the 4 interior faces; door_gap = (y0,y1) opening on the west face."""
    x0, x1, y0, y1 = rect
    bm = bmesh.new()
    box(bm, x0, x1, y0, y0 + thick, 0, H)
    box(bm, x0, x1, y1 - thick, y1, 0, H)
    box(bm, x1 - thick, x1, y0, y1, 0, H)
    if door_gap:
        g0, g1 = door_gap
        box(bm, x0, x0 + thick, y0, g0, 0, H)
        box(bm, x0, x0 + thick, g1, y1, 0, H)
        box(bm, x0, x0 + thick, g0, g1, DOOR_H, H)
    else:
        box(bm, x0, x0 + thick, y0, y1, 0, H)
    finish("FIX_Cladding_" + name, bm, C_SAN, MAT["tile"])


clad("Bathroom", (636, 796, 650, 822), (718, 798))
clad("WC", (636, 796, 832, 970), (872, 952))


def vent(room, cx, cy, axis):
    bm = bmesh.new()
    disc(bm, cx, cy, 238, 6, 1.0, axis, 32)
    finish("FIX_Vent_" + room, bm, C_SAN, MAT["ceramic"])


def mirror(name, cx, cy, cz, r, axis, face):
    """round LED mirror: emissive ring behind + mirror disc. `face` = coordinate of the wall plane (+/- offset in cx/cy)."""
    bm = bmesh.new()
    disc(bm, cx, cy, cz, r + 2.5, 1.2, axis, 64)
    finish("FIX_Mirror_%s_LEDRing" % name, bm, C_SAN, MAT["led"])
    bm = bmesh.new()
    disc(bm, cx - (0.9 if axis == 'x' else 0), cy + (0.9 if axis == 'y' else 0), cz, r, 1.0, axis, 64)   # glass stands proud of the LED ring, towards the room
    finish("FIX_Mirror_%s_Glass" % name, bm, C_SAN, MAT["mirror"])


def flush_plate(name, cx, cy, cz, axis):
    bm = bmesh.new()
    if axis == 'x':
        box(bm, cx - 1.0, cx, cy - 11, cy + 11, cz - 7, cz + 7)
    else:
        box(bm, cx - 11, cx + 11, cy - 1.0, cy, cz - 7, cz + 7)
    finish("FIX_FlushPlate_" + name, bm, C_SAN, MAT["ceramic"])
    bm = bmesh.new()
    for dz in (-3.5, 3.5):
        if axis == 'x':
            disc(bm, cx - 1.1, cy - 4, cz + dz, 1.8, 0.3, 'x', 24)
            disc(bm, cx - 1.1, cy + 4, cz + dz, 1.8, 0.3, 'x', 24)
        else:
            pass
    finish("FIX_FlushButtons_" + name, bm, C_SAN, MAT["steel"])


def vanity(name, x0, x1, y0, y1, axis_front):
    """wall-hung walnut vanity (2 flush drawers) + white ceramic washbasin with a stepped, recessed bowl,
    black drain plug and black single-lever tap on the back rim; front faces `axis_front` ('-x' / '+y')."""
    if axis_front == '-x':
        D, W = x1 - x0, y1 - y0
        cw = (y0 + y1) / 2

        def rb(bm, d0, d1, w0, w1, z0, z1):
            box(bm, x1 - d1, x1 - d0, cw + w0, cw + w1, z0, z1)

        def pt(d, w):
            return x1 - d, cw + w
    else:
        D, W = y1 - y0, x1 - x0
        cw = (x0 + x1) / 2

        def rb(bm, d0, d1, w0, w1, z0, z1):
            box(bm, cw + w0, cw + w1, y0 + d0, y0 + d1, z0, z1)

        def pt(d, w):
            return cw + w, y0 + d
    bm = bmesh.new()                                              # two flush drawers with a 0.8 cm shadow gap
    rb(bm, 0, D, -W / 2, W / 2, 36, 58.6)
    rb(bm, 0, D, -W / 2, W / 2, 59.4, 82)
    finish("FIX_Vanity_%s_Cabinet" % name, bm, C_SAN, MAT["wood_dark"])
    bm = bmesh.new()                                              # ceramic top (stepped bowl: wide shallow step + deep inner bowl)
    ov = 1.0
    TD0, TD1, TW = -ov, D + ov, W / 2 + ov
    hd0, hd1, hw = 10.5, D - 2.5, min(W / 2 - 5, 17)             # outer recess
    id0, id1, iw = hd0 + 3, hd1 - 3, hw - 3                       # inner bowl
    rb(bm, TD0, TD1, -TW, TW, 82, 83.6)                           # bowl floor
    for (z0, z1, d0, d1, w) in ((83.6, 86.5, id0, id1, iw), (86.5, 91, hd0, hd1, hw)):
        rb(bm, TD0, d0, -TW, TW, z0, z1)                          # back
        rb(bm, d1, TD1, -TW, TW, z0, z1)                          # front
        rb(bm, d0, d1, -TW, -w, z0, z1)                           # left
        rb(bm, d0, d1, w, TW, z0, z1)                             # right
    finish("FIX_Vanity_%s_BasinTop" % name, bm, C_SAN, MAT["ceramic"])
    bm = bmesh.new()                                              # black pop-up drain plug
    px, py = pt((id0 + id1) / 2 + 1.5, 0)
    disc(bm, px, py, 83.9, 2.6, 0.7, 'z', 24)
    finish("FIX_Vanity_%s_Drain" % name, bm, C_SAN, MAT["black"])
    bm = bmesh.new()                                              # black tap: round body, curved-looking spout, side lever
    tx, ty = pt(5.5, 0)
    disc(bm, tx, ty, 99, 1.7, 16, 'z', 20)
    sx, sy = pt(9.5, 0)
    if axis_front == '-x':
        box(bm, tx - 10.5, tx + 1.5, ty - 1.2, ty + 1.2, 104.5, 107)
        box(bm, tx - 11.5, tx - 9.5, ty - 1.2, ty + 1.2, 102.5, 107)
        box(bm, tx - 1, tx + 1, ty + 1.7, ty + 6.5, 100, 101.6)
    else:
        box(bm, tx - 1.2, tx + 1.2, ty - 1.5, ty + 10.5, 104.5, 107)
        box(bm, tx - 1.2, tx + 1.2, ty + 9.5, ty + 11.5, 102.5, 107)
        box(bm, tx + 1.7, tx + 6.5, ty - 1, ty + 1, 100, 101.6)
    finish("FIX_Vanity_%s_Tap" % name, bm, C_SAN, MAT["black"])


def fluted_front(name, x0, x1, y1):
    """ribbed (fluted) dark-walnut front on a vanity facing +y (photo 19)."""
    bm = bmesh.new()
    xa = x0 + 1
    while xa + 1 < x1 - 0.5:
        box(bm, xa, xa + 1.1, y1, y1 + 0.5, 37, 81)
        xa += 2.2
    finish("FIX_Vanity_%s_Fluting" % name, bm, C_SAN, MAT["wood_dark"])


def ell(bm, cx, cy, z0, z1, rx, ry, k=1.0, seg=40):
    """vertical elliptical (tapered) prism in plan coordinates: radius rx along x, ry along y, top scaled by k."""
    m = Matrix.Translation((cx * M, -cy * M, (z0 + z1) / 2 * M)) @ Matrix.Diagonal((rx * M, ry * M, 1.0, 1.0))
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=1.0, radius2=k, depth=(z1 - z0) * M, matrix=m)


def toilet_wallhung(name, wall_x, cy, prewall_y0, prewall_y1):
    """concealed-cistern pre-wall (stone tile), wall-hung rimless toilet (rounded D-shaped bowl, seat ring, soft-close lid,
    black hinges); against east wall (x = wall_x)."""
    fx = wall_x - 20                                              # front face of the pre-wall
    bm = bmesh.new()
    box(bm, fx - 12, fx, cy - 15.5, cy + 15.5, 22, 40)            # rear block where the bowl meets the pre-wall
    ell(bm, fx - 24, cy, 22, 31, 17, 16.5, 1.25)                  # lower bowl (flares out)
    ell(bm, fx - 24, cy, 31, 40, 27, 18.5, 1.0)                   # upper bowl (D shape)
    finish("FIX_Toilet_%s_Pan" % name, bm, C_SAN, MAT["ceramic"])
    bm = bmesh.new()
    ell(bm, fx - 24.5, cy, 40, 42.4, 27.6, 19, 1.0)               # seat ring
    ell(bm, fx - 24.5, cy, 42.4, 44.2, 26.4, 17.9, 0.97)          # lid
    box(bm, fx - 12, fx - 1, cy - 14, cy + 14, 40, 44.2)          # rear of the seat unit
    finish("FIX_Toilet_%s_Seat" % name, bm, C_SAN, MAT["ceramic"])
    bm = bmesh.new()
    for yy in (-9, 9):
        box(bm, fx - 5, fx - 1.5, cy + yy - 1.8, cy + yy + 1.8, 44.2, 46)
    finish("FIX_Toilet_%s_Hinges" % name, bm, C_SAN, MAT["steel"])
    flush_plate(name, wall_x - 20, cy, 92, 'x')


def wall_ledge(name, y0, y1, x0=775, x1=795):
    """ONE continuous tiled pre-wall (20 cm deep, 106 high) + stone ledge on top, uniform along the whole back (east) wall."""
    bm = bmesh.new()
    box(bm, x0, x1, y0, y1, 0, 106)
    finish("FIX_PreWall_" + name, bm, C_SAN, MAT["tile"])
    bm = bmesh.new()
    box(bm, x0 - 0.8, x1, y0, y1, 106, 108.5)
    finish("FIX_StoneLedge_" + name, bm, C_SAN, MAT["tile"])


# ---- Bathroom (x 636..796, y 650..822); standing in the doorway (west wall) looking east (photos 16-18):
#      LEFT (north) = shower strip with a flush plain-tile back wall (NO pre-wall / NO ledge there),
#      the smoked-glass screen marks the start of the pre-wall + ledge which carries on over vanity + toilet only,
#      right (south) wall = towel dryer, light switch, small box
SH_Y = 728


def tri_prism(bm, pts, z0, z1):
    """pts: 3 plan points (cm) -> vertical triangular prism."""
    bot = [bm.verts.new((x * M, -y * M, z0 * M)) for x, y in pts]
    top = [bm.verts.new((x * M, -y * M, z1 * M)) for x, y in pts]
    bm.faces.new(bot)
    bm.faces.new(top[::-1])
    for i in range(3):
        j = (i + 1) % 3
        bm.faces.new((bot[i], bot[j], top[j], top[i]))


wall_ledge("Bathroom", 731, 821)                                     # ledge ONLY from the glass to the south wall
bm = bmesh.new()
box(bm, 729, 741, SH_Y - 17, SH_Y - 5, 0, 0.6)                        # square drain, flush, fully INSIDE the shower area (west of the glass, y 711..723)
finish("FIX_Shower_Drain", bm, C_SAN, MAT["steel"])
bm = bmesh.new()
box(bm, 696, 795, SH_Y - 0.5, SH_Y + 0.5, 0, 200)                    # fixed smoked-glass screen, from the back wall outwards
finish("FIX_Shower_GlassPanel", bm, C_SAN, MAT["smoke"])
bm = bmesh.new()
box(bm, 696, 795, SH_Y - 0.9, SH_Y + 0.9, 199, 200.8)
finish("FIX_Shower_GlassFrame", bm, C_SAN, MAT["black"])
bm = bmesh.new()                                                     # exposed black shower column on the EAST wall (photo): pole, arm, square rain head
box(bm, 790.5, 793.5, 698.5, 701.5, 100, 205.5)                       # vertical pole
box(bm, 770, 793.5, 698.5, 701.5, 203, 205.5)                         # arm towards the shower
box(bm, 744, 772, 686, 714, 201.5, 203.2)                             # square rain head
box(bm, 793, 795, 696, 704, 104, 110)                                 # wall plates
box(bm, 793, 795, 696, 704, 198, 204)
finish("FIX_Shower_RainHead", bm, C_SAN, MAT["black"])
bm = bmesh.new()                                                     # hand-shower holder + hand shower on the pole
box(bm, 784, 790.5, 697, 703, 143, 152)
box(bm, 784.5, 788, 697.5, 702.5, 152, 180)
finish("FIX_Shower_HandShower", bm, C_SAN, MAT["black"])
bm = bmesh.new()                                                     # thermostat mixer (horizontal bar + lever) and hose
box(bm, 777, 793.5, 696, 706, 98, 106)
box(bm, 777, 782, 706, 716, 100, 104)
box(bm, 782, 783.5, 700, 701.5, 40, 98)
box(bm, 782, 785, 700, 701.5, 36, 40)
finish("FIX_Shower_Thermostat_Bar", bm, C_SAN, MAT["black"])
bm = bmesh.new()                                                     # two black triangular corner shelves, NE corner of the shower
for z in (122, 84):
    tri_prism(bm, [(795, 651), (769, 651), (795, 677)], z, z + 2)
finish("FIX_Shower_CornerShelves", bm, C_SAN, MAT["black"])

vanity("Bathroom", 730, 775, 731, 777, '-x')
toilet_wallhung("Bathroom", 795, 799, 781, 821)
mirror("Bathroom_Vanity", 795 - 1.2, 776, 150, 40, 'x', 795)         # ONLY mirror: fully over vanity+toilet (y 736..816), never over the shower
vent("Bathroom", 700, 651, 'y')
bm = bmesh.new()                                                     # black 3-tube towel dryer on the SOUTH wall, ~35 cm from the back corner
for k in range(3):
    xa = 650 + k * 12                                                # near the bathroom door (west end of the south wall)
    box(bm, xa, xa + 3.8, 818, 822, 22, 190)
    for zz in (70, 128, 178):
        box(bm, xa + 0.6, xa + 3.2, 816.2, 818, zz, zz + 2.5)
finish("RAD_Bathroom_Towel_Black", bm, C_RAD, MAT["black"])
bm = bmesh.new()                                                     # ONE small white box beside the dryer
box(bm, 698, 705, 815, 822, 92, 102)
finish("FIX_Bathroom_WallBox_Switch", bm, C_SAN, MAT["trim"])

# (Bathroom has exactly ONE LED mirror - over the vanity; none in the shower)
# ---- WC (x 636..796, y 832..970)
vanity("WC", 690, 736, 833, 871, '+y')
wall_ledge("WC", 833, 969)
fluted_front("WC", 690, 736, 871)
bm = bmesh.new()                                                     # white inspection hatch on the pre-wall, left of the toilet
box(bm, 771.5, 775, 858, 874, 4, 20)                          # white inspection hatch: low on the pre-wall, LEFT of the toilet (north side)
box(bm, 770.9, 771.5, 859.2, 872.8, 5.2, 18.8)
finish("FIX_WC_InspectionHatch", bm, C_SAN, MAT["trim"])
toilet_wallhung("WC", 795, 927, 897, 957)
mirror("WC", 713, 833 + 1.2, 150, 40, 'y', 833)   # identical size/height to the bathroom mirror
vent("WC", 713, 969, 'y')

# ---------------------------------------------------------------- room annotation empties
for n, (x0, x1, y0, y1) in ROOMS.items():
    e = bpy.data.objects.new("ROOM_" + n, None)
    e.empty_display_type = 'PLAIN_AXES'
    e.empty_display_size = 0.25
    e.location = ((x0 + x1) / 2 * M, -(y0 + y1) / 2 * M, 0.02)
    e["area_m2_model"] = round((x1 - x0) * (y1 - y0) / 1e4, 2)
    C_ANN.objects.link(e)

# ---------------------------------------------------------------- electrical details (switches, sockets, ceiling lamps)
C_ELEC = coll("06_Electrical", C_FIX)


def plate_y(name, cx, yface, sgn, z, w=8, h=8):
    """wall plate on a wall running along x; sgn=+1 -> plate sits on the +y side of yface."""
    bm = bmesh.new()
    y0, y1 = (yface, yface + 1.2) if sgn > 0 else (yface - 1.2, yface)
    box(bm, cx - w / 2, cx + w / 2, y0, y1, z - h / 2, z + h / 2)
    finish("ELEC_" + name, bm, C_ELEC, MAT["trim"])


def plate_x(name, xface, cy, sgn, z, w=8, h=8):
    bm = bmesh.new()
    x0, x1 = (xface, xface + 1.2) if sgn > 0 else (xface - 1.2, xface)
    box(bm, x0, x1, cy - w / 2, cy + w / 2, z - h / 2, z + h / 2)
    finish("ELEC_" + name, bm, C_ELEC, MAT["trim"])


plate_y("Switch_Living_Hall", 622, 408, -1, 105)                 # beside the living-room doorway
plate_y("Socket_Living_Hall", 640, 408, -1, 30)
plate_y("Socket_Living_NorthWall", 990, 0, +1, 30)        # low on the side wall next to the window corner
plate_y("Socket_Living_SouthWall", 990, 408, -1, 30)       # low on the opposite side wall next to the window corner
plate_x("Socket_Dining", 1008, 625, -1, 30)
plate_x("Switch_Bedroom2", 450, 448, -1, 105)      # beside the Bedroom2 door (outside its casing)
plate_x("Socket_Bedroom2_A", 0, 300, +1, 30)
plate_x("Socket_Bedroom1_A", 450, 262, -1, 30)     # beside the double door, not on it
# (no ceiling lamps: the apartment is shown by daylight only)

# ---------------------------------------------------------------- bed (movable furniture group)
# 180 x 200 cm mattress, white storage bed with a pulled-out drawer. Move/rotate the empty `BED_Main` to relocate the whole bed.
C_FURN = coll("07_Furniture")
MAT["mattress"] = mat("MAT_Mattress_White", (0.97, 0.97, 0.97), 0.95)
BED_CX, BED_CY = 161.1, 173          # centre of the mattress in plan cm (position chosen by the owner - keep)
bed_root = bpy.data.objects.new("BED_Main", None)
bed_root.empty_display_type = 'ARROWS'
bed_root.empty_display_size = 0.4
bed_root.location = (BED_CX * M, -BED_CY * M, 0)
bed_root.rotation_euler = (0, 0, math.pi)       # owner's orientation (turned 180 deg)
C_FURN.objects.link(bed_root)


def bed_part(name, material, build):
    bm = bmesh.new()
    build(bm)
    return finish("BED_" + name, bm, C_FURN, material, parent=bed_root)


def hb(bm):                                                    # headboard: posts, rails, two panels, centre stile
    box(bm, -94, -86, -104, -97, 0, 100)                       # posts
    box(bm, 86, 94, -104, -97, 0, 100)
    box(bm, -86, 86, -104, -97, 88, 100)                       # top rail
    box(bm, -96, 96, -105, -96, 100, 102.5)                    # cap
    box(bm, -86, 86, -104, -97, 28, 50)                        # lower bar
    box(bm, -86, -2, -102, -99, 50, 88)                        # panels
    box(bm, 2, 86, -102, -99, 50, 88)
    box(bm, -2, 2, -104, -97, 50, 88)                          # centre stile


def frame(bm):
    box(bm, -90, 90, -100, 100, 34, 38)                        # slat deck
    box(bm, 90, 94, -97, 100, 8, 38)                           # +x side board (solid)
    box(bm, -94, -90, -97, 8, 8, 38)                           # -x side board (up to the open drawer)
    box(bm, -94, -90, 98, 100, 8, 38)
    box(bm, -90, 90, 100, 104, 8, 38)                          # foot board
    for sx in (-1, 1):                                         # foot posts, a little taller than the boards
        box(bm, (88 if sx > 0 else -94), (94 if sx > 0 else -88), 98, 104, 0, 46)
    box(bm, -90, 90, -97, -96, 8, 34)                          # inner back
    box(bm, -2, 2, -97, 100, 8, 12)                            # centre support


def mattress(bm):
    box(bm, -90, 90, -100, 100, 38, 62)


D = 0                                                          # drawer CLOSED (it slides 60 cm along local -x; the web viewer animates it)
def drawer(bm):                                                # drawers on the -x side (mirrored)
    box(bm, -94 - D, -90 - D, 8, 98, 10, 36)                   # front
    box(bm, -90 - D, -10 - D, 10, 98, 11, 13)                  # base
    box(bm, -90 - D, -10 - D, 8, 10, 11, 31)                   # sides + back
    box(bm, -90 - D, -10 - D, 96, 98, 11, 31)
    box(bm, -12 - D, -10 - D, 10, 96, 11, 31)


def drawer_closed(bm):                                         # second drawer front (head half) - closed
    box(bm, -94, -90, -95, -4, 10, 36)


bed_part("Headboard", MAT["trim"], hb)
bed_part("Frame", MAT["trim"], frame)
bed_drawer = bed_part("Drawer_Sliding", MAT["trim"], drawer)
bed_drawer["slide_local_m"] = [-0.6, 0.0, 0.0]            # travel when opened (parent-local, glTF axes)
bed_part("Drawer_Closed", MAT["trim"], drawer_closed)
bed_part("Mattress", MAT["mattress"], mattress)

# ---------------------------------------------------------------- height-adjustable desk (movable furniture group)
# 160 x 60 cm, walnut top with black back strip, cable tray, black T-legs, controller + handset, 2 hooks.
# Change the height: select `DESK_Main` -> Object properties -> Custom Properties -> Desk_Height_cm (62..128).
MAT["desk_walnut"] = mat("MAT_Desk_Walnut", (0.30, 0.15, 0.08), 0.5)
DESK_CX, DESK_CY = 230, 322          # centre in plan cm (Bedroom 2, against the north partition) - move DESK_Main to relocate
desk_root = bpy.data.objects.new("DESK_Main", None)
desk_root.empty_display_type = 'ARROWS'
desk_root.empty_display_size = 0.4
desk_root.location = (DESK_CX * M, -DESK_CY * M, 0)
desk_root["Desk_Height_cm"] = 75.0
desk_root.id_properties_ui("Desk_Height_cm").update(min=62.0, max=128.0, default=75.0, description="Height of the desk top")
C_FURN.objects.link(desk_root)
desk_top = bpy.data.objects.new("DESK_Top_Assembly", None)      # everything that moves up/down
desk_top.empty_display_type = 'PLAIN_AXES'
desk_top.empty_display_size = 0.1
desk_top.parent = desk_root
C_FURN.objects.link(desk_top)
drv = desk_top.driver_add("location", 2).driver
drv.type = 'SCRIPTED'
dv = drv.variables.new()
dv.name = "h"
dv.type = 'SINGLE_PROP'
dv.targets[0].id = desk_root
dv.targets[0].data_path = '["Desk_Height_cm"]'
drv.expression = "(h - 75.0) / 100.0"


def desk_part(name, material, build, moving=True):
    bm = bmesh.new()
    build(bm)
    return finish("DESK_" + name, bm, C_FURN, material, parent=desk_top if moving else desk_root)


def d_top(bm):
    box(bm, -80, 80, -19, 30, 72.5, 75)


def d_strip(bm):
    box(bm, -80, 80, -30, -19, 72.5, 75)                       # black back strip
    box(bm, 52, 76, -27, -21, 75, 75.3)                        # pen / cable tray (right)
    box(bm, -22, -4, -27, -24, 75, 75.3)                       # cable slot lids
    box(bm, 4, 22, -27, -24, 75, 75.3)


def d_under(bm):
    box(bm, -62, 62, 10, 14, 68, 72.5)                         # cross rail
    for sx in (-1, 1):
        c = sx * 68
        box(bm, c - 5, c + 5, -12, 12, 70, 72.5)               # leg plate
        box(bm, c - 3, c + 3, -2.5, 2.5, 15, 70)               # inner (moving) column
    box(bm, 66, 78, -28, -12, 54, 72.5)                        # power / control box (right end)
    box(bm, 48, 62, 18, 29, 70.3, 72.5)                        # handset


def d_legs(bm):
    for sx in (-1, 1):
        c = sx * 68
        box(bm, c - 3.5, c + 3.5, -28, 28, 0, 4)               # foot
        box(bm, c - 3.5, c + 3.5, -3, 3, 4, 70)                # outer (fixed) column


desk_top["lift_cm"] = 43.0                                   # clicking the desk in the web viewer raises the top by this much (75 -> 118 cm)
desk_part("Top_Walnut", MAT["desk_walnut"], d_top)
desk_part("Top_BlackStrip", MAT["black"], d_strip)
desk_part("Underside_Black", MAT["black"], d_under)
desk_part("Legs_Fixed", MAT["black"], d_legs, moving=False)

# ---------------------------------------------------------------- ergonomic office chair (movable furniture group)
# seat 52 x 52 cm (8.6 thick, top at 48), mesh back 51 wide, 4-way arms (26-33 above seat), headrest 28 x 18, 70 cm five-star chrome base.
MAT["chair_black"] = mat("MAT_Chair_Fabric_Black", (0.025, 0.025, 0.027), 0.85)
MAT["chair_mesh"] = mat("MAT_Chair_Mesh_Grey", (0.30, 0.30, 0.31), 0.9)
MAT["chrome"] = mat("MAT_Chair_Chrome", (0.82, 0.83, 0.85), 0.12, metal=1.0)
CHAIR_CX, CHAIR_CY = 230, 388        # plan cm: behind the desk, facing the desk (north)
chair_root = bpy.data.objects.new("CHAIR_Main", None)
chair_root.empty_display_type = 'ARROWS'
chair_root.empty_display_size = 0.4
chair_root.location = (CHAIR_CX * M, -CHAIR_CY * M, 0)
C_FURN.objects.link(chair_root)


def smooth(ob, width, seg=4, angle=35):
    """soft rounded edges: smooth shading + bevel (applied at export)."""
    for p in ob.data.polygons:
        p.use_smooth = True
    md = ob.modifiers.new("Soft_Bevel", 'BEVEL')
    md.width = width * M
    md.segments = seg
    md.limit_method = 'ANGLE'
    md.angle_limit = math.radians(angle)
    return ob


def chair_part(name, material, build, bevel=None, seg=4):
    bm = bmesh.new()
    build(bm)
    ob = finish("CHAIR_" + name, bm, C_FURN, material, parent=chair_root)
    if bevel:
        smooth(ob, bevel, seg)
    return ob


def add_rot(bm, x0, x1, y0, y1, z0, z1, axis, ang):
    """box rotated about its own centre (axis 'Y' tilts in the x-z plane, 'X' in the y-z plane)."""
    tmp = bmesh.new()
    box(tmp, x0, x1, y0, y1, z0, z1)
    c = ((x0 + x1) / 2 * M, -(y0 + y1) / 2 * M, (z0 + z1) / 2 * M)
    bmesh.ops.rotate(tmp, verts=tmp.verts, cent=c, matrix=Matrix.Rotation(ang, 3, axis))
    me = bpy.data.meshes.new("tmp_r")
    tmp.to_mesh(me)
    tmp.free()
    bm.from_mesh(me)
    bpy.data.meshes.remove(me)


def pv(bm, x, y, z):
    return bm.verts.new((x * M, -y * M, z * M))


def prism(bm, pts, vec):
    """closed solid: polygon (plan cm x,y,z) extruded by vec."""
    f = bm.faces.new([pv(bm, *q) for q in pts])
    r = bmesh.ops.extrude_face_region(bm, geom=[f])
    vs = [e for e in r["geom"] if isinstance(e, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, verts=vs, vec=(vec[0] * M, -vec[1] * M, vec[2] * M))


def ring_prism(bm, outer, inner, vec):
    """frame ring between two point loops (same count), extruded by vec as one solid."""
    O = [pv(bm, *q) for q in outer]
    I = [pv(bm, *q) for q in inner]
    n = len(O)
    fs = [bm.faces.new((O[i], O[(i + 1) % n], I[(i + 1) % n], I[i])) for i in range(n)]
    r = bmesh.ops.extrude_face_region(bm, geom=fs)
    vs = [e for e in r["geom"] if isinstance(e, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, verts=vs, vec=(vec[0] * M, -vec[1] * M, vec[2] * M))


def band(bm, p0, p1, w, y0, t):
    """flat strip in the x-z plane from p0 to p1 (x,z), width w, thickness t along +y."""
    dx, dz = p1[0] - p0[0], p1[1] - p0[1]
    L = math.hypot(dx, dz)
    nx, nz = -dz / L * w / 2, dx / L * w / 2
    pts = [(p0[0] + nx, y0, p0[1] + nz), (p1[0] + nx, y0, p1[1] + nz), (p1[0] - nx, y0, p1[1] - nz), (p0[0] - nx, y0, p0[1] - nz)]
    prism(bm, pts, (0, t, 0))


def rrect(hx, hy, r, n=6):
    """rounded-rectangle outline (half sizes hx, hy, corner radius r) as (x,y) points."""
    pts = []
    for (cx, cy, a0) in ((hx - r, hy - r, 0), (-hx + r, hy - r, 90), (-hx + r, -hy + r, 180), (hx - r, -hy + r, 270)):
        for k in range(n + 1):
            a = math.radians(a0 + 90 * k / n)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


TILT = math.radians(8)                       # backrest leans back by 8 degrees


def tilt(bm):
    bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, -24 * M, 42 * M), matrix=Matrix.Rotation(TILT, 3, 'X'))


def c_seat(bm):
    pts = [(x, y, 41) for (x, y) in rrect(26, 26, 10, 8)]
    prism(bm, pts, (0, 0, 7.6))                                # soft rounded cushion, top at 48.6 (8.6 thick incl. pan)
    box(bm, -21, 21, -21, 21, 38.5, 41)                        # seat pan
    box(bm, -13, 13, -9, 15, 34, 38.5)                         # tilt mechanism housing


def c_seat_trim(bm):
    pts = [(x, y, 40.0) for (x, y) in rrect(26.5, 26.5, 10.4, 8)]
    prism(bm, pts, (0, 0, 1.8))                                # edge piping
    box(bm, -24, 24, -24.5, -23.5, 48.3, 48.8)                 # front seam line
    box(bm, -0.5, 0.5, -23, 23, 48.5, 48.9)                    # centre seam


def c_levers(bm):
    box(bm, 13, 30, 0, 3, 35, 37.5)                            # height lever (right)
    box(bm, 28, 32, -1, 4, 33, 39.5)
    disc(bm, -16, 6, 36, 2.8, 4, 'x', 20)                      # tilt-lock knob (left)
    disc(bm, 16, 12, 36, 2.4, 3, 'x', 20)                      # tension knob (right)


HALF = [(0, 121), (11, 121), (19, 120), (23.5, 117), (25.5, 111), (25, 101), (23, 90), (21.5, 80), (21.5, 70), (21, 62), (17.5, 54.5), (10, 50.8), (0, 50)]
OUT = [(x, z) for (x, z) in HALF] + [(-x, z) for (x, z) in reversed(HALF[1:-1])]


def c_back(bm):
    # spine, perimeter ring and the dark plastic Y / X support shapes
    box(bm, -3, 3, 17, 26, 40, 74)                             # spine from the mechanism
    inner = [(x * 0.88, 85.5 + (z - 85.5) * 0.93) for (x, z) in OUT]
    ring_prism(bm, [(x, 25.2, z) for (x, z) in OUT], [(x, 25.2, z) for (x, z) in inner], (0, 4.4, 0))   # frame ring (51 wide)
    for sx in (-1, 1):
        band(bm, (sx * 20, 116.5), (sx * 3.5, 87), 6.2, 25.2, 4.4)    # Y arms from the top corners
        band(bm, (sx * 19, 69), (sx * 20.5, 56), 5.5, 25.2, 4.4)      # lower side struts
        band(bm, (sx * 3.5, 87), (sx * 14, 78), 5, 25.2, 4.4)         # arms into the lumbar basket
    band(bm, (0, 87), (0, 79), 6, 25.2, 4.4)                           # centre stem
    box(bm, -8, 8, 25.2, 29.6, 112, 118)                              # top bridge around the U-shaped notch
    box(bm, -8, -4.5, 25.2, 29.6, 100, 118)
    box(bm, 4.5, 8, 25.2, 29.6, 100, 118)
    box(bm, -3.5, 3.5, 25.2, 29.6, 96, 100)                            # headrest post socket
    tilt(bm)


def c_lumbar(bm):
    # oval slatted lumbar basket
    ell_o = [(20 * math.cos(math.radians(a)), 71 + 10 * math.sin(math.radians(a))) for a in range(0, 360, 15)]
    ell_i = [(x * 0.84, 71 + (z - 71) * 0.7) for (x, z) in ell_o]
    ring_prism(bm, [(x, 23.6, z) for (x, z) in ell_o], [(x, 23.6, z) for (x, z) in ell_i], (0, 3.0, 0))
    for k in range(4):                                         # slats
        zz = 66 + k * 3.4
        hw = 20 * math.sqrt(max(0.0, 1 - ((zz - 71) / 10) ** 2)) * 0.9
        box(bm, -hw, hw, 24, 26.2, zz - 0.7, zz + 0.7)
    tilt(bm)


def c_headrest(bm):
    box(bm, -2.4, 2.4, 27.5, 31, 96, 110)                      # height-adjustable post
    box(bm, -4.5, 4.5, 26.5, 31.5, 108, 112)                   # post collar
    pts = [(x, 28.2, 115 + z * 1.0) for (x, z) in [(px, py * 0.9 / 1.0) for (px, py) in rrect(14, 9, 5, 6)]]
    prism(bm, pts, (0, 6.0, 0))                                # headrest 28 x 18, rounded
    tilt(bm)


def c_mesh(bm):
    inner = [(x * 0.88, 85.5 + (z - 85.5) * 0.93) for (x, z) in OUT]
    prism(bm, [(x, 27.0, z) for (x, z) in inner], (0, 0.8, 0))  # mesh panel behind the frame
    tilt(bm)


def c_arms(bm):
    for sx in (-1, 1):
        x0, x1 = (27, 30.5) if sx > 0 else (-30.5, -27)
        box(bm, x0, x1, 6, 10.5, 50, 77.5)                     # post
        add_rot(bm, min(sx * 20, sx * 31), max(sx * 20, sx * 31), 6, 10.5, 40, 43, 'Y', 0)   # support under the seat
        add_rot(bm, min(sx * 26.5, sx * 29.5), max(sx * 26.5, sx * 29.5), 6, 10.5, 40, 54, 'Y', sx * 0.55)   # curved elbow
        box(bm, min(sx * 27.5, sx * 30), max(sx * 27.5, sx * 30), 5, 12, 58, 72)    # height-adjust sleeve
        box(bm, min(sx * 24, sx * 28), max(sx * 24, sx * 28), 13.5, 15.5, 62, 70)   # adjust button plate


def c_pads(bm):
    for sx in (-1, 1):
        pa, pb = (25.5, 32.5) if sx > 0 else (-32.5, -25.5)
        box(bm, pa, pb, -16, 18, 77.5, 81)                     # soft pad (top at 48 + 33)
        box(bm, pa + 1, pb - 1, -14, 16, 81, 82)               # raised cushion


def c_lift(bm):
    disc(bm, 0, 0, 30, 3.2, 22, 'z', 32)                       # chrome piston


def c_cover(bm):
    disc(bm, 0, 0, 27, 4.8, 18, 'z', 32)                       # black telescopic cover
    disc(bm, 0, 0, 14, 7.2, 8, 'z', 40)                        # hub cap
    disc(bm, 0, 0, 19, 5.4, 3, 'z', 32)


def c_base(bm):
    for k in range(5):
        th = math.radians(90 + k * 72)
        tmp = bmesh.new()
        box(tmp, 3, 36, -2.6, 2.6, 7, 10)                      # tapered arm (70 cm star)
        box(tmp, 18, 36, -2.2, 2.2, 10, 11)                    # raised rib
        box(tmp, 28, 36, -2.6, 2.6, 4, 10)                     # caster seat
        bmesh.ops.rotate(tmp, verts=tmp.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(-th, 3, 'Z'))
        me = bpy.data.meshes.new("tmp_arm")
        tmp.to_mesh(me)
        tmp.free()
        bm.from_mesh(me)
        bpy.data.meshes.remove(me)


def c_wheels(bm):
    for k in range(5):
        th = math.radians(90 + k * 72)
        cx, cy = 32 * math.cos(th), 32 * math.sin(th)
        disc(bm, cx, cy, 7.5, 1.4, 5, 'z', 16)                 # caster stem
        for off in (-1.7, 1.7):                                # twin soft wheels
            ox, oy = -math.sin(th) * off, math.cos(th) * off
            tmp = bmesh.new()
            disc(tmp, cx + ox, cy + oy, 3.2, 3.2, 2.0, 'x', 28)
            bmesh.ops.rotate(tmp, verts=tmp.verts, cent=(cx * M, -cy * M, 0), matrix=Matrix.Rotation(-th + math.pi / 2, 3, 'Z'))
            me = bpy.data.meshes.new("tmp_w")
            tmp.to_mesh(me)
            tmp.free()
            bm.from_mesh(me)
            bpy.data.meshes.remove(me)


chair_part("Seat", MAT["chair_black"], c_seat, 2.6, 5)
chair_part("Seat_Trim", MAT["chair_mesh"], c_seat_trim, 0.3, 2)
chair_part("Levers", MAT["chair_black"], c_levers, 0.5, 3)
chair_part("Backrest_Frame", MAT["chair_black"], c_back, 0.9, 4)
chair_part("Lumbar_Support", MAT["chair_black"], c_lumbar, 0.5, 3)
chair_part("Headrest", MAT["chair_black"], c_headrest, 2.0, 5)
chair_part("Backrest_Mesh", MAT["chair_mesh"], c_mesh)
chair_part("Armrests", MAT["chair_black"], c_arms, 0.8, 3)
chair_part("Armrest_Pads", MAT["chair_black"], c_pads, 1.2, 4)
chair_part("GasLift_Chrome", MAT["chrome"], c_lift, 0.3, 2)
chair_part("GasLift_Cover", MAT["chair_black"], c_cover, 0.4, 3)
chair_part("Base_Chrome", MAT["chrome"], c_base, 0.9, 4)
chair_part("Casters", MAT["chair_black"], c_wheels, 0.3, 2)

# ---------------------------------------------------------------- shoe rack 79 x 32 x 37 cm (by the entrance, on the hall's west wall)
MAT["rack_wood"] = mat("MAT_ShoeRack_Black_Wood", (0.045, 0.045, 0.05), 0.55)
MAT["rack_steel"] = mat("MAT_ShoeRack_Steel_Brushed", (0.60, 0.61, 0.63), 0.35, metal=1.0)
RACK_CX, RACK_CY = 477.5, 920        # plan cm: against the west wall, between the shelf unit and the entrance wall
rack_root = bpy.data.objects.new("SHOERACK_Main", None)
rack_root.empty_display_type = 'ARROWS'
rack_root.empty_display_size = 0.3
rack_root.location = (RACK_CX * M, -RACK_CY * M, 0)
rack_root.rotation_euler = (0, 0, math.pi / 2)        # long side along the wall, open side facing into the hall
C_FURN.objects.link(rack_root)
RL, RD, RH = 79, 32, 37


def rack_part(name, material, build, bevel=None):
    bm = bmesh.new()
    build(bm)
    ob = finish("SHOERACK_" + name, bm, C_FURN, material, parent=rack_root)
    if bevel:
        smooth(ob, bevel, 3)
    return ob


def r_frame(bm):
    for sx in (-1, 1):
        xa, xb = (RL / 2 - 4.4, RL / 2) if sx > 0 else (-RL / 2, -RL / 2 + 4.4)
        for ya, yb in ((RD / 2 - 3.4, RD / 2), (-RD / 2, -RD / 2 + 3.4)):
            box(bm, xa, xb, ya, yb, 0, RH)                     # four posts, 37 cm high
        for z0 in (6, 22):                                     # side rails carrying the tubes
            box(bm, xa + (0.3 if sx > 0 else 0), xb - (0 if sx > 0 else 0.3), -RD / 2 + 3.4, RD / 2 - 3.4, z0, z0 + 5)


def r_tubes(bm):
    for zc in (12.2, 28.2):
        for k in range(5):
            y = -11.6 + k * 5.8
            disc(bm, 0, y, zc, 1.1, RL - 8.8, 'x', 20)        # 5 stainless tubes per shelf


def r_screws(bm):
    for sx in (-1, 1):
        for z in (8.5, 24.5):
            disc(bm, sx * (RL / 2 + 0.2), RD / 2 - 1.7, z, 0.5, 0.5, 'x', 10)


rack_part("Frame_BlackWood", MAT["rack_wood"], r_frame, 0.3)
rack_part("Tubes_Steel", MAT["rack_steel"], r_tubes)
rack_part("Screws", MAT["rack_steel"], r_screws)

# ---------------------------------------------------------------- sofa (204 x 89 x 78) and armchair (89 x 89 x 78): tufted sage-green fabric, wooden feet
MAT["sofa_fabric"] = mat("MAT_Sofa_Fabric_SageGreen", (0.66, 0.73, 0.64), 0.97)
MAT["sofa_seam"] = mat("MAT_Sofa_Seam_DarkSage", (0.50, 0.57, 0.49), 0.97)
MAT["sofa_wood"] = mat("MAT_Sofa_Foot_Birch", (0.78, 0.60, 0.38), 0.55)


def make_sofa(prefix, W, cx, cy, rot_z):
    D, SEAT_Z, LEG, ARM, ARM_TOP = 89.0, 44.0, 15.0, 12.0, 62.0
    root = bpy.data.objects.new(prefix + "_Main", None)
    root.empty_display_type = 'ARROWS'
    root.empty_display_size = 0.4
    root.location = (cx * M, -cy * M, 0)
    root.rotation_euler = (0, 0, rot_z)
    C_FURN.objects.link(root)
    n = 2 if W > 120 else 1                                   # seats
    iw = W - 2 * ARM                                          # inner width between the arms
    cw = iw / n                                               # seat cushion width
    yb = -D / 2                                               # back of the sofa
    TL = math.radians(10)                                     # backrest cushions lean back

    def part(name, material, build, bevel=None, seg=4):
        bm = bmesh.new()
        build(bm)
        ob = finish(prefix + "_" + name, bm, C_FURN, material, parent=root)
        if bevel:
            smooth(ob, bevel, seg)
        return ob

    def lean(bm):
        bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, -(yb + 8) * M, 36 * M), matrix=Matrix.Rotation(-TL, 3, 'X'))

    def base(bm):
        box(bm, -iw / 2, iw / 2, yb, D / 2 - 1, LEG, 31)                 # seat base / front rail
        box(bm, -iw / 2, iw / 2, yb, yb + 9, 31, 70)                      # back panel behind the cushions
        for sx in (-1, 1):                                                 # box arms (12 wide, top at 62)
            box(bm, (W / 2 - ARM) if sx > 0 else -W / 2, W / 2 if sx > 0 else -(W / 2 - ARM), yb, D / 2, LEG, ARM_TOP)

    def seat(bm):
        for k in range(n):
            x0 = -iw / 2 + k * cw + 0.4
            box(bm, x0, x0 + cw - 0.8, yb + 10, D / 2 + 1.5, 31, SEAT_Z)

    def back(bm):
        for k in range(n):
            x0 = -iw / 2 + k * cw + 0.4
            box(bm, x0, x0 + cw - 0.8, yb + 9, yb + 27, 36, 75.5)
        lean(bm)

    def seams(bm):                                                         # tufting grid (piping lines)
        for k in range(n):
            x0 = -iw / 2 + k * cw + 0.4
            x1 = x0 + cw - 0.8
            ny = 4 if n == 2 else 4
            for i in range(1, 5):                                          # seat top
                xx = x0 + (x1 - x0) * i / 5
                box(bm, xx - 0.25, xx + 0.25, yb + 13, D / 2 - 2, SEAT_Z, SEAT_Z + 0.35)
            for j in range(1, 5):
                yy = yb + 10 + (D / 2 + 1.5 - yb - 10) * j / 5
                box(bm, x0 + 3, x1 - 3, yy - 0.25, yy + 0.25, SEAT_Z, SEAT_Z + 0.35)
        for sx in (-1, 1):                                                 # vertical seams on the outer arm faces
            xo = sx * W / 2
            for j in range(1, 4):
                yy = yb + D * j / 4
                box(bm, min(xo, xo + sx * 0.35), max(xo, xo + sx * 0.35), yy - 0.3, yy + 0.3, LEG + 3, ARM_TOP - 3)

    def back_seams(bm):
        for k in range(n):
            x0 = -iw / 2 + k * cw + 0.4
            x1 = x0 + cw - 0.8
            yf = yb + 9
            for i in range(1, 6 if n == 2 else 5):
                xx = x0 + (x1 - x0) * i / (6 if n == 2 else 5)
                box(bm, xx - 0.25, xx + 0.25, yf - 0.35, yf, 39, 72.5)
            for j in range(1, 4):
                zz = 36 + 39.5 * j / 4
                box(bm, x0 + 3, x1 - 3, yf - 0.35, yf, zz - 0.25, zz + 0.25)
        lean(bm)

    def legs_fabric(bm):
        for sx in (-1, 1):
            for sy in (-1, 1):
                disc(bm, sx * (W / 2 - 9), sy * (D / 2 - 9), LEG - 3.5, 2.7, 7, 'z', 20)

    def legs_wood(bm):
        for sx in (-1, 1):
            for sy in (-1, 1):
                disc(bm, sx * (W / 2 - 9), sy * (D / 2 - 9), 4, 2.5, 8, 'z', 20)

    part("Frame_Arms", MAT["sofa_fabric"], base, 1.6, 4)
    part("Seat_Cushions", MAT["sofa_fabric"], seat, 3.2, 5)
    part("Back_Cushions", MAT["sofa_fabric"], back, 3.4, 5)
    part("Seams_Tufting", MAT["sofa_seam"], seams)
    part("Back_Tufting", MAT["sofa_seam"], back_seams)
    part("Feet_Fabric", MAT["sofa_fabric"], legs_fabric, 0.3, 2)
    part("Feet_Wood", MAT["sofa_wood"], legs_wood, 0.3, 2)
    return root


make_sofa("SOFA", 204.0, 829.5, 56.5, 0.0)                           # three-seater, back to the north wall, facing the TV
make_sofa("ARMCHAIR", 89.0, 646.8, 112.5, math.radians(40))               # armchair on the west side of the rug, facing east

# ---------------------------------------------------------------- 6 dining chairs (55 x 54.5 x 79 cm): beige bouclé, wrap-around back, oak-coloured metal legs
MAT["dc_fabric"] = mat("MAT_DiningChair_Fabric_Beige", (0.78, 0.74, 0.67), 0.96)
MAT["dc_oak"] = mat("MAT_DiningChair_Oak_Metal", (0.70, 0.50, 0.28), 0.45)
MAT["dc_foot"] = mat("MAT_DiningChair_Foot_Black", (0.03, 0.03, 0.03), 0.6)


def tube(bm, p0, p1, r, seg=20):
    """cylinder between two points given in plan cm (x, y, z)."""
    a = Vector((p0[0] * M, -p0[1] * M, p0[2] * M))
    b = Vector((p1[0] * M, -p1[1] * M, p1[2] * M))
    d = b - a
    mtx = Matrix.Translation((a + b) / 2) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r * M, radius2=r * M, depth=d.length, matrix=mtx)


def make_dining_chair(idx, cx, cy, rot_z):
    root = bpy.data.objects.new("DINING_CHAIR_%d_Main" % idx, None)
    root.empty_display_type = 'ARROWS'
    root.empty_display_size = 0.3
    root.location = (cx * M, -cy * M, 0)
    root.rotation_euler = (0, 0, rot_z)                       # 0 = chair faces south (+y); pi = faces north
    C_FURN.objects.link(root)

    def part(name, material, build, bevel=None, seg=4):
        bm = bmesh.new()
        build(bm)
        ob = finish("DCHAIR%d_%s" % (idx, name), bm, C_FURN, material, parent=root)
        if bevel:
            smooth(ob, bevel, seg)
        return ob

    def seat(bm):
        prism(bm, [(x, y + 2, 41.8) for (x, y) in rrect(25, 23, 10, 7)], (0, 0, 4.6))      # upholstered seat, top at 46.4

    def rail(bm):
        outer = [(x, y + 2, 38) for (x, y) in rrect(23.5, 21.5, 8, 7)]
        inner = [(x, y + 2, 38) for (x, y) in rrect(21.5, 19.5, 6.5, 7)]
        ring_prism(bm, outer, inner, (0, 0, 3.8))                                           # oak seat frame
        box(bm, -22, 22, -20, -18, 38, 41.8)

    def back(bm):
        N = 22
        ot, ob_, it, ib = [], [], [], []
        for i in range(N + 1):
            ph = math.radians(-100 + 200 * i / N)
            t = (ph / math.radians(100)) ** 2
            zt, zb = 79 - 10 * t, 53 + 4 * t
            for (lst_t, lst_b, rx, ry) in ((ot, ob_, 26.0, 26.5), (it, ib, 22.2, 22.5)):
                x, y = rx * math.sin(ph), 2 - ry * math.cos(ph)
                lst_t.append(pv(bm, x, y, zt))
                lst_b.append(pv(bm, x, y, zb))
        for i in range(N):
            bm.faces.new((ot[i], ot[i + 1], it[i + 1], it[i]))
            bm.faces.new((ob_[i], ib[i], ib[i + 1], ob_[i + 1]))
            bm.faces.new((ot[i], ob_[i], ob_[i + 1], ot[i + 1]))
            bm.faces.new((it[i], it[i + 1], ib[i + 1], ib[i]))
        bm.faces.new((ot[0], it[0], ib[0], ob_[0]))
        bm.faces.new((ot[N], ob_[N], ib[N], it[N]))

    def legs(bm):
        for sx in (-1, 1):
            tube(bm, (sx * 24.6, 6, 62), (sx * 25.8, 16, 0.6), 1.65)          # tall legs up to the ends of the backrest
            tube(bm, (sx * 21.0, -20, 55), (sx * 22.5, -27, 0.6), 1.65)       # rear legs up to the rear of the backrest

    def feet(bm):
        for sx in (-1, 1):
            tube(bm, (sx * 25.8, 16, 0.6), (sx * 25.8, 16, 0.0), 1.7, 16)
            tube(bm, (sx * 22.5, -27, 0.6), (sx * 22.5, -27, 0.0), 1.7, 16)
        for sx in (-1, 1):
            tube(bm, (sx * 12, 22.5, 36.2), (sx * 12, 22.5, 38), 0.7, 10)     # black screws on the rail

    part("Seat", MAT["dc_fabric"], seat, 1.6, 4)
    part("Backrest", MAT["dc_fabric"], back, 1.4, 4)
    part("Rail_Oak", MAT["dc_oak"], rail, 0.3, 2)
    part("Legs_Oak", MAT["dc_oak"], legs)
    part("Feet_Black", MAT["dc_foot"], feet)
    return root


# chair placement as arranged by the owner (x, y, rotation in degrees)
for i, (x, y, r) in enumerate(((714.4, 462.3, -21.3), (776.4, 481.2, 0.0), (838.4, 481.2, 0.0),
                               (714.4, 563.6, 180.0), (776.4, 563.6, 180.0), (838.4, 563.6, 180.0))):
    make_dining_chair(i + 1, x, y, math.radians(r))

# ---------------------------------------------------------------- dining table 230 x 90 x 75 cm: oak top, two ribbed slab legs, walnut-toned beam
MAT["tbl_top"] = mat("MAT_DiningTable_Oak_Top", (0.80, 0.62, 0.42), 0.5)
MAT["tbl_leg"] = mat("MAT_DiningTable_Oak_Legs", (0.56, 0.34, 0.19), 0.5)
MAT["tbl_core"] = mat("MAT_DiningTable_Rib_Gap_Dark", (0.20, 0.11, 0.06), 0.7)
MAT["tbl_beam"] = mat("MAT_DiningTable_Beam", (0.46, 0.27, 0.15), 0.5)
TBL_CX, TBL_CY = 776.4, 523.3            # plan cm: centre of the dining area
TL_, TW_, TH_, TT_ = 230, 90, 75, 3.2
tbl_root = bpy.data.objects.new("DINING_TABLE_Main", None)
tbl_root.empty_display_type = 'ARROWS'
tbl_root.empty_display_size = 0.4
tbl_root.location = (TBL_CX * M, -TBL_CY * M, 0)
C_FURN.objects.link(tbl_root)


def tbl_part(name, material, build, bevel=None, seg=3):
    bm = bmesh.new()
    build(bm)
    ob = finish("DTABLE_" + name, bm, C_FURN, material, parent=tbl_root)
    if bevel:
        smooth(ob, bevel, seg)
    return ob


LEG_IN, LEG_D, LEG_T = 28, 64, 8                      # leg inset from the table ends, panel depth and thickness
LX = TL_ / 2 - LEG_IN                                  # centre line of each leg


def t_top(bm):
    box(bm, -TL_ / 2, TL_ / 2, -TW_ / 2, TW_ / 2, TH_ - TT_, TH_)


def t_top_seams(bm):
    for yy in (-33.75, -11.25, 11.25, 33.75):           # plank joints
        box(bm, -TL_ / 2, TL_ / 2, yy - 0.12, yy + 0.12, TH_, TH_ + 0.04)


def t_legs(bm):
    h = TH_ - TT_
    for sx in (-1, 1):
        xc = sx * LX
        box(bm, xc - 3, xc + 3, -LEG_D / 2, LEG_D / 2, 0, h)                         # core slab (6 cm)
        for yy in (-LEG_D / 2, LEG_D / 2 - 3):
            box(bm, xc - LEG_T / 2, xc + LEG_T / 2, yy, yy + 3, 0, h)               # plain edge boards (8 cm)


def t_ribs(bm):
    h = TH_ - TT_
    n = int((LEG_D - 6) / 2.0)
    for sx in (-1, 1):
        xc = sx * LX
        for k in range(n):
            yy = -LEG_D / 2 + 3 + 1.0 + k * 2.0
            for sf in (-1, 1):
                x0, x1 = (xc + 3, xc + LEG_T / 2) if sf > 0 else (xc - LEG_T / 2, xc - 3)
                box(bm, x0, x1, yy, yy + 1.1, 1.0, h - 1.0)                          # vertical slat on each face


def t_beam(bm):
    box(bm, -LX + LEG_T / 2, LX - LEG_T / 2, -1.6, 1.6, TH_ - TT_ - 17, TH_ - TT_)   # beam between the legs


tbl_part("Top_Oak", MAT["tbl_top"], t_top, 0.4, 2)
tbl_part("Top_Plank_Seams", MAT["tbl_core"], t_top_seams)
tbl_part("Legs_Core", MAT["tbl_core"], t_legs)
tbl_part("Legs_Ribs", MAT["tbl_leg"], t_ribs)
tbl_part("Beam", MAT["tbl_beam"], t_beam, 0.3, 2)

# ---------------------------------------------------------------- rug 240 x 300 cm (living room), textured from textures/rug_grey.jpg
RUG_W, RUG_L, RUG_T = 240, 300, 1.5
RUG_CX, RUG_CY = 801, 215            # plan cm: centred on the TV wall axis, 18 cm clear of the TV block (y 383) - move RUG_Living to relocate
rm = bpy.data.materials.new("MAT_Rug_Grey_Texture")
rm.use_nodes = True
rb = rm.node_tree.nodes.get("Principled BSDF")
rb.inputs["Roughness"].default_value = 1.0
timg = rm.node_tree.nodes.new("ShaderNodeTexImage")
timg.image = bpy.data.images.load(PROJECT + "/textures/rug_grey.jpg", check_existing=True)
rm.node_tree.links.new(timg.outputs["Color"], rb.inputs["Base Color"])
bm = bmesh.new()
box(bm, -RUG_W / 2, RUG_W / 2, -RUG_L / 2, RUG_L / 2, 0, RUG_T)      # built around its own centre -> origin = centre of the rug
uvl = bm.loops.layers.uv.new("UVMap")
for f in bm.faces:
    for lp in f.loops:
        v = lp.vert.co
        lp[uvl].uv = ((v.x / M + RUG_W / 2) / RUG_W, 1 - ((-v.y / M) + RUG_L / 2) / RUG_L)   # image top = north edge
rug = finish("RUG_Living", bm, C_FURN, rm)
rug.location = (RUG_CX * M, -RUG_CY * M, 0)
rug["size_cm"] = "240 x 300"

# ---------------------------------------------------------------- bedside cabinet 40 x 50 x 53 cm (white, 2 drawers) between the bed and the window
MAT["cab_white"] = mat("MAT_Bedside_Cabinet_White", (0.95, 0.95, 0.93), 0.4)
MAT["cab_foot"] = mat("MAT_Bedside_Cabinet_Feet_Black", (0.03, 0.03, 0.03), 0.6)


def make_bedside(cx, cy, rot_z):
    bw, bd = bmesh.new(), bmesh.new()
    box(bw, -20, 20, -25, 25, 51.4, 53)                         # top plate 40 x 50 x 1.6
    box(bw, -19.2, 19.2, -24.2, 24.2, 6, 51.4)                  # carcass
    box(bw, -17.7, 17.7, -22.7, 23.2, 2, 6)                     # recessed plinth
    for (z0, z1) in ((7.2, 27.2), (30, 49.3)):                  # drawer fronts, flush
        box(bw, -18.4, 18.4, 24.2, 25.0, z0, z1)
    for (z0, z1) in ((27.2, 30), (49.3, 51.4)):                 # handle rails (finger grip) above each front
        box(bw, -18.4, 18.4, 24.2, 25.5, z0, z1)
    for sx in (-1, 1):
        for sy in (-1, 1):
            box(bd, sx * 15 - 1.6, sx * 15 + 1.6, sy * 20 - 1.6, sy * 20 + 1.6, 0, 2)    # black feet
    for sx in (-1, 1):                                          # shadow gaps between the drawers
        pass
    box(bd, -18.4, 18.4, 24.9, 25.05, 27.0, 27.2)
    box(bd, -18.4, 18.4, 24.9, 25.05, 49.1, 49.3)
    me = bpy.data.meshes.new("BEDSIDE_CABINET")
    tmp = bmesh.new()
    for src, mi in ((bw, 0), (bd, 1)):
        bmesh.ops.recalc_face_normals(src, faces=src.faces[:])
        m2 = bpy.data.meshes.new("t")
        src.to_mesh(m2)
        src.free()
        tmp.from_mesh(m2)
        bpy.data.meshes.remove(m2)
        for f in tmp.faces:
            if f.material_index == 0 and mi == 1 and f.index >= nfaces[0]:
                f.material_index = 1
        if mi == 0:
            nfaces = [len(tmp.faces)]
    tmp.to_mesh(me)
    tmp.free()
    me.materials.append(MAT["cab_white"])
    me.materials.append(MAT["cab_foot"])
    for p_ in me.polygons:
        p_.use_smooth = False
    ob = bpy.data.objects.new("BEDSIDE_CABINET", me)
    C_FURN.objects.link(ob)
    ob.location = (cx * M, -cy * M, 0)
    ob.rotation_euler = (0, 0, rot_z)                           # 0 = drawers face south; pi/2 = face east
    return ob


make_bedside(25, 256, math.pi / 2)                              # against the west wall, beside the bed, drawers facing the room

# ---------------------------------------------------------------- drawer unit 36 x 58 x 70 cm, 5 drawers, black-brown (next to the work desk)
MAT["alex_body"] = mat("MAT_DrawerUnit_BlackBrown", (0.055, 0.050, 0.046), 0.55)
MAT["alex_gap"] = mat("MAT_DrawerUnit_ShadowGap", (0.012, 0.011, 0.010), 0.8)


def make_drawer_unit(cx, cy, rot_z):
    W_, D_, H_ = 36.0, 58.0, 70.0
    bb, bg = bmesh.new(), bmesh.new()
    t = 1.6
    box(bb, -W_ / 2, W_ / 2, -D_ / 2, D_ / 2, H_ - 1.6, H_)                     # top plate
    box(bb, -W_ / 2, -W_ / 2 + t, -D_ / 2, D_ / 2, 1.5, H_ - 1.6)                # side panels
    box(bb, W_ / 2 - t, W_ / 2, -D_ / 2, D_ / 2, 1.5, H_ - 1.6)
    box(bb, -W_ / 2 + t, W_ / 2 - t, -D_ / 2, -D_ / 2 + 1, 1.5, H_ - 1.6)        # back
    box(bb, -W_ / 2 + t, W_ / 2 - t, -D_ / 2 + 1, D_ / 2, 1.5, 3.2)              # bottom
    box(bg, -W_ / 2 + t, W_ / 2 - t, -D_ / 2 + 1, D_ / 2 - 0.6, 3.2, H_ - 1.6)   # dark interior seen in the gaps
    z = 4.5
    for hh in (13, 13, 13, 11.5, 11.5):                                           # drawer fronts, bottom -> top
        box(bb, -W_ / 2 + t + 0.3, W_ / 2 - t - 0.3, D_ / 2 - 1.1, D_ / 2 - 0.5, z, z + hh)
        zt = z + hh                                                               # crescent finger grip cut-out in the top edge
        pts = [(-7.0 * math.cos(math.radians(a)), 0.0, zt - 2.7 * math.sin(math.radians(a))) for a in range(0, 181, 15)]
        f = bg.faces.new([bg.verts.new((px * M, -(D_ / 2 - 0.45) * M, pz * M)) for (px, _, pz) in pts])
        r = bmesh.ops.extrude_face_region(bg, geom=[f])
        vs = [e for e in r["geom"] if isinstance(e, bmesh.types.BMVert)]
        bmesh.ops.translate(bg, verts=vs, vec=(0, 0.5 * M, 0))
        z += hh + 0.4
    for sx in (-1, 1):
        for sy in (-1, 1):
            tmp = bmesh.new()
            bmesh.ops.create_cone(tmp, cap_ends=True, segments=14, radius1=1.3 * M, radius2=1.3 * M, depth=1.5 * M,
                                  matrix=Matrix.Translation((sx * 13.5 * M, -sy * 24.5 * M, 0.75 * M)))
            me_ = bpy.data.meshes.new("t")
            tmp.to_mesh(me_)
            tmp.free()
            bg.from_mesh(me_)
            bpy.data.meshes.remove(me_)
    me = bpy.data.meshes.new("DRAWER_UNIT")
    allbm = bmesh.new()
    n0 = 0
    for k, src in enumerate((bb, bg)):
        bmesh.ops.recalc_face_normals(src, faces=src.faces[:])
        m2 = bpy.data.meshes.new("t")
        src.to_mesh(m2)
        src.free()
        allbm.from_mesh(m2)
        bpy.data.meshes.remove(m2)
        for f2 in allbm.faces:
            if f2.index >= n0:
                f2.material_index = k
        n0 = len(allbm.faces)
    allbm.to_mesh(me)
    allbm.free()
    me.materials.append(MAT["alex_body"])
    me.materials.append(MAT["alex_gap"])
    ob = bpy.data.objects.new("DRAWER_UNIT", me)
    C_FURN.objects.link(ob)
    ob.location = (cx * M, -cy * M, 0)
    ob.rotation_euler = (0, 0, rot_z)                                             # 0 = drawers face south
    return ob


make_drawer_unit(334, 319, 0.0)                                                   # right of the work desk, back to the north wall

# ---------------------------------------------------------------- PC case 46 (deep) x 29 (wide) x 49 (high) cm on the work desk (moves with the desk height)
MAT["pc_black"] = mat("MAT_PCCase_Black_Matte", (0.020, 0.020, 0.022), 0.55)
MAT["pc_mesh"] = mat("MAT_PCCase_Mesh_Grey", (0.11, 0.11, 0.12), 0.6)
MAT["pc_fan"] = mat("MAT_PCCase_Fan_DarkGrey", (0.035, 0.035, 0.04), 0.5)
MAT["pc_blue"] = mat("MAT_PCCase_IO_Accent_Blue", (0.10, 0.20, 0.80), 0.4)
MAT["pc_glass"] = mat("MAT_PCCase_Glass_Smoked", (0.08, 0.08, 0.09), 0.05, glass=True)


def make_pc_case(parent, lx, ly, lz):
    CW, CD, CH = 29.0, 46.0, 49.0                  # width (x), depth (y, front = +y), height (z)
    hx, hy = CW / 2, CD / 2
    F = 1.2                                        # rubber feet
    black, mesh, fan, blue, glass = (bmesh.new() for _ in range(5))
    box(black, -hx, hx, -hy, hy, CH - 0.8, CH)                         # top plate
    box(black, -hx, hx, -hy, hy, F, F + 0.8)                           # bottom plate
    box(black, -hx, hx, -hy, -hy + 0.8, F, CH - 0.8)                   # rear plate
    box(black, hx - 0.8, hx, -hy, hy, F, CH - 0.8)                     # solid right side panel
    for sx in (-1, 1):                                                 # corner posts
        for sy in (-1, 1):
            box(black, sx * (hx - 0.6) - 0.6, sx * (hx - 0.6) + 0.6, sy * (hy - 0.6) - 0.6, sy * (hy - 0.6) + 0.6, F, CH)
    box(black, 8.4, 9.2, -hy + 0.8, hy - 1.5, F + 0.8, CH - 0.8)       # motherboard tray (vertical, right side)
    box(black, -hx + 0.8, hx - 0.8, -hy + 0.8, 8, F + 0.8, 10.5)       # PSU shroud
    box(black, -hx + 0.6, hx - 0.6, hy - 0.8, hy, F, F + 3)            # front bottom bar
    for k in range(7):                                                 # expansion-slot covers on the rear plate
        box(black, 1.5, 8.0, -hy + 0.8, -hy + 1.9, 13.5 + k * 2.15, 13.5 + k * 2.15 + 1.8)
    for k in range(5):                                                 # shroud ventilation slots
        box(mesh, -10 + k * 4.4, -7 + k * 4.4, -hy + 6, 4, 10.5, 10.75)
    for i in range(0, 17):                                             # mesh top: crossing bars
        xx = -11 + i * 1.375
        box(mesh, xx - 0.12, xx + 0.12, -19.5, 15.5, CH, CH + 0.12)
    for j in range(0, 29):
        yy = -19.5 + j * 1.25
        box(mesh, -11, 11, yy - 0.12, yy + 0.12, CH, CH + 0.12)
    for z_ in (10.5, 26.0, 41.5):                                      # three 140 mm front fans (frame + ring + hub)
        box(fan, -7.2, 7.2, hy - 3.7, hy - 1.0, z_ - 7.2, z_ + 7.2)
        disc(fan, 0, hy - 2.4, z_, 6.6, 1.4, 'y', 40)
        disc(fan, 0, hy - 2.0, z_, 2.6, 1.8, 'y', 24)
    disc(fan, -2, -hy + 2.2, CH - 10, 6.0, 1.5, 'y', 36)               # rear exhaust fan (top-left of the rear plate)
    disc(fan, -2, -hy + 1.9, CH - 10, 2.3, 1.8, 'y', 24)
    disc(fan, 11.2, hy - 3.2, CH + 0.1, 0.9, 0.3, 'z', 20)             # power button (top front edge, right)
    for k in range(3):
        box(blue, 5.4 - k * 1.8, 6.6 - k * 1.8, hy - 3.8, hy - 1.8, CH, CH + 0.2)  # I/O ports
    box(glass, -hx, -hx + 0.6, -hy + 0.4, hy - 0.4, F + 0.4, CH - 0.4)       # tempered-glass side panel
    box(glass, -hx + 0.6, hx - 0.8, hy - 0.5, hy, F + 0.4, CH - 0.8)         # tempered-glass front panel
    for sx in (-1, 1):
        for sy in (-1, 1):
            tmp = bmesh.new()
            bmesh.ops.create_cone(tmp, cap_ends=True, segments=14, radius1=1.4 * M, radius2=1.4 * M, depth=F * M,
                                  matrix=Matrix.Translation((sx * 10.5 * M, -sy * 17 * M, F / 2 * M)))
            m_ = bpy.data.meshes.new("t")
            tmp.to_mesh(m_)
            tmp.free()
            black.from_mesh(m_)
            bpy.data.meshes.remove(m_)
    allbm = bmesh.new()
    mats = [MAT["pc_black"], MAT["pc_mesh"], MAT["pc_fan"], MAT["pc_blue"], MAT["pc_glass"]]
    n0 = 0
    for k, src in enumerate((black, mesh, fan, blue, glass)):
        bmesh.ops.recalc_face_normals(src, faces=src.faces[:])
        m2 = bpy.data.meshes.new("t")
        src.to_mesh(m2)
        src.free()
        allbm.from_mesh(m2)
        bpy.data.meshes.remove(m2)
        for f2 in allbm.faces:
            if f2.index >= n0:
                f2.material_index = k
        n0 = len(allbm.faces)
    me = bpy.data.meshes.new("PC_CASE")
    allbm.to_mesh(me)
    allbm.free()
    for m_ in mats:
        me.materials.append(m_)
    ob = bpy.data.objects.new("PC_CASE", me)
    C_FURN.objects.link(ob)
    ob.parent = parent
    ob.location = (lx * M, -ly * M, lz * M)
    return ob


make_pc_case(desk_top, -64, 0, 75)                  # at the far left of the desk top, beside the monitors; rides up/down with the desk

# ---------------------------------------------------------------- dual 27" monitors on one gas-spring arm, keyboard and mouse (all ride up/down with the desk)
MAT["mon_body"] = mat("MAT_Monitor_Bezel_Black", (0.012, 0.012, 0.014), 0.45)
MAT["mon_screen"] = mat("MAT_Monitor_Screen_Off", (0.004, 0.004, 0.006), 0.12)
MAT["arm_black"] = mat("MAT_MonitorArm_Black", (0.035, 0.035, 0.04), 0.4, metal=0.6)
MAT["kb_body"] = mat("MAT_Keyboard_Body", (0.03, 0.03, 0.033), 0.5)
MAT["kb_keys"] = mat("MAT_Keyboard_Keys", (0.10, 0.10, 0.105), 0.55)
MAT["mouse_body"] = mat("MAT_Mouse_Black", (0.03, 0.03, 0.035), 0.4)


def multi_object(name, parts, parent):
    """one object from [(bmesh, material), ...]; geometry is in the parent's local space."""
    allbm = bmesh.new()
    n0 = 0
    for k, (src, _m) in enumerate(parts):
        bmesh.ops.recalc_face_normals(src, faces=src.faces[:])
        m2 = bpy.data.meshes.new("t")
        src.to_mesh(m2)
        src.free()
        allbm.from_mesh(m2)
        bpy.data.meshes.remove(m2)
        for f2 in allbm.faces:
            if f2.index >= n0:
                f2.material_index = k
        n0 = len(allbm.faces)
    me = bpy.data.meshes.new(name)
    allbm.to_mesh(me)
    allbm.free()
    for (_s, m_) in parts:
        me.materials.append(m_)
    ob = bpy.data.objects.new(name, me)
    C_FURN.objects.link(ob)
    ob.parent = parent
    return ob


MON_W, MON_H, MON_BOTTOM = 61.1, 36.4, 86.0           # 27" 16:9 panel; lower edge 11 cm above the desk top
MON_CZ = MON_BOTTOM + MON_H / 2
MON_ANGLE = 160.0                                       # angle between the two screens (each turned 10 deg inward)
POLE_X = -47.0 + MON_W                                   # pole between the two monitors (x = 14.1)
_half = math.radians((180.0 - MON_ANGLE) / 2)
MON_X = (POLE_X - (MON_W / 2) * math.cos(_half), POLE_X + (MON_W / 2) * math.cos(_half))   # inner bezel edges just touch
MON_PY = -17.45                                          # y of the VESA mounting point (= pivot of each monitor)


def make_monitor(name, cx, parent, turn):
    """origin / pivot = the VESA mounting point (centre of the monitor back); turn = rotation about the vertical axis."""
    bez, scr, ves = bmesh.new(), bmesh.new(), bmesh.new()
    Y = lambda v: v - MON_PY
    box(bez, -30.55, 30.55, Y(-16.2), Y(-13.2), -18.2, 18.2)                          # bezel frame
    box(bez, -27, 27, Y(-17.2), Y(-16.2), -14, 14)                                    # back shell
    box(scr, -29.8, 29.8, Y(-13.25), Y(-13.0), -17.0, 17.0)                           # screen (off)
    box(ves, -4.2, 4.2, Y(-17.7), Y(-17.2), -4.2, 4.2)                                # VESA 100 plate
    for sx in (-1, 1):
        for sz in (-1, 1):
            disc(ves, sx * 3.8, Y(-17.9), sz * 3.8, 0.55, 0.5, 'y', 12)
    ob = multi_object(name, [(bez, MAT["mon_body"]), (scr, MAT["mon_screen"]), (ves, MAT["arm_black"])], parent)
    ob.location = (cx * M, -MON_PY * M, MON_CZ * M)
    ob.rotation_euler = (0, 0, turn)
    return ob


def make_monitor_arm(parent):
    a = bmesh.new()
    cx0, py = POLE_X, -26.5
    box(a, cx0 - 6, cx0 + 6, -31.8, -22.6, 75, 76.2)                                  # top clamp plate
    box(a, cx0 - 3, cx0 + 3, -32.2, -30.4, 68.4, 76.2)                                # clamp back bar
    box(a, cx0 - 3, cx0 + 3, -32.2, -24.5, 68.4, 70.2)                                # clamp lower plate (under the desk)
    tube(a, (cx0, py - 1, 70.2), (cx0, py - 1, 63.5), 1.0)                            # clamp screw
    disc(a, cx0, py - 1, 63.2, 2.3, 1.4, 'z', 20)                                     # clamp knob
    tube(a, (cx0, py, 76.2), (cx0, py, 99.5), 2.5)                                    # pole
    disc(a, cx0, py, 99.8, 2.9, 1.2, 'z', 24)
    for side, mx in ((-1, MON_X[0]), (1, MON_X[1])):
        sh = (cx0 + side * 1.2, py, 97.0)
        el = (cx0 + side * 19.0, -23.2, 101.0)
        hd = (mx, MON_PY - 1.55, MON_CZ)
        tube(a, sh, el, 2.0)                                                           # lower arm
        tube(a, (sh[0], sh[1] + 0.8, sh[2] + 3.2), (el[0], el[1] + 0.8, el[2] + 3.4), 0.9)   # gas spring
        disc(a, el[0], el[1], el[2], 2.6, 4.6, 'z', 24)                                # elbow joint
        tube(a, el, hd, 1.8)                                                           # upper arm
        tube(a, (el[0], el[1] - 0.6, el[2] + 2.6), (hd[0], hd[1] - 0.6, hd[2] + 2.8), 0.8)
        disc(a, hd[0], hd[1] + 0.3, hd[2], 2.4, 2.6, 'y', 24)                          # swivel head
        disc(a, hd[0], -17.2, hd[2], 1.6, 0.6, 'y', 16)
    return multi_object("MONITOR_ARM_Dual", [(a, MAT["arm_black"])], parent)


def make_keyboard(parent, cx, cy):
    body, keys = bmesh.new(), bmesh.new()
    box(body, cx - 22, cx + 22, cy - 6.5, cy + 6.5, 75, 76.6)
    box(body, cx - 22, cx + 22, cy - 6.5, cy - 4.5, 76.6, 77.2)                        # raised back edge
    cols = [(cx - 21 + i * 1.8) for i in range(15)] + [(cx + 7.5 + i * 1.8) for i in range(3)] + [(cx + 14.4 + i * 1.8) for i in range(4)]
    for r in range(6):
        yy = cy - 5.2 + r * 1.9
        if r == 5:
            box(keys, cx - 17, cx - 4, yy, yy + 1.6, 76.6, 77.4)                       # space bar
            for x0 in (cx - 21, cx - 19.2, cx - 17.4 - 0.0):
                pass
            for i in range(3):
                box(keys, cx + 7.5 + i * 1.8, cx + 7.5 + i * 1.8 + 1.55, yy, yy + 1.6, 76.6, 77.4)
            for i in range(4):
                box(keys, cx + 14.4 + i * 1.8, cx + 14.4 + i * 1.8 + 1.55, yy, yy + 1.6, 76.6, 77.4)
            for x0 in (cx - 21, cx - 19.2, cx - 17.4 - 2.0 + 0.0, cx - 3.2, cx - 1.4, cx + 0.4, cx + 2.2):
                box(keys, x0, x0 + 1.5, yy, yy + 1.6, 76.6, 77.4)
            continue
        for x0 in cols:
            box(keys, x0, x0 + 1.55, yy, yy + 1.6, 76.6, 77.4)
    return multi_object("KEYBOARD", [(body, MAT["kb_body"]), (keys, MAT["kb_keys"])], parent)


def make_mouse(parent, cx, cy):
    m_ = bmesh.new()
    prism(m_, [(x + cx, y + cy, 75) for (x, y) in rrect(3.2, 5.8, 2.8, 6)], (0, 0, 3.6))
    bmesh.ops.bevel(m_, geom=list(m_.edges), offset=1.2 * M, segments=3, affect='EDGES')
    for f_ in m_.faces:
        f_.smooth = True
    d_ = bmesh.new()
    box(d_, cx - 0.9, cx + 0.9, cy - 4.2, cy - 2.2, 78.4, 79.0)                        # scroll wheel
    box(d_, cx - 0.06, cx + 0.06, cy - 5.5, cy - 0.5, 78.35, 78.62)                    # button split
    return multi_object("MOUSE", [(m_, MAT["mouse_body"]), (d_, MAT["kb_keys"])], parent)


make_monitor("MONITOR_27in_Left", MON_X[0], desk_top, _half)         # turned inward -> 160 deg between the screens
make_monitor("MONITOR_27in_Right", MON_X[1], desk_top, -_half)
make_monitor_arm(desk_top)
make_keyboard(desk_top, 0, 14.5)
make_mouse(desk_top, 33, 14.5)

# ---------------------------------------------------------------- merge each furniture piece into ONE object (click once = whole piece moves)
def merge_group(root, new_name):
    """join all child meshes of `root` (modifiers applied, multi-material) into one object at root's transform."""
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    kids = [c for c in root.children if c.type == 'MESH']
    mats, bm = [], bmesh.new()
    for k in kids:
        ev = k.evaluated_get(dg)
        me = ev.to_mesh()
        me.transform(k.matrix_local)
        tmp = bmesh.new()
        tmp.from_mesh(me)
        ev.to_mesh_clear()
        m = k.data.materials[0] if k.data.materials else None
        if m not in mats:
            mats.append(m)
        for f in tmp.faces:
            f.material_index = mats.index(m)
        me2 = bpy.data.meshes.new("tmp_merge")
        tmp.to_mesh(me2)
        tmp.free()
        bm.from_mesh(me2)
        bpy.data.meshes.remove(me2)
    me = bpy.data.meshes.new(new_name)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(m)
    ob = bpy.data.objects.new(new_name, me)
    C_FURN.objects.link(ob)
    ob.location = root.location
    ob.rotation_euler = root.rotation_euler
    for k in kids:
        bpy.data.objects.remove(k, do_unlink=True)
    bpy.data.objects.remove(root, do_unlink=True)
    return ob


for _root, _nm in [(chair_root, "OFFICE_CHAIR"), (rack_root, "SHOE_RACK"), (tbl_root, "DINING_TABLE")]:
    merge_group(_root, _nm)
for _o in [o for o in bpy.data.objects if o.type == 'EMPTY' and (o.name.startswith(("SOFA_", "ARMCHAIR_", "DINING_CHAIR_")))]:
    merge_group(_o, _o.name.replace("_Main", ""))

# ---------------------------------------------------------------- cameras & lights
def add_cam(name, loc, target, lens=18, ortho=None):
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    if ortho:
        cd.type = 'ORTHO'
        cd.ortho_scale = ortho
    cam = bpy.data.objects.new(name, cd)
    cam.location = loc
    d = Vector(target) - Vector(loc)
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    C_CAM.objects.link(cam)
    return cam


top = add_cam("CAM_Top_Ortho", (5.04, -4.85, 12), (5.04, -4.85, 0), ortho=14)
top.rotation_euler = (0, 0, 0)
cam_ov = add_cam("CAM_Overview_SW", (-3.5, -14.0, 9.5), (5.0, -4.8, 1.0), lens=24)
add_cam("CAM_Interior_Living", (5.2, -0.4, 1.5), (10.0, -4.0, 1.2), lens=16)
add_cam("CAM_Interior_Hall", (6.0, -9.4, 1.5), (5.4, -5.0, 1.3), lens=16)
scn.camera = cam_ov

sd = bpy.data.lights.new("LGT_Sun_Main", 'SUN')
sd.energy = 5.0
sun = bpy.data.objects.new("LGT_Sun_Main", sd)
sun.rotation_euler = (math.radians(55), 0, math.radians(-115))   # afternoon sun from the east-south-east, shining in through the windows
C_CAM.objects.link(sun)

w = scn.world or bpy.data.worlds.new("World")
scn.world = w
w.use_nodes = True
bg = w.node_tree.nodes.get("Background")
if bg:
    bg.inputs[0].default_value = (0.75, 0.8, 0.85, 1)
    bg.inputs[1].default_value = 1.0

# ---------------------------------------------------------------- metadata
scn["HT_area_m2"] = 78.5
scn["HT_ceiling_height_cm"] = H
scn["HT_wall_exterior_cm"] = T_EXT
scn["HT_wall_interior_cm"] = T_INT
scn["HT_window_sill_head_cm"] = "%d / %d (assumed)" % (WIN_SILL, WIN_HEAD)
scn["HT_door_height_cm"] = DOOR_H
scn["HT_units"] = "1 BU = 1 m; plan cm x0.01; plan Y mapped to -Y"

# ceiling hidden in viewport by default (toggle collection 03_Ceiling_Slab)
bpy.context.view_layer.layer_collection.children["01_STRUCTURE"].children["03_Ceiling_Slab"].hide_viewport = True


# ---------------------------------------------------------------- freestanding wardrobe 150 x 60 x 236 (same style as the hall wardrobes) - one group (parent empty)
def make_wardrobe(name, cx, cy_back, rot_z, W=150, D=60, H=236):
    root = bpy.data.objects.new(name, None); root.empty_display_type = 'PLAIN_AXES'; root.empty_display_size = 0.3
    C_FURN.objects.link(root)
    def _box(bm, x0, x1, y0, y1, z0, z1):
        vs = [bm.verts.new((x * M, y * M, z * M)) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
        bmesh.ops.convex_hull(bm, input=vs)
    def _fin(nm, bm, material):
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        me = bpy.data.meshes.new(nm); bm.to_mesh(me); bm.free()
        ob = bpy.data.objects.new(nm, me); ob.data.materials.append(material); C_FURN.objects.link(ob); ob.parent = root
        for pg in ob.data.polygons: pg.use_smooth = False
    b, hw, zt = -D / 2, W / 2, H - 1
    bm = bmesh.new(); _box(bm, b, b + D - 0.6, -hw, hw, 0, 8); _box(bm, b, b + D - 0.6, -hw, hw, zt, H); _fin(name + "_Plinth_TopFiller", bm, MAT["trim"])
    bm = bmesh.new(); _box(bm, b, b + 52.4, -hw, hw, 8, zt); _fin(name + "_Carcass", bm, MAT["ward"])
    n = 3; mod = W / n
    for i in range(n):
        ya, yb = -hw + i * mod + 0.4, -hw + (i + 1) * mod - 0.4
        bm = bmesh.new(); _box(bm, b + 52.4, b + 56.4, ya, yb, 8, zt)
        st, f0, f1 = 6.5, b + 56.4, b + 57.1
        _box(bm, f0, f1, ya, ya + st, 8, zt); _box(bm, f0, f1, yb - st, yb, 8, zt)
        for za, zb in ((8, 16), (71, 77), (122, 128), (178, 184), (zt - 8, zt)): _box(bm, f0, f1, ya + st, yb - st, za, zb)
        _fin("%s_Door_%02d" % (name, i + 1), bm, MAT["ward"])
        hb = bmesh.new(); yh = (yb - 3.5) if i % 2 == 0 else (ya + 3.5)
        _box(hb, b + 58.2, b + 60.0, yh - 0.5, yh + 0.5, 95, 115); _fin("%s_Handle_%02d" % (name, i + 1), hb, MAT["brass"])
    root.location = (cx * M, -(cy_back + D / 2) * M, 0); root.rotation_euler = (0, 0, rot_z)

make_wardrobe("WARDROBE_150x60x236", 110, 290, -math.pi / 2)    # Bedroom 2, back against the north partition

os.makedirs(PROJECT + "/blender", exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=BLEND, relative_remap=True)
print("saved", BLEND)
