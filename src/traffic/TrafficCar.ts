import * as THREE from 'three';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import { CG, makeCollisionGroups } from '../physics/collisionGroups';
import { BODY_FRICTION, BOUNCE, Motion, carHull, ramp, yawInertia } from '../physics/crash';
import { PhysicsWorld, RAPIER } from '../physics/PhysicsWorld';
import { Dents } from '../vehicle/Dents';
import { ROAD_SURFACE_LIFT, VehicleModelName, getVehicleModel } from '../vehicle/VehicleModels';
import { MapDefinition } from '../world/mapData';
import { RoadEdge } from '../world/RoadGraph';
import { Footprint } from './footprint';

export type TrafficMotorVehicleKind = 'sedan' | 'hatchback' | 'van' | 'bus' | 'truck' | 'police';
export type TrafficVehicleKind = TrafficMotorVehicleKind | 'cyclist';

export interface VehicleSpec {
  kind: TrafficVehicleKind;
  w: number;
  h: number;
  l: number;
  mass: number;
  colors: number[];
}

/** Gap TrafficManager keeps between the road and the bottom of a vehicle's collision box. */
export const RIDE_CLEARANCE = 0.04;

export const CYCLIST_SPEED_MIN = 5.5;
export const CYCLIST_SPEED_MAX = 7.0;

const SPECS: VehicleSpec[] = [
  { kind: 'sedan', w: 1.88, h: 1.38, l: 4.35, mass: 1150, colors: [0xc62828, 0x1976d2, 0x2e7d32, 0xe65100, 0x6a1b9a, 0xdce3e8, 0x455a64] },
  { kind: 'hatchback', w: 1.78, h: 1.32, l: 3.75, mass: 950, colors: [0x00acc1, 0xf4511e, 0x7cb342, 0xd81b60, 0xfdd835] },
  { kind: 'van', w: 2.02, h: 1.98, l: 4.95, mass: 1700, colors: [0xeceff1, 0x607d8b, 0x1565c0, 0xbf360c] },
  { kind: 'bus', w: 2.42, h: 2.85, l: 8.6, mass: 4800, colors: [0x1565c0, 0xef6c00, 0x2e7d32] },
  { kind: 'truck', w: 2.38, h: 2.75, l: 7.4, mass: 4200, colors: [0xb71c1c, 0x37474f, 0xf9a825] },
  { kind: 'police', w: 1.9, h: 1.4, l: 4.5, mass: 1350, colors: [0xb9c1c9] },
  { kind: 'cyclist', w: 0.68, h: 1.65, l: 1.85, mass: 95, colors: [0xe53935, 0x1e88e5, 0x43a047, 0xfb8c00, 0x8e24aa, 0x00acc1, 0xfdd835] },
];

export const VEHICLE_SPECS: Record<TrafficVehicleKind, VehicleSpec> = Object.fromEntries(
  SPECS.map((s) => [s.kind, s])
) as Record<TrafficVehicleKind, VehicleSpec>;

/**
 * 30-slot repeating motor-vehicle pool pattern:
 * - bus:   1/30 (3.33%) — 80% reduction from previous 1/6 (16.67%)
 * - truck: 1/30 (3.33%) — 80% reduction from previous 1/6 (16.67%)
 * - police: 2/30 (6.67%) — each of them can start a chase, so meeting one has to be something special
 * - regular cars (sedan 9 + hatchback 9 + van 8): 26/30 (86.67%)
 */
const TRAFFIC_POOL_PATTERN: readonly TrafficMotorVehicleKind[] = [
  'sedan', 'hatchback', 'van', 'sedan', 'van',
  'hatchback', 'sedan', 'van', 'hatchback', 'sedan',
  'police', 'van', 'hatchback', 'sedan', 'bus',
  'hatchback', 'van', 'sedan', 'hatchback', 'hatchback',
  'van', 'sedan', 'hatchback', 'police', 'van',
  'sedan', 'hatchback', 'van', 'sedan', 'truck',
];

export function pickTrafficKindForPoolIndex(poolIndex: number): TrafficMotorVehicleKind {
  const len = TRAFFIC_POOL_PATTERN.length;
  const normalized = ((Math.trunc(poolIndex) % len) + len) % len;
  return TRAFFIC_POOL_PATTERN[normalized];
}

/** Exact 60-slot motor-vehicle pool distribution matching BALANCE.trafficMaxCount. */
export const TRAFFIC_POOL_KINDS: readonly TrafficMotorVehicleKind[] = Array.from(
  { length: 60 },
  (_, i) => pickTrafficKindForPoolIndex(i)
);

/** Deterministic individual cyclist cruise speed within [5.5, 7.0] m/s. */
export function getCyclistCruiseSpeed(seed: number): number {
  const steps = 16;
  const idx = ((Math.trunc(seed * 7) % steps) + steps) % steps;
  return CYCLIST_SPEED_MIN + idx * ((CYCLIST_SPEED_MAX - CYCLIST_SPEED_MIN) / (steps - 1));
}

function prepNonIndexed(geo: THREE.BufferGeometry, colorHex?: number): THREE.BufferGeometry {
  const g = geo.index ? geo.toNonIndexed() : geo.clone();
  if (!g.attributes.normal) g.computeVertexNormals();
  if (g.attributes.uv) g.deleteAttribute('uv');
  if (colorHex !== undefined) {
    const count = g.attributes.position.count;
    const cols = new Float32Array(count * 3);
    const c = new THREE.Color(colorHex);
    for (let i = 0; i < count; i++) {
      cols[i * 3] = c.r;
      cols[i * 3 + 1] = c.g;
      cols[i * 3 + 2] = c.b;
    }
    g.setAttribute('color', new THREE.BufferAttribute(cols, 3));
  }
  return g;
}

