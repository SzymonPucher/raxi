import * as THREE from 'three';
import { mergeStaticChildMeshes } from '../world/StaticBatching';
import { ArcadeVehicle } from './ArcadeVehicle';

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
  tex.repeat.set(3, 1);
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
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

/**
 * Extrudes a 2D side silhouette (Z forward-to-back as X, height as Y) across vehicle width.
 */
function extrudeSideProfile(points: Array<[number, number]>, width: number, bevel = 0.07): THREE.BufferGeometry {
  const shape = new THREE.Shape();
  shape.moveTo(points[0][0], points[0][1]);
  for (let i = 1; i < points.length; i++) {
    shape.lineTo(points[i][0], points[i][1]);
  }
  shape.closePath();

  const innerW = Math.max(0.1, width - bevel * 2);
  const geo = new THREE.ExtrudeGeometry(shape, {
    depth: innerW,
    bevelEnabled: bevel > 0,
    bevelThickness: bevel,
    bevelSize: bevel * 0.8,
    bevelSegments: 2,
    curveSegments: 4,
  });
  // Extrusion is along +Z; rotateY(-PI/2) maps shape +X -> +Z (front/rear) and extrusion depth -> -X..+X
  geo.translate(0, 0, -innerW * 0.5);
  geo.rotateY(-Math.PI * 0.5);
  geo.computeVertexNormals();
  return geo;
}

