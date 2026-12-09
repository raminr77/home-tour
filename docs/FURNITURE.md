# Furniture

Every piece is one selectable object (origin at the centre of its floor footprint), so it can be moved with `G` in Blender.
Exceptions that keep a parent empty because their parts move: `BED_Main` (sliding drawer) and `DESK_Main` (height-adjustable top).

| Object | Size (cm) | Notes |
|---|---|---|
| `BED_Main` | mattress 180 × 200 | white storage bed, sliding drawer (opens in the web app) |
| `BEDSIDE_CABINET` | 40 × 50 × 53 | two drawers, finger-grip rails |
| `DESK_Main` | 160 × 60, height 62–128 | custom property `Desk_Height_cm`; the top, monitors, PC case, keyboard and mouse move with it |
| `PC_CASE` | 29 × 46 × 49 | dual-chamber glass case (empty), parented to the desk top |
| `MONITOR_27in_Left/Right`, `MONITOR_ARM_Dual` | 61.1 × 36.4 each | pivot = VESA mount, 160° between the screens |
| `KEYBOARD`, `MOUSE` | 44 × 13, 6.6 × 11.8 | on the desk |
| `OFFICE_CHAIR` | 52 seat, 70 base, ~124 high | mesh back, 4D arms, headrest |
| `DRAWER_UNIT` | 36 × 58 × 70 | five drawers, black-brown |
| `SOFA` / `ARMCHAIR` | 204 × 89 × 78 / 89 × 89 × 78 | sage-green tufted fabric, birch feet |
| `RUG_Living` | 240 × 300 | textured (`textures/rug_grey.jpg`) |
| `DINING_TABLE` | 230 × 90 × 75 | oak top, ribbed slab legs |
| `DINING_CHAIR_1…6` | 55 × 54 × 79 | beige bouclé, oak-coloured legs |
| `SHOE_RACK` | 79 × 32 × 37 | black wood, steel tubes |
| `WARDROBE_150x60x236` | 150 × 60 × 236 | free-standing, same style as the hall wardrobes (3 shaker doors, brass handles); one group, Bedroom 2 north wall |

Placement lives in `scripts/build_apartment.py` (constants such as `BED_CX`, `TBL_CX`, calls to `make_sofa` …).
