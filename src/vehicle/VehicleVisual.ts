import * as THREE from 'three';
import { EventBus } from '../core/EventBus';
import { Flame } from '../fx/Flame';
import { AfterImages, createGhostMaterial } from '../fx/ghostMaterial';
import type { TaxiStains } from '../fx/TaxiStains';
import { ArcadeVehicle, BARREL_ROLL_TIME, MONSTER } from './ArcadeVehicle';
import { PartsState, PowerParts } from './parts/PowerParts';
import { Swing } from './parts/Swing';
import { Dents } from './Dents';
import type { Rumble } from './Rumble';
import { ROAD_SURFACE_LIFT, getVehicleModel } from './VehicleModels';

/** Unlit indicators: smoked clear plastic, dark enough for the amber to stand out. */
const BLINKER_OFF = 0x6f6a66;

/** Height above the road that the taxi turns around in a barrel roll */
const ROLL_AXIS = 0.75;
/** Height above the road where rams and springs meet the body, just below the bonnet */
const STRUT_TOP = 0.9;
const STEP = 1 / 60;
/** Metres by which the body is pushed in at most: wheels and powers stay where they are */
const DEEPEST_DENT = 0.2;
/** How far rough ground throws the body about on its springs: metres up and down, radians to the sides and nodding */
const RUMBLE = { bounce: 0.05, roll: 0.04, pitch: 0.02 };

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
 * supplies the materials so it can drive the lamps, the ghost effect and the drawn textures. The parts of
 * the powers are bolted on by PowerParts.
 */
export class VehicleVisual {
  public readonly root = new THREE.Group();
  public readonly parts: PowerParts;
  /** Extra height the camera needs to look over the taxi and what is piled up on it */
  public cameraRaise = 0;
  /** What rough ground does to the taxi */
  public rumble: Rumble | null = null;

  private readonly car = new THREE.Group();
  private readonly bodyTiltGroup = new THREE.Group();
  private readonly wheelPivots: THREE.Group[] = [];
  private readonly wheelMeshes: THREE.Group[] = [];
  private readonly wheels: THREE.Mesh[] = [];
  private readonly brakeLightMat: THREE.MeshBasicMaterial;
  private readonly leftBlinkerMat: THREE.MeshBasicMaterial;
  private readonly rightBlinkerMat: THREE.MeshBasicMaterial;
  private readonly groundY: number;
  private readonly halfTrack: number;
  private blinkerPhase = 0;

  /** The taxi's own meshes with what they are normally made of, for turning into a ghost and back */
  private readonly surfaces: Array<{ mesh: THREE.Mesh; material: THREE.Material; shadow: boolean }> = [];
  private readonly ghost = createGhostMaterial();
  private readonly afterImages: AfterImages;
  private ghostly = false;
  private readonly dents: Dents;

  private readonly exhausts: Flame[] = [];
  private readonly rocket = new Flame(0.4, 4.4, { hot: 0xffe9a8, tip: 0xff4a12, diamonds: true });
  /** Left and right side jets of the barrel roll */
  private readonly jets = [-1, 1].map(() => new Flame(0.11, 1.5, { hot: 0xbdf3ff, tip: 0x3d7bff }));
  private readonly wheelGap = [0.6, 0.6, 0.6, 0.6];
  /** Leans with the body; its origin is the point on the road below the taxi */
  private readonly frame = new THREE.Group();
  private readonly rise = new Swing(1.9, 0.32);
  private readonly stance = new Swing(1.6, 0.25);

  private readonly tmpPos = new THREE.Vector3();
  private readonly tmpQuat = new THREE.Quaternion();
  private readonly turn = new THREE.Quaternion();
  private readonly axis = new THREE.Vector3();

