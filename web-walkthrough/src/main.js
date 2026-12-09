import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';

/* ---------------------------------------------------------------- setup */
const canvas = document.getElementById('view');
const overlay = document.getElementById('overlay');
const statusEl = document.getElementById('status');
const loadingEl = document.getElementById('loading');
const barFill = document.getElementById('bar-fill');
const startBtn = document.getElementById('start');
const hintEl = document.getElementById('hint');

const IS_TOUCH = window.matchMedia('(pointer: coarse)').matches || (navigator.maxTouchPoints > 0 && !window.matchMedia('(pointer: fine)').matches);
if (IS_TOUCH) document.body.classList.add('is-touch');

const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' });
renderer.setPixelRatio(IS_TOUCH ? Math.min(window.devicePixelRatio, 1.5) : Math.min(Math.max(window.devicePixelRatio, 1.5), 2));   // phones: lighter, desktop: supersampled
renderer.shadowMap.autoUpdate = false;            // the scene is static except for doors / drawer / desk: re-render shadows only when something moves
renderer.shadowMap.needsUpdate = true;
renderer.setSize(window.innerWidth, window.innerHeight);

const scene = new THREE.Scene();
scene.background = new THREE.Color(0x9cc7ee);   // daylight sky
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.05;
renderer.outputColorSpace = THREE.SRGBColorSpace;

const camera = new THREE.PerspectiveCamera(68, window.innerWidth / window.innerHeight, 0.05, 80);
camera.rotation.order = 'YXZ';

// daylight only (no lamps): soft sky light + a warm sun that shines in through the windows and casts shadows
scene.add(new THREE.HemisphereLight(0xdcecff, 0xb9ada0, 0.95));
scene.add(new THREE.AmbientLight(0xffffff, 0.25));
const sun = new THREE.DirectionalLight(0xfff0d2, 3.6);
sun.position.set(5.0 + 17, 14, 5.0 + 9);          // from the east-south-east, ~35 deg above the horizon
sun.target.position.set(5.0, 0, 5.0);
sun.castShadow = true;
const SM_MAX = renderer.capabilities.maxTextureSize;
sun.shadow.mapSize.set(Math.min(IS_TOUCH ? 2048 : 8192, SM_MAX), Math.min(IS_TOUCH ? 2048 : 8192, SM_MAX));
const sc = sun.shadow.camera; sc.left = -13; sc.right = 13; sc.top = 13; sc.bottom = -13; sc.near = 1; sc.far = 60;
sun.shadow.bias = -0.0004; sun.shadow.normalBias = 0.02;
scene.add(sun); scene.add(sun.target);
// second, softer daylight from the west-south-west so the glazed balcony is in natural daylight too
const sun2 = new THREE.DirectionalLight(0xfff6e6, 2.2);
sun2.position.set(-12, 12, 14); sun2.target.position.set(-1.5, 0, 3.0);
sun2.castShadow = true; sun2.shadow.mapSize.set(Math.min(IS_TOUCH ? 1024 : 4096, SM_MAX), Math.min(IS_TOUCH ? 1024 : 4096, SM_MAX));
const sc2 = sun2.shadow.camera; sc2.left = -14; sc2.right = 14; sc2.top = 14; sc2.bottom = -14; sc2.near = 1; sc2.far = 60;
sun2.shadow.bias = -0.0004; sun2.shadow.normalBias = 0.02;
scene.add(sun2); scene.add(sun2.target);

/* ---------------------------------------------------------------- constants */
// model coordinates: x = east (m), z = plan "down" (south) (m), y = up. Entrance door in the south wall.
const EYE = 1.60;   // viewer 170 cm tall -> eyes at ~160 cm
const RADIUS = 0.27;
const START = { pos: new THREE.Vector3(5.7, EYE, 11.6), yaw: 0 };   // on the landing, facing the entrance door (north)
const WALK = 1.7, RUN = 3.2;

const colliders = [];            // meshes the player cannot walk through
const doors = new Map();         // id -> { leaves: [{node, closedQ, openQ, t, target}], meshes: [] }
const doorMeshes = [];           // meshes used to detect "looking at a door"

