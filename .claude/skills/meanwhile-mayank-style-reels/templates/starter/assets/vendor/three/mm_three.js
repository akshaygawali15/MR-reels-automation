/**
 * Seek-safe Three.js studio engine for HyperFrames MM-Reels.
 *
 * Follows HyperFrames deterministic WebGL rules:
 * - No requestAnimationFrame or THREE.Clock loops; all motion is a pure function of seek time `t`.
 * - preserveDrawingBuffer: true + alpha: true so 3D PBR meshes & ground shadows composite cleanly over paper/desk backdrops.
 * - Registers setup in window.__hf.buildReady and updates inside the `hf-seek` event listener.
 */
import * as THREE from "./three.module.min.js";

export function makePrng(seed = 1337) {
  let a = seed >>> 0;
  return function () {
    a |= 0;
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function easeOutBack(x) {
  const c1 = 1.70158;
  const c3 = c1 + 1;
  return 1 + c3 * Math.pow(x - 1, 3) + c1 * Math.pow(x - 1, 2);
}

function easeOutCubic(x) {
  return 1 - Math.pow(1 - Math.min(1, Math.max(0, x)), 3);
}

function heroPop(lt, dur, instantFrame0) {
  const p = Math.min(1, Math.max(0, lt / Math.max(0.01, dur)));
  if (instantFrame0) {
    return 0.84 + 0.16 * easeOutBack(p);
  }
  return lt < dur ? easeOutBack(p) : 1;
}

function addStudioLighting(scene, opts = {}) {
  const hemi = new THREE.HemisphereLight(0xfff5e4, 0x2a1d32, 1.05);
  scene.add(hemi);

  const key = new THREE.DirectionalLight(opts.keyColor || 0xfff0d6, 2.35);
  key.position.set(4.5, 6.8, 5.2);
  key.castShadow = true;
  key.shadow.mapSize.set(1024, 1024);
  key.shadow.camera.near = 1;
  key.shadow.camera.far = 20;
  key.shadow.camera.left = -4;
  key.shadow.camera.right = 4;
  key.shadow.camera.top = 4;
  key.shadow.camera.bottom = -4;
  key.shadow.bias = -0.0005;
  scene.add(key);

  const rim = new THREE.DirectionalLight(opts.rimColor || 0x71fafd, 1.15);
  rim.position.set(-5.0, 2.2, -3.5);
  scene.add(rim);

  const fill = new THREE.PointLight(opts.fillColor || 0xfcbe51, 1.1, 14);
  fill.position.set(-2.5, -1.5, 4.5);
  scene.add(fill);

  const floor = new THREE.Mesh(
    new THREE.PlaneGeometry(14, 14),
    new THREE.ShadowMaterial({ opacity: 0.34 })
  );
  floor.rotation.x = -Math.PI / 2;
  floor.position.y = opts.floorY !== undefined ? opts.floorY : -1.65;
  floor.receiveShadow = true;
  scene.add(floor);
}

const PRESETS = {
  globe(scene, opts) {
    const group = new THREE.Group();
    const core = new THREE.Mesh(
      new THREE.SphereGeometry(1.18, 40, 40),
      new THREE.MeshPhysicalMaterial({
        color: new THREE.Color(opts.color || "#1c6e8c"),
        roughness: 0.32,
        metalness: 0.12,
        clearcoat: 0.55,
      })
    );
    core.castShadow = true;
    group.add(core);

    const grid = new THREE.Mesh(
      new THREE.SphereGeometry(1.205, 18, 12),
      new THREE.MeshBasicMaterial({
        color: new THREE.Color(opts.wireColor || "#fcbe51"),
        wireframe: true,
        transparent: true,
        opacity: 0.42,
      })
    );
    group.add(grid);

    const ring = new THREE.Mesh(
      new THREE.TorusGeometry(1.62, 0.032, 16, 72),
      new THREE.MeshStandardMaterial({
        color: new THREE.Color(opts.ringColor || "#71fafd"),
        roughness: 0.25,
        metalness: 0.85,
        emissive: new THREE.Color(opts.ringColor || "#71fafd"),
        emissiveIntensity: 0.25,
      })
    );
    ring.rotation.x = Math.PI * 0.38;
    group.add(ring);

    const beacon = new THREE.Mesh(
      new THREE.SphereGeometry(0.11, 20, 20),
      new THREE.MeshStandardMaterial({
        color: 0xfd6272,
        emissive: 0xfd6272,
        emissiveIntensity: 0.9,
        roughness: 0.2,
      })
    );
    ring.add(beacon);
    group.rotation.z = 0.28;
    scene.add(group);

    return (lt, dur) => {
      const p = Math.min(1, Math.max(0, lt / Math.max(0.01, dur)));
      const pop = heroPop(lt, 0.42, Boolean(opts.instantFrame0));
      group.scale.setScalar(pop);
      group.rotation.y = lt * 1.15;
      ring.rotation.z = p * Math.PI * 2;
      beacon.position.set(Math.cos(lt * 3.0) * 1.62, Math.sin(lt * 3.0) * 1.62, 0);
    };
  },

  bar_chart(scene, opts) {
    const vals = opts.values || [0.35, 0.65, 1.0];
    const cols = opts.colors || ["#e3243b", "#fcbe51", "#3be07a"];
    const group = new THREE.Group();
    const n = vals.length;
    const spacing = 0.95;
    const baseY = -1.4;
    const bars = vals.map((v, i) => {
      const targetH = Math.max(0.35, v * 2.5);
      const geo = new THREE.BoxGeometry(0.62, 1, 0.62);
      const mat = new THREE.MeshPhysicalMaterial({
        color: new THREE.Color(cols[i % cols.length]),
        roughness: 0.28,
        metalness: 0.22,
        clearcoat: 0.6,
      });
      const mesh = new THREE.Mesh(geo, mat);
      mesh.castShadow = true;
      mesh.receiveShadow = true;
      mesh.position.x = (i - (n - 1) / 2) * spacing;
      group.add(mesh);
      return { mesh, targetH, delay: i * 0.22 };
    });

    const basePlate = new THREE.Mesh(
      new THREE.BoxGeometry(n * spacing + 0.7, 0.14, 1.3),
      new THREE.MeshStandardMaterial({ color: 0x3b2a1e, roughness: 0.55, metalness: 0.25 })
    );
    basePlate.position.y = baseY - 0.08;
    basePlate.receiveShadow = true;
    group.add(basePlate);
    scene.add(group);

    return (lt) => {
      bars.forEach((b) => {
        const local = Math.max(0, lt - b.delay);
        const frac = opts.instantFrame0 ? (0.45 + 0.55 * easeOutCubic(local / 0.5)) : easeOutCubic(local / 0.55);
        const hScale = Math.max(0.02, b.targetH * frac);
        b.mesh.scale.y = hScale;
        b.mesh.position.y = baseY + hScale / 2;
      });
      group.rotation.y = -0.24 + Math.sin(lt * 0.9) * 0.16;
      group.rotation.x = 0.16;
    };
  },

  atom_molecule(scene, opts) {
    const rand = makePrng(404);
    const group = new THREE.Group();
    const core = new THREE.Mesh(
      new THREE.SphereGeometry(0.55, 36, 36),
      new THREE.MeshPhysicalMaterial({
        color: new THREE.Color(opts.coreColor || "#d96b27"),
        roughness: 0.2,
        metalness: 0.35,
        clearcoat: 0.7,
      })
    );
    core.castShadow = true;
    group.add(core);

    const orbits = (opts.orbits || 3);
    const orbitGroups = [];
    for (let i = 0; i < orbits; i++) {
      const og = new THREE.Group();
      og.rotation.set(rand() * Math.PI, rand() * Math.PI, (i * Math.PI) / orbits);
      const track = new THREE.Mesh(
        new THREE.TorusGeometry(1.38 + i * 0.16, 0.022, 12, 64),
        new THREE.MeshStandardMaterial({ color: 0xfceada, roughness: 0.4, transparent: true, opacity: 0.45 })
      );
      og.add(track);
      const orb = new THREE.Mesh(
        new THREE.SphereGeometry(0.18, 24, 24),
        new THREE.MeshStandardMaterial({
          color: new THREE.Color(opts.orbitColor || "#71fafd"),
          emissive: new THREE.Color(opts.orbitColor || "#71fafd"),
          emissiveIntensity: 0.35,
          roughness: 0.25,
          metalness: 0.4,
        })
      );
      orb.castShadow = true;
      og.add(orb);
      group.add(og);
      orbitGroups.push({ og, orb, r: 1.38 + i * 0.16, speed: 2.2 + i * 0.65, phase: i * 1.4 });
    }
    scene.add(group);

    return (lt) => {
      const pop = heroPop(lt, 0.4, Boolean(opts.instantFrame0));
      group.scale.setScalar(pop);
      group.rotation.y = lt * 0.55;
      orbitGroups.forEach((o) => {
        const a = lt * o.speed + o.phase;
        o.orb.position.set(Math.cos(a) * o.r, Math.sin(a) * o.r, 0);
      });
    };
  },

  virus_cell(scene, opts) {
    const rand = makePrng(991);
    const group = new THREE.Group();
    const bodyMat = new THREE.MeshPhysicalMaterial({
      color: new THREE.Color(opts.color || "#9b234d"),
      roughness: 0.34,
      metalness: 0.08,
      clearcoat: 0.45,
    });
    const sphere = new THREE.Mesh(new THREE.SphereGeometry(0.95, 36, 36), bodyMat);
    sphere.castShadow = true;
    group.add(sphere);

    const spikeMat = new THREE.MeshStandardMaterial({
      color: new THREE.Color(opts.spikeColor || "#ff7d92"),
      roughness: 0.28,
      metalness: 0.2,
    });
    const dirs = [];
    for (let i = 0; i < 24; i++) {
      const phi = Math.acos(1 - (2 * (i + 0.5)) / 24);
      const theta = Math.PI * (1 + Math.sqrt(5)) * i + (rand() - 0.5) * 0.1;
      const v = new THREE.Vector3(Math.sin(phi) * Math.cos(theta), Math.sin(phi) * Math.sin(theta), Math.cos(phi));
      dirs.push(v);
      const stem = new THREE.Mesh(new THREE.CylinderGeometry(0.045, 0.07, 0.36, 10), spikeMat);
      stem.position.copy(v).multiplyScalar(1.06);
      stem.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), v);
      stem.castShadow = true;
      group.add(stem);

      const cap = new THREE.Mesh(new THREE.SphereGeometry(0.11, 14, 14), spikeMat);
      cap.position.copy(v).multiplyScalar(1.24);
      cap.castShadow = true;
      group.add(cap);
    }
    scene.add(group);

    return (lt) => {
      const pop = heroPop(lt, 0.42, Boolean(opts.instantFrame0));
      const pulse = 1 + Math.sin(lt * 3.8) * 0.035;
      group.scale.setScalar(pop * pulse);
      group.rotation.y = lt * 0.85;
      group.rotation.x = Math.sin(lt * 1.1) * 0.25;
      group.position.y = Math.sin(lt * 2.2) * 0.14;
    };
  },

  shield_badge(scene, opts) {
    const group = new THREE.Group();
    const shape = new THREE.Shape();
    shape.moveTo(0, 1.35);
    shape.lineTo(1.05, 0.92);
    shape.quadraticCurveTo(1.02, -0.55, 0, -1.4);
    shape.quadraticCurveTo(-1.02, -0.55, -1.05, 0.92);
    shape.closePath();

    const shieldGeo = new THREE.ExtrudeGeometry(shape, {
      depth: 0.24,
      bevelEnabled: true,
      bevelSegments: 4,
      steps: 1,
      bevelSize: 0.08,
      bevelThickness: 0.08,
    });
    shieldGeo.center();

    const shield = new THREE.Mesh(
      shieldGeo,
      new THREE.MeshPhysicalMaterial({
        color: new THREE.Color(opts.color || "#1c809e"),
        roughness: 0.22,
        metalness: 0.72,
        clearcoat: 0.8,
      })
    );
    shield.castShadow = true;
    group.add(shield);

    const crossMat = new THREE.MeshStandardMaterial({
      color: new THREE.Color(opts.crossColor || "#9be830"),
      emissive: new THREE.Color(opts.crossColor || "#9be830"),
      emissiveIntensity: 0.35,
      roughness: 0.25,
    });
    const barV = new THREE.Mesh(new THREE.BoxGeometry(0.28, 0.96, 0.34), crossMat);
    const barH = new THREE.Mesh(new THREE.BoxGeometry(0.84, 0.28, 0.34), crossMat);
    barV.position.z = 0.08;
    barH.position.z = 0.08;
    group.add(barV, barH);
    scene.add(group);

    return (lt) => {
      const pop = heroPop(lt, 0.42, Boolean(opts.instantFrame0));
      group.scale.setScalar(pop);
      group.rotation.y = Math.sin(lt * 1.4) * 0.45;
      group.position.y = Math.cos(lt * 2.0) * 0.1;
    };
  },

  coin_stack(scene, opts) {
    const count = Math.min(10, Math.max(2, opts.count || 6));
    const group = new THREE.Group();
    const coinMat = new THREE.MeshStandardMaterial({
      color: new THREE.Color(opts.color || "#fcbe51"),
      roughness: 0.22,
      metalness: 0.88,
    });
    const coins = [];
    for (let i = 0; i < count; i++) {
      const c = new THREE.Mesh(new THREE.CylinderGeometry(0.85, 0.85, 0.16, 40), coinMat);
      c.castShadow = true;
      c.receiveShadow = true;
      group.add(c);
      coins.push({ mesh: c, targetY: -1.1 + i * 0.2, delay: i * 0.16 });
    }
    scene.add(group);

    return (lt) => {
      coins.forEach((c, idx) => {
        const p = Math.min(1, Math.max(0, (lt - c.delay) / 0.28));
        const eased = easeOutCubic(p);
        c.mesh.position.y = c.targetY + (1 - eased) * 2.8;
        c.mesh.visible = lt >= c.delay;
        c.mesh.rotation.y = idx * 0.35 + lt * 0.6;
      });
      group.rotation.x = 0.24;
    };
  },

  pill_capsule(scene, opts) {
    const group = new THREE.Group();
    const matA = new THREE.MeshPhysicalMaterial({
      color: new THREE.Color(opts.colorA || "#e3243b"),
      roughness: 0.18,
      clearcoat: 0.9,
      metalness: 0.08,
    });
    const matB = new THREE.MeshPhysicalMaterial({
      color: new THREE.Color(opts.colorB || "#fceada"),
      roughness: 0.18,
      clearcoat: 0.9,
      metalness: 0.05,
    });
    const topHalf = new THREE.Mesh(new THREE.CapsuleGeometry(0.58, 0.62, 16, 32), matA);
    topHalf.position.y = 0.32;
    topHalf.scale.y = 0.65;
    topHalf.castShadow = true;
    const botHalf = new THREE.Mesh(new THREE.CapsuleGeometry(0.56, 0.62, 16, 32), matB);
    botHalf.position.y = -0.32;
    botHalf.scale.y = 0.65;
    botHalf.castShadow = true;
    group.add(topHalf, botHalf);
    group.rotation.z = -0.45;
    scene.add(group);

    return (lt) => {
      const pop = heroPop(lt, 0.4, Boolean(opts.instantFrame0));
      group.scale.setScalar(pop);
      group.rotation.y = lt * 1.4;
      group.position.y = Math.sin(lt * 2.4) * 0.14;
    };
  },
};

