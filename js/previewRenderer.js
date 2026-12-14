/**
 * PreviewRenderer — Single shared interactive 360-degree WebGL model preview canvas.
 * Avoids running separate permanent WebGL contexts per catalog card.
 * Supports mouse & touch OrbitControls and clean model swapping without leaking cached GLBs.
 */
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { AssetManager } from './assetManager.js';

export class PreviewRenderer {
  constructor(containerEl) {
    this.container = containerEl;
    this.currentModel = null;
    this.rafId = null;
    this.disposed = false;

    const w = Math.max(containerEl.clientWidth || 260, 180);
    const h = Math.max(containerEl.clientHeight || 190, 160);

    this.renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.75));
    this.renderer.setSize(w, h);
    this.renderer.outputColorSpace = THREE.SRGBColorSpace;
    this.renderer.toneMapping = THREE.ACESFilmicToneMapping;
    this.renderer.toneMappingExposure = 1.22;
    this.container.appendChild(this.renderer.domElement);

    this.scene = new THREE.Scene();
    const pmrem = new THREE.PMREMGenerator(this.renderer);
    const env = new RoomEnvironment();
    this.envRT = pmrem.fromScene(env, 0.04);
    this.scene.environment = this.envRT.texture;
    env.dispose();
    pmrem.dispose();

    this.camera = new THREE.PerspectiveCamera(36, w / h, 0.05, 40);
    this.camera.position.set(0.75, 0.25, 2.35);

    this.controls = new OrbitControls(this.camera, this.renderer.domElement);
    this.controls.enableDamping = true;
    this.controls.enablePan = false;
    this.controls.autoRotate = true;
    this.controls.autoRotateSpeed = 1.8;
    this.controls.minDistance = 1.1;
    this.controls.maxDistance = 4.5;

    this.scene.add(new THREE.HemisphereLight(0xfff4e2, 0x8999a8, 1.5));
    const key = new THREE.DirectionalLight(0xffe5c2, 2.3);
    key.position.set(2.5, 4, 3.5);
    this.scene.add(key);
    const rim = new THREE.DirectionalLight(0xd2e7ff, 1.1);
    rim.position.set(-3, 2, -3);
    this.scene.add(rim);

    this.resizeObserver = new ResizeObserver(() => this.resize());
    this.resizeObserver.observe(this.container);

    this._animate = this._animate.bind(this);
    this._animate();
  }

  resize() {
    if (this.disposed) return;
    const w = this.container.clientWidth;
    const h = this.container.clientHeight;
    if (w > 20 && h > 20) {
      this.camera.aspect = w / h;
      this.camera.updateProjectionMatrix();
      this.renderer.setSize(w, h);
    }
  }

  setModel(object3D) {
    if (this.currentModel) {
      this.scene.remove(this.currentModel);
      AssetManager.disposeInstance(this.currentModel);
      this.currentModel = null;
    }
    if (!object3D) return;

    this.currentModel = object3D;
    this.scene.add(object3D);

    // Frame model smoothly centered with full head-to-toe padding in preview viewport
    const box = new THREE.Box3().setFromObject(object3D);
    const center = box.getCenter(new THREE.Vector3());
    const size = box.getSize(new THREE.Vector3());
    const vFov = THREE.MathUtils.degToRad(this.camera.fov);
    const fitH = (Math.max(size.y, 0.4) * 0.5) / Math.tan(vFov * 0.5);
    const fitW = (Math.max(size.x, 0.4) * 0.5) / (Math.tan(vFov * 0.5) * Math.max(this.camera.aspect, 0.6));
    const dist = Math.max(fitH, fitW) * 1.38 + Math.max(size.z, 0.4) * 0.5;

    this.controls.target.copy(center);
    this.camera.position.copy(center).add(new THREE.Vector3(0.32, 0.14, 1.0).normalize().multiplyScalar(dist));
    this.controls.update();
  }

  _animate() {
    if (this.disposed) return;
    this.rafId = requestAnimationFrame(this._animate);
    if (this.container.offsetParent !== null) {
      this.controls.update();
      this.renderer.render(this.scene, this.camera);
    }
  }

  dispose() {
    this.disposed = true;
    cancelAnimationFrame(this.rafId);
    this.resizeObserver.disconnect();
    if (this.currentModel) {
      this.scene.remove(this.currentModel);
      AssetManager.disposeInstance(this.currentModel);
    }
    this.envRT?.dispose();
    this.controls.dispose();
    this.renderer.dispose();
  }
}
