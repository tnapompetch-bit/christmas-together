/**
 * Curated Holiday Scene Backdrops & Atmospheric Lighting Presets for Christmas Together.
 * Generates high-resolution procedural CanvasTextures (zero external hotlink/CORS issues,
 * crisp WebGL rendering, and clean high-res PNG export).
 */
import * as THREE from 'three';

export const SCENE_THEMES = [
  {
    id: 'nordic-sunset',
    label: 'Nordic Sunset',
    swatch: 'linear-gradient(135deg, #c77e71 0%, #f6c9a1 55%, #efe4d7 100%)',
    darkUI: false,
    groundColor: 0xeadfd4,
    rockColors: [0xe3d5c8, 0xc8b6a4],
    hemiSky: 0xffecd4,
    hemiGround: 0x7e9088,
    hemiIntensity: 1.85,
    keyColor: 0xffdeb8,
    keyIntensity: 2.7,
    fillColor: 0xc6d7ea,
    fillIntensity: 1.0,
    envIntensity: 0.72,
    exposure: 1.22,
    snowColor: 0xfff9ef,
  },
  {
    id: 'aurora-night',
    label: 'Aurora Night',
    swatch: 'linear-gradient(135deg, #081822 0%, #1c6b63 52%, #68e8c3 100%)',
    darkUI: true,
    groundColor: 0x98b4c4,
    rockColors: [0x829eb0, 0x678194],
    hemiSky: 0x78e8d0,
    hemiGround: 0x1c3542,
    hemiIntensity: 1.35,
    keyColor: 0xdff6ff,
    keyIntensity: 2.35,
    fillColor: 0x4fd1b5,
    fillIntensity: 1.25,
    envIntensity: 0.62,
    exposure: 1.18,
    snowColor: 0xe6faff,
  },
  {
    id: 'arctic-starlight',
    label: 'Starlight Bokeh',
    swatch: 'linear-gradient(135deg, #0d1a2e 0%, #244068 58%, #f7cb75 100%)',
    darkUI: true,
    groundColor: 0xb7c9db,
    rockColors: [0x9bb0c4, 0x7e95ad],
    hemiSky: 0x9cc0e8,
    hemiGround: 0x24364a,
    hemiIntensity: 1.45,
    keyColor: 0xffe4b5,
    keyIntensity: 2.6,
    fillColor: 0x7aa4d6,
    fillIntensity: 1.15,
    envIntensity: 0.68,
    exposure: 1.20,
    snowColor: 0xf2f8ff,
  },
  {
    id: 'cozy-chalet',
    label: 'Golden Gala',
    swatch: 'linear-gradient(135deg, #2d1118 0%, #7c2d2e 52%, #f4c167 100%)',
    darkUI: true,
    groundColor: 0xcab4a2,
    rockColors: [0xb49c89, 0x997e6b],
    hemiSky: 0xffd7a3,
    hemiGround: 0x452324,
    hemiIntensity: 1.55,
    keyColor: 0xffcf87,
    keyIntensity: 2.85,
    fillColor: 0xe89974,
    fillIntensity: 1.05,
    envIntensity: 0.78,
    exposure: 1.22,
    snowColor: 0xfff2dc,
  },
];

function seededRandom(seed) {
  let s = seed >>> 0;
  return () => {
    s = (s * 1664525 + 1013904223) >>> 0;
    return s / 4294967296;
  };
}

function drawStars(ctx, w, h, rand, count, maxYRatio = 0.68) {
  for (let i = 0; i < count; i++) {
    const x = rand() * w;
    const y = rand() * h * maxYRatio;
    const r = 0.7 + rand() * 1.9;
    const alpha = 0.25 + rand() * 0.7;
    ctx.fillStyle = `rgba(255, 250, 238, ${alpha.toFixed(2)})`;
    ctx.beginPath();
    ctx.arc(x, y, r, 0, Math.PI * 2);
    ctx.fill();
    if (rand() > 0.88) {
      // Subtle 4-point star sparkle
      ctx.strokeStyle = `rgba(255, 245, 215, ${(alpha * 0.65).toFixed(2)})`;
      ctx.lineWidth = 1;
      const len = r * 4.2;
      ctx.beginPath();
      ctx.moveTo(x - len, y); ctx.lineTo(x + len, y);
      ctx.moveTo(x, y - len); ctx.lineTo(x, y + len);
      ctx.stroke();
    }
  }
}