/* ---------------------------------------------------------------- materials (plain & simple) */
function simplify(mesh) {
  const old = mesh.material;
  const n = (old.name || '').toLowerCase();
  const color = old.color ? old.color.clone() : new THREE.Color(0xcccccc);
  let m;
  if (old.map) {
    old.map.colorSpace = THREE.SRGBColorSpace; old.map.anisotropy = 8;
    m = new THREE.MeshStandardMaterial({ map: old.map, roughness: 1, metalness: 0 });   // textured rug
  } else if (n.includes('led_ring')) {
    m = new THREE.MeshStandardMaterial({ color: 0xf2efe6, roughness: 0.5 });   // lights are off in daylight
  } else if (n.includes('glass_clear')) {
    m = new THREE.MeshStandardMaterial({ color: 0xcfe6f5, roughness: 0.1, transparent: true, opacity: 0.22, depthWrite: false });
  } else if (n.includes('frosted')) {
    m = new THREE.MeshStandardMaterial({ color: 0xf2f4f4, roughness: 0.6, transparent: true, opacity: 0.62, depthWrite: false });
  } else if (n.includes('smoked')) {
    m = new THREE.MeshStandardMaterial({ color: 0x3a3c40, roughness: 0.1, transparent: true, opacity: 0.55, depthWrite: false });
  } else if (n.includes('mirror')) {
    m = new THREE.MeshStandardMaterial({ color: 0xdfe6ea, roughness: 0.08, metalness: 0.0 });
  } else {
    m = new THREE.MeshStandardMaterial({ color, roughness: 0.85, metalness: 0 });
  }
  m.name = old.name;
  const glassy = /glass|frosted|smoked|mirror/.test(n);
  mesh.castShadow = !glassy; mesh.receiveShadow = true;
  old.dispose();
  mesh.material = m;
}