interface MergedVehicleTemplate {
  paintGeo: THREE.BufferGeometry; // Tinted by per-car paint material (1 draw call)
  detailsGeo: THREE.BufferGeometry; // Vertex-colored glass, bumpers, lights, trim (1 draw call)
  wheels?: { geo: THREE.BufferGeometry; radius: number; centers: THREE.Vector3[] }; // Instanced (1 draw call)
}

interface TrafficSharedAssets {
  templates: Record<TrafficVehicleKind | 'bus_czernica', MergedVehicleTemplate>;
  detailsMat: THREE.MeshPhongMaterial;
  cyclistWheelGeo: THREE.BufferGeometry;
  cyclistLegGeo: THREE.BufferGeometry;
}

let sharedAssets: TrafficSharedAssets | null = null;

function createTubeBetween(
  ax: number,
  ay: number,
  az: number,
  bx: number,
  by: number,
  bz: number,
  radiusTop: number,
  radiusBottom = radiusTop,
  radialSegments = 7
): THREE.BufferGeometry {
  const start = new THREE.Vector3(ax, ay, az);
  const end = new THREE.Vector3(bx, by, bz);
  const dir = end.clone().sub(start);
  const len = Math.max(0.001, dir.length());
  const geo = new THREE.CylinderGeometry(radiusTop, radiusBottom, len, radialSegments);
  const quat = new THREE.Quaternion().setFromUnitVectors(
    new THREE.Vector3(0, 1, 0),
    dir.normalize()
  );
  geo.applyQuaternion(quat);
  const mid = start.add(end).multiplyScalar(0.5);
  geo.translate(mid.x, mid.y, mid.z);
  return geo;
}

function buildCyclistWheelGeo(): THREE.BufferGeometry {
  const parts: THREE.BufferGeometry[] = [];
  const push = (geo: THREE.BufferGeometry, hex: number) => {
    parts.push(prepNonIndexed(geo, hex));
    geo.dispose();
  };

  // Tire + alloy rim in YZ plane (rolls forward along -Z, spins around X)
  const tire = new THREE.TorusGeometry(0.32, 0.032, 8, 18);
  tire.rotateY(Math.PI * 0.5);
  push(tire, 0x181a1d);

  const rim = new THREE.TorusGeometry(0.285, 0.014, 6, 18);
  rim.rotateY(Math.PI * 0.5);
  push(rim, 0xd4dde5);

  const hub = new THREE.CylinderGeometry(0.032, 0.032, 0.1, 8);
  hub.rotateZ(Math.PI * 0.5);
  push(hub, 0x54606c);

  // 3 diameter spokes (6 spokes) so wheel spin is clearly visible
  for (let i = 0; i < 3; i++) {
    const ang = (i * Math.PI) / 3;
    const spoke = new THREE.CylinderGeometry(0.008, 0.008, 0.56, 5);
    spoke.rotateX(ang);
    push(spoke, 0xcfd8dc);
  }

  const merged = mergeGeometries(parts, false)!;
  for (const p of parts) p.dispose();
  return merged;
}

function buildCyclistLegGeo(): THREE.BufferGeometry {
  const parts: THREE.BufferGeometry[] = [];
  const push = (geo: THREE.BufferGeometry, hex: number) => {
    parts.push(prepNonIndexed(geo, hex));
    geo.dispose();
  };

  // Hip pivot is at local (0, 0, 0); bent knee forward toward -Z, foot at bottom bracket level
  push(createTubeBetween(0, 0, 0, 0, -0.25, -0.18, 0.052, 0.064, 7), 0x1e242c);
  const knee = new THREE.SphereGeometry(0.052, 7, 6);
  knee.translate(0, -0.25, -0.18);
  push(knee, 0xf0c29e);
  push(createTubeBetween(0, -0.25, -0.18, 0, -0.55, -0.14, 0.035, 0.047, 7), 0xf0c29e);
  const shoe = new THREE.BoxGeometry(0.09, 0.065, 0.2);
  shoe.translate(0, -0.58, -0.17);
  push(shoe, 0x263238);

  const merged = mergeGeometries(parts, false)!;
  for (const p of parts) p.dispose();
  return merged;
}