function drawBokehOrbs(ctx, w, h, rand, colors, count) {
  ctx.save();
  ctx.globalCompositeOperation = 'screen';
  for (let i = 0; i < count; i++) {
    const x = rand() * w;
    const y = rand() * h * 0.88;
    const r = 18 + rand() * 88;
    const col = colors[Math.floor(rand() * colors.length)];
    const alpha = 0.06 + rand() * 0.16;
    const grad = ctx.createRadialGradient(x, y, r * 0.1, x, y, r);
    grad.addColorStop(0, `rgba(${col}, ${(alpha * 1.15).toFixed(3)})`);
    grad.addColorStop(0.65, `rgba(${col}, ${(alpha * 0.55).toFixed(3)})`);
    grad.addColorStop(1, `rgba(${col}, 0)`);
    ctx.fillStyle = grad;
    ctx.beginPath();
    ctx.arc(x, y, r, 0, Math.PI * 2);
    ctx.fill();
  }
  ctx.restore();
}

function drawMountainRidge(ctx, w, h, yBase, amp, color, seed) {
  const rand = seededRandom(seed);
  ctx.fillStyle = color;
  ctx.beginPath();
  ctx.moveTo(0, h);
  ctx.lineTo(0, yBase);
  const steps = 14;
  for (let i = 1; i <= steps; i++) {
    const x = (i / steps) * w;
    const peak = Math.sin(i * 1.15 + seed) * amp * 0.55 + (rand() - 0.5) * amp;
    ctx.lineTo(x, yBase - Math.abs(peak));
  }
  ctx.lineTo(w, h);
  ctx.closePath();
  ctx.fill();
}

