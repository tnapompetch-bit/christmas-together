/**
 * PhotoOrnaments — Enhanced personalized employee photo ornaments:
 *   - elf           (Sculpted Elf Face — V3 compatible)
 *   - card          (Framed Portrait Ornament — V3 compatible)
 *   - photo-circle  (Circular Brass Medallion Photo Ornament)
 *   - photo-bauble  (Cranberry Glass Photo Bauble with framed circular inset)
 *
 * All models follow the Hanging Anchor Standard (origin 0,0,0 at top of hanging loop, geometry below Y <= 0).
 * Uploaded photos are cropped cleanly without distortion and kept strictly local in the browser.
 */
import * as THREE from 'three';

const TAU = Math.PI * 2;

function loadImage(src) {
  return new Promise((resolve) => {
    if (!src) return resolve(null);
    const img = new Image();
    img.onload = () => resolve(img);
    img.onerror = () => resolve(null);
    img.src = src;
  });
}

function makeCanvasTex(drawFn, w = 512, h = 512) {
  const c = document.createElement('canvas');
  c.width = w;
  c.height = h;
  const ctx = c.getContext('2d');
  drawFn(ctx, c);
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.anisotropy = 4;
  return tex;
}

function drawCoverCircle(ctx, img, cx, cy, r) {
  ctx.save();
  ctx.beginPath();
  ctx.arc(cx, cy, r, 0, TAU);
  ctx.clip();
  if (img) {
    const k = Math.max((r * 2) / img.width, (r * 2) / img.height);
    ctx.drawImage(img, cx - (img.width * k) / 2, cy - (img.height * k) / 2, img.width * k, img.height * k);
  } else {
    ctx.fillStyle = '#e7d0b8';
    ctx.fill();
    ctx.fillStyle = '#fff5e9';
    ctx.beginPath(); ctx.arc(cx, cy - r * 0.18, r * 0.32, 0, TAU); ctx.fill();
    ctx.beginPath(); ctx.ellipse(cx, cy + r * 0.52, r * 0.54, r * 0.44, 0, 0, TAU); ctx.fill();
  }
  ctx.restore();
}

function makeBrassLoop(yTop = 0.0, radius = 0.06, tube = 0.012) {
  const mat = new THREE.MeshStandardMaterial({ color: 0xe3b85b, metalness: 0.9, roughness: 0.22 });
  const loop = new THREE.Mesh(new THREE.TorusGeometry(radius, tube, 10, 24), mat);
  loop.position.y = yTop - radius - tube;
  const cap = new THREE.Mesh(new THREE.CylinderGeometry(0.05, 0.065, 0.055, 18), mat);
  cap.position.y = yTop - radius * 2 - tube * 1.5;
  const g = new THREE.Group();
  g.add(loop, cap);
  return g;
}

function wrapSwing(innerGroup) {
  // Snap top bounding box to exact Y = 0 so every photo ornament hangs from its loop
  const box = new THREE.Box3().setFromObject(innerGroup);
  if (Number.isFinite(box.max.y)) {
    innerGroup.position.y -= box.max.y;
  }
  const swing = new THREE.Group();
  swing.userData.isSwingGroup = true;
  swing.userData.swingPhase = Math.random() * TAU;
  swing.userData.swingAmp = 0.026;
  swing.add(innerGroup);
  return swing;
}