function buildCyclistTemplate(): MergedVehicleTemplate {
  const paintParts: THREE.BufferGeometry[] = [];
  const detailParts: THREE.BufferGeometry[] = [];

  const addPaint = (geo: THREE.BufferGeometry, tx = 0, ty = 0, tz = 0, rx = 0) => {
    const g = geo.clone();
    if (rx !== 0) g.rotateX(rx);
    if (tx !== 0 || ty !== 0 || tz !== 0) g.translate(tx, ty, tz);
    paintParts.push(prepNonIndexed(g));
    g.dispose();
    geo.dispose();
  };

  const addDetail = (geo: THREE.BufferGeometry, hex: number, tx = 0, ty = 0, tz = 0, rx = 0) => {
    const g = geo.clone();
    if (rx !== 0) g.rotateX(rx);
    if (tx !== 0 || ty !== 0 || tz !== 0) g.translate(tx, ty, tz);
    detailParts.push(prepNonIndexed(g, hex));
    g.dispose();
    geo.dispose();
  };

  // --- Low-poly diamond bicycle frame (painted in cyclist's primary color) ---
  // Top tube, down tube, seat tube, head tube
  addPaint(createTubeBetween(0, -0.02, 0.22, 0, 0.04, -0.39, 0.02));
  addPaint(createTubeBetween(0, -0.5, 0.06, 0, -0.08, -0.42, 0.022));
  addPaint(createTubeBetween(0, -0.5, 0.06, 0, 0.0, 0.24, 0.02));
  addPaint(createTubeBetween(0, -0.1, -0.42, 0, 0.07, -0.39, 0.024));
  // Rear triangle (chainstays + seatstays) and front fork blades
  for (const sx of [-1, 1]) {
    addPaint(createTubeBetween(sx * 0.04, -0.5, 0.06, sx * 0.06, -0.5, 0.56, 0.013));
    addPaint(createTubeBetween(sx * 0.03, -0.05, 0.22, sx * 0.06, -0.5, 0.56, 0.012));
    addPaint(createTubeBetween(sx * 0.04, -0.1, -0.42, sx * 0.06, -0.5, -0.56, 0.015));
  }

  // --- Bicycle details (seat, handlebars, lights, chainring) ---
  addDetail(createTubeBetween(0, -0.02, 0.23, 0, 0.05, 0.26, 0.014), 0x2a2f36);
  addDetail(new THREE.BoxGeometry(0.14, 0.055, 0.26), 0x1b1f24, 0, 0.07, 0.27);
  addDetail(createTubeBetween(0, 0.05, -0.4, 0, 0.1, -0.45, 0.016), 0x2a2f36);
  addDetail(createTubeBetween(-0.27, 0.1, -0.45, 0.27, 0.1, -0.45, 0.015), 0x2a2f36);
  for (const sx of [-1, 1]) {
    addDetail(createTubeBetween(sx * 0.18, 0.1, -0.45, sx * 0.28, 0.1, -0.45, 0.021), 0x16191d);
  }
  // Front white lamp & rear red taillight
  addDetail(new THREE.BoxGeometry(0.055, 0.045, 0.06), 0xfff8d6, 0, 0.11, -0.49);
  addDetail(new THREE.BoxGeometry(0.055, 0.045, 0.045), 0xff1744, 0, 0.04, 0.4);
  // Crankset chainring
  const chainring = new THREE.CylinderGeometry(0.085, 0.085, 0.018, 10);
  chainring.rotateZ(Math.PI * 0.5);
  addDetail(chainring, 0x90a4ae, 0.055, -0.5, 0.06);

  // --- Cyclist rider (leaning forward ~32 deg toward handlebars) ---
  // Pelvis / cycling shorts
  addDetail(new THREE.BoxGeometry(0.3, 0.16, 0.24), 0x1e242c, 0, 0.15, 0.24);
  // Torso jersey (painted) + crisp white back stripe
  addPaint(new THREE.BoxGeometry(0.34, 0.44, 0.2), 0, 0.36, 0.09, -0.55);
  addDetail(new THREE.BoxGeometry(0.1, 0.34, 0.03), 0xf4f6f8, 0, 0.38, 0.19, -0.55);
  // Neck + head + visor/sunglasses + sculpted aero helmet (painted)
  addDetail(new THREE.CylinderGeometry(0.052, 0.058, 0.09, 8), 0xf0c29e, 0, 0.59, -0.06);
  addDetail(new THREE.SphereGeometry(0.105, 10, 8), 0xf0c29e, 0, 0.67, -0.1);
  addDetail(new THREE.BoxGeometry(0.18, 0.045, 0.08), 0x182028, 0, 0.68, -0.19);
  const helmet = new THREE.SphereGeometry(0.132, 10, 8);
  helmet.scale(0.95, 0.78, 1.18);
  addPaint(helmet, 0, 0.74, -0.11);

  // Arms reaching forward to the handlebar grips
  for (const sx of [-1, 1]) {
    addPaint(createTubeBetween(sx * 0.19, 0.51, -0.02, sx * 0.23, 0.35, -0.17, 0.048, 0.056, 7));
    addDetail(createTubeBetween(sx * 0.23, 0.35, -0.17, sx * 0.24, 0.11, -0.44, 0.036, 0.044, 7), 0xf0c29e);
    addDetail(new THREE.SphereGeometry(0.045, 7, 6), 0x22262b, sx * 0.24, 0.11, -0.45);
  }

  const paintGeo = mergeGeometries(paintParts, false)!;
  const detailsGeo = mergeGeometries(detailParts, false)!;
  for (const g of paintParts) g.dispose();
  for (const g of detailParts) g.dispose();

  return { paintGeo, detailsGeo };
}

/** Blender model of a motor vehicle, or a plain box of the right size where none is loaded. */
function buildCarTemplate(spec: VehicleSpec, name: VehicleModelName): MergedVehicleTemplate {
  const model = getVehicleModel(name);
  if (!model) {
    const box = new THREE.BoxGeometry(spec.w, spec.h, spec.l);
    return { paintGeo: prepNonIndexed(box, 0xffffff), detailsGeo: new THREE.BufferGeometry() };
  }
  // Models stand on the road; the rigid body's centre rides half a car height above it.
  const dropToRoad = ROAD_SURFACE_LIFT - (spec.h * 0.5 + RIDE_CLEARANCE);
  return {
    paintGeo: model.parts.get('Paint')!.clone().translate(0, dropToRoad, 0),
    detailsGeo: model.parts.get('Details')!.clone().translate(0, dropToRoad, 0),
    wheels: {
      geo: model.wheelGeo,
      radius: model.wheelRadius,
      centers: model.wheelCenters.map((c) => new THREE.Vector3(c.x, c.y + dropToRoad, c.z)),
    },
  };
}

