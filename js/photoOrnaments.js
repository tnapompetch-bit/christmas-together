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
    img.crossOrigin = 'anonymous';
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

const FONT_STACK = "'Segoe UI', 'Noto Sans Thai', 'Tahoma', system-ui, sans-serif";

function drawWrappedText(ctx, text, x, y, maxWidth, lineHeight, maxLines = 2) {
  const words = text.trim().split(/\s+/);
  const lines = [];
  let line = '';
  for (const w of words) {
    const test = line ? `${line} ${w}` : w;
    if (ctx.measureText(test).width <= maxWidth) {
      line = test;
    } else {
      if (line) lines.push(line);
      line = w;
    }
  }
  if (line) lines.push(line);
  // Handle Thai strings without spaces by slicing gracefully if a single line is still too wide
  const finalLines = [];
  for (const l of lines) {
    if (ctx.measureText(l).width <= maxWidth) {
      finalLines.push(l);
    } else {
      let cur = '';
      for (const ch of Array.from(l)) {
        if (ctx.measureText(cur + ch).width > maxWidth && cur) {
          finalLines.push(cur);
          cur = ch;
        } else {
          cur += ch;
        }
      }
      if (cur) finalLines.push(cur);
    }
  }
  finalLines.slice(0, maxLines).forEach((l, i) => {
    ctx.fillText(l, x, y + i * lineHeight, maxWidth);
  });
}

/**
 * Builds a neat cream-and-gold festive gift tag plaque showing custom Name & Wish.
 */
export function createGiftTagPlaque(name, wish) {
  const cleanName = (name || '').trim();
  const cleanWish = (wish || '').trim();
  if (!cleanName && !cleanWish) return null;

  const tex = makeCanvasTex((ctx) => {
    ctx.clearRect(0, 0, 512, 220);
    // Warm cream card with gold border
    ctx.fillStyle = '#fff9ef';
    ctx.beginPath();
    ctx.roundRect(14, 14, 484, 192, 26);
    ctx.fill();
    ctx.strokeStyle = '#d4a64e';
    ctx.lineWidth = 10;
    ctx.stroke();

    ctx.textAlign = 'center';
    if (cleanName && cleanWish) {
      ctx.fillStyle = '#5a2f22';
      ctx.font = `700 44px ${FONT_STACK}`;
      ctx.fillText(cleanName.slice(0, 24), 256, 84, 440);
      ctx.fillStyle = '#26533e';
      ctx.font = `600 30px ${FONT_STACK}`;
      drawWrappedText(ctx, cleanWish, 256, 134, 440, 36, 2);
    } else {
      ctx.fillStyle = '#5a2f22';
      ctx.font = `700 42px ${FONT_STACK}`;
      drawWrappedText(ctx, cleanName || cleanWish, 256, 114, 440, 44, 2);
    }
  }, 512, 220);

  const tagGroup = new THREE.Group();
  const board = new THREE.Mesh(
    new THREE.BoxGeometry(0.68, 0.29, 0.024),
    new THREE.MeshStandardMaterial({ color: 0xdcb15b, metalness: 0.55, roughness: 0.35 })
  );
  const front = new THREE.Mesh(
    new THREE.PlaneGeometry(0.65, 0.27),
    new THREE.MeshBasicMaterial({ map: tex, transparent: true })
  );
  front.position.z = 0.014;
  const back = new THREE.Mesh(
    new THREE.PlaneGeometry(0.65, 0.27),
    new THREE.MeshBasicMaterial({ map: tex, transparent: true })
  );
  back.position.z = -0.014;
  back.rotation.y = Math.PI;
  tagGroup.add(board, front, back);
  return tagGroup;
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
      if (data.name || data.wish) {
        ctx.save();
        ctx.beginPath(); ctx.arc(256, 256, 244, 0, TAU); ctx.clip();
        ctx.fillStyle = 'rgba(255, 249, 239, 0.92)';
        ctx.fillRect(0, 355, 512, 160);
        ctx.textAlign = 'center';
        ctx.fillStyle = '#5a2f22';
        ctx.font = `700 34px ${FONT_STACK}`;
        ctx.fillText((data.name || 'Happy Holidays').slice(0, 20), 256, 404, 340);
        if (data.wish) {
          ctx.fillStyle = '#26533e';
          ctx.font = `600 24px ${FONT_STACK}`;
          ctx.fillText(data.wish.slice(0, 28), 256, 444, 300);
        }
        ctx.restore();
      }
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
      ctx.font = `700 40px ${FONT_STACK}`;
      ctx.textAlign = 'center';
      ctx.fillText((data.name || 'Christmas').slice(0, 18), 256, 238, 370);
      ctx.font = `600 28px ${FONT_STACK}`;
      drawWrappedText(ctx, data.wish || 'Together 2026', 256, 294, 360, 34, 2);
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

    const tag = createGiftTagPlaque(data.name, data.wish);
    if (tag) {
      tag.position.set(0, cy - r - 0.17, 0.08);
      g.add(tag);
    }
    return wrapSwing(g);
  }

  if (data.kind === 'card') {
    // Upgraded beveled champagne-gold Framed Portrait Ornament with crisp Thai-friendly Name & Wish
    const cy = -0.58;
    g.add(makeBrassLoop(0.0));
    const goldMat = std(0xdcb05c, { metalness: 0.72, roughness: 0.28 });
    const backing = new THREE.Mesh(new THREE.BoxGeometry(0.76, 0.96, 0.075), goldMat);
    backing.position.y = cy;
    const tx = makeCanvasTex((ctx) => {
      ctx.fillStyle = '#fff8ee';
      ctx.fillRect(0, 0, 512, 650);
      ctx.strokeStyle = '#d4aa5e';
      ctx.lineWidth = 8;
      ctx.strokeRect(24, 24, 464, 434);
      if (img) {
        ctx.save();
        ctx.beginPath(); ctx.rect(32, 32, 448, 418); ctx.clip();
        const k = Math.max(448 / img.width, 418 / img.height);
        ctx.drawImage(img, 256 - (img.width * k) / 2, 241 - (img.height * k) / 2, img.width * k, img.height * k);
        ctx.restore();
      } else {
        ctx.fillStyle = '#e5ccb2'; ctx.fillRect(32, 32, 448, 418);
        ctx.fillStyle = '#fff5e8';
        ctx.beginPath(); ctx.arc(256, 198, 78, 0, TAU); ctx.fill();
        ctx.beginPath(); ctx.ellipse(256, 368, 124, 110, 0, 0, TAU); ctx.fill();
      }
      ctx.textAlign = 'center';
      ctx.fillStyle = '#5a2f22';
      ctx.font = `700 38px ${FONT_STACK}`;
      ctx.fillText((data.name || 'Happy Holidays').slice(0, 24), 256, 518, 456);
      if (data.wish) {
        ctx.fillStyle = '#25533e';
        ctx.font = `600 26px ${FONT_STACK}`;
        drawWrappedText(ctx, data.wish, 256, 566, 452, 34, 2);
      }
    }, 512, 650);
    const face = new THREE.Mesh(new THREE.PlaneGeometry(0.68, 0.87), new THREE.MeshBasicMaterial({ map: tx }));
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

  const tag = createGiftTagPlaque(data.name, data.wish);
  if (tag) {
    tag.position.set(0, -0.74, 0.06);
    g.add(tag);
  }
  return wrapSwing(g);
}