export function createBackdropTexture(themeId, width = 1600, height = 900) {
  const c = document.createElement('canvas');
  c.width = width;
  c.height = height;
  const ctx = c.getContext('2d');
  const rand = seededRandom(themeId.split('').reduce((a, ch) => a * 31 + ch.charCodeAt(0), 17));

  if (themeId === 'aurora-night') {
    const sky = ctx.createLinearGradient(0, 0, 0, height);
    sky.addColorStop(0.0, '#06111b');
    sky.addColorStop(0.35, '#0b2230');
    sky.addColorStop(0.68, '#13373a');
    sky.addColorStop(1.0, '#1f4544');
    ctx.fillStyle = sky;
    ctx.fillRect(0, 0, width, height);

    // Sweeping Northern Lights aurora curtains
    ctx.save();
    ctx.globalCompositeOperation = 'screen';
    const ribbons = [
      { y: 0.28, amp: 95, spread: 165, col1: 'rgba(72, 242, 198, 0.34)', col2: 'rgba(42, 178, 172, 0.08)' },
      { y: 0.20, amp: 70, spread: 130, col1: 'rgba(130, 110, 245, 0.24)', col2: 'rgba(75, 224, 196, 0.06)' },
      { y: 0.36, amp: 80, spread: 145, col1: 'rgba(110, 255, 185, 0.28)', col2: 'rgba(30, 150, 145, 0.04)' },
    ];
    for (let r = 0; r < ribbons.length; r++) {
      const rb = ribbons[r];
      for (let x = 0; x < width; x += 6) {
        const t = x / width;
        const waveY = height * rb.y
          + Math.sin(t * Math.PI * 2.4 + r * 1.7) * rb.amp
          + Math.cos(t * Math.PI * 5.2 + r) * (rb.amp * 0.25);
        const hCol = rb.spread * (0.65 + 0.5 * Math.sin(t * Math.PI * 3.1 + r * 2.2));
        const g = ctx.createLinearGradient(x, waveY - hCol, x, waveY + hCol * 0.45);
        g.addColorStop(0, 'rgba(0,0,0,0)');
        g.addColorStop(0.52, rb.col1);
        g.addColorStop(0.85, rb.col2);
        g.addColorStop(1, 'rgba(0,0,0,0)');
        ctx.fillStyle = g;
        ctx.fillRect(x, waveY - hCol, 8, hCol * 1.45);
      }
    }
    ctx.restore();

    drawStars(ctx, width, height, rand, 180, 0.70);
    drawMountainRidge(ctx, width, height, height * 0.78, 68, 'rgba(10, 26, 33, 0.62)', 11);
    drawMountainRidge(ctx, width, height, height * 0.84, 42, 'rgba(14, 34, 40, 0.78)', 29);
  } else if (themeId === 'arctic-starlight') {
    const sky = ctx.createLinearGradient(0, 0, 0, height);
    sky.addColorStop(0.0, '#0a1426');
    sky.addColorStop(0.38, '#162947');
    sky.addColorStop(0.72, '#27466b');
    sky.addColorStop(1.0, '#3e5e7d');
    ctx.fillStyle = sky;
    ctx.fillRect(0, 0, width, height);

    // Soft moonlit zenith glow
    const moonGlow = ctx.createRadialGradient(width * 0.22, height * 0.20, 12, width * 0.22, height * 0.20, width * 0.32);
    moonGlow.addColorStop(0, 'rgba(255, 246, 224, 0.30)');
    moonGlow.addColorStop(0.35, 'rgba(176, 210, 250, 0.12)');
    moonGlow.addColorStop(1, 'rgba(0, 0, 0, 0)');
    ctx.fillStyle = moonGlow;
    ctx.fillRect(0, 0, width, height);

    // Crisp crescent moon
    ctx.fillStyle = 'rgba(255, 249, 232, 0.92)';
    ctx.beginPath();
    ctx.arc(width * 0.22, height * 0.20, 26, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = '#11223b';
    ctx.beginPath();
    ctx.arc(width * 0.22 + 11, height * 0.20 - 5, 23, 0, Math.PI * 2);
    ctx.fill();

    drawStars(ctx, width, height, rand, 210, 0.72);
    drawBokehOrbs(ctx, width, height, rand, ['255, 214, 122', '255, 186, 98', '185, 222, 255'], 42);
    drawMountainRidge(ctx, width, height, height * 0.82, 56, 'rgba(16, 33, 56, 0.62)', 41);
  } else if (themeId === 'cozy-chalet') {
    const sky = ctx.createLinearGradient(0, 0, 0, height);
    sky.addColorStop(0.0, '#230d14');
    sky.addColorStop(0.38, '#4a1c22');
    sky.addColorStop(0.72, '#78342d');
    sky.addColorStop(1.0, '#9c563f');
    ctx.fillStyle = sky;
    ctx.fillRect(0, 0, width, height);

    // Warm fireplace champagne radial halo behind center tree
    const hearth = ctx.createRadialGradient(width * 0.5, height * 0.52, 30, width * 0.5, height * 0.52, width * 0.52);
    hearth.addColorStop(0, 'rgba(255, 214, 134, 0.34)');
    hearth.addColorStop(0.45, 'rgba(232, 132, 74, 0.16)');
    hearth.addColorStop(1, 'rgba(0, 0, 0, 0)');
    ctx.fillStyle = hearth;
    ctx.fillRect(0, 0, width, height);

    drawBokehOrbs(ctx, width, height, rand, ['255, 224, 145', '255, 178, 92', '255, 128, 96', '255, 245, 205'], 64);
    drawStars(ctx, width, height, rand, 65, 0.55);
  } else {
    // Default: Nordic Sunset (warm rose-terracotta dusk -> champagne peach -> soft ivory snow mist)
    const sky = ctx.createLinearGradient(0, 0, 0, height);
    sky.addColorStop(0.0, '#bf776b');
    sky.addColorStop(0.50, '#f3c59e');
    sky.addColorStop(0.80, '#efe3d5');
    sky.addColorStop(1.0, '#e8dcd0');
    ctx.fillStyle = sky;
    ctx.fillRect(0, 0, width, height);

    // Soft glowing horizon sun halo positioned lower behind the tree
    const sun = ctx.createRadialGradient(width * 0.5, height * 0.62, 24, width * 0.5, height * 0.62, width * 0.48);
    sun.addColorStop(0, 'rgba(255, 244, 224, 0.46)');
    sun.addColorStop(0.5, 'rgba(255, 213, 170, 0.18)');
    sun.addColorStop(1, 'rgba(255, 213, 170, 0)');
    ctx.fillStyle = sun;
    ctx.fillRect(0, 0, width, height);

    drawBokehOrbs(ctx, width, height, rand, ['255, 246, 228', '255, 222, 180'], 24);
    drawMountainRidge(ctx, width, height, height * 0.82, 48, 'rgba(186, 138, 122, 0.22)', 7);
  }

  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.needsUpdate = true;
  return tex;
}