/* ---------------------------------------------------------------- outside landing (simple stair-landing) */
function speckle(base, dots, n, size) {
  const c = document.createElement('canvas'); c.width = c.height = 256;
  const g = c.getContext('2d'); g.fillStyle = base; g.fillRect(0, 0, 256, 256);
  for (let i = 0; i < n; i++) {
    g.fillStyle = dots[i % dots.length];
    g.fillRect(Math.random() * 256, Math.random() * 256, size * (0.5 + Math.random()), size * (0.5 + Math.random()));
  }
  const t = new THREE.CanvasTexture(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.colorSpace = THREE.SRGBColorSpace;
  return t;
}
function addLanding() {
  // stair-landing outside the entrance door (photo 40): speckled blue-grey walls with light stripes,
  // terrazzo floor, yellow ceiling with a dark acoustic panel, round column, glass street door, lift door, wall lamp
  const X0 = 3.4, X1 = 8.0, Z0 = 9.93, Z1 = 13.55, W = X1 - X0, D = Z1 - Z0, CX = (X0 + X1) / 2, CZ = (Z0 + Z1) / 2, HH = 2.45;
  const std = (o) => new THREE.MeshStandardMaterial(Object.assign({ roughness: 0.9 }, o));
  const tFloor = speckle('#cfcdc6', ['#3b3d42', '#8a8a86', '#e8e6df', '#55575c'], 900, 3); tFloor.repeat.set(4, 4);
  const tWall = speckle('#8e9ba9', ['#6c7886', '#b7c1cb', '#4d5560'], 500, 2); tWall.repeat.set(3, 2);
  const tUp = speckle('#a4aab0', ['#808890', '#c9ced3', '#5d6269'], 500, 2); tUp.repeat.set(3, 2);
  const mFloor = std({ map: tFloor }), mWall = std({ map: tWall }), mUp = std({ map: tUp });
  const mStripe = std({ color: 0xc9d0d6 }), mSkirt = std({ color: 0x6f757c });
  const mCeil = std({ color: 0xd9c98f }), mPanel = std({ color: 0x3c424d });
  const mSteel = new THREE.MeshStandardMaterial({ color: 0xb4b8bc, metalness: 0.6, roughness: 0.4 });
  const walls = [];
  const box = (w, h, d, x, y, z, m, solid) => {
    const mesh = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), m);
    mesh.position.set(x, y, z); mesh.name = 'LANDING_Part'; mesh.castShadow = true; mesh.receiveShadow = true; scene.add(mesh);   // closed landing: sun stays out
    if (solid) { walls.push(mesh); colliders.push(mesh); }
    return mesh;
  };
  box(W, 0.25, D, CX, -0.145, CZ, mFloor);                              // terrazzo floor
  box(W, 0.12, D + 0.1, CX, HH + 0.06, CZ, mCeil);                      // ceiling
  box(1.7, 0.03, 1.1, CX + 0.2, HH - 0.01, CZ - 0.3, mPanel);           // dark acoustic panel
  // side & back walls: lower speckled band, two light stripes, upper lighter band
  const sides = [
    { w: 0.15, d: D, x: X0 - 0.075, z: CZ, rot: false },
    { w: 0.15, d: D, x: X1 + 0.075, z: CZ, rot: false },
    { w: W + 0.3, d: 0.15, x: CX, z: Z1 + 0.075, rot: true },
  ];
  for (const s of sides) {
    box(s.w, 1.35, s.d, s.x, 0.675, s.z, mWall, true);
    box(s.w + 0.01, 0.05, s.d + (s.rot ? 0 : 0.01), s.x, 1.40, s.z, mStripe);
    box(s.w + 0.01, 0.03, s.d + (s.rot ? 0 : 0.01), s.x, 1.50, s.z, mStripe);
    box(s.w, HH - 1.35, s.d, s.x, 1.35 + (HH - 1.35) / 2, s.z, mUp, true);
    box(s.w + (s.rot ? 0 : 0.02), 0.1, s.d + (s.rot ? 0 : 0), s.x, 0.05, s.z, mSkirt);
  }
  // entrance-wall facade seen from the landing (z > Z0): grey-blue panels left/right of the door
  for (const [fx0, fx1] of [[X0, 5.18], [6.22, X1]]) {
    const fw = fx1 - fx0, fcx = (fx0 + fx1) / 2, fz = Z0 + 0.012;
    box(fw, 1.35, 0.02, fcx, 0.675, fz, mWall); box(fw, HH - 1.35, 0.02, fcx, 1.35 + (HH - 1.35) / 2, fz, mUp);
    box(fw, 0.05, 0.03, fcx, 1.40, fz + 0.005, mStripe); box(fw, 0.03, 0.03, fcx, 1.50, fz + 0.005, mStripe);
  }
  box(1.04, 0.5, 0.02, 5.7, 2.2 + 0.1, Z0 + 0.012, mUp);   // over-door panel
  // round column left of the flat door, with a steel plate
  const col = new THREE.Mesh(new THREE.CylinderGeometry(0.34, 0.34, HH, 32), mUp);
  col.position.set(4.7, HH / 2, Z0 + 0.38); scene.add(col); colliders.push(col);
  const plate = new THREE.Mesh(new THREE.CylinderGeometry(0.11, 0.11, 0.06, 24), mSteel);
  plate.rotation.x = Math.PI / 2; plate.position.set(4.7, 1.2, Z0 + 0.74); scene.add(plate);
  // glass street door in the west wall (aluminium frame, glass, bar handle, closer on top)
  box(0.08, 2.15, 1.15, X0 + 0.04, 1.075, 12.6, mSteel);
  const gl = box(0.04, 1.85, 0.9, X0 + 0.06, 1.2, 12.6, new THREE.MeshStandardMaterial({ color: 0x9fb6c4, transparent: true, opacity: 0.45, roughness: 0.1, depthWrite: false }));
  box(0.07, 0.04, 0.55, X0 + 0.12, 1.1, 12.95, mSteel);
  box(0.12, 0.12, 0.6, X0 + 0.08, 2.28, 12.6, mPanel);
  // lift door in the east wall (brushed steel, two leaves)
  box(0.06, 2.1, 1.0, X1 - 0.03, 1.05, 11.2, mSteel); box(0.07, 2.1, 0.01, X1 - 0.035, 1.05, 11.2, mPanel);
  // wall lamp (warm round) near the column
  const lamp = new THREE.Mesh(new THREE.CircleGeometry(0.17, 32), new THREE.MeshStandardMaterial({ color: 0xe8e4da, roughness: 0.6 }));
  lamp.position.set(X0 + 0.01, 2.0, 11.2); lamp.rotation.y = Math.PI / 2; scene.add(lamp);
  // ceiling lamps: the stairwell is lit by lamp light only (no sun gets in)
  for (const lz of [10.9, 12.7]) {
    const fix = new THREE.Mesh(new THREE.CylinderGeometry(0.18, 0.18, 0.05, 24), new THREE.MeshBasicMaterial({ color: 0xfff0c8 }));
    fix.position.set(CX, HH - 0.03, lz); scene.add(fix);
    const lamp2 = new THREE.PointLight(0xffe2ad, 3.2, 6.5, 1.6); lamp2.position.set(CX, HH - 0.25, lz); scene.add(lamp2);
  }
  // stair rail on the east side
  box(0.04, 0.04, 1.2, X1 - 0.12, 0.95, 12.8, mPanel);
}
addLanding();

