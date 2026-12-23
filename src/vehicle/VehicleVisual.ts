import * as THREE from 'three';
import type { TaxiStains } from '../fx/TaxiStains';
import { ArcadeVehicle } from './ArcadeVehicle';
import { ROAD_SURFACE_LIFT, getVehicleModel } from './VehicleModels';

/** Unlit indicators: smoked clear plastic, dark enough for the amber to stand out. */
const BLINKER_OFF = 0x6f6a66;

function createTaxiStripeTexture(): THREE.CanvasTexture {
  const canvas = document.createElement('canvas');
  canvas.width = 128;
  canvas.height = 32;
  const ctx = canvas.getContext('2d')!;
  ctx.fillStyle = '#f9c718';
  ctx.fillRect(0, 0, 128, 32);
  ctx.fillStyle = '#111111';
  ctx.fillRect(0, 4, 128, 2);
  ctx.fillRect(0, 26, 128, 2);
  for (let x = 0; x < 16; x++) {
    ctx.fillStyle = x % 2 === 0 ? '#111111' : '#ffffff';
    ctx.fillRect(x * 8, 8, 8, 8);
    ctx.fillStyle = x % 2 === 1 ? '#111111' : '#ffffff';
    ctx.fillRect(x * 8, 16, 8, 8);
  }
  const tex = new THREE.CanvasTexture(canvas);
  tex.wrapS = THREE.RepeatWrapping;
  tex.wrapT = THREE.ClampToEdgeWrapping;
  tex.flipY = false; // glTF texture coordinates start at the top
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

function createTaxiSignTexture(): THREE.CanvasTexture {
  const canvas = document.createElement('canvas');
  canvas.width = 160;
  canvas.height = 56;
  const ctx = canvas.getContext('2d')!;
  ctx.fillStyle = '#fff5b8';
  ctx.fillRect(0, 0, 160, 56);
  ctx.strokeStyle = '#111';
  ctx.lineWidth = 5;
  ctx.strokeRect(3, 3, 154, 50);
  ctx.fillStyle = '#111';
  ctx.font = '900 34px sans-serif';
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  ctx.fillText('TAXI', 80, 29);
  const tex = new THREE.CanvasTexture(canvas);
  tex.flipY = false;
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

function createPlateTexture(text: string): THREE.CanvasTexture {
  const canvas = document.createElement('canvas');
  canvas.width = 128;
  canvas.height = 48;
  const ctx = canvas.getContext('2d')!;
  ctx.fillStyle = '#f4f6f8';
  ctx.fillRect(0, 0, 128, 48);
  ctx.fillStyle = '#1565c0';
  ctx.fillRect(0, 0, 128, 11);
  ctx.strokeStyle = '#222';
  ctx.lineWidth = 3;
  ctx.strokeRect(2, 2, 124, 44);
  ctx.fillStyle = '#111';
  ctx.font = 'bold 24px monospace';
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  ctx.fillText(text, 64, 30);
  const tex = new THREE.CanvasTexture(canvas);
  tex.flipY = false;
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

/** Tiny sky-over-asphalt cube map that gives the windows and gloss black pillars something to reflect. */
function createReflectionTexture(): THREE.CubeTexture {
  const size = 16;
  const zenith = new THREE.Color(0x4f9fe0);
  const horizon = new THREE.Color(0xd8eefb);
  const ground = new THREE.Color(0x4b4f52);
  const color = new THREE.Color();
  const faces = Array.from({ length: 6 }, (_, face) => {
    const data = new Uint8Array(size * size * 4);
    for (let y = 0; y < size; y++) {
      for (let x = 0; x < size; x++) {
        const u = (2 * (x + 0.5)) / size - 1;
        const v = (2 * (y + 0.5)) / size - 1;
        const up = (face === 2 ? 1 : face === 3 ? -1 : -v) / Math.hypot(1, u, v);
        if (up > 0) color.lerpColors(horizon, zenith, Math.min(1, up * 1.4));
        else color.copy(ground);
        const o = (y * size + x) * 4;
        data[o] = color.r * 255;
        data[o + 1] = color.g * 255;
        data[o + 2] = color.b * 255;
        data[o + 3] = 255;
      }
    }
    const tex = new THREE.DataTexture(data, size, size);
    tex.needsUpdate = true;
    return tex;
  });
  const cube = new THREE.CubeTexture(faces as unknown as HTMLImageElement[]);
  cube.magFilter = THREE.LinearFilter;
  cube.minFilter = THREE.LinearFilter;
  cube.generateMipmaps = false;
  cube.needsUpdate = true;
  return cube;
}

/**
 * "Yellow Classic" taxi visual (§5.4): a saloon in the shape of a 2020 Mazda 6, modelled in Blender. The game
 * supplies the materials so it can drive the lamps, the ghost effect and the drawn textures.
 */
export class VehicleVisual {
  public readonly root = new THREE.Group();
  private readonly bodyTiltGroup = new THREE.Group();
  private readonly wheelPivots: THREE.Group[] = [];
  private readonly wheelMeshes: THREE.Group[] = [];
  private readonly brakeLightMat: THREE.MeshBasicMaterial;
  private readonly leftBlinkerMat: THREE.MeshBasicMaterial;
  private readonly rightBlinkerMat: THREE.MeshBasicMaterial;
  private readonly bodyMat: THREE.MeshPhongMaterial;
  private readonly glassMat: THREE.MeshPhongMaterial;
  private readonly roofMat: THREE.MeshPhongMaterial;
  private readonly flameLeft: THREE.Mesh;
  private readonly flameRight: THREE.Mesh;
  private readonly flameMat: THREE.MeshBasicMaterial;
  private blinkerPhase = 0;

  private readonly tmpPos = new THREE.Vector3();
  private readonly tmpQuat = new THREE.Quaternion();

  /** @param stains shows blood on the body, if there is any */
  constructor(
    private readonly vehicle: ArcadeVehicle,
    stains?: TaxiStains
  ) {
    const cfg = vehicle.vehicleStats.config;
    const model = getVehicleModel('taxi');
    if (!model) throw new Error('The taxi model is not loaded: await loadVehicleModels() first');
    this.root.add(this.bodyTiltGroup);

    // The body origin rides at the rigid-body centre; at rest the springs sit partly compressed,
    // so derive the ground line the model stands on from the config.
    const staticComp = Math.min(
      cfg.suspensionRestLength * 0.9,
      (cfg.mass * 9.81) / (4 * cfg.suspensionStiffness)
    );
    const wheelCenterY = cfg.wheelMountY - (cfg.suspensionRestLength - staticComp);
    const groundY = wheelCenterY - cfg.wheelRadius;

    const reflection = createReflectionTexture();
    this.bodyMat = new THREE.MeshPhongMaterial({
      color: 0xffc400,
      emissive: 0x2e1c00, // keeps the yellow warm in the shade
      specular: 0x886633,
      shininess: 90,
      vertexColors: true,
    });
    this.roofMat = new THREE.MeshPhongMaterial({
      color: 0x111316,
      specular: 0x666666,
      shininess: 110,
      envMap: reflection,
      reflectivity: 0.07,
      combine: THREE.MixOperation,
    });
    this.glassMat = new THREE.MeshPhongMaterial({
      color: 0x1b2b38,
      specular: 0x99ccff,
      shininess: 110,
      envMap: reflection,
      reflectivity: 0.16,
      combine: THREE.MixOperation,
    });
    this.brakeLightMat = new THREE.MeshBasicMaterial({ color: 0x770000 });
    this.leftBlinkerMat = new THREE.MeshBasicMaterial({ color: BLINKER_OFF });
    this.rightBlinkerMat = new THREE.MeshBasicMaterial({ color: BLINKER_OFF });
    const detailsMat = new THREE.MeshPhongMaterial({ vertexColors: true, specular: 0x555555, shininess: 70 });
    // Wheels turn, so the stains of the body are not for them
    const wheelMat = detailsMat.clone();
    const materials: Record<string, THREE.Material> = {
      Paint: this.bodyMat,
      Roof: this.roofMat,
      Glass: this.glassMat,
      Details: detailsMat,
      BrakeLight: this.brakeLightMat,
      BlinkerLeft: this.leftBlinkerMat,
      BlinkerRight: this.rightBlinkerMat,
      Headlight: new THREE.MeshBasicMaterial({ color: 0xfff8d2 }),
      Reverse: new THREE.MeshBasicMaterial({ color: 0xe8f0f8 }),
      Checker: new THREE.MeshPhongMaterial({ map: createTaxiStripeTexture(), specular: 0x333333, shininess: 30 }),
      Sign: new THREE.MeshBasicMaterial({ map: createTaxiSignTexture() }),
      Plate: new THREE.MeshBasicMaterial({ map: createPlateTexture('RAXI-01') }),
    };
    for (const name of ['Paint', 'Roof', 'Glass', 'Details', 'Checker']) stains?.showOn(materials[name]);
    for (const [name, geo] of model.parts) {
      const mesh = new THREE.Mesh(geo, materials[name] ?? detailsMat);
      mesh.position.y = groundY;
      mesh.castShadow = name === 'Paint' || name === 'Roof' || name === 'Glass' || name === 'Details';
      mesh.receiveShadow = name === 'Paint';
      this.bodyTiltGroup.add(mesh);
    }

    // Nitro boost & drift-exit exhaust flames (one per tailpipe)
    const flameGeo = new THREE.ConeGeometry(0.14, 1.1, 8);
    flameGeo.rotateX(Math.PI * 0.5);
    this.flameMat = new THREE.MeshBasicMaterial({ color: 0x33ddff, transparent: true, opacity: 0.85 });
    this.flameLeft = new THREE.Mesh(flameGeo, this.flameMat);
    this.flameLeft.position.set(-0.65, groundY + 0.322, 2.97);
    this.flameLeft.visible = false;
    this.flameRight = new THREE.Mesh(flameGeo, this.flameMat);
    this.flameRight.position.set(0.65, groundY + 0.322, 2.97);
    this.flameRight.visible = false;
    this.bodyTiltGroup.add(this.flameLeft, this.flameRight);

    const halfTrack = Math.abs(model.wheelCenters[0].x);
    for (const w of vehicle.wheels) {
      const pivot = new THREE.Group();
      // The physics track is wider than the bodywork, so the drawn wheels sit where the model has them.
      pivot.position.set(Math.sign(w.localMount.x) * halfTrack, w.localMount.y, w.localMount.z);
      const wheelGroup = new THREE.Group();
      const wheel = new THREE.Mesh(model.wheelGeo, wheelMat);
      wheel.castShadow = true;
      // The model's rim faces +X; turn it around on the left-hand side.
      wheel.rotation.y = w.localMount.x < 0 ? Math.PI : 0;
      wheelGroup.add(wheel);
      pivot.add(wheelGroup);
      this.root.add(pivot);
      this.wheelPivots.push(pivot);
      this.wheelMeshes.push(wheelGroup);
    }
  }

  update(alpha: number, dt: number): void {
    this.vehicle.getInterpolatedTransform(alpha, this.tmpPos, this.tmpQuat);
    this.root.position.copy(this.tmpPos);
    this.root.position.y += ROAD_SURFACE_LIFT;
    this.root.quaternion.copy(this.tmpQuat);

    this.bodyTiltGroup.rotation.z = this.vehicle.visualRoll;
    this.bodyTiltGroup.rotation.x = this.vehicle.visualPitch;
    // Extra squat while in Drift Mode
    this.bodyTiltGroup.position.y = -this.vehicle.driftBlend * 0.055;

    const rest = this.vehicle.vehicleStats.config.suspensionRestLength;
    for (let i = 0; i < this.vehicle.wheels.length; i++) {
      const w = this.vehicle.wheels[i];
      const pivot = this.wheelPivots[i];
      const wheelMesh = this.wheelMeshes[i];

      const travelY = w.grounded ? -(rest - w.compression) : -rest;
      pivot.position.y = w.localMount.y + travelY;
      pivot.rotation.y = w.isFront ? this.vehicle.visualWheelSteerAngle : 0;
      wheelMesh.rotation.x = -w.spinAngle;
    }

    this.brakeLightMat.color.setHex(this.vehicle.isBraking ? 0xff1e1e : 0x770000);

    this.blinkerPhase += dt * 7.0;
    const blinkOn = Math.sin(this.blinkerPhase * Math.PI) > 0;
    this.leftBlinkerMat.color.setHex(
      this.vehicle.blinker === 'left' && blinkOn ? 0xffaa00 : BLINKER_OFF
    );
    this.rightBlinkerMat.color.setHex(
      this.vehicle.blinker === 'right' && blinkOn ? 0xffaa00 : BLINKER_OFF
    );

    const ghostOpacity = this.vehicle.isGhost ? 0.42 : 1.0;
    this.bodyMat.transparent = this.vehicle.isGhost;
    this.bodyMat.opacity = ghostOpacity;
    this.glassMat.transparent = this.vehicle.isGhost;
    this.glassMat.opacity = ghostOpacity;
    this.roofMat.transparent = this.vehicle.isGhost;
    this.roofMat.opacity = ghostOpacity;

    const showNitro = this.vehicle.isBoosting;
    const showExitSurge = !showNitro && this.vehicle.driftExitBoostTimer > 0 && !this.vehicle.isDriftMode;
    const showFlame = showNitro || showExitSurge;
    this.flameLeft.visible = showFlame;
    this.flameRight.visible = showFlame;
    if (showFlame) {
      this.flameMat.color.setHex(showNitro ? 0x33ddff : 0xffaa22);
      const scaleMult = showNitro ? 1.0 : 0.65;
      const flicker = (0.8 + Math.random() * 0.45) * scaleMult;
      this.flameLeft.scale.set(scaleMult, scaleMult, flicker);
      this.flameRight.scale.set(scaleMult, scaleMult, flicker);
    }
  }
}