function getSharedAssets(): TrafficSharedAssets {
  if (sharedAssets) return sharedAssets;
  const templates = {} as TrafficSharedAssets['templates'];
  for (const spec of SPECS) {
    templates[spec.kind] = spec.kind === 'cyclist' ? buildCyclistTemplate() : buildCarTemplate(spec, spec.kind);
  }
  templates.bus_czernica = buildCarTemplate(VEHICLE_SPECS.bus, 'bus_czernica');
  sharedAssets = {
    templates,
    detailsMat: new THREE.MeshPhongMaterial({
      vertexColors: true,
      specular: 0x667788,
      shininess: 65,
    }),
    cyclistWheelGeo: buildCyclistWheelGeo(),
    cyclistLegGeo: buildCyclistLegGeo(),
  };
  return sharedAssets;
}

export interface TrafficTurnCurve {
  p0x: number;
  p0z: number;
  p1x: number;
  p1z: number;
  p2x: number;
  p2z: number;
  y0: number;
  y2: number;
  arcLength: number;
  distTraveled: number;
  isSharpTurn: boolean;
  nextEdge: RoadEdge;
  nextForward: boolean;
  nextLaneOffset: number;
  nextStartProgress: number;
}

const _tmpEuler = new THREE.Euler(0, 0, 0, 'YXZ');
const _tmpQuat = new THREE.Quaternion();
const _tmpMatrix = new THREE.Matrix4();
const _dentAt = new THREE.Vector3();
const _dentPush = new THREE.Vector3();
/** Metres by which a bumper is pushed in at most */
const DEEPEST_DENT = 0.55;

const COLLIDES_WITH = CG.GROUND | CG.STATIC_WORLD | CG.TRAFFIC | CG.PROPS_BREAKABLE | CG.PEDESTRIAN;
/** Who drives off the lanes keeps the car on its wheels by himself: see `Pursuit` */
const DRIVES_INTO = CG.STATIC_WORLD | CG.TRAFFIC | CG.PROPS_BREAKABLE;
/** Seconds a car thrown through the air cannot hit the taxi. */
const FLIGHT_TIME = 1.6;
/** Height of a flattened car compared to before. */
const CRUSHED_HEIGHT = 0.24;
const CRUSHED_DESPAWN_TIME = 6;
/** Extra deceleration (m/s^2) across the tyres of a sliding car, beyond chassis friction. */
const TYRE_SCRUB = 4;
/** A hard corner hit can spin a car around, but keep it under one revolution per second. */
const MAX_SKID_SPIN = 5.5;

/** Drives a car over the road by itself instead of along the lanes, like the police on a chase. */
export interface FreeDriver {
  /**
   * The car was jolted by this many m/s.
   * @returns false once that was too much for it: then it is a wreck like any other
   */
  takesBlow(jolt: number): boolean;
}

/** Shared by everyone who was hit by the taxi or by someone it hit. */
export interface PileUp {
  /** How many of them are wrecks that the taxi gets paid for */
  cars: number;
}

const CYCLIST_WHEEL_RADIUS = 0.34;
const CYCLIST_HIP_Y = 0.1;
const CYCLIST_HIP_Z = 0.23;

export class TrafficCar {
  public readonly id: number;
  public readonly spec: VehicleSpec;
  public readonly isCyclist: boolean;
  public readonly cruiseSpeed: number;
  public readonly mesh: THREE.Group;
  public body: RAPIER.RigidBody;
  public collider: RAPIER.Collider;

  public active = false;
  public knocked = false;
  public knockedTimer = 0;
  /** Seconds left as a block of ice */
  public frozenFor = 0;
  /** Lies flat on the road after a giant wheel rolled over it */
  public crushed = false;
  /** Something has really hit it. Otherwise it only made room in the physics for a taxi that came close. */
  public struck = false;
  /** Hit by the taxi (0), by a car that the taxi hit (1) and so on */
  public generation = 0;
  public pileUp: PileUp | null = null;
  /** Seconds for which smoke still comes out of it */
  public smokeFor = 0;
  private launched = false;
  /** Has been counted as a wreck: every car only counts once */
  public wrecked = false;
  /** Whoever drives it off the lanes. Without one it follows the traffic, or is a wreck. */
  public driver: FreeDriver | null = null;
  /** A police car on its way home, which looks for nobody any more */
  public offDuty = false;

  // Lane navigation state
  public edge: RoadEdge | null = null;
  public forward = true;
  public progress = 0;
  public laneOffset = 3.2;
  /** How far the car has moved over to the right, and where it is heading */
  public swerveOffset = 0;
  public swerveTarget = 0;
  public swerveTimer = 0;
  public speed = 0;
  public stuckTimer = 0;
  public nearMissCooldown = 0;
  public turn: TrafficTurnCurve | null = null;
  public roundaboutEntryEdgeId: string | null = null;
  public roundaboutSteps = 0;

  public x = 0;
  public y = -200;
  public z = 0;
  public yaw = 0;
  public dirX = 0;
  public dirZ = -1;

  // Spinning wheels of motor vehicles
  private wheelMesh: THREE.InstancedMesh | null = null;
  private wheels: MergedVehicleTemplate['wheels'];
  private wheelSpin = 0;
  private readonly lostWheels = new Set<number>();
  private dents!: Dents;
  /** Where the car is after the last physics step, and where it was before. The mesh is drawn in between. */
  private readonly position = new THREE.Vector3();
  private readonly rotation = new THREE.Quaternion();
  private readonly lastPosition = new THREE.Vector3();
  private readonly lastRotation = new THREE.Quaternion();

  // Optional animated sub-meshes for cyclists
  private frontWheelMesh: THREE.Mesh | null = null;
  private rearWheelMesh: THREE.Mesh | null = null;
  private leftLegMesh: THREE.Mesh | null = null;
  private rightLegMesh: THREE.Mesh | null = null;
  private pedalPhase = 0;