  /** @param stains shows blood on the body, if there is any */
  constructor(
    private readonly vehicle: ArcadeVehicle,
    events: EventBus,
    stains?: TaxiStains
  ) {
    const cfg = vehicle.vehicleStats.config;
    const model = getVehicleModel('taxi');
    if (!model) throw new Error('The taxi model is not loaded: await loadVehicleModels() first');
    this.root.add(this.car);
    this.car.add(this.bodyTiltGroup);

    // The body origin rides at the rigid-body centre; at rest the springs sit partly compressed,
    // so derive the ground line the model stands on from the config.
    const staticComp = Math.min(
      cfg.suspensionRestLength * 0.9,
      (cfg.mass * 9.81) / (4 * cfg.suspensionStiffness)
    );
    const wheelCenterY = cfg.wheelMountY - (cfg.suspensionRestLength - staticComp);
    const groundY = wheelCenterY - cfg.wheelRadius;
    this.groundY = groundY;

    const reflection = createReflectionTexture();
    this.brakeLightMat = new THREE.MeshBasicMaterial({ color: 0x770000 });
    this.leftBlinkerMat = new THREE.MeshBasicMaterial({ color: BLINKER_OFF });
    this.rightBlinkerMat = new THREE.MeshBasicMaterial({ color: BLINKER_OFF });
    const detailsMat = new THREE.MeshPhongMaterial({ vertexColors: true, specular: 0x555555, shininess: 70 });
    // Wheels turn, so the stains of the body are not for them
    const wheelMat = detailsMat.clone();
    const materials: Record<string, THREE.Material> = {
      Paint: new THREE.MeshPhongMaterial({
        color: 0xffc400,
        emissive: 0x2e1c00, // keeps the yellow warm in the shade
        specular: 0x886633,
        shininess: 90,
        vertexColors: true,
      }),
      Roof: new THREE.MeshPhongMaterial({
        color: 0x111316,
        specular: 0x666666,
        shininess: 110,
        envMap: reflection,
        reflectivity: 0.07,
        combine: THREE.MixOperation,
      }),
      Glass: new THREE.MeshPhongMaterial({
        color: 0x1b2b38,
        specular: 0x99ccff,
        shininess: 110,
        envMap: reflection,
        reflectivity: 0.16,
        combine: THREE.MixOperation,
      }),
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
    const shell: THREE.Mesh[] = [];
    for (const [name, geo] of model.parts) {
      const mesh = new THREE.Mesh(geo, materials[name] ?? detailsMat);
      mesh.position.y = groundY;
      mesh.castShadow = name === 'Paint' || name === 'Roof' || name === 'Glass' || name === 'Details';
      mesh.receiveShadow = name === 'Paint';
      this.bodyTiltGroup.add(mesh);
      this.surfaces.push({ mesh, material: mesh.material, shadow: mesh.castShadow });
      if (name === 'Paint' || name === 'Glass') shell.push(mesh);
    }

    this.dents = new Dents(this.surfaces.map(({ mesh }) => mesh), DEEPEST_DENT);

    this.halfTrack = Math.abs(model.wheelCenters[0].x);
    for (const w of vehicle.wheels) {
      const pivot = new THREE.Group();
      // The physics track is wider than the bodywork, so the drawn wheels sit where the model has them.
      pivot.position.set(Math.sign(w.localMount.x) * this.halfTrack, w.localMount.y, w.localMount.z);
      const wheelGroup = new THREE.Group();
      const wheel = new THREE.Mesh(model.wheelGeo, wheelMat);
      wheel.castShadow = true;
      // The model's rim faces +X; turn it around on the left-hand side.
      wheel.rotation.y = w.localMount.x < 0 ? Math.PI : 0;
      wheelGroup.add(wheel);
      pivot.add(wheelGroup);
      this.car.add(pivot);
      this.wheelPivots.push(pivot);
      this.wheelMeshes.push(wheelGroup);
      this.wheels.push(wheel);
      this.surfaces.push({ mesh: wheel, material: wheelMat, shadow: true });
    }

    this.afterImages = new AfterImages(shell, [0.06, 0.13, 0.21]);
    this.root.add(this.afterImages.group);

    // Everything the powers add is modelled around the point on the road below the taxi
    const { frame } = this;
    frame.position.y = groundY;
    this.bodyTiltGroup.add(frame);
    for (const x of [-0.65, 0.65]) {
      const flame = new Flame(0.17, 2.1, { hot: 0x9df0ff, tip: 0x2f6bff });
      flame.mesh.position.set(x, 0.322, 2.44);
      this.exhausts.push(flame);
      frame.add(flame.mesh);
    }
    this.rocket.mesh.position.set(0, 1.36, 2.96);
    frame.add(this.rocket.mesh);
    this.jets.forEach((jet, i) => {
      const side = i === 0 ? -1 : 1;
      jet.mesh.position.set(side * 1.04, 0.2, -0.62);
      jet.mesh.quaternion.setFromUnitVectors(new THREE.Vector3(0, 0, 1), new THREE.Vector3(side * 0.6, -0.8, 0));
      frame.add(jet.mesh);
    });
    this.parts = new PowerParts({ body: frame, hubs: this.wheelPivots, wheels: this.wheelMeshes }, events);
  }

  /**
   * Crumples the bodywork around a place in the world.
   * @param dirX which way the metal is pushed
   */
  dent(x: number, y: number, z: number, dirX: number, dirZ: number, depth: number): void {
    this.turn.copy(this.vehicle.currQuaternion).invert();
    this.tmpPos.set(x, y, z).sub(this.vehicle.currPosition).applyQuaternion(this.turn);
    this.tmpPos.y -= this.groundY;
    this.axis.set(dirX, 0, dirZ).applyQuaternion(this.turn);
    this.dents.add(this.tmpPos, this.axis, depth, 0.75 + depth * 2.5);
  }

  /** Beats the dents out until only this share of their depth is left. */
  mendDents(left: number): void {
    this.dents.mend(left);
  }

  dispose(): void {
    this.dents.mend(0);
    this.parts.dispose();
  }

  /**
   * Where a moving piece of a part is, as metres to the right, up from the road and to the front of
   * the taxi. False when the taxi has no such piece.
   */
  locatePart(powerId: string, piece: string, into: THREE.Vector3): boolean {
    if (!this.partPosition(powerId, piece, into)) return false;
    this.car.worldToLocal(into);
    into.set(into.x, into.y - this.groundY, -into.z);
    return true;
  }

  /** Where a moving piece of a part is in the world. False when the taxi has no such piece. */
  partPosition(powerId: string, piece: string, into: THREE.Vector3): boolean {
    const joint = this.parts.find(powerId, piece);
    if (!joint) return false;
    joint.updateWorldMatrix(true, false);
    into.setFromMatrixPosition(joint.matrixWorld);
    return true;
  }

  /** A point on the bodywork in the world: metres to the right, up from the road and to the back. */
  pointOnBody(right: number, up: number, back: number, into: THREE.Vector3): THREE.Vector3 {
    this.frame.updateWorldMatrix(true, false);
    return into.set(right, up, back).applyMatrix4(this.frame.matrixWorld);
  }

  private setGhostly(ghostly: boolean): void {
    if (this.ghostly === ghostly) return;
    this.ghostly = ghostly;
    for (const { mesh, material, shadow } of this.surfaces) {
      mesh.material = ghostly ? this.ghost : material;
      mesh.castShadow = shadow && !ghostly;
    }
    this.parts.wear(ghostly ? this.ghost : null);
  }

  /** Turns the taxi around its long axis while it rolls: `progress` 0..1 of a full turn. */
  private rollOver(direction: number, progress: number): void {
    if (direction === 0) return;
    const eased = progress * progress * (3 - 2 * progress);
    this.turn.setFromAxisAngle(this.axis.set(0, 0, 1), -direction * eased * Math.PI * 2);
    // Around the middle of the car instead of the point its position stands for
    const up = ROLL_AXIS + this.groundY;
    this.axis.set(0, up, 0).applyQuaternion(this.car.quaternion);
    this.car.position.add(this.axis);
    this.car.quaternion.multiply(this.turn);
    this.axis.set(0, up, 0).applyQuaternion(this.car.quaternion);
    this.car.position.sub(this.axis);
    this.car.position.y += Math.sin(Math.PI * progress) * (0.25 + this.parts.loadHeight * 0.6);
  }

  update(alpha: number, dt: number, state: PartsState): void {
    const { vehicle } = this;
    vehicle.getInterpolatedTransform(alpha, this.tmpPos, this.tmpQuat);
    this.car.position.copy(this.tmpPos);
    this.car.position.y += ROAD_SURFACE_LIFT;
    this.car.quaternion.copy(this.tmpQuat);
    const progress = Math.max(0, vehicle.rollProgress - ((1 - alpha) * STEP) / BARREL_ROLL_TIME);
    this.rollOver(vehicle.rollDirection, progress);

    const big = Math.max(0, this.rise.update(dt, vehicle.isMonster ? 1 : 0));
    this.cameraRaise = big * 1.1 + Math.max(0, this.parts.loadHeight - 0.7) * 0.9;

    this.bodyTiltGroup.rotation.z = vehicle.visualRoll * (1 + big * 0.8);
    this.bodyTiltGroup.rotation.x = vehicle.visualPitch * (1 + big * 0.8);
    // Extra squat while in Drift Mode
    this.bodyTiltGroup.position.y =
      -vehicle.driftBlend * 0.055 + big * MONSTER.lift + this.stance.update(dt, vehicle.stance);
    if (this.rumble) {
      this.bodyTiltGroup.position.y += this.rumble.bounce * RUMBLE.bounce;
      this.bodyTiltGroup.rotation.z += this.rumble.roll * RUMBLE.roll;
      this.bodyTiltGroup.rotation.x += this.rumble.pitch * RUMBLE.pitch;
    }

    const { suspensionRestLength: rest, wheelRadius } = vehicle.vehicleStats.config;
    const bigWheel = MONSTER.wheelRadius - wheelRadius;
    for (let i = 0; i < vehicle.wheels.length; i++) {
      const w = vehicle.wheels[i];
      const pivot = this.wheelPivots[i];

      const travelY = w.grounded ? -(rest - w.compression) : -rest;
      pivot.position.y = w.localMount.y + travelY + big * bigWheel;
      pivot.position.x = Math.sign(w.localMount.x) * THREE.MathUtils.lerp(this.halfTrack, MONSTER.wheelX, big);
      pivot.rotation.y = w.isFront ? vehicle.visualWheelSteerAngle : 0;
      this.wheelMeshes[i].rotation.x = -w.spinAngle * (vehicle.isMonster ? wheelRadius / MONSTER.wheelRadius : 1);
      this.wheels[i].visible = !vehicle.isMonster;
      this.wheelGap[i] = STRUT_TOP + this.groundY + this.bodyTiltGroup.position.y - pivot.position.y;
    }

    this.brakeLightMat.color.setHex(vehicle.isBraking ? 0xff1e1e : 0x770000);

    this.blinkerPhase += dt * 7.0;
    const blinkOn = Math.sin(this.blinkerPhase * Math.PI) > 0;
    this.leftBlinkerMat.color.setHex(vehicle.blinker === 'left' && blinkOn ? 0xffaa00 : BLINKER_OFF);
    this.rightBlinkerMat.color.setHex(vehicle.blinker === 'right' && blinkOn ? 0xffaa00 : BLINKER_OFF);

    this.setGhostly(vehicle.isGhost);
    this.ghost.uniforms.time.value += dt;
    this.burn(dt, state);
    this.parts.update(dt, state, this.wheelGap);
    this.afterImages.update(dt, vehicle.isGhost);
  }

  private burn(dt: number, { powers }: PartsState): void {
    const { vehicle } = this;
    const rocketOn = powers.getSlot('rocket_booster')?.isActive ?? false;
    const nitro = powers.getSlot('nitro_tank')?.isActive ?? false;
    const surging = (vehicle.isBoosting && !nitro) || (vehicle.driftExitBoostTimer > 0 && !vehicle.isDriftMode);
    for (const flame of this.exhausts) {
      if (nitro) flame.setColors(0xb6f6ff, 0x2f6bff);
      else if (surging) flame.setColors(0xffe28a, 0xff5a14);
      flame.update(dt, rocketOn ? 0 : nitro ? 1.15 : surging ? 0.6 : 0);
    }
    this.rocket.update(dt, rocketOn ? 1 : 0);
    // The jets on one side throw the car over to the other
    this.jets.forEach((jet, i) => {
      const away = i === 0 ? 1 : -1;
      jet.update(dt, vehicle.rollDirection === away && vehicle.rollProgress < 0.55 ? 1 : 0);
    });
  }
}
