// Witherstorm live viewer.
// Loads the generated model JSON + textures, builds it in three.js, and plays the same
// "wave" animations the game uses. Reloads by itself when the dev server says files changed.
import * as THREE from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";

// Must match RENDER_SCALE in WitherStormRenderer.java so sizes here match the game.
const RENDER_SCALE = 2.0;
const S = RENDER_SCALE / 16; // model units -> blocks

const $ = (id) => document.getElementById(id);

// --- scene --------------------------------------------------------------------------
const renderer = new THREE.WebGLRenderer({ antialias: true });
renderer.setPixelRatio(window.devicePixelRatio);
renderer.setSize(innerWidth, innerHeight);
renderer.outputColorSpace = THREE.SRGBColorSpace;
document.body.appendChild(renderer.domElement);

const scene = new THREE.Scene();
scene.background = new THREE.Color(0x182030);
const camera = new THREE.PerspectiveCamera(50, innerWidth / innerHeight, 0.1, 1000);
camera.position.set(0, 9, 34);
const controls = new OrbitControls(camera, renderer.domElement);
controls.target.set(0, 9, 0);
controls.update();

scene.add(new THREE.AmbientLight(0xffffff, 1.4));
const sun = new THREE.DirectionalLight(0xffffff, 1.6);
sun.position.set(10, 20, 15);
scene.add(sun);

const grid = new THREE.GridHelper(40, 40, 0x3a4a66, 0x26324a); // 1 cell = 1 block
scene.add(grid);

// Model space is Y-down and faces -Z (like Minecraft). Flipping Y and Z turns it right way up,
// facing the camera. Model y=24 is the entity's feet, so lift it so the feet sit on the grid.
const world = new THREE.Group();
world.scale.set(S, -S, -S);
world.position.y = 24 * S;
scene.add(world);

// --- loading ------------------------------------------------------------------------
const texLoader = new THREE.TextureLoader();
function loadTexture(url) {
  return new Promise((resolve, reject) => texLoader.load(url, (t) => {
    t.magFilter = THREE.NearestFilter;
    t.minFilter = THREE.NearestFilter;
    t.colorSpace = THREE.SRGBColorSpace;
    t.generateMipmaps = false;
    resolve(t);
  }, undefined, reject));
}

let model = null; // { data, root, parts: Map(name -> {obj, pivot, rotation}), waves }

async function load() {
  const v = Date.now(); // cache-buster so we always get the newest files
  const [data, base, glow] = await Promise.all([
    fetch(`/assets/models/entity/witherstorm.json?v=${v}`).then((r) => r.json()),
    loadTexture(`/assets/textures/entity/witherstorm.png?v=${v}`),
    loadTexture(`/assets/textures/entity/witherstorm_glow.png?v=${v}`),
  ]);
  const material = new THREE.MeshLambertMaterial({
    map: base, alphaTest: 0.5, emissive: 0xffffff, emissiveMap: glow,
  });
  const built = build(data, material);
  if (model) {
    world.remove(model.root);
    model.root.traverse((o) => o.geometry && o.geometry.dispose());
    model.material.dispose();
  }
  world.add(built.root);
  model = { ...built, data, material };
  status(`${data.parts.length} parts · updated ${new Date().toLocaleTimeString()}`, true);
}

// --- building -----------------------------------------------------------------------
function build(data, material) {
  const root = new THREE.Group();
  const parts = new Map();
  for (const p of data.parts) {
    const obj = new THREE.Group();
    obj.name = p.name;
    for (const c of p.cubes) obj.add(new THREE.Mesh(cubeGeometry(c, data.texture_width, data.texture_height), material));
    parts.set(p.name, { obj, pivot: p.pivot, rotation: p.rotation });
    (p.parent ? parts.get(p.parent).obj : root).add(obj);
  }
  // Pre-match each wave to its parts (same rule as the game).
  const names = data.parts.map((p) => p.name);
  const waves = data.waves.map((w) => ({ ...w, hits: names.filter((n) => globMatch(w.parts, n)) }));
  return { root, parts, waves };
}

function globMatch(pattern, name) {
  const re = new RegExp("^" + pattern.split("*").map((s) => s.replace(/[.+?^${}()|[\]\\]/g, "\\$&")).join(".*") + "$");
  return re.test(name);
}

