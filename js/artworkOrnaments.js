/**
 * ArtworkOrnaments — Original image-based NomPong ornaments & unaltered QR card.
 * Intentionally distinct from the 3D character collection.
 * Preserves exact original artwork proportions, colors, transparency, and QR quiet zone.
 * Follows the Hanging Anchor Standard (origin 0,0,0 at top of hanging loop, geometry below Y <= 0).
 */
import * as THREE from 'three';

const textureCache = new Map();

function loadArtworkTexture(url) {
  if (textureCache.has(url)) {
    return textureCache.get(url);
  }
  const p = new Promise((resolve) => {
    const img = new Image();
    img.crossOrigin = 'anonymous';
    img.onload = () => {
      const tex = new THREE.Texture(img);
      tex.colorSpace = THREE.SRGBColorSpace;
      tex.anisotropy = 4;
      tex.needsUpdate = true;
      tex.userData.sharedAsset = true;
      resolve({ tex, width: img.naturalWidth || 1, height: img.naturalHeight || 1 });
    };
    img.onerror = () => resolve(null);
    img.src = url;
  });
  textureCache.set(url, p);
  return p;
}

function makeHangingLoop(yTop = 0.0, radius = 0.058, tube = 0.012) {
  const mat = new THREE.MeshStandardMaterial({ color: 0xdfb45e, metalness: 0.9, roughness: 0.22 });
  const loop = new THREE.Mesh(new THREE.TorusGeometry(radius, tube, 10, 24), mat);
  loop.position.y = yTop - radius - tube;
  const collar = new THREE.Mesh(new THREE.CylinderGeometry(0.038, 0.044, 0.045, 18), mat);
  collar.position.y = yTop - radius * 2 - tube * 1.4;
  const g = new THREE.Group();
  g.add(loop, collar);
  return g;
}

function roundedRectShape(w, h, r) {
  const s = new THREE.Shape();
  const hw = w / 2, hh = h / 2;
  s.moveTo(-hw + r, -hh);
  s.lineTo(hw - r, -hh);
  s.quadraticCurveTo(hw, -hh, hw, -hh + r);
  s.lineTo(hw, hh - r);
  s.quadraticCurveTo(hw, hh, hw - r, hh);
  s.lineTo(-hw + r, hh);
  s.quadraticCurveTo(-hw, hh, -hw, hh - r);
  s.lineTo(-hw, -hh + r);
  s.quadraticCurveTo(-hw, -hh, -hw + r, -hh);
  return s;
}

/**
 * Creates a physical 3D original-artwork ornament anchored at Y=0 top of hanging loop.
 */