/* ---------------------------------------------------------------- load the model */
const COLLIDE_RE = /^(WALL_|STR_|RAD_|WIN_|BALC_(Parapet|Glazing|Wall)|FIX_(?!.*(Mirror|Vent|Buttons|Plate|Drain|Hatch|Breakers|Knobs|Handle|Tap|Fluting|ElectricalCabinet_Door))|DOOR_.*_(Leaf\d|Frame)$)/;

new GLTFLoader().load('models/regissorgatan11.glb', (gltf) => {
  const root = gltf.scene;
  scene.add(root);
  root.updateMatrixWorld(true);

  root.traverse((o) => {
    if (!o.isMesh) return;
    simplify(o);
    if (/^DOOR_Entrance_Leaf1$/.test(o.name)) o.material.color.set(0x8a4a22);   // mahogany front door as in the photo
    o.frustumCulled = true;
    if (COLLIDE_RE.test(o.name)) {
      o.material.side = THREE.DoubleSide;            // raycasts must also hit from behind
      colliders.push(o);
    }
  });

  // doors: every node DOOR_<id>_Leaf<n> is a leaf hinged at its own origin
  const leafRe = /^DOOR_(.+)_Leaf(\d+)$/;
  root.traverse((o) => {
    const m = leafRe.exec(o.name);
    if (!m || o.isMesh === undefined) return;
    if (o.parent && leafRe.test(o.parent.name)) return;          // glass / handle children are named ..._Glass etc., skipped by regex
    const id = m[1];
    const delta = (o.userData && typeof o.userData.open_delta_rad === 'number') ? o.userData.open_delta_rad : Math.PI / 2;
    const closedQ = o.quaternion.clone();
    const openQ = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), delta).multiply(closedQ);
    if (!doors.has(id)) doors.set(id, { leaves: [], label: id.replace(/_/g, ' ') });
    doors.get(id).leaves.push({ node: o, closedQ, openQ, t: 0, target: 0 });
    o.traverse((c) => { if (c.isMesh) { c.userData.doorId = id; doorMeshes.push(c); } });
  });

  // sliding / lifting furniture: bed drawer (click the drawer front) and the height-adjustable desk (click the desk)
  const addSlider = (id, node, vec, what, acts) => {
    const closedPos = node.position.clone();
    doors.set(id, { leaves: [{ node, slide: true, closedPos, openPos: closedPos.clone().add(vec), t: 0, target: 0 }], what, acts });
    node.traverse((c) => { if (c.isMesh) { c.userData.doorId = id; doorMeshes.push(c); } });
  };
  const drawer = root.getObjectByName('BED_Drawer_Sliding');
  if (drawer) { const v = drawer.userData.slide_local_m || [-0.6, 0, 0]; addSlider('Bed_Drawer', drawer, new THREE.Vector3(...v), 'drawer', ['Open', 'Close']); }
  const deskTop = root.getObjectByName('DESK_Top_Assembly');
  if (deskTop) {
    addSlider('Desk', deskTop, new THREE.Vector3(0, (deskTop.userData.lift_cm || 43) / 100, 0), 'desk', ['Raise', 'Lower']);
    root.traverse((c) => { if (c.isMesh && c.name.startsWith('DESK_') && !c.userData.doorId) { c.userData.doorId = 'Desk'; doorMeshes.push(c); } });
  }

  statusEl.textContent = `Ready - ${[...doors.values()].filter(d => !d.what).length} doors, the bed drawer and the desk can be operated`;
  loadingEl.classList.add('done');
  startBtn.textContent = 'Start';
  startBtn.disabled = false;
  renderer.shadowMap.needsUpdate = true;
  resetPlayer();
}, (e) => {
  if (e.lengthComputable && e.total) {
    const pct = Math.min(99, Math.round(e.loaded / e.total * 100));
    barFill.classList.remove('indeterminate'); barFill.style.width = pct + '%';
    statusEl.textContent = `Loading the 3D model… ${pct}% - please wait`;
  }
}, (err) => {
  statusEl.textContent = 'Failed to load the model. Open the page through a web server (start.bat) or reload.';
  barFill.classList.remove('indeterminate'); barFill.style.width = '100%'; barFill.style.background = '#d9534f';
  startBtn.textContent = 'Reload'; startBtn.disabled = false; startBtn.onclick = () => location.reload();
  console.error(err);
});