  constructor(
    id: number,
    specIndexOrKind: number | TrafficVehicleKind,
    physics: PhysicsWorld,
    busModel: MapDefinition['busModel'] = 'bus'
  ) {
    this.id = id;
    const kind: TrafficVehicleKind =
      typeof specIndexOrKind === 'string'
        ? specIndexOrKind
        : pickTrafficKindForPoolIndex(specIndexOrKind);
    this.spec = VEHICLE_SPECS[kind];
    this.isCyclist = kind === 'cyclist';
    this.cruiseSpeed = this.isCyclist ? getCyclistCruiseSpeed(id) : 0;
    this.mesh = this.buildMesh(this.spec, kind === 'bus' ? busModel : kind);
    this.mesh.visible = false;

    const bodyDesc = RAPIER.RigidBodyDesc.kinematicPositionBased().setTranslation(0, -200, 0).setSoftCcdPrediction(1);
    this.body = physics.world.createRigidBody(bodyDesc);
    const hull = carHull(this.spec.w * 0.5, this.spec.h * 0.5, this.spec.l * 0.5, this.spec.w * 0.16);
    const colDesc = RAPIER.ColliderDesc.convexHull(hull)!
      .setMass(this.spec.mass)
      .setFriction(BODY_FRICTION)
      .setRestitution(BOUNCE)
      .setActiveEvents(RAPIER.ActiveEvents.CONTACT_FORCE_EVENTS)
      .setCollisionGroups(makeCollisionGroups(CG.TRAFFIC, CG.PLAYER | COLLIDES_WITH));
    this.collider = physics.world.createCollider(colDesc, this.body);
    physics.registerTag(this.collider, { kind: 'traffic', id });
  }

  private buildMesh(spec: VehicleSpec, model: keyof TrafficSharedAssets['templates']): THREE.Group {
    const group = new THREE.Group();
    const assets = getSharedAssets();
    const tmpl = assets.templates[model];
    const { color } = this;
    const paintMat = new THREE.MeshPhongMaterial({
      color,
      vertexColors: !!tmpl.paintGeo.attributes.color, // baked ambient occlusion
      specular: 0x555555,
      shininess: 55,
    });

    // Only 3 draw calls per visible motor vehicle: paint, details and its four wheels
    const paintMesh = new THREE.Mesh(tmpl.paintGeo, paintMat);
    paintMesh.castShadow = true;
    const detailsMesh = new THREE.Mesh(tmpl.detailsGeo, assets.detailsMat);
    detailsMesh.castShadow = spec.kind === 'truck'; // its white cargo box is a detail, not paint
    group.add(paintMesh, detailsMesh);
    this.dents = new Dents([paintMesh, detailsMesh], DEEPEST_DENT);

    if (tmpl.wheels) {
      this.wheelMesh = new THREE.InstancedMesh(tmpl.wheels.geo, assets.detailsMat, tmpl.wheels.centers.length);
      this.wheels = tmpl.wheels;
      this.poseWheels();
      this.wheelMesh.computeBoundingSphere();
      group.add(this.wheelMesh);
    }

    if (spec.kind === 'cyclist') {
      const frontWheel = new THREE.Mesh(assets.cyclistWheelGeo, assets.detailsMat);
      frontWheel.position.set(0, -0.5, -0.56);
      const rearWheel = new THREE.Mesh(assets.cyclistWheelGeo, assets.detailsMat);
      rearWheel.position.set(0, -0.5, 0.56);

      const leftLeg = new THREE.Mesh(assets.cyclistLegGeo, assets.detailsMat);
      leftLeg.position.set(-0.11, CYCLIST_HIP_Y, CYCLIST_HIP_Z);
      const rightLeg = new THREE.Mesh(assets.cyclistLegGeo, assets.detailsMat);
      rightLeg.position.set(0.11, CYCLIST_HIP_Y, CYCLIST_HIP_Z);

      group.add(frontWheel, rearWheel, leftLeg, rightLeg);
      this.frontWheelMesh = frontWheel;
      this.rearWheelMesh = rearWheel;
      this.leftLegMesh = leftLeg;
      this.rightLegMesh = rightLeg;
    }

    return group;
  }

  spawnOnEdge(
    edge: RoadEdge,
    forward: boolean,
    progress: number,
    laneOffset: number,
    x: number,
    y: number,
    z: number,
    yaw: number
  ): void {
    this.active = true;
    this.clearDamage();
    this.edge = edge;
    this.forward = forward;
    this.progress = progress;
    this.laneOffset = laneOffset;
    this.swerveOffset = 0;
    this.swerveTarget = 0;
    this.swerveTimer = 0;
    this.speed = this.isCyclist
      ? Math.min(this.cruiseSpeed, edge.speedLimit * 0.6) * 0.85
      : edge.speedLimit * 0.75;
    this.stuckTimer = 0;
    this.nearMissCooldown = 0;
    this.turn = null;
    this.roundaboutEntryEdgeId = null;
    this.roundaboutSteps = 0;
    this.pedalPhase = (this.id * 1.7) % (Math.PI * 2);

    this.body.setBodyType(RAPIER.RigidBodyType.KinematicPositionBased, true);
    this.setKinematicPose(x, y, z, yaw);
    this.rememberPose();
    this.updateAnimation(0);
    this.mesh.visible = true;
  }

  /** Of its paint */
  get color(): number {
    return this.spec.colors[this.id % this.spec.colors.length];
  }

  /**
   * Crumples the bodywork around a place in the world.
   * @param dirX which way the metal is pushed
   */
  dent(x: number, y: number, z: number, dirX: number, dirZ: number, depth: number): void {
    if (this.isCyclist || this.crushed || depth <= 0) return;
    _tmpQuat.copy(this.rotation).invert();
    _dentAt.set(x, y, z).sub(this.position).applyQuaternion(_tmpQuat);
    _dentPush.set(dirX, 0, dirZ).applyQuaternion(_tmpQuat);
    this.dents.add(_dentAt, _dentPush, depth, 0.9 + depth * 2);
  }