export async function createArtworkOrnament(item) {
  const swingGroup = new THREE.Group();
  swingGroup.userData.isSwingGroup = true;
  swingGroup.userData.swingPhase = Math.random() * Math.PI * 2;
  swingGroup.userData.swingAmp = 0.028;

  const loaded = await loadArtworkTexture(item.artworkPath);
  const aspect = loaded ? loaded.width / loaded.height : 1.0;
  const bodyH = 0.88;
  const bodyW = Math.min(1.05, Math.max(0.62, bodyH * aspect));
  const centerY = -0.14 - bodyH / 2;

  swingGroup.add(makeHangingLoop(0.0));

  if (item.style === 'acrylic') {
    // Physical beveled clear acrylic slab with front artwork (transparent PNG/WebP preserved) + pearl rear
    const shape = roundedRectShape(bodyW + 0.09, bodyH + 0.09, 0.14);
    const slabGeo = new THREE.ExtrudeGeometry(shape, {
      depth: 0.055,
      bevelEnabled: true,
      bevelSize: 0.018,
      bevelThickness: 0.018,
      bevelSegments: 3,
    });
    slabGeo.center();
    const acrylicMat = new THREE.MeshPhysicalMaterial({
      color: 0xf7fbff,
      roughness: 0.08,
      metalness: 0.0,
      transmission: 0.72,
      thickness: 0.08,
      clearcoat: 1.0,
      clearcoatRoughness: 0.05,
      transparent: true,
      opacity: 0.42,
    });
    const slab = new THREE.Mesh(slabGeo, acrylicMat);
    slab.position.y = centerY;
    swingGroup.add(slab);

    // Subtle cream-pearl backer inside acrylic so art reads brightly on dark pine needles
    const backPlane = new THREE.Mesh(
      new THREE.PlaneGeometry(bodyW, bodyH),
      new THREE.MeshStandardMaterial({ color: 0xfff8f0, roughness: 0.45, metalness: 0.05 })
    );
    backPlane.position.set(0, centerY, -0.028);
    backPlane.rotation.y = Math.PI;
    swingGroup.add(backPlane);

    if (loaded) {
      const artMat = new THREE.MeshBasicMaterial({ map: loaded.tex, transparent: true, alphaTest: 0.03 });
      const frontArt = new THREE.Mesh(new THREE.PlaneGeometry(bodyW, bodyH), artMat);
      frontArt.position.set(0, centerY, 0.048);
      swingGroup.add(frontArt);
    }
  } else if (item.style === 'pendant') {
    // Beveled brushed-gold circular/oval pendant bezel
    const r = 0.46;
    const bezelMat = new THREE.MeshStandardMaterial({ color: 0xe3b95c, metalness: 0.88, roughness: 0.24 });
    const rim = new THREE.Mesh(new THREE.TorusGeometry(r, 0.036, 14, 42), bezelMat);
    rim.position.y = centerY;
    const disk = new THREE.Mesh(new THREE.CylinderGeometry(r - 0.01, r - 0.01, 0.05, 42), new THREE.MeshStandardMaterial({ color: 0xfff8f0, roughness: 0.35 }));
    disk.rotation.x = Math.PI / 2;
    disk.position.y = centerY;
    swingGroup.add(rim, disk);

    if (loaded) {
      const wFit = aspect >= 1 ? r * 1.62 : r * 1.62 * aspect;
      const hFit = aspect >= 1 ? (r * 1.62) / aspect : r * 1.62;
      const artMat = new THREE.MeshBasicMaterial({ map: loaded.tex, transparent: true, alphaTest: 0.03 });
      const front = new THREE.Mesh(new THREE.PlaneGeometry(wFit, hFit), artMat);
      front.position.set(0, centerY, 0.028);
      const back = new THREE.Mesh(new THREE.PlaneGeometry(wFit, hFit), artMat);
      back.position.set(0, centerY, -0.028);
      back.rotation.y = Math.PI;
      swingGroup.add(front, back);
    }
  } else if (item.style === 'qr') {
    // Exact 1:1 QR card preserving full quiet zone & crisp un-distorted proportions
    const side = 0.88;
    const frameMat = new THREE.MeshStandardMaterial({ color: 0xd9ae57, metalness: 0.82, roughness: 0.26 });
    const cardMat = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.35 });
    const backing = new THREE.Mesh(new THREE.BoxGeometry(side + 0.10, side + 0.10, 0.055), frameMat);
    backing.position.y = centerY;
    const inner = new THREE.Mesh(new THREE.BoxGeometry(side + 0.03, side + 0.03, 0.062), cardMat);
    inner.position.y = centerY;
    swingGroup.add(backing, inner);

    if (loaded) {
      // Exact 1:1 plane with linear/nearest crispness — NO cropping of quiet zone!
      const qrMat = new THREE.MeshBasicMaterial({ map: loaded.tex });
      const front = new THREE.Mesh(new THREE.PlaneGeometry(side, side), qrMat);
      front.position.set(0, centerY, 0.034);
      const back = new THREE.Mesh(new THREE.PlaneGeometry(side, side), qrMat);
      back.position.set(0, centerY, -0.034);
      back.rotation.y = Math.PI;
      swingGroup.add(front, back);
    }
  } else {
    // Framed artwork or laminated sticker-style ornament
    const frameColor = item.style === 'framed' ? 0x7c4a2b : 0xfff7ec;
    const pad = item.style === 'framed' ? 0.12 : 0.06;
    const frame = new THREE.Mesh(
      new THREE.BoxGeometry(bodyW + pad, bodyH + pad, 0.065),
      new THREE.MeshStandardMaterial({ color: frameColor, roughness: 0.42, metalness: item.style === 'framed' ? 0.12 : 0.05 })
    );
    frame.position.y = centerY;
    swingGroup.add(frame);

    const matBoard = new THREE.Mesh(
      new THREE.PlaneGeometry(bodyW + 0.02, bodyH + 0.02),
      new THREE.MeshStandardMaterial({ color: 0xfffaf3, roughness: 0.7 })
    );
    matBoard.position.set(0, centerY, 0.035);
    swingGroup.add(matBoard);

    if (loaded) {
      const artMat = new THREE.MeshBasicMaterial({ map: loaded.tex, transparent: true, alphaTest: 0.03 });
      const front = new THREE.Mesh(new THREE.PlaneGeometry(bodyW, bodyH), artMat);
      front.position.set(0, centerY, 0.038);
      swingGroup.add(front);
    }
  }

  return swingGroup;
}