/* ---------------------------------------------------------------- player + input */
let yaw = START.yaw, pitch = 0;
const keys = new Set();
let locked = false;

function resetPlayer() {
  camera.position.copy(START.pos);
  yaw = START.yaw; pitch = 0;
}

const touchUI = document.getElementById('touch');
function beginPlay() {
  if (startBtn.disabled || startBtn.textContent === 'Reload') return;
  if (IS_TOUCH) {
    locked = true;
    overlay.classList.add('off');
    touchUI.classList.remove('hidden');
    if (document.documentElement.requestFullscreen && !document.fullscreenElement) {
      document.documentElement.requestFullscreen({ navigationUI: 'hide' }).then(() => screen.orientation?.lock?.('landscape').catch(() => {})).catch(() => {});
    }
  } else canvas.requestPointerLock();
}
startBtn.addEventListener('click', beginPlay);
overlay.addEventListener('click', (e) => { if (e.target === overlay && !startBtn.disabled) beginPlay(); });
document.addEventListener('pointerlockchange', () => {
  if (IS_TOUCH) return;
  locked = document.pointerLockElement === canvas;
  overlay.classList.toggle('off', locked);
  if (!locked) keys.clear();
});
document.addEventListener('mousemove', (e) => {
  if (!locked) return;
  yaw -= e.movementX * 0.0022;
  pitch -= e.movementY * 0.0022;
  pitch = Math.max(-1.45, Math.min(1.45, pitch));
});
document.addEventListener('keydown', (e) => {
  if (e.repeat) return;
  const k = e.code;
  keys.add(k);
  if (k === 'KeyF') toggleLookedDoor();
  if (k === 'KeyR' && locked) resetPlayer();
  if (['ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight', 'Space'].includes(k)) e.preventDefault();
});
document.addEventListener('keyup', (e) => keys.delete(e.code));
canvas.addEventListener('mousedown', (e) => { if (locked && e.button === 0) toggleLookedDoor(); });
const FOV_MIN = 35, FOV_MAX = 85;   // zoom limits (camera never moves, so the view cannot leave the house)
let zoomFov = 68;
function applyFov() {
  const a = window.innerWidth / window.innerHeight;
  // portrait phones: widen the vertical FOV so the horizontal view does not become a tunnel
  camera.fov = a >= 1.3 ? zoomFov : Math.min(100, THREE.MathUtils.radToDeg(2 * Math.atan(Math.tan(THREE.MathUtils.degToRad(zoomFov) / 2) * 1.3 / a)));
  camera.aspect = a;
  camera.updateProjectionMatrix();
}
canvas.addEventListener('wheel', (e) => {
  e.preventDefault();
  zoomFov = Math.min(FOV_MAX, Math.max(FOV_MIN, zoomFov + Math.sign(e.deltaY) * 4));
  applyFov();
}, { passive: false });
window.addEventListener('resize', () => {
  applyFov();
  renderer.setSize(window.innerWidth, window.innerHeight);
});
applyFov();