  /** The wheel nearest to a place comes off. Null if there is none left there. */
  loseWheel(
    x: number,
    y: number,
    z: number
  ): { geometry: THREE.BufferGeometry; material: THREE.Material; radius: number; at: THREE.Vector3 } | null {
    if (!this.wheels || !this.wheelMesh) return null;
    const { centers, geo, radius } = this.wheels;
    _dentAt.set(x, y, z).sub(this.position).applyQuaternion(_tmpQuat.copy(this.rotation).invert());
    const distance = (i: number) => centers[i].distanceToSquared(_dentAt);
    const nearest = centers.map((_, i) => i).reduce((a, b) => (distance(b) < distance(a) ? b : a));
    if (this.lostWheels.has(nearest)) return null;
    this.lostWheels.add(nearest);
    this.poseWheels();
    const at = centers[nearest].clone().applyQuaternion(this.rotation).add(this.position);
    return { geometry: geo, material: this.wheelMesh.material as THREE.Material, radius, at };
  }

  private poseWheels(): void {
    if (!this.wheelMesh || !this.wheels) return;
    this.wheels.centers.forEach((center, i) => {
      // Left-hand wheels are the same model turned around, so the rims face outwards on both sides.
      _tmpEuler.set(-this.wheelSpin, center.x < 0 ? Math.PI : 0, 0, 'XYZ');
      _tmpMatrix.makeRotationFromEuler(_tmpEuler).setPosition(center);
      if (this.lostWheels.has(i)) _tmpMatrix.makeScale(0, 0, 0);
      this.wheelMesh!.setMatrixAt(i, _tmpMatrix);
    });
    this.wheelMesh.instanceMatrix.needsUpdate = true;
  }

  /** Spins the wheels with ground speed; cyclists also pedal, legs in antiphase. */
  updateAnimation(dt: number): void {
    if (this.knocked) return;
    if (!this.isCyclist) {
      if (this.wheels && this.speed > 0.05 && dt > 0) {
        this.wheelSpin = (this.wheelSpin + (this.speed / this.wheels.radius) * dt) % (Math.PI * 2);
        this.poseWheels();
      }
      return;
    }
    if (this.speed > 0.15 && dt > 0) {
      const wheelStep = (this.speed / CYCLIST_WHEEL_RADIUS) * dt;
      if (this.frontWheelMesh) this.frontWheelMesh.rotation.x -= wheelStep;
      if (this.rearWheelMesh) this.rearWheelMesh.rotation.x -= wheelStep;
      this.pedalPhase = (this.pedalPhase + wheelStep * 0.55) % (Math.PI * 2);
    }
    const amp = this.speed > 0.15 ? 1 : 0.25;
    const lp = this.pedalPhase;
    const rp = this.pedalPhase + Math.PI;
    if (this.leftLegMesh) {
      this.leftLegMesh.position.y = CYCLIST_HIP_Y + Math.sin(lp) * 0.075 * amp;
      this.leftLegMesh.position.z = CYCLIST_HIP_Z + Math.cos(lp) * 0.045 * amp;
      this.leftLegMesh.rotation.x = Math.cos(lp) * 0.34 * amp;
    }
    if (this.rightLegMesh) {
      this.rightLegMesh.position.y = CYCLIST_HIP_Y + Math.sin(rp) * 0.075 * amp;
      this.rightLegMesh.position.z = CYCLIST_HIP_Z + Math.cos(rp) * 0.045 * amp;
      this.rightLegMesh.rotation.x = Math.cos(rp) * 0.34 * amp;
    }
  }

  setKinematicPose(x: number, y: number, z: number, yaw: number, pitch = 0): void {
    this.x = x;
    this.y = y;
    this.z = z;
    this.yaw = yaw;
    this.dirX = -Math.sin(yaw);
    this.dirZ = -Math.cos(yaw);
    _tmpEuler.set(pitch, yaw, 0, 'YXZ');
    _tmpQuat.setFromEuler(_tmpEuler);
    this.body.setNextKinematicTranslation({ x, y, z });
    this.body.setNextKinematicRotation({ x: _tmpQuat.x, y: _tmpQuat.y, z: _tmpQuat.z, w: _tmpQuat.w });
    this.position.set(x, y, z);
    this.rotation.copy(_tmpQuat);
  }

  /** Call before each physics step, so that the car can be drawn between two of them. */
  rememberPose(): void {
    this.lastPosition.copy(this.position);
    this.lastRotation.copy(this.rotation);
  }

  /** Draws the car between the last step (0) and this one (1). */
  draw(alpha: number): void {
    this.mesh.position.lerpVectors(this.lastPosition, this.position, alpha);
    this.mesh.quaternion.slerpQuaternions(this.lastRotation, this.rotation, alpha);
  }

  /**
   * Switches a kinematic traffic car to dynamic physics right before imminent player impact
   * so Rapier solves a finite-mass dynamic collision instead of an infinite-mass kinematic catapult.
   */
  wakeDynamicForCollision(): void {
    if (!this.active || this.knocked || this.driver) return;
    this.comeLoose(this.isCyclist ? 0.35 : 0.15);
    this.body.setLinvel({ x: this.dirX * this.speed, y: 0, z: this.dirZ * this.speed }, true);
    this.body.setAngvel({ x: 0, y: 0, z: 0 }, true);
  }

