// Product viewer for three.js. Copy it into the project and pass it a THREE.Object3D.
// Tested with three 0.188.0. No loop runs while nothing moves; the page keeps its own scrolling.
// Usage, only after the visitor asks for 3D or the stage comes near:
//   const { mountProduct } = await import("./product-viewer.js");
//   const view = mountProduct(stage, product);  // stage needs a size in CSS
//   view.turn(Math.PI / 6);                     // buttons and arrow keys
//   view.invalidate();                          // after changing a color or part
//   view.dispose();                             // when the stage goes away
import * as THREE from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { RoomEnvironment } from "three/addons/environments/RoomEnvironment.js";

export function mountProduct(stage, product, { zoom = false } = {}) {
  const renderer = new THREE.WebGLRenderer({ alpha: true, antialias: true });
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  renderer.toneMapping = THREE.NeutralToneMapping; // keeps the product's real colors
  const canvas = renderer.domElement;
  stage.append(canvas);

  const scene = new THREE.Scene();
  const pmrem = new THREE.PMREMGenerator(renderer);
  const room = new RoomEnvironment();
  const environment = pmrem.fromScene(room, 0.04);
  scene.environment = environment.texture;
  room.dispose();
  pmrem.dispose();
  scene.add(product);

  // Frame the product from its own size.
  const box = new THREE.Box3().setFromObject(product);
  const sphere = box.getBoundingSphere(new THREE.Sphere());
  const camera = new THREE.PerspectiveCamera(28, 1, sphere.radius / 50, sphere.radius * 50);
  const controls = new OrbitControls(camera, canvas);
  controls.target.copy(sphere.center);
  controls.enablePan = false;
  controls.enableZoom = zoom; // the wheel keeps scrolling the page
  controls.maxPolarAngle = Math.PI / 2;
  canvas.style.touchAction = "pan-y"; // a vertical swipe still scrolls

  // Draw only when something changed.
  let queued = 0;
  const draw = () => { queued = 0; renderer.render(scene, camera); };
  const invalidate = () => { queued ||= requestAnimationFrame(draw); };
  controls.addEventListener("change", invalidate);

  const resize = new ResizeObserver(() => {
    const { clientWidth: w, clientHeight: h } = stage;
    if (!w || !h) return;
    renderer.setSize(w, h);
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
    const fov = THREE.MathUtils.degToRad(camera.fov) / 2;
    const distance = (sphere.radius * 1.05) / Math.sin(Math.min(fov, Math.atan(Math.tan(fov) * camera.aspect)));
    const direction = camera.position.lengthSq()
      ? camera.position.clone().sub(controls.target).normalize()
      : new THREE.Vector3(0.5, 0.25, 1).normalize();
    camera.position.copy(controls.target).addScaledVector(direction, distance);
    controls.update();
    draw();
  });
  resize.observe(stage);

  return {
    invalidate,
    turn(angle) { // for the arrow keys and visible buttons
      const offset = camera.position.clone().sub(controls.target);
      camera.position.copy(controls.target).add(offset.applyAxisAngle(THREE.Object3D.DEFAULT_UP, angle));
      controls.update();
    },
    dispose() {
      cancelAnimationFrame(queued);
      resize.disconnect();
      controls.dispose();
      product.traverse((part) => {
        part.geometry?.dispose();
        for (const material of [part.material ?? []].flat()) {
          for (const value of Object.values(material)) if (value?.isTexture) value.dispose();
          material.dispose();
        }
      });
      environment.dispose();
      renderer.dispose();
      canvas.remove();
    },
  };
}
