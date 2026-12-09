# Home Tour

An accurate 3D model of a 78.5 m² apartment (Regissörgatan 11, Malmö) and a small web app to **walk through it in the browser**.
The model is generated from a floor plan with a Blender Python script, then exported to glTF and shown with Three.js.

**Live demo:** https://ramiiin.ir/home-tour/web-walkthrough/ (served by GitHub Pages from the `main` branch root; the root `index.html` also redirects there).

## Features
- Walk in through the front door, with arrow keys or WASD, mouse look and a limited mouse-wheel zoom (you can never leave the apartment).
- Open and close every door with a click or `F`, plus the bed drawer and the height-adjustable desk.
- Daylight only: sky light and a warm, shadow-casting sun through the windows. The stairwell outside is lit by lamps.
- Fully furnished with real products: bed, desk with dual monitors, office chair, sofa set, rug, dining table and 6 chairs, shoe rack, cabinets.
- Everything is procedural: dimensions are in code, so changing a number and re-running the script rebuilds the whole flat.

## Quick start
```powershell
cd web-walkthrough
.\start.bat        # starts http://localhost:8080 (needs Python)
```
The page needs an HTTP server (ES modules + loading the `.glb`). Opening `index.html` directly from disk does not work.
On GitHub Pages it is a plain static site; no backend is required and Three.js is vendored (no CDN).

### Phone / tablet
Works on touch devices: left on-screen joystick to walk (push fully to run), drag to look, pinch to zoom, tap a door/drawer/desk to operate it, buttons for menu, back to the entrance and fullscreen. A loading bar shows while the model downloads. Landscape gives the widest view.

### Controls (desktop)
| Input | Action |
|---|---|
| ↑ / ↓ or W / S | Move forward / back |
| ← / → | Turn |
| A / D | Strafe |
| Mouse | Look around |
| Mouse wheel | Zoom (FOV 35–85°) |
| Shift | Walk faster |
| Click or `F` | Open / close the door, drawer or desk you look at |
| R | Return to the entrance |
| Esc | Release the mouse |

Viewer height is 170 cm (eye level 160 cm), ceilings are 245 cm.

## Repository layout
```
blender/            Regissorgatan11_Apartment.blend  - the model (metres)
scripts/
  build_apartment.py   rebuilds the whole model in Blender
  export_web.py        exports web-walkthrough/models/regissorgatan11.glb
textures/           rug_grey.jpg
exports/            Regissorgatan11_Apartment.glb    - standalone glTF export
web-walkthrough/    the web app (index.html, src/, vendor/three, models/, start.bat)
docs/               model, furniture and build documentation
index.html          redirects to web-walkthrough/ (entry point for GitHub Pages)
```

## Rebuilding the model
1. Open `blender/Regissorgatan11_Apartment.blend` in Blender 5.x (the folder must stay `<repo>/blender/`, or set `HOME_TOUR_ROOT`).
2. Run `scripts/build_apartment.py` (Text editor → Run Script). **It wipes and recreates everything, so manual edits in the .blend are lost.**
3. Run `scripts/export_web.py`; it writes the GLB used by the web app (doors are exported closed, the open angle is stored as the custom property `open_delta_rad`).
4. Copy the GLB to `exports/` if you want a standalone file.

More detail: [docs/MODEL.md](docs/MODEL.md), [docs/FURNITURE.md](docs/FURNITURE.md), [docs/WEB.md](docs/WEB.md).

## Assumptions
Taken from the plan: interior 450 + 10 + 548 = 1008 wide, 280 + 10 + 260 bedrooms, 408 + 10 + 222 + 330 = 970 deep, TV wall block 180 × 25 with a 130 × 78 × 25 niche.
Assumed (change at the top of the build script): exterior walls 23 cm, partitions 10 cm, window sill 90 / head 215, door height 206, ceiling 245 (given), balcony 200 × 591, wet-room fixture positions approximate.

## License
MIT, see [LICENSE](LICENSE). Furniture is modelled after commercial products for visualisation only; product designs belong to their makers.
