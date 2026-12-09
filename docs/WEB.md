# Web walkthrough

Plain static site: `index.html`, `src/main.js`, `src/style.css`, `vendor/three` (Three.js r170, vendored) and `models/regissorgatan11.glb`.

- **Start position:** on the stairwell landing facing the entrance door. The landing is built in code (`addLanding()`); the flat comes from the GLB.
- **Collisions:** raycasts at three heights against walls, fixtures and door leaves (`COLLIDE_RE` in `main.js`). Furniture is not a collider.
- **Interaction:** a ray from the screen centre finds door leaves (rotate about their hinge), the bed drawer (slides along `slide_local_m`) and the desk (raises by `lift_cm`).
- **Lighting:** hemisphere + ambient light, two shadow-casting directional suns (east-south-east and west-south-west for the balcony), ACES tone mapping. The stairwell has lamp lights only.
- **Debug hook:** `window.__walk` exposes the camera, door map and `setView(yaw, pitch)`.

## Run
`start.bat` or `python -m http.server 8080` inside `web-walkthrough/`. Hosting: GitHub Pages straight from the `main` branch root; the root `index.html` redirects to `web-walkthrough/`. No build step or workflow needed.