/* ---------------------------------------------------------------- touch controls */
const joy = { x: 0, y: 0, id: null };
if (IS_TOUCH) {
  const joyEl = document.getElementById('joy'), knob = document.getElementById('knob');
  const R = () => joyEl.clientWidth / 2;
  const setKnob = (dx, dy) => { knob.style.transform = `translate(${dx}px, ${dy}px)`; };
  const joyMove = (e) => {
    const r = joyEl.getBoundingClientRect();
    let dx = e.clientX - (r.left + r.width / 2), dy = e.clientY - (r.top + r.height / 2);
    const max = R() * 0.8, len = Math.hypot(dx, dy);
    if (len > max) { dx *= max / len; dy *= max / len; }
    joy.x = dx / max; joy.y = dy / max; setKnob(dx, dy);
  };
  joyEl.addEventListener('pointerdown', (e) => { joy.id = e.pointerId; joyEl.setPointerCapture(e.pointerId); joyMove(e); e.preventDefault(); });
  joyEl.addEventListener('pointermove', (e) => { if (e.pointerId === joy.id) joyMove(e); });
  const joyEnd = (e) => { if (e.pointerId !== joy.id) return; joy.id = null; joy.x = joy.y = 0; setKnob(0, 0); };
  joyEl.addEventListener('pointerup', joyEnd); joyEl.addEventListener('pointercancel', joyEnd);

  // one finger drags to look around (a short tap opens/closes what is under it); two fingers pinch to zoom
  const pts = new Map(); let tapStart = null, pinch0 = 0, zoom0 = 68;
  canvas.addEventListener('pointerdown', (e) => {
    if (!locked) return;
    canvas.setPointerCapture(e.pointerId);
    pts.set(e.pointerId, { x: e.clientX, y: e.clientY });
    if (pts.size === 1) tapStart = { id: e.pointerId, x: e.clientX, y: e.clientY, t: performance.now(), moved: false };
    else { tapStart = null; const [a, b] = [...pts.values()]; pinch0 = Math.hypot(a.x - b.x, a.y - b.y); zoom0 = zoomFov; }
  });
  canvas.addEventListener('pointermove', (e) => {
    const p = pts.get(e.pointerId); if (!p) return;
    const dx = e.clientX - p.x, dy = e.clientY - p.y;
    p.x = e.clientX; p.y = e.clientY;
    if (pts.size >= 2) {
      const [a, b] = [...pts.values()];
      const d = Math.hypot(a.x - b.x, a.y - b.y);
      if (pinch0 > 0) { zoomFov = Math.min(FOV_MAX, Math.max(FOV_MIN, zoom0 * pinch0 / d)); applyFov(); }
      return;
    }
    if (tapStart && Math.hypot(e.clientX - tapStart.x, e.clientY - tapStart.y) > 10) tapStart.moved = true;
    const k = 0.0042 * (camera.fov / 68);
    yaw -= dx * k; pitch = Math.max(-1.45, Math.min(1.45, pitch - dy * k));
  });
  const up = (e) => {
    if (tapStart && tapStart.id === e.pointerId && !tapStart.moved && performance.now() - tapStart.t < 350) toggleDoorAt(e.clientX, e.clientY);
    pts.delete(e.pointerId); if (pts.size < 2) pinch0 = 0; if (!pts.size) tapStart = null;
  };
  canvas.addEventListener('pointerup', up); canvas.addEventListener('pointercancel', up);

  document.getElementById('btn-reset').addEventListener('click', resetPlayer);
  document.getElementById('btn-menu').addEventListener('click', () => { locked = false; joy.x = joy.y = 0; setKnob(0, 0); overlay.classList.remove('off'); touchUI.classList.add('hidden'); });
  document.getElementById('btn-fs').addEventListener('click', () => {
    if (document.fullscreenElement) document.exitFullscreen?.(); else document.documentElement.requestFullscreen?.({ navigationUI: 'hide' }).catch(() => {});
  });
  const fsBtn = document.getElementById('btn-fs');
  if (!document.documentElement.requestFullscreen) fsBtn.classList.add('hidden');   // e.g. iPhone Safari
  document.addEventListener('contextmenu', (e) => e.preventDefault());
}

/* ---------------------------------------------------------------- collisions */
const ray = new THREE.Raycaster();
const HEIGHTS = IS_TOUCH ? [0.4, 1.2] : [0.3, 0.9, 1.5];     // fewer rays on phones
const OFFSETS = IS_TOUCH ? [-0.15, 0.15] : [-0.17, 0, 0.17];
const _dir = new THREE.Vector3(), _side = new THREE.Vector3(), _o = new THREE.Vector3();

function blocked(pos, dx, dz) {
  const len = Math.hypot(dx, dz);
  if (len < 1e-6) return false;
  _dir.set(dx / len, 0, dz / len);
  _side.set(-_dir.z, 0, _dir.x);
  ray.near = 0; ray.far = RADIUS + len;
  for (const h of HEIGHTS) {
    for (const off of OFFSETS) {
      _o.set(pos.x + _side.x * off, h, pos.z + _side.z * off);
      ray.set(_o, _dir);
      const hit = ray.intersectObjects(colliders, false);
      if (hit.length && hit[0].distance < RADIUS + len) return true;
    }
  }
  return false;
}