  private comeLoose(linearDamping = 0.35): void {
    this.letGo();
    this.knocked = true;
    this.knockedTimer = 0;
    this.frozenFor = 0;
    this.body.setBodyType(RAPIER.RigidBodyType.Dynamic, true);
    this.body.setLinearDamping(linearDamping);
    this.body.setAngularDamping(0.45);
  }

  /**
   * Leaves the lanes: from now on `driver` gives the body its velocity before every step. Someone who was
   * hit, but still stands on all four wheels, can do that as well.
   */
  takeWheel(driver: FreeDriver): boolean {
    if (!this.active || this.crushed || this.launched || !this.upright) return false;
    const { vx, vz, spin } = this.motion;
    if (!this.knocked) {
      // On its rails the body is always one step behind, and after it was put on the road even further
      this.body.setTranslation(this.position, true);
      this.body.setRotation(this.rotation, true);
    }
    this.driver = driver;
    this.knocked = false;
    this.knockedTimer = 0;
    this.struck = false;
    this.generation = 0;
    this.pileUp = null;
    this.turn = null;
    this.stuckTimer = 0;
    this.body.setBodyType(RAPIER.RigidBodyType.Dynamic, true);
    this.body.setGravityScale(0, true);
    this.body.setLinearDamping(0);
    this.body.setAngularDamping(0);
    this.body.setLinvel({ x: vx, y: 0, z: vz }, true);
    this.body.setAngvel({ x: 0, y: spin, z: 0 }, true);
    this.collider.setCollisionGroups(makeCollisionGroups(CG.TRAFFIC, CG.PLAYER | DRIVES_INTO));
    return true;
  }

  private letGo(): void {
    if (!this.driver) return;
    this.driver = null;
    this.body.setGravityScale(1, true);
    this.collider.setCollisionGroups(makeCollisionGroups(CG.TRAFFIC, CG.PLAYER | COLLIDES_WITH));
  }

  /** Back into the lane that it is driving along anyway. It moves over to its middle by and by. */
  joinTraffic(edge: RoadEdge, forward: boolean, progress: number, laneOffset: number, lateral: number): void {
    this.letGo();
    this.edge = edge;
    this.forward = forward;
    this.progress = progress;
    this.laneOffset = laneOffset;
    this.swerveOffset = lateral - laneOffset;
    this.swerveTarget = 0;
    this.swerveTimer = 0;
    this.speed = Math.max(0, this.speed);
    this.body.setBodyType(RAPIER.RigidBodyType.KinematicPositionBased, true);
  }

  /** Where the last physics step has left the body. */
  followBody(): void {
    const t = this.body.translation();
    const r = this.body.rotation();
    this.x = t.x;
    this.y = t.y;
    this.z = t.z;
    this.position.set(t.x, t.y, t.z);
    this.rotation.set(r.x, r.y, r.z, r.w);
    // Where it points now, seen from above
    const dirX = -2 * (r.x * r.z + r.w * r.y);
    const dirZ = 2 * (r.x * r.x + r.y * r.y) - 1;
    const len = Math.hypot(dirX, dirZ);
    if (len > 0.3) {
      this.dirX = dirX / len;
      this.dirZ = dirZ / len;
      this.yaw = Math.atan2(-this.dirX, -this.dirZ);
    }
  }

  /** Nothing came of it: drives on from where it has rolled to. */
  driveOn(): void {
    if (!this.knocked || this.struck || this.crushed) return;
    const rolled = this.speed * this.knockedTimer;
    if (this.turn) this.turn.distTraveled += rolled;
    else this.progress += rolled;
    this.knocked = false;
    this.knockedTimer = 0;
    this.body.setBodyType(RAPIER.RigidBodyType.KinematicPositionBased, true);
  }

  /** How it moves right now. Right before a physics step that is how it goes into a collision. */
  get motion(): Motion {
    const { spec, free } = this;
    const { mass } = spec;
    const v = free ? this.body.linvel() : { x: this.dirX * this.speed, z: this.dirZ * this.speed };
    const spin = free ? this.body.angvel().y : 0;
    return { x: this.x, z: this.z, vx: v.x, vz: v.z, spin, mass, inertia: yawInertia(mass, spec.w, spec.l) };
  }

  /** Moved by the physics engine rather than along a lane */
  get free(): boolean {
    return (this.knocked || this.driver !== null) && !this.crushed;
  }

  /** Rapier has already transferred momentum at the contact point. Only the Bulldozer adds a shove. */
  takeBlow(jolt: number, dirX: number, dirZ: number, shove = 0): number {
    if (!this.active || this.crushed) return 0;
    if (this.driver) {
      if (this.driver.takesBlow(jolt + shove)) return ramp(jolt, 9, 21) * 0.6;
      this.comeLoose(0.15);
    }
    if (!this.knocked) this.wakeDynamicForCollision();
    this.struck = true;
    this.turn = null;
    if (shove > 0) {
      const impulse = this.spec.mass * shove;
      this.body.applyImpulse({ x: dirX * impulse, y: 0, z: dirZ * impulse }, true);
    }
    return this.isCyclist ? 0 : ramp(jolt, 9, 21);
  }

