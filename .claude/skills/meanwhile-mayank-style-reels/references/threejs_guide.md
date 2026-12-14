# Three.js (`3JS`) Tactile 3D Studio Guide

Use bundled Three.js (`v0.187.0`, local under `assets/vendor/three/`) whenever a beat benefits from real 3D lighting, specular rim highlights, physical depth, orbiting particles, or rotating data visualizations without spending AI image-generation credits.

## 1. Built-In Seek-Safe Presets (in `reel_plan.json`)

Add `"three3d"` inside any scene object in `reel_plan.json` (kept strictly below the title zone `y >= 640 px`):

```json
"three3d": {
  "id": "thBars",
  "preset": "bar_chart",
  "start": 3.0,
  "end": 6.0,
  "left": 90,
  "top": 640,
  "width": 900,
  "height": 760,
  "options": {
    "values": [0.35, 0.72, 1.0],
    "colors": ["#e3243b", "#fcbe51", "#3be07a"]
  }
}
```

Available presets in `assets/vendor/three/mm_three.js`:
1. **`globe`** — Tactile physical globe sphere, wireframe grid, glowing orbital ring, and rotating beacon. Options: `color`, `wireColor`, `ringColor`.
2. **`bar_chart`** — Beveled glossy 3D columns rising sequentially from a physical wooden/dark base plate with subtle 3/4 drift. Options: `values` (normalized `0..1` heights), `colors`.
3. **`atom_molecule`** — Metallic/ceramic core + multi-axis tilted translucent orbital rings and glowing electrons. Options: `coreColor`, `orbitColor`, `orbits`.
4. **`virus_cell`** — Ceramic crimson-purple pathogen body with 24 seeded 3D protein spikes + subtle breathing pulse & rotation. Options: `color`, `spikeColor`.
5. **`shield_badge`** — Extruded beveled metallic shield with glowing medical cross emblem. Options: `color`, `crossColor`.
6. **`coin_stack`** — Brushed metallic coin stack dropping and settling sequentially with cast ground shadows. Options: `count`, `color`.
7. **`pill_capsule`** — High-gloss capsule spinning cleanly under rim lighting. Options: `colorA`, `colorB`.
8. **`custom`** — Registers a custom scene function via `window.MM3D_CUSTOM[id] = (THREE, { scene, camera, renderer, opts }) => (localT, dur) => { ... }`.

## 2. HyperFrames Determinism Contract (Never Break These)

1. **Always local (`assets/vendor/three/`):** Never rely on external Three.js CDNs during render. `build_reel.py` copies `three.module.min.js`, `three.core.min.js`, `mm_three.js`, and `LICENSE` automatically whenever `"three3d"` appears in `reel_plan.json`.
2. **Never use `requestAnimationFrame` or `THREE.Clock`:** Chrome renders multi-worker seeks frame-by-frame. Every transform (`rotation`, `position`, `scale`) MUST be derived deterministically from seek time `t` inside `hf-seek` / `MM3D_SEEK`.
3. **Keep `preserveDrawingBuffer: true` and `alpha: true`:** Ensures crisp transparent 3D overlays cast real `ShadowMaterial` contact shadows directly onto underlying paper/desk/emerald plates with zero blank WebGL buffers.
4. **Await shader warm-up:** `mm_three.js` registers `window.__hf.buildReady["mm_three"]` and calls `await renderer.compileAsync(scene, camera)` + `gl.readPixels` flush before Seek `0`.
5. **Verify determinism:** Check repeated seek snapshots (`npx hyperframes snapshot --at 1.5,4.5,1.5`) and inspect the rendered PNGs visually to confirm crisp 3D objects, titles, and shadows.