/* ---------------------------------------------------------------- doors */
const center = new THREE.Vector2(0, 0);
const _tap = new THREE.Vector2();
function lookedDoor(ndc = center) {
  ray.setFromCamera(ndc, camera);
  ray.near = 0; ray.far = 2.6;
  const hits = ray.intersectObjects(doorMeshes, false);
  if (!hits.length) return null;
  // a wall in front of the door blocks the interaction
  const wallHit = ray.intersectObjects(colliders.filter(c => !c.name.startsWith('DOOR_')), false);
  if (wallHit.length && wallHit[0].distance < hits[0].distance - 0.02) return null;
  return hits[0].object.userData.doorId;
}
function toggleDoorAt(px, py) {
  if (!locked) return;
  _tap.set((px / window.innerWidth) * 2 - 1, -(py / window.innerHeight) * 2 + 1);
  toggleLookedDoor(lookedDoor(_tap));
}
function toggleLookedDoor(forcedId) {
  if (!locked) return;
  const id = forcedId !== undefined ? forcedId : lookedDoor();
  if (!id) return;
  const d = doors.get(id);
  const open = d.leaves[0].target === 0;
  d.leaves.forEach(l => { l.target = open ? 1 : 0; });
}
const ease = (t) => t * t * (3 - 2 * t);
function updateDoors(dt) {
  for (const d of doors.values()) {
    for (const l of d.leaves) {
      if (l.t === l.target) continue;
      const step = dt / 0.9;
      l.t = l.target > l.t ? Math.min(l.target, l.t + step) : Math.max(l.target, l.t - step);
      if (l.slide) l.node.position.lerpVectors(l.closedPos, l.openPos, ease(l.t));
      else l.node.quaternion.slerpQuaternions(l.closedQ, l.openQ, ease(l.t));
      l.node.updateMatrixWorld(true);
      renderer.shadowMap.needsUpdate = true;
    }
  }
}

/* ---------------------------------------------------------------- loop */
const clock = new THREE.Clock();
function frame() {
  const dt = Math.min(clock.getDelta(), 0.05);

  if (locked) {
    const fwd = (keys.has('KeyW') || keys.has('ArrowUp') ? 1 : 0) - (keys.has('KeyS') || keys.has('ArrowDown') ? 1 : 0) - joy.y;
    const str = (keys.has('KeyD') ? 1 : 0) - (keys.has('KeyA') ? 1 : 0) + joy.x;
    yaw += ((keys.has('ArrowLeft') ? 1 : 0) - (keys.has('ArrowRight') ? 1 : 0)) * 1.8 * dt;
    if (Math.abs(fwd) > 0.05 || Math.abs(str) > 0.05) {
      const mag = Math.min(1, Math.hypot(fwd, str));
      const fast = keys.has('ShiftLeft') || keys.has('ShiftRight') || (joy.id !== null && Math.hypot(joy.x, joy.y) > 0.93);
      const speed = (fast ? RUN : WALK) * dt * mag;
      const sin = Math.sin(yaw), cos = Math.cos(yaw);
      // forward = (-sin, -cos); right = (cos, -sin)
      let mx = (-sin * fwd + cos * str), mz = (-cos * fwd - sin * str);
      const l = Math.hypot(mx, mz); mx = mx / l * speed; mz = mz / l * speed;
      if (!blocked(camera.position, mx, 0)) camera.position.x += mx;
      if (!blocked(camera.position, 0, mz)) camera.position.z += mz;
    }
  }

  updateDoors(dt);
  camera.rotation.set(pitch, yaw, 0);

  if (locked) {
    const id = lookedDoor();
    if (id) {
      const open = doors.get(id).leaves[0].target === 1;
      const dd = doors.get(id);
      hintEl.innerHTML = `${IS_TOUCH ? 'Tap' : '<kbd>F</kbd> / Click'}: ${dd.acts ? dd.acts[open ? 1 : 0] : (open ? 'Close' : 'Open')} ${dd.what || 'door'}`;
      hintEl.classList.remove('hidden');
    } else hintEl.classList.add('hidden');
  } else hintEl.classList.add('hidden');

  renderer.render(scene, camera);
  requestAnimationFrame(frame);
}
resetPlayer();
frame();

// small debug hook for tests
window.__walk = { setView: (y, p) => { yaw = y; pitch = p; }, camera, doors, colliders, get locked() { return locked; }, toggle: (id) => { const d = doors.get(id); if (d) d.leaves.forEach(l => { l.target = l.target ? 0 : 1; }); } };