export function initThreeSpecs(specs) {
  window.__hf = window.__hf || {};
  window.__hf.buildReady = window.__hf.buildReady || {};
  window.MM3D_CUSTOM = window.MM3D_CUSTOM || {};

  const rigs = [];
  const setupPromises = [];

  for (const spec of specs) {
    const canvas = document.getElementById(spec.id);
    if (!canvas) continue;

    const w = canvas.clientWidth || spec.width || 900;
    const h = canvas.clientHeight || spec.height || 900;
    const renderer = new THREE.WebGLRenderer({
      canvas,
      antialias: true,
      alpha: true,
      preserveDrawingBuffer: true,
      powerPreference: "high-performance",
    });
    renderer.setPixelRatio(1);
    renderer.setSize(w, h, false);
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 1.15;
    renderer.shadowMap.enabled = true;
    renderer.shadowMap.type = THREE.PCFShadowMap;

    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(36, w / h, 0.1, 50);
    camera.position.set(0, 0.55, 6.2);
    camera.lookAt(0, -0.1, 0);

    const opts = spec.options || {};
    addStudioLighting(scene, opts);

    let updateFn = null;
    if (spec.preset === "custom" && window.MM3D_CUSTOM[spec.id]) {
      updateFn = window.MM3D_CUSTOM[spec.id](THREE, { scene, camera, renderer, opts });
    } else if (PRESETS[spec.preset]) {
      updateFn = PRESETS[spec.preset](scene, opts);
    } else {
      updateFn = PRESETS.globe(scene, opts);
    }

    const st = Number(spec.start || 0);
    const en = Number(spec.end || 10);
    const rig = { spec, renderer, scene, camera, updateFn, st, en, dur: Math.max(0.05, en - st) };
    rigs.push(rig);

    const setup = (async () => {
      if (typeof renderer.compileAsync === "function") {
        await renderer.compileAsync(scene, camera);
      }
      if (rig.updateFn) rig.updateFn(0, rig.dur);
      renderer.render(scene, camera);
      const gl = renderer.getContext();
      gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array(4));
    })();
    setupPromises.push(setup);
  }

  window.__hf.buildReady["mm_three"] = Promise.all(setupPromises);

  function renderAllAt(t) {
    for (const r of rigs) {
      if (t >= r.st - 0.15 && t <= r.en + 0.15) {
        const localT = Math.max(0, t - r.st);
        if (r.updateFn) r.updateFn(localT, r.dur);
        r.renderer.render(r.scene, r.camera);
      }
    }
  }

  window.addEventListener("hf-seek", (e) => {
    const t = e && e.detail && typeof e.detail.time === "number" ? e.detail.time : 0;
    renderAllAt(t);
  });
  window.MM3D_SEEK = renderAllAt;
  renderAllAt(0);
}