// One cube with Minecraft "box UV" mapping. Corner order per face matches ModelPart.Cube:
// [u2,v1], [u1,v1], [u1,v2], [u2,v2].
function cubeGeometry(c, tw, th) {
  const [x0, y0, z0] = c.origin;
  const [w, h, d] = c.size;
  const [u, v] = c.uv;
  const x1 = x0 + w, y1 = y0 + h, z1 = z0 + d;
  const V = [
    [x0, y0, z0], [x1, y0, z0], [x1, y1, z0], [x0, y1, z0],
    [x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1],
  ];
  const faces = [
    [[5, 4, 0, 1], [u + d, v, u + d + w, v + d]],
    [[2, 3, 7, 6], [u + d + w, v + d, u + d + 2 * w, v]],
    [[0, 4, 7, 3], [u, v + d, u + d, v + d + h]],
    [[1, 0, 3, 2], [u + d, v + d, u + d + w, v + d + h]],
    [[5, 1, 2, 6], [u + d + w, v + d, u + 2 * d + w, v + d + h]],
    [[4, 5, 6, 7], [u + 2 * d + w, v + d, u + 2 * d + 2 * w, v + d + h]],
  ];
  const pos = [], uv = [], idx = [];
  for (const [corners, [u1, v1, u2, v2]] of faces) {
    const base = pos.length / 3;
    const uvs = [[u2, v1], [u1, v1], [u1, v2], [u2, v2]];
    corners.forEach((ci, k) => {
      pos.push(...V[ci]);
      uv.push(uvs[k][0] / tw, 1 - uvs[k][1] / th);
    });
    // Seen from outside, Minecraft's corner order goes counter-clockwise, which is what
    // three.js treats as the front of a face.
    idx.push(base, base + 1, base + 2, base, base + 2, base + 3);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute("uv", new THREE.Float32BufferAttribute(uv, 2));
  g.setIndex(idx);
  g.computeVertexNormals();
  return g;
}

// --- animation ----------------------------------------------------------------------
const CH = { x: 0, y: 1, z: 2, xRot: 3, yRot: 4, zRot: 5 };
let age = 0; // ticks (20 per second), like the game

function pose() {
  if (!model) return;
  const state = new Map();
  for (const [name, p] of model.parts) state.set(name, [...p.pivot, ...p.rotation]);
  for (const w of model.waves) {
    w.hits.forEach((n, i) => {
      const amp = (w.amplitude || 0) + i * (w.amplitude_step || 0);
      state.get(n)[CH[w.channel]] += amp * Math.sin(age * (w.speed || 0) + (w.phase || 0) + i * (w.phase_step || 0));
    });
  }
  const yaw = THREE.MathUtils.degToRad(+$("yaw").value);
  const pitch = THREE.MathUtils.degToRad(+$("pitch").value);
  for (const l of model.data.look || []) {
    const s = state.get(l.part);
    if (!s) continue;
    s[4] += yaw * l.yaw;
    s[3] += pitch * l.pitch;
  }
  for (const [name, p] of model.parts) {
    const s = state.get(name);
    p.obj.position.set(s[0], s[1], s[2]);
    p.obj.rotation.set(s[3], s[4], s[5], "ZYX"); // Minecraft applies Z, then Y, then X
  }
}

const clock = new THREE.Clock();
renderer.setAnimationLoop(() => {
  const dt = clock.getDelta();
  if ($("play").checked) age += dt * 20 * +$("speed").value;
  pose();
  renderer.render(scene, camera);
});

// --- UI + live reload ---------------------------------------------------------------
function status(text, flash) {
  const el = $("status");
  el.textContent = text;
  if (flash) {
    el.classList.add("flash");
    setTimeout(() => el.classList.remove("flash"), 600);
  }
}

function showError(text) {
  $("error").style.display = text ? "block" : "none";
  $("error").textContent = text || "";
}

$("grid").onchange = () => (grid.visible = $("grid").checked);
addEventListener("resize", () => {
  camera.aspect = innerWidth / innerHeight;
  camera.updateProjectionMatrix();
  renderer.setSize(innerWidth, innerHeight);
});

fetch("/refs").then((r) => r.json()).then((names) => {
  for (const n of names) $("refs").add(new Option(n, n));
  if (names.includes("img_2.png")) $("refs").value = "img_2.png";
  $("refs").onchange();
});
$("refs").onchange = () => {
  const n = $("refs").value;
  $("ref").style.display = n ? "block" : "none";
  if (n) $("ref").src = `/ref/${n}`;
};

const events = new EventSource("/events");
events.addEventListener("reload", () => load().catch((e) => showError(String(e))));
events.addEventListener("ok", () => showError(""));
events.addEventListener("error", (e) => { if (e.data) showError("generate.py failed:\n" + e.data); });
events.onerror = () => status("dev server not reachable… retrying");
events.onopen = () => model && status("connected");

load().catch((e) => showError(String(e)));