export async function createPhotoOrnament(data) {
  const img = await loadImage(data.photo);
  const g = new THREE.Group();
  const std = (color, extra = {}) => new THREE.MeshStandardMaterial({ color, roughness: 0.55, metalness: 0.1, ...extra });

  if (data.kind === 'photo-circle') {
    const r = 0.44;
    const cy = -0.15 - r;
    g.add(makeBrassLoop(0.0));
    const goldMat = std(0xe5ba5c, { metalness: 0.88, roughness: 0.22 });
    const bezel = new THREE.Mesh(new THREE.TorusGeometry(r, 0.042, 16, 48), goldMat);
    bezel.position.y = cy;
    const core = new THREE.Mesh(new THREE.CylinderGeometry(r - 0.01, r - 0.01, 0.06, 48), std(0xfff7ec, { roughness: 0.35 }));
    core.rotation.x = Math.PI / 2;
    core.position.y = cy;

    const frontTex = makeCanvasTex((ctx) => {
      ctx.fillStyle = '#fff6e8';
      ctx.fillRect(0, 0, 512, 512);
      drawCoverCircle(ctx, img, 256, 256, 246);
      ctx.strokeStyle = '#e5ba5c';
      ctx.lineWidth = 14;
      ctx.beginPath(); ctx.arc(256, 256, 244, 0, TAU); ctx.stroke();
    }, 512, 512);

    const backTex = makeCanvasTex((ctx) => {
      ctx.fillStyle = '#8b1e28';
      ctx.fillRect(0, 0, 512, 512);
      ctx.strokeStyle = '#e8c16d';
      ctx.lineWidth = 12;
      ctx.beginPath(); ctx.arc(256, 256, 224, 0, TAU); ctx.stroke();
      ctx.fillStyle = '#f8e6be';
      ctx.font = 'bold 40px Georgia, serif';
      ctx.textAlign = 'center';
      ctx.fillText((data.name || 'Christmas').slice(0, 16), 256, 248, 380);
      ctx.font = '26px system-ui';
      ctx.fillText((data.wish || 'Together 2026').slice(0, 24), 256, 304, 380);
    }, 512, 512);

    const front = new THREE.Mesh(new THREE.CircleGeometry(r - 0.018, 48), new THREE.MeshBasicMaterial({ map: frontTex }));
    front.position.set(0, cy, 0.034);
    const back = new THREE.Mesh(new THREE.CircleGeometry(r - 0.018, 48), new THREE.MeshBasicMaterial({ map: backTex }));
    back.position.set(0, cy, -0.034);
    back.rotation.y = Math.PI;
    g.add(bezel, core, front, back);
    return wrapSwing(g);
  }

  if (data.kind === 'photo-bauble') {
    const r = 0.45;
    const cy = -0.17 - r;
    g.add(makeBrassLoop(0.0, 0.065, 0.013));
    const ball = new THREE.Mesh(
      new THREE.SphereGeometry(r, 36, 24),
      new THREE.MeshPhysicalMaterial({ color: 0x9b1826, metalness: 0.22, roughness: 0.14, clearcoat: 1.0, clearcoatRoughness: 0.08 })
    );
    ball.position.y = cy;
    const collar = new THREE.Mesh(new THREE.CylinderGeometry(0.11, 0.135, 0.11, 24), std(0xe2b659, { metalness: 0.9, roughness: 0.24 }));
    collar.position.y = cy + r + 0.01;

    // Gold circular portrait frame inset on the front of the bauble
    const frameR = 0.255;
    const rim = new THREE.Mesh(new THREE.TorusGeometry(frameR, 0.028, 12, 36), std(0xe8bf66, { metalness: 0.92, roughness: 0.20 }));
    rim.position.set(0, cy + 0.02, r - 0.042);

    const tex = makeCanvasTex((ctx) => {
      ctx.fillStyle = '#fff6e8';
      ctx.fillRect(0, 0, 512, 512);
      drawCoverCircle(ctx, img, 256, 256, 250);
    }, 512, 512);
    const inset = new THREE.Mesh(new THREE.CircleGeometry(frameR - 0.01, 36), new THREE.MeshBasicMaterial({ map: tex }));
    inset.position.set(0, cy + 0.02, r - 0.026);
    g.add(ball, collar, rim, inset);
    return wrapSwing(g);
  }

  if (data.kind === 'card') {
    // Upgraded beveled champagne-gold Framed Portrait Ornament
    const cy = -0.58;
    g.add(makeBrassLoop(0.0));
    const goldMat = std(0xdcb05c, { metalness: 0.72, roughness: 0.28 });
    const backing = new THREE.Mesh(new THREE.BoxGeometry(0.76, 0.94, 0.075), goldMat);
    backing.position.y = cy;
    const tx = makeCanvasTex((ctx) => {
      ctx.fillStyle = '#fff6e8';
      ctx.fillRect(0, 0, 512, 640);
      ctx.strokeStyle = '#d4aa5e';
      ctx.lineWidth = 8;
      ctx.strokeRect(24, 26, 464, 468);
      if (img) {
        ctx.save();
        ctx.beginPath(); ctx.rect(32, 34, 448, 452); ctx.clip();
        const k = Math.max(448 / img.width, 452 / img.height);
        ctx.drawImage(img, 256 - (img.width * k) / 2, 260 - (img.height * k) / 2, img.width * k, img.height * k);
        ctx.restore();
      } else {
        ctx.fillStyle = '#e5ccb2'; ctx.fillRect(32, 34, 448, 452);
        ctx.fillStyle = '#fff5e8';
        ctx.beginPath(); ctx.arc(256, 215, 82, 0, TAU); ctx.fill();
        ctx.beginPath(); ctx.ellipse(256, 392, 130, 118, 0, 0, TAU); ctx.fill();
      }
      ctx.fillStyle = '#5c3c29';
      ctx.font = 'bold 34px Georgia, serif';
      ctx.textAlign = 'center';
      ctx.fillText((data.name || 'Happy Holidays').slice(0, 22), 256, 558, 450);
      if (data.wish) {
        ctx.fillStyle = '#8b6f5c';
        ctx.font = '22px system-ui';
        ctx.fillText(data.wish.slice(0, 32), 256, 600, 450);
      }
    }, 512, 640);
    const face = new THREE.Mesh(new THREE.PlaneGeometry(0.68, 0.85), new THREE.MeshBasicMaterial({ map: tx }));
    face.position.set(0, cy, 0.041);
    g.add(backing, face);
    return wrapSwing(g);
  }

  // Default: 'elf' (Preserved sculpted Elf Face ornament, normalized to Hanging Anchor Standard)
  const green = 0x2f6b47, red = 0xbe313a, cream = 0xffead1;
  const sphere = (col, x, y, z, sx, sy, sz, rough = 0.55) => {
    const m = new THREE.Mesh(new THREE.SphereGeometry(1, 20, 14), std(col, { roughness: rough, metalness: 0 }));
    m.position.set(x, y, z); m.scale.set(sx, sy, sz); g.add(m); return m;
  };
  sphere(red, 0, -0.04, 0, 0.23, 0.29, 0.16);
  sphere(0x372e28, 0, -0.17, 0, 0.238, 0.055, 0.165);
  const buckle = new THREE.Mesh(new THREE.BoxGeometry(0.105, 0.08, 0.025), std(0xf3c86b, { metalness: 0.78, roughness: 0.25 }));
  buckle.position.set(0, -0.17, 0.165); g.add(buckle);
  for (const side of [-1, 1]) {
    const arm = sphere(green, side * 0.24, 0.02, 0, 0.075, 0.18, 0.08); arm.rotation.z = side * 0.6;
    sphere(cream, side * 0.33, -0.08, 0, 0.063, 0.065, 0.06);
    sphere(cream, side * 0.11, -0.36, 0, 0.06, 0.17, 0.065);
    sphere(red, side * 0.13, -0.50, 0.055, 0.10, 0.063, 0.13);
    sphere(cream, side * 0.20, 0.36, 0, 0.065, 0.09, 0.065);
  }
  sphere(cream, 0, 0.37, 0.025, 0.22, 0.225, 0.20);
  if (img) {
    const tx = makeCanvasTex((ctx) => drawCoverCircle(ctx, img, 128, 128, 126), 256, 256);
    const face = new THREE.Mesh(new THREE.CircleGeometry(0.188, 36), new THREE.MeshBasicMaterial({ map: tx, transparent: true }));
    face.position.set(0, 0.37, 0.226); g.add(face);
  } else {
    for (const side of [-1, 1]) sphere(0x3a2921, side * 0.07, 0.40, 0.207, 0.023, 0.03, 0.016);
    sphere(0xb86c59, 0, 0.32, 0.216, 0.045, 0.018, 0.012);
  }
  sphere(cream, 0, 0.54, 0, 0.24, 0.055, 0.218);
  const hat = new THREE.Mesh(new THREE.ConeGeometry(0.22, 0.37, 28), std(green, { roughness: 0.72 }));
  hat.position.set(0.045, 0.70, 0); hat.rotation.z = -0.21; g.add(hat);
  sphere(cream, 0.085, 0.89, 0, 0.057, 0.057, 0.057);
  const loop = new THREE.Mesh(new THREE.TorusGeometry(0.062, 0.013, 8, 20), std(0xdfb45e, { metalness: 0.88, roughness: 0.24 }));
  loop.position.y = 0.99; g.add(loop);
  return wrapSwing(g);
}