  /** A struck car rolls more freely along its wheels than across them. Opposing
   * slip at the two axles also brings a spin to a gradual stop. */
  rollOnRoad(dt: number): void {
    if (!this.knocked || !this.struck || this.isCyclist || this.launched || !this.upright || this.body.isSleeping()) return;
    const v = this.body.linvel();
    const w = this.body.angvel();
    const spin = THREE.MathUtils.clamp(w.y, -MAX_SKID_SPIN, MAX_SKID_SPIN);
    if (spin !== w.y) this.body.setAngvel({ x: w.x, y: spin, z: w.z }, true);

    const across = v.z * this.dirX - v.x * this.dirZ;
    const { mass, l } = this.spec;
    const limit = TYRE_SCRUB * dt;
    // Use Rapier's centre of mass even on the first frame after switching from kinematic motion.
    const p = this.body.worldCom();
    for (const axle of [-0.3 * l, 0.3 * l]) {
      const slip = across - spin * axle;
      const impulse = -0.5 * mass * THREE.MathUtils.clamp(slip, -limit, limit);
      this.body.applyImpulseAtPoint(
        { x: -this.dirZ * impulse, y: 0, z: this.dirX * impulse },
        { x: p.x + this.dirX * axle, y: p.y, z: p.z + this.dirZ * axle },
        false
      );
    }
    if (this.wheels) {
      const along = v.x * this.dirX + v.z * this.dirZ;
      this.wheelSpin = (this.wheelSpin + (along / this.wheels.radius) * dt) % (2 * Math.PI);
      this.poseWheels();
    }
  }

  /** Turns the car into a wreck that slides along the road with this velocity. */
  knock(impX: number, impZ: number): void {
    if (!this.active || this.crushed) return;
    if (!this.knocked) this.comeLoose();
    this.struck = true;
    this.turn = null;
    this.body.setLinvel({ x: impX, y: 0, z: impZ }, true);
    this.body.setAngvel({ x: 0, y: 0, z: 0 }, true);
  }

  /** Thrown through the air, where the taxi cannot touch it */
  get flying(): boolean {
    return this.launched && this.knockedTimer < FLIGHT_TIME;
  }

  /** Stands on its wheels, or nearly so */
  get upright(): boolean {
    const { x, z } = this.rotation;
    return 1 - 2 * (x * x + z * z) > 0.7;
  }

  /** Throws the car through the air, tumbling around the given axes. */
  launch(vx: number, vy: number, vz: number, spin: { x: number; y: number; z: number }): void {
    if (!this.active || this.crushed) return;
    this.knock(vx, vz);
    this.launched = true;
    this.knockedTimer = 0;
    this.body.setLinvel({ x: vx, y: vy, z: vz }, true);
    this.body.setAngvel(spin, true);
    this.collider.setCollisionGroups(makeCollisionGroups(CG.TRAFFIC, COLLIDES_WITH));
  }

  /** Turns the car into a block of ice. False if it is not driving. */
  freeze(seconds: number): boolean {
    if (!this.active || this.knocked) return false;
    this.frozenFor = seconds;
    this.speed = 0;
    return true;
  }

  /** Flattens the car where it stands. */
  crush(): void {
    if (!this.active || this.crushed) return;
    this.letGo();
    this.knocked = true;
    this.knockedTimer = 0;
    this.crushed = true;
    this.struck = true;
    this.frozenFor = 0;
    this.speed = 0;
    this.turn = null;
    this.body.setBodyType(RAPIER.RigidBodyType.KinematicPositionBased, true);
    this.body.setTranslation({ x: 0, y: -200, z: 0 }, false);
    this.body.setNextKinematicTranslation({ x: 0, y: -200, z: 0 });
  }

  /** Follows the wreck of a car that was hit, thrown or flattened. False once it can go. */
  updateWreck(dt: number): boolean {
    this.knockedTimer += dt;
    if (this.crushed) {
      const height = Math.max(CRUSHED_HEIGHT, 1 - this.knockedTimer * 7);
      const spread = 1 + (1 - height) * 0.12;
      this.mesh.scale.set(spread, height, spread);
      this.position.y = this.y - this.spec.h * 0.5 * (1 - height);
      return this.knockedTimer < CRUSHED_DESPAWN_TIME;
    }
    this.followBody();
    if (this.launched && !this.flying) {
      this.launched = false;
      this.collider.setCollisionGroups(makeCollisionGroups(CG.TRAFFIC, CG.PLAYER | COLLIDES_WITH));
    }
    return true;
  }

  /** Its speed in this direction, also as a wreck that slides along the road. */
  speedAlong(dirX: number, dirZ: number): number {
    if (!this.knocked && !this.driver) return this.speed * (this.dirX * dirX + this.dirZ * dirZ);
    const v = this.body.linvel();
    return v.x * dirX + v.z * dirZ;
  }

  footprint(): Footprint {
    return {
      x: this.x,
      z: this.z,
      dirX: this.dirX,
      dirZ: this.dirZ,
      halfWidth: this.spec.w * 0.5,
      halfLength: this.spec.l * 0.5,
    };
  }

  private clearDamage(): void {
    this.letGo();
    this.offDuty = false;
    this.knocked = false;
    this.knockedTimer = 0;
    this.frozenFor = 0;
    this.crushed = false;
    this.launched = false;
    this.wrecked = false;
    this.struck = false;
    this.generation = 0;
    this.pileUp = null;
    this.smokeFor = 0;
    this.mesh.scale.set(1, 1, 1);
    this.dents.mend(0);
    if (this.lostWheels.size > 0) {
      this.lostWheels.clear();
      this.poseWheels();
    }
    this.collider.setCollisionGroups(makeCollisionGroups(CG.TRAFFIC, CG.PLAYER | COLLIDES_WITH));
  }

  despawn(): void {
    this.active = false;
    this.clearDamage();
    this.edge = null;
    this.turn = null;
    this.roundaboutEntryEdgeId = null;
    this.roundaboutSteps = 0;
    this.mesh.visible = false;
    this.body.setBodyType(RAPIER.RigidBodyType.KinematicPositionBased, true);
    this.body.setTranslation({ x: 0, y: -200, z: 0 }, false);
    this.body.setNextKinematicTranslation({ x: 0, y: -200, z: 0 });
  }
}
