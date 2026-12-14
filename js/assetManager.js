/**
 * AssetManager — Shared GLTF/GLB caching, independent transform cloning,
 * Hanging-Anchor two-group swing rig, and safe resource disposal for Three.js.
 */
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';

export class AssetManager {
  constructor() {
    this.loader = new GLTFLoader();
    this.cache = new Map();      // url -> { scene, stats }
    this.inflight = new Map();   // url -> Promise
    this.loadMetrics = [];       // [{ url, ms, cached }]
  }

  /**
   * Loads a GLB once and caches its parsed scene graph and GPU buffers.
   */
  async loadGLB(url) {
    if (this.cache.has(url)) {
      return this.cache.get(url);
    }
    if (this.inflight.has(url)) {
      return this.inflight.get(url);
    }

    const t0 = performance.now();
    const promise = this.loader.loadAsync(url).then((gltf) => {
      const root = gltf.scene;
      let triangles = 0;
      const mats = new Set();

      root.traverse((obj) => {
        if (obj.isMesh) {
          obj.userData.sharedAsset = true;
          const geo = obj.geometry;
          if (geo) {
            triangles += geo.index ? geo.index.count / 3 : (geo.attributes.position?.count || 0) / 3;
          }
          const list = Array.isArray(obj.material) ? obj.material : [obj.material];
          list.forEach((m) => {
            if (m) {
              m.userData = m.userData || {};
              m.userData.sharedAsset = true;
              mats.add(m);
            }
          });
        }
      });

      const entry = {
        scene: root,
        stats: {
          triangles: Math.round(triangles),
          materialCount: mats.size,
          loadMs: +(performance.now() - t0).toFixed(1),
        },
      };
      this.cache.set(url, entry);
      this.inflight.delete(url);
      this.loadMetrics.push({ url, ms: entry.stats.loadMs, cached: false });
      return entry;
    }).catch((err) => {
      this.inflight.delete(url);
      throw err;
    });

    this.inflight.set(url, promise);
    return promise;
  }

  /**
   * Creates an independent ornament instance with a two-group Hanging Anchor rig:
   *   placementGroup (branch position + user yaw/rotation)
   *     └─ swingGroup (pivots around local 0,0,0 = top of hanging loop)
   *          └─ cloned GLB scene (geometry & base materials shared with cache)
   */
  async createInstance(url, { scale = 1.0, cloneMaterials = false } = {}) {
    const entry = await this.loadGLB(url);
    const cloned = entry.scene.clone(true);

    cloned.traverse((obj) => {
      if (obj.isMesh) {
        obj.userData.sharedAsset = true;
        if (cloneMaterials && obj.material) {
          obj.material = Array.isArray(obj.material)
            ? obj.material.map((m) => {
                const c = m.clone();
                c.userData = { ...m.userData, sharedAsset: false };
                return c;
              })
            : Object.assign(obj.material.clone(), { userData: { sharedAsset: false } });
        }
      }
    });

    const swingGroup = new THREE.Group();
    swingGroup.name = 'HangingSwingRig';
    swingGroup.userData.isSwingGroup = true;
    swingGroup.userData.swingPhase = Math.random() * Math.PI * 2;
    swingGroup.userData.swingAmp = 0.025 + Math.random() * 0.022;
    swingGroup.scale.setScalar(scale);
    swingGroup.add(cloned);

    return swingGroup;
  }

  /**
   * Ensures a mesh has an independent material copy before per-instance mutation.
   */
  static ensureUniqueMaterial(mesh) {
    if (!mesh || !mesh.material) return;
    if (Array.isArray(mesh.material)) {
      mesh.material = mesh.material.map((m) => {
        if (m.userData?.sharedAsset) {
          const c = m.clone();
          c.userData = { ...m.userData, sharedAsset: false };
          return c;
        }
        return m;
      });
    } else if (mesh.material.userData?.sharedAsset) {
      const c = mesh.material.clone();
      c.userData = { ...mesh.material.userData, sharedAsset: false };
      mesh.material = c;
    }
  }

  /**
   * Disposes only non-shared resources on an ornament instance so cached GLB assets stay intact.
   */
  static disposeInstance(root) {
    if (!root) return;
    const geos = new Set();
    const mats = new Set();
    const texs = new Set();

    root.traverse((o) => {
      if (o.isMesh || o.isSprite) {
        if (o.geometry && !o.userData?.sharedAsset) {
          geos.add(o.geometry);
        }
        if (o.material) {
          const list = Array.isArray(o.material) ? o.material : [o.material];
          for (const m of list) {
            if (m && !m.userData?.sharedAsset) {
              mats.add(m);
              if (m.map && !m.map.userData?.sharedAsset) texs.add(m.map);
            }
          }
        }
      }
    });
    geos.forEach((g) => g.dispose());
    mats.forEach((m) => m.dispose());
    texs.forEach((t) => t.dispose());
  }

  getSummary() {
    const totalMs = this.loadMetrics.reduce((s, m) => s + m.ms, 0);
    return {
      cachedModels: this.cache.size,
      totalLoadMs: +totalMs.toFixed(1),
      loads: [...this.loadMetrics],
    };
  }
}
