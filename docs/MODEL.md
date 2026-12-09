# Model

Units: metres in Blender (1 BU = 1 m). Plan coordinates in the script are centimetres, X east, Y south, origin at the interior north-west corner of Bedroom 1 (Blender Y = −plan y).

## Collections
`00_REFERENCE`, `01_STRUCTURE` (walls, floors, ceiling slab [hidden in viewport], balcony), `02_OPENINGS` (windows, doors), `03_TRIM` (baseboards, casings, sills),
`04_FIXED_INSTALLATIONS` (radiators, wardrobes, kitchen, sanitary, TV wall, electrical), `05_ANNOTATION`, `06_CAMERAS_LIGHTS`, `07_Furniture`.

## Naming
`WALL_`, `FLOOR_`, `SLAB_`, `CEIL_`, `BALC_`, `WIN_`, `DOOR_`, `TRIM_`, `RAD_`, `FIX_`, `STR_`, `ROOM_`, `CAM_`, `LGT_`, `REF_`, `MAT_`; furniture is named by piece (`SOFA`, `DINING_TABLE`, `PC_CASE` …).

## Contents
- Enclosed, glazed balcony with frosted lower glass; hall wardrobes (4 modules) and a walnut shelf unit; entrance electrical cabinet.
- Kitchen: double-door fridge tower, oven tower, hob and hood, stone-tile splash back, upper cabinets.
- Two wet rooms: pre-wall with stone ledge, round LED mirrors, wall-hung toilets, washbasins on walnut vanities, glass shower with rain head, towel dryer, inspection hatch.
- Panel radiators, switches and sockets (`ELEC_`). The living-room doorway has a frame but no door leaf. Doors fit their frames with 0.4 cm clearance.
- Dimensions: ceiling 245 cm, door height 206 cm.

## Doors
Door leaves are named `DOOR_<id>_Leaf<n>`, hinged at their own origin. The exporter stores `closed_angle_rad` → `open_delta_rad`; the web app rotates each leaf by that delta.