/**
 * Sculpted "Yellow Classic" taxi visual (§5.4), styled as a lowered wide-body sports coupe:
 * wedge nose, fastback greenhouse, flared arches, carbon aero and a rear wing.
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

  constructor(private readonly vehicle: ArcadeVehicle) {
    const cfg = vehicle.vehicleStats.config;
    const hl = cfg.chassisLength * 0.5;
    this.root.add(this.bodyTiltGroup);

    // Body-space reference heights. The body origin rides at the rigid-body centre; at rest the
    // springs sit partly compressed, so derive the ground line and wheel centre from the config.
    const staticComp = Math.min(
      cfg.suspensionRestLength * 0.9,
      (cfg.mass * 9.81) / (4 * cfg.suspensionStiffness)
    );
    const wheelCenterY = cfg.wheelMountY - (cfg.suspensionRestLength - staticComp);
    const groundY = wheelCenterY - cfg.wheelRadius;
    const h = (aboveGround: number): number => groundY + aboveGround;

    // Wide-body: the shell is a touch wider than the physics box so the tyres sit flush in the arches.
    const bodyW = cfg.chassisWidth + 0.06;
    const bhw = bodyW * 0.5;
    const archR = cfg.wheelRadius + 0.08;
    const sillY = h(0.16);

    const stripeTex = createTaxiStripeTexture();
    const signTex = createTaxiSignTexture();
    const plateTex = createPlateTexture('RAXI-01');

    this.bodyMat = new THREE.MeshPhongMaterial({
      color: 0xffc400,
      specular: 0x886633,
      shininess: 90,
    });
    this.roofMat = new THREE.MeshPhongMaterial({ color: 0x111316, specular: 0x666666, shininess: 110 });
    const stripeMat = new THREE.MeshPhongMaterial({
      map: stripeTex,
      specular: 0x333333,
      shininess: 30,
    });
    this.glassMat = new THREE.MeshPhongMaterial({
      color: 0x1b2b38,
      specular: 0x99ccff,
      shininess: 110,
    });
    const trimMat = new THREE.MeshPhongMaterial({ color: 0x1a1d22, specular: 0x222222, shininess: 20 });
    const carbonMat = new THREE.MeshPhongMaterial({ color: 0x23262b, specular: 0x555555, shininess: 70 });
    const chromeMat = new THREE.MeshPhongMaterial({ color: 0xdde5ec, specular: 0xffffff, shininess: 120 });
    const headlightMat = new THREE.MeshBasicMaterial({ color: 0xfff8d2 });
    const reverseMat = new THREE.MeshBasicMaterial({ color: 0xe8f0f8 });
    this.brakeLightMat = new THREE.MeshBasicMaterial({ color: 0x770000 });
    this.leftBlinkerMat = new THREE.MeshBasicMaterial({ color: 0x553300 });
    this.rightBlinkerMat = new THREE.MeshBasicMaterial({ color: 0x553300 });
    const plateMat = new THREE.MeshBasicMaterial({ map: plateTex });

    const add = (geo: THREE.BufferGeometry, mat: THREE.Material, x: number, y: number, z: number): THREE.Mesh => {
      const m = new THREE.Mesh(geo, mat);
      m.position.set(x, y, z);
      this.bodyTiltGroup.add(m);
      return m;
    };

    // 1. Low wedge body: a centre tub (low hood between the wheels, ducktail rear) flanked by two
    //    side pods whose fenders bulge up over each wheel, with real wheel-arch cut-outs.
    const zf = -cfg.wheelBaseHalfZ;
    const zr = cfg.wheelBaseHalfZ;
    const noseAndTail = (top: Array<[number, number]>): Array<[number, number]> => [
      [-hl + 0.12, sillY], // front splitter base
      [-hl, h(0.27)], // chin
      [-hl - 0.02, h(0.42)], // nose
      ...top,
      [hl + 0.03, h(0.7)], // tail
      [hl + 0.02, h(0.4)], // rear bumper
      [hl - 0.08, sillY], // diffuser
    ];
    const tubW = 2 * (cfg.trackHalfX - 0.16);
    const tubMesh = new THREE.Mesh(
      extrudeSideProfile(
        noseAndTail([
          [-hl + 0.22, h(0.55)], // hood leading edge
          [-1.3, h(0.66)], // mid hood
          [-0.62, h(0.76)], // base of windshield
          [1.55, h(0.83)], // rear deck
          [hl - 0.08, h(0.86)], // ducktail lip
        ]),
        tubW,
        0.05
      ),
      this.bodyMat
    );
    tubMesh.castShadow = true;
    tubMesh.receiveShadow = true;
    this.bodyTiltGroup.add(tubMesh);

    const podPts = noseAndTail([
      [-hl + 0.2, h(0.6)],
      [zf - 0.25, h(0.88)], // front fender crest
      [zf + 0.35, h(0.88)],
      [-0.4, h(0.8)],
      [0.7, h(0.84)],
      [zr - 0.25, h(0.94)], // rear haunch
      [zr + 0.3, h(0.93)],
      [hl - 0.08, h(0.86)],
    ]);
    // Bottom edge back-to-front with a semicircular arch around each axle
    const archDy = sillY - wheelCenterY;
    const archDz = Math.sqrt(Math.max(0.01, archR * archR - archDy * archDy));
    const archStart = Math.atan2(archDy, archDz);
    for (const zc of [zr, zf]) {
      const steps = 12;
      for (let i = 0; i <= steps; i++) {
        const t = archStart + ((Math.PI - 2 * archStart) * i) / steps;
        podPts.push([zc + Math.cos(t) * archR, wheelCenterY + Math.sin(t) * archR]);
      }
    }
    const podW = bhw - tubW * 0.5 + 0.06;
    const podGeo = extrudeSideProfile(podPts, podW, 0.04);
    for (const sx of [-1, 1]) {
      const pod = add(podGeo, this.bodyMat, sx * (bhw - podW * 0.5), 0, 0);
      pod.castShadow = true;
      pod.receiveShadow = true;
    }

    // 2. Fastback greenhouse (steeply raked windshield, short roof, long sloping rear glass)
    const roofY = h(1.3);
    const cabinMesh = new THREE.Mesh(
      extrudeSideProfile(
        [
          [-0.72, h(0.74)],
          [0.02, roofY - 0.04],
          [0.66, roofY - 0.05],
          [1.82, h(0.8)],
        ],
        bodyW * 0.8,
        0.05
      ),
      this.glassMat
    );
    cabinMesh.castShadow = true;
    this.bodyTiltGroup.add(cabinMesh);

    // Gloss black roof panel
    const roofMesh = new THREE.Mesh(
      extrudeSideProfile(
        [
          [-0.02, roofY - 0.06],
          [0.06, roofY + 0.01],
          [0.62, roofY + 0.01],
          [0.76, roofY - 0.07],
        ],
        bodyW * 0.79,
        0.03
      ),
      this.roofMat
    );
    roofMesh.castShadow = true;
    this.bodyTiltGroup.add(roofMesh);

    // Hood vents + side air intakes ahead of the rear wheels
    const ventGeo = new THREE.BoxGeometry(0.34, 0.03, 0.05);
    for (const sx of [-0.32, 0.32]) {
      for (let i = 0; i < 3; i++) {
        const v = add(ventGeo, trimMat, sx, h(0.69) + i * 0.012, -1.3 + i * 0.1);
        v.rotation.x = -0.12;
      }
    }
    const intakeGeo = new THREE.BoxGeometry(bodyW + 0.1, 0.16, 0.42);
    add(intakeGeo, trimMat, 0, h(0.44), zr - archDz - 0.32);

    // Carbon aero: front splitter, side skirts, rear diffuser with fins
    add(new THREE.BoxGeometry(bodyW + 0.04, 0.05, 0.4), carbonMat, 0, sillY - 0.03, -hl + 0.1);
    add(
      new THREE.BoxGeometry(bodyW + 0.1, 0.09, 2 * (zr - archDz) - 0.06),
      carbonMat,
      0,
      sillY - 0.01,
      0
    );
    add(new THREE.BoxGeometry(bodyW - 0.1, 0.1, 0.36), carbonMat, 0, sillY + 0.01, hl - 0.06);
    const finGeo = new THREE.BoxGeometry(0.03, 0.14, 0.3);
    for (const fx of [-0.5, -0.17, 0.17, 0.5]) {
      add(finGeo, carbonMat, fx, sillY + 0.04, hl + 0.02);
    }

    // Rear wing on two struts
    const wingY = h(1.06);
    const wingZ = hl - 0.2;
    const wing = add(new THREE.BoxGeometry(bodyW - 0.06, 0.04, 0.34), carbonMat, 0, wingY, wingZ);
    wing.rotation.x = 0.08;
    wing.castShadow = true;
    const endPlateGeo = new THREE.BoxGeometry(0.03, 0.16, 0.38);
    const strutGeo = new THREE.BoxGeometry(0.05, wingY - h(0.85), 0.12);
    for (const sx of [-1, 1]) {
      add(endPlateGeo, carbonMat, sx * (bhw - 0.04), wingY - 0.03, wingZ);
      add(strutGeo, carbonMat, sx * 0.52, (wingY + h(0.85)) * 0.5, wingZ + 0.02);
    }

    // Checkered taxi band along the doors (between the arches) + slim mirrors
    const bandLen = 2 * (zr - archDz) - 0.9;
    add(new THREE.BoxGeometry(bodyW + 0.13, 0.12, bandLen), stripeMat, 0, h(0.5), -0.25);

    const mirrorGeo = new THREE.BoxGeometry(0.18, 0.09, 0.16);
    const mirrorArmGeo = new THREE.BoxGeometry(0.12, 0.03, 0.05);
    for (const sx of [-1, 1]) {
      add(mirrorGeo, this.bodyMat, sx * (bhw + 0.13), h(0.88), -0.5);
      add(mirrorArmGeo, trimMat, sx * (bhw + 0.03), h(0.86), -0.48);
    }

    // 3. Low-profile roof TAXI sign
    add(new THREE.BoxGeometry(0.66, 0.05, 0.3), trimMat, 0, roofY + 0.04, 0.34);
    add(
      new THREE.BoxGeometry(0.6, 0.17, 0.24),
      new THREE.MeshBasicMaterial({ map: signTex }),
      0,
      roofY + 0.14,
      0.34
    );

    // 4. Front: wide lower intake, slim raked headlights, plate
    add(new THREE.BoxGeometry(1.36, 0.16, 0.1), trimMat, 0, h(0.32), -hl - 0.03);
    add(new THREE.BoxGeometry(1.44, 0.03, 0.11), chromeMat, 0, h(0.41), -hl - 0.04);
    const plateGeo = new THREE.PlaneGeometry(0.42, 0.13);
    const frontPlate = add(plateGeo, plateMat, 0, h(0.32), -hl - 0.09);
    frontPlate.rotation.y = Math.PI;

    const headGeo = new THREE.BoxGeometry(0.44, 0.05, 0.24);
    const blinkGeo = new THREE.BoxGeometry(0.16, 0.07, 0.12);
    for (const side of [-1, 1]) {
      const lamp = add(headGeo, headlightMat, side * 0.6, h(0.5), -hl + 0.02);
      lamp.rotation.x = -0.5;
    }

    // Rear: full-width light bar + clusters, reverse lamps, plate, quad exhaust
    add(new THREE.BoxGeometry(1.3, 0.04, 0.06), this.brakeLightMat, 0, h(0.73), hl + 0.08);
    const tailGeo = new THREE.BoxGeometry(0.42, 0.12, 0.07);
    const revGeo = new THREE.BoxGeometry(0.16, 0.06, 0.06);
    for (const side of [-1, 1]) {
      add(tailGeo, this.brakeLightMat, side * 0.66, h(0.72), hl + 0.085);
      add(revGeo, reverseMat, side * 0.66, h(0.6), hl + 0.085);
    }
    add(plateGeo, plateMat, 0, h(0.5), hl + 0.09);

    const pipeGeo = new THREE.CylinderGeometry(0.05, 0.05, 0.2, 10);
    pipeGeo.rotateX(Math.PI * 0.5);
    const exhaustX = [-0.36, -0.24, 0.24, 0.36];
    for (const ex of exhaustX) {
      add(pipeGeo, chromeMat, ex, sillY + 0.08, hl + 0.06);
    }

    // Amber corner blinkers (front below the headlights, rear outboard of the tail lamps)
    for (const zSign of [-1, 1]) {
      const y = zSign < 0 ? h(0.42) : h(0.6);
      const z = zSign < 0 ? -hl - 0.02 : hl + 0.04;
      add(blinkGeo, this.leftBlinkerMat, -(bhw - 0.12), y, z);
      add(blinkGeo, this.rightBlinkerMat, bhw - 0.12, y, z);
    }

    // Nitro boost & drift-exit exhaust flames (one per pair of pipes)
    const flameGeo = new THREE.ConeGeometry(0.14, 1.1, 8);
    flameGeo.rotateX(Math.PI * 0.5);
    this.flameMat = new THREE.MeshBasicMaterial({ color: 0x33ddff, transparent: true, opacity: 0.85 });
    this.flameLeft = new THREE.Mesh(flameGeo, this.flameMat);
    this.flameLeft.position.set(-0.3, sillY + 0.08, hl + 0.66);
    this.flameLeft.visible = false;
    this.flameRight = new THREE.Mesh(flameGeo, this.flameMat);
    this.flameRight.position.set(0.3, sillY + 0.08, hl + 0.66);
    this.flameRight.visible = false;
    this.bodyTiltGroup.add(this.flameLeft, this.flameRight);

    // 5. Wide low-profile tyres on big 5-spoke alloys
    const tyreW = cfg.wheelWidth * 1.15;
    const tireGeo = new THREE.CylinderGeometry(cfg.wheelRadius, cfg.wheelRadius, tyreW, 18);
    tireGeo.rotateZ(Math.PI * 0.5);
    const tireMat = new THREE.MeshPhongMaterial({ color: 0x17191c, specular: 0x222222, shininess: 15 });
    const rimMat = new THREE.MeshPhongMaterial({ color: 0x8a9099, specular: 0xffffff, shininess: 100 });
    const rimR = cfg.wheelRadius * 0.74;
    const rimGeo = new THREE.CylinderGeometry(rimR, rimR, tyreW + 0.01, 18);
    rimGeo.rotateZ(Math.PI * 0.5);
    const barrelGeo = new THREE.CylinderGeometry(rimR * 0.86, rimR * 0.86, tyreW + 0.02, 18);
    barrelGeo.rotateZ(Math.PI * 0.5);
    const hubCapGeo = new THREE.CylinderGeometry(cfg.wheelRadius * 0.14, cfg.wheelRadius * 0.14, tyreW + 0.05, 10);
    hubCapGeo.rotateZ(Math.PI * 0.5);
    const spokeLen = rimR * 0.9;
    const spokeGeo = new THREE.BoxGeometry(tyreW + 0.04, spokeLen, 0.07);
    spokeGeo.translate(0, spokeLen * 0.5, 0);

    for (const w of vehicle.wheels) {
      const pivot = new THREE.Group();
      pivot.position.copy(w.localMount);
      const wheelGroup = new THREE.Group();
      const tire = new THREE.Mesh(tireGeo, tireMat);
      tire.castShadow = true;
      const rim = new THREE.Mesh(rimGeo, rimMat);
      const barrel = new THREE.Mesh(barrelGeo, trimMat);
      const cap = new THREE.Mesh(hubCapGeo, chromeMat);
      wheelGroup.add(tire, rim, barrel, cap);
      for (let s = 0; s < 5; s++) {
        const spoke = new THREE.Mesh(spokeGeo, rimMat);
        spoke.rotation.x = (s * Math.PI * 2) / 5;
        wheelGroup.add(spoke);
      }
      mergeStaticChildMeshes(wheelGroup);
      pivot.add(wheelGroup);
      this.root.add(pivot);
      this.wheelPivots.push(pivot);
      this.wheelMeshes.push(wheelGroup);
    }
    // Collapse the rigid body trim (bumpers, handles, lamps, grille, …) into one mesh per
    // material: ~40 draw calls -> ~12, with identical shading. Flames toggle visibility, so stay.
    mergeStaticChildMeshes(this.bodyTiltGroup, [this.flameLeft, this.flameRight]);
  }

  update(alpha: number, dt: number): void {
    this.vehicle.getInterpolatedTransform(alpha, this.tmpPos, this.tmpQuat);
    this.root.position.copy(this.tmpPos);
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
      pivot.position.set(w.localMount.x, w.localMount.y + travelY, w.localMount.z);
      pivot.rotation.y = w.isFront ? this.vehicle.visualWheelSteerAngle : 0;
      wheelMesh.rotation.x = -w.spinAngle;
    }

    this.brakeLightMat.color.setHex(this.vehicle.isBraking ? 0xff1e1e : 0x770000);

    this.blinkerPhase += dt * 7.0;
    const blinkOn = Math.sin(this.blinkerPhase * Math.PI) > 0;
    this.leftBlinkerMat.color.setHex(
      this.vehicle.blinker === 'left' && blinkOn ? 0xffaa00 : 0x553300
    );
    this.rightBlinkerMat.color.setHex(
      this.vehicle.blinker === 'right' && blinkOn ? 0xffaa00 : 0x553300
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
