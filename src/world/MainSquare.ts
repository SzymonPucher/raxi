import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import squareUrl from '../assets/models/main_square.glb?url';
import patternUrl from '../assets/textures/main_square_paving.webp?url';
import shadeUrl from '../assets/textures/main_square_shade.webp?url';
import settsUrl from '../assets/textures/setts.webp?url';
import mosaicUrl from '../assets/textures/fountain_mosaic.webp?url';
import leavesUrl from '../assets/textures/leaves.webp?url';
import shopsUrl from '../assets/textures/shops.webp?url';
import { Rng } from '../core/Rng';
import { CG } from '../physics/collisionGroups';
import { PhysicsWorld } from '../physics/PhysicsWorld';
import { HeightMap } from './HeightMap';
import { MapDefinition } from './mapData';
import { markPaved } from './PavedGround';
import { planShopfronts } from './Shopfronts';

/** Someone's place on a bench: the middle of the bench at that spot, and the way they face. */
export interface BenchSeat {
  x: number;
  y: number;
  z: number;
  yaw: number;
}

/**
 * Mikołów's Rynek, ul. Jana Pawła II and ul. Krakowska, made in Blender
 * (blender/build_main_square.py → src/assets/models/main_square.glb and src/assets/textures).
 *
 * The file is a flat plan of the whole area. Here it is laid on the terrain: the paving point by
 * point, the fountain level, everything else piece by piece. Pieces are told apart by the start of
 * their name ("Lamp.012" is a Lamp) and merged into a few meshes per tile. Shopfronts and house doors
 * come one of each; planShopfronts says where on the houses to put them. If the file fails to load,
 * the area stays bare ground.
 */
export interface MainSquare {
  group: THREE.Group;
  /** Places on the benches that are taken. */
  seats: BenchSeat[];
  /** Moves the water. */
  update(timeSec: number): void;
  updateVisibility(x: number, z: number, drawDistance: number): void;
  /** Frees the textures that are not on a material. */
  dispose(): void;
}

const TEXTURE_URLS = {
  pattern: patternUrl,
  shade: shadeUrl,
  setts: settsUrl,
  mosaic: mosaicUrl,
  leaves: leavesUrl,
  shops: shopsUrl,
};

type SquareTextures = Record<keyof typeof TEXTURE_URLS, THREE.Texture>;
type SquareAssets = SquareTextures & { pieces: THREE.Object3D[] };

let assets: SquareAssets | undefined;

/** Height of the paving above the physics ground, like the road meshes. */
const PAVING_LIFT = 0.04;
const TILE = 64;
/** Benches, bins and other small things are not drawn further away than this... */
const SMALL_RANGE = 150;
/** ...and only throw a shadow when closer than this. Shopfronts do the same. */
const SMALL_SHADOW_RANGE = 45;

/** What cars bump into: half width, height and half depth of a box around the origin. */
const SOLID: Record<string, [number, number, number]> = {
  Lamp: [0.2, 3, 0.2],
  LampFour: [0.2, 3, 0.2],
  Bench: [0.95, 0.9, 0.42],
  Bin: [0.25, 1, 0.16],
  PlanterSpruce: [0.5, 0.9, 0.5],
  PlanterJuniper: [0.5, 0.9, 0.5],
  Bollard: [0.09, 0.9, 0.09],
  Tree: [0.26, 2.5, 0.26],
  TreeBig: [0.3, 3, 0.3],
  UmbrellaSquare: [1.05, 0.8, 0.75],
  UmbrellaRound: [1.1, 0.8, 1.1],
  UmbrellaCafe: [1.1, 0.8, 1.1],
  UmbrellaTeal: [1.1, 0.8, 1.1],
  BeerHut: [2.35, 3, 1.9],
  FencePanel: [1, 1, 0.07],
  PotConifer: [0.22, 0.9, 0.22],
  AdColumn: [0.66, 3, 0.66],
  Goats: [1.35, 1.6, 1],
  Saint: [1.2, 3, 1.2],
  PoetBench: [0.85, 1, 0.4],
  ShrubBed: [1.6, 0.8, 0.6],
  Collider: [0.5, 1, 0.5],
};

const SMALL = new Set([
  'Bench',
  'Bin',
  'PlanterSpruce',
  'PlanterJuniper',
  'Bollard',
  'FencePanel',
  'PotConifer',
  'PoetBench',
  'ShrubBed',
]);

/** Downloads the model. Must finish before the first world is built. */
export async function loadMainSquareModel(): Promise<void> {
  if (assets) return;
  try {
    const loader = new THREE.TextureLoader();
    const [gltf, textures] = await Promise.all([
      new GLTFLoader().loadAsync(squareUrl),
      Promise.all(
        Object.entries(TEXTURE_URLS).map(
          async ([name, url]) => [name, await loader.loadAsync(url)] as const
        )
      ),
    ]);
    registerMainSquareModel(gltf, Object.fromEntries(textures) as SquareTextures);
  } catch (err) {
    console.warn('main_square.glb failed to load; the Rynek stays unpaved', err);
  }
}

export function registerMainSquareModel(
  gltf: { scene: THREE.Group },
  textures: SquareTextures
): void {
  const { pattern, shade, setts, mosaic, leaves, shops } = textures;
  for (const tex of [pattern, shade, setts, mosaic, leaves, shops]) tex.flipY = false; // as glTF has it
  // Only for what is seen at a low angle and has lines or letters: it is costly over a whole street
  for (const tex of [pattern, shops]) tex.anisotropy = 4;
  setts.anisotropy = 2;
  for (const tex of [setts, mosaic]) tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
  for (const tex of [mosaic, leaves, shops]) tex.colorSpace = THREE.SRGBColorSpace;
  assets = { ...textures, pieces: gltf.scene.children };
}

/** Null for maps without the square and until the model is loaded (headless tests never load it). */
export function buildMainSquare(map: MapDefinition, physics: PhysicsWorld): MainSquare | null {
  if (!assets || !map.pedestrianZone) return null;
  const { heightMap } = map;
  const { pattern, shade, setts } = assets;
  const sprayNoise = createSprayNoise();
  const group = new THREE.Group();
  group.name = 'MainSquare';
  const time = { value: 0 };
  const paving = createPavingMaterial(assets);
  const furniture = new THREE.MeshLambertMaterial({ vertexColors: true });
  const leaves = createLeafMaterial(assets.leaves);
  const fronts = createFrontMaterial(assets.shops);
  const tiles = new Map<string, Tile>();
  const water: THREE.BufferGeometry[] = [];
  const jets: THREE.Object3D[] = [];
  const shopModels: THREE.Object3D[] = [];
  const doorModels: THREE.Object3D[] = [];
  const seats: BenchSeat[] = [];
  let fountainLevel = 0;
  const tileAt = (x: number, z: number): Tile => {
    const key = `${Math.floor(x / TILE)}_${Math.floor(z / TILE)}`;
    let tile = tiles.get(key);
    if (!tile) tiles.set(key, (tile = { big: [], small: [], leaves: [], fronts: [] }));
    return tile;
  };

  for (const piece of assets.pieces) {
    const kind = piece.name.replace(/[\d_.]+$/, '');
    piece.updateMatrixWorld(true);
    const { x, z } = piece.position;
    const meshes: THREE.Mesh[] = [];
    piece.traverse((o) => {
      if ((o as THREE.Mesh).isMesh) meshes.push(o as THREE.Mesh);
    });

    if (piece.name.startsWith('Paving')) {
      for (const mesh of meshes) {
        const geo = drape(mesh.geometry.clone(), heightMap, PAVING_LIFT);
        const stones = geo.getAttribute('uv1');
        for (let i = 0; i < stones.count; i++) stones.setY(i, 1 - stones.getY(i)); // glTF counts v downwards
        geo.setAttribute('setts', stones);
        geo.deleteAttribute('uv1');
        geo.computeVertexNormals();
        geo.computeBoundingSphere();
        const ground = new THREE.Mesh(geo, paving);
        ground.receiveShadow = true;
        // Drawn once everything standing on it is there, so that hidden stones cost nothing (terrain is 1)
        ground.renderOrder = 0.5;
        group.add(markPaved(ground));
      }
      continue;
    }
    if (kind.startsWith('Jet')) {
      jets.push(piece);
      continue;
    }
    if (kind.startsWith('Shop') || kind.startsWith('Door')) {
      (kind.startsWith('Shop') ? shopModels : doorModels).push(piece);
      continue;
    }

    if (kind === 'Seat') {
      const yaw = new THREE.Euler().setFromQuaternion(piece.quaternion, 'YXZ').y;
      seats.push({ x, y: heightMap.sample(x, z) + PAVING_LIFT, z, yaw });
      continue;
    }

    // The fountain stays level at the height of its middle
    let level = heightMap.sample(x, z) + PAVING_LIFT;
    if (kind === 'Fountain' || kind === 'Water') {
      const middle = new THREE.Box3().setFromObject(piece).getCenter(new THREE.Vector3());
      level = fountainLevel = heightMap.sample(middle.x, middle.z);
    }
    const solid = SOLID[kind];
    if (solid) {
      const [hx, h, hz] = solid;
      const s = piece.scale;
      physics.createStaticBox(
        x,
        level + (h * s.y) / 2,
        z,
        hx * s.x,
        (h * s.y) / 2,
        hz * s.z,
        { kind: 'building' },
        // Not STATIC_WORLD: the camera would jump in front of every lamp post it passes
        CG.PROPS_BREAKABLE,
        new THREE.Euler().setFromQuaternion(piece.quaternion, 'YXZ').y
      );
    }
    if (kind === 'Collider') continue;

    for (const mesh of meshes) {
      const material = (mesh.material as THREE.MeshStandardMaterial).name;
      const geo = mesh.geometry.clone().applyMatrix4(mesh.matrixWorld);
      if (kind.startsWith('Channel')) drape(geo, heightMap, PAVING_LIFT);
      else geo.translate(0, level, 0);
      if (material === 'Water') {
        water.push(onlyAttributes(geo, ['position', 'normal', 'uv']));
        continue;
      }
      const tile = tileAt(x, z);
      if (material === 'Leaves') {
        tile.leaves.push(onlyAttributes(geo, ['position', 'normal', 'color', 'uv']));
      } else {
        // Parts with a material of their own (the lamp globes) get its colour painted on
        if (material !== 'Details') tint(geo, (mesh.material as THREE.MeshStandardMaterial).color);
        tile[SMALL.has(kind) ? 'small' : 'big'].push(
          onlyAttributes(geo, ['position', 'normal', 'color'])
        );
      }
    }
  }

  const rng = new Rng(1222);
  const next = { shop: [] as THREE.Object3D[], door: [] as THREE.Object3D[] };
  for (const front of planShopfronts(map)) {
    const models = front.kind === 'shop' ? shopModels : doorModels;
    if (models.length === 0) continue;
    // Every model once before any comes again
    if (next[front.kind].length === 0) next[front.kind] = rng.shuffle(models);
    const model = next[front.kind].pop()!;
    const place = new THREE.Matrix4().compose(
      new THREE.Vector3(front.x, front.y, front.z),
      new THREE.Quaternion().setFromEuler(new THREE.Euler(0, front.yaw, 0)),
      new THREE.Vector3(front.scaleX, front.scaleY, 1)
    );
    const out = [-Math.sin(front.yaw), -Math.cos(front.yaw)];
    const halfWidth = ((front.kind === 'shop' ? 4.75 : 2) * front.scaleX) / 2;
    physics.createStaticBox(
      front.x + out[0] * 0.13,
      front.y + 1.4,
      front.z + out[1] * 0.13,
      halfWidth,
      1.5,
      0.15,
      { kind: 'building' },
      CG.PROPS_BREAKABLE,
      front.yaw
    );
    tileAt(front.x, front.z).fronts.push(...frontGeometries(model, place, rng.chance(0.5)));
  }

  const culled: Array<{ mesh: THREE.Mesh; range: number; shadowRange: number }> = [];
  const addMerged = (
    geos: THREE.BufferGeometry[],
    material: THREE.Material,
    range = Infinity,
    shadowRange = Infinity
  ) => {
    if (geos.length === 0) return;
    const merged = mergeGeometries(geos);
    for (const g of geos) g.dispose();
    merged.computeBoundingSphere();
    const mesh = new THREE.Mesh(merged, material);
    // Near tiles first, and all of them before the houses behind, so that less is painted over
    mesh.position.copy(merged.boundingSphere!.center);
    merged.translate(-mesh.position.x, -mesh.position.y, -mesh.position.z);
    mesh.renderOrder = -1;
    // The shade inside a crown is painted on; looking it up for every leaf is slow and hardly shows
    mesh.receiveShadow = material !== leaves;
    culled.push({ mesh, range, shadowRange });
    group.add(mesh);
  };
  for (const tile of tiles.values()) {
    addMerged(tile.big, furniture);
    addMerged(tile.small, furniture, SMALL_RANGE, SMALL_SHADOW_RANGE);
    addMerged(tile.leaves, leaves);
    addMerged(tile.fronts, fronts, Infinity, SMALL_SHADOW_RANGE);
  }

  if (water.length > 0) {
    const pool = new THREE.Mesh(
      mergeGeometries(water),
      createWaterMaterial(assets.mosaic, time, jets)
    );
    pool.receiveShadow = true;
    group.add(pool);
  }
  if (jets.length > 0) group.add(...createSpray(jets, fountainLevel, time, sprayNoise));

  return {
    group,
    seats,
    update(timeSec: number) {
      time.value = timeSec;
    },
    updateVisibility(x: number, z: number, drawDistance: number) {
      for (const { mesh, range, shadowRange } of culled) {
        const away =
          Math.hypot(mesh.position.x - x, mesh.position.z - z) -
          mesh.geometry.boundingSphere!.radius;
        mesh.visible = away <= Math.min(range, drawDistance + 180);
        mesh.castShadow = away <= shadowRange;
      }
    },
    dispose() {
      // Only the shaders know these, so clearing the materials does not reach them
      for (const tex of [pattern, shade, setts, sprayNoise]) tex.dispose();
    },
  };
}

interface Tile {
  big: THREE.BufferGeometry[];
  small: THREE.BufferGeometry[];
  leaves: THREE.BufferGeometry[];
  fronts: THREE.BufferGeometry[];
}

/** Rows of the shop picture as v from its top (see square_shops.py): signs, then a strip with plain
 * white in the middle, then what is behind the glass. */
const SIGNS_END = 0.31;
const WINDOWS_START = 0.4;
const WHITE: [number, number] = [0.5, 0.35];

/** One shopfront or door for the merged mesh. The second name of a shop is half a picture further. */
function frontGeometries(
  model: THREE.Object3D,
  place: THREE.Matrix4,
  secondName: boolean
): THREE.BufferGeometry[] {
  const out: THREE.BufferGeometry[] = [];
  model.traverse((o) => {
    const mesh = o as THREE.Mesh;
    if (!mesh.isMesh) return;
    const geo = mesh.geometry.clone().applyMatrix4(place);
    if ((mesh.material as THREE.Material).name !== 'Shop') {
      const count = geo.getAttribute('position').count;
      geo.setAttribute(
        'uv',
        new THREE.Float32BufferAttribute(Array.from({ length: count }, () => WHITE).flat(), 2)
      );
    } else if (secondName) {
      const uv = geo.getAttribute('uv');
      for (let i = 0; i < uv.count; i++) if (uv.getY(i) < SIGNS_END) uv.setX(i, uv.getX(i) + 0.5);
    }
    out.push(onlyAttributes(geo, ['position', 'normal', 'color', 'uv']));
  });
  return out;
}

/** Shop windows are lit from inside, so they stay bright on the shady side of the street. */
function createFrontMaterial(map: THREE.Texture): THREE.MeshLambertMaterial {
  const mat = new THREE.MeshLambertMaterial({ map, vertexColors: true });
  mat.onBeforeCompile = (shader) => {
    shader.fragmentShader = shader.fragmentShader.replace(
      '#include <emissivemap_fragment>',
      `if (vMapUv.y > ${WINDOWS_START.toFixed(2)}) totalEmissiveRadiance += sampledDiffuseColor.rgb * 0.45;`
    );
  };
  return mat;
}

/** Lifts every point of a flat model onto the terrain. */
function drape(
  geo: THREE.BufferGeometry,
  heightMap: HeightMap,
  lift: number
): THREE.BufferGeometry {
  const pos = geo.getAttribute('position');
  for (let i = 0; i < pos.count; i++) {
    pos.setY(i, pos.getY(i) + heightMap.sample(pos.getX(i), pos.getZ(i)) + lift);
  }
  return geo;
}

function onlyAttributes(geo: THREE.BufferGeometry, names: string[]): THREE.BufferGeometry {
  for (const name of Object.keys(geo.attributes)) {
    if (!names.includes(name)) geo.deleteAttribute(name);
  }
  return geo;
}

function tint(geo: THREE.BufferGeometry, color: THREE.Color): void {
  const attr = geo.getAttribute('color');
  for (let i = 0; i < attr.count; i++) {
    attr.setXYZ(i, attr.getX(i) * color.r, attr.getY(i) * color.g, attr.getZ(i) * color.b);
  }
}

/**
 * Setts: a tiling texture gives the relief of the 10 cm stones, and every stone is ordinary, pale or
 * dark. The two grids and the cross lines of the streets are worked out here, everything that does
 * not repeat comes from the pattern picture. Close up both are read once per stone, so each has one
 * colour and lines stay sharp; further away they blend.
 */
function createPavingMaterial({ setts, pattern, shade }: SquareAssets): THREE.MeshLambertMaterial {
  const mat = new THREE.MeshLambertMaterial({
    polygonOffset: true,
    polygonOffsetFactor: -1,
    polygonOffsetUnits: -1,
  });
  mat.onBeforeCompile = (shader) => {
    shader.uniforms.settsMap = { value: setts };
    shader.uniforms.patternMap = { value: pattern };
    shader.uniforms.shadeMap = { value: shade };
    shader.vertexShader = shader.vertexShader
      .replace(
        '#include <common>',
        '#include <common>\nattribute vec2 setts;\nvarying vec2 vSetts;\nvarying vec2 vPlace;'
      )
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvSetts = setts;\nvPlace = uv;');
    shader.fragmentShader = shader.fragmentShader
      .replace(
        '#include <common>',
        /* glsl */ `#include <common>
        uniform sampler2D settsMap;
        uniform sampler2D patternMap;
        uniform sampler2D shadeMap;
        varying vec2 vSetts;
        varying vec2 vPlace;

        // How much of a pixel lies on a strip that repeats every 'period' metres
        vec2 strip(vec2 v, vec2 period, float centre, float halfWidth, vec2 pixel) {
          vec2 d = abs(mod(v - centre + period * 0.5, period) - period * 0.5);
          vec2 w = max(pixel, vec2(0.004));
          return clamp((halfWidth - d) / w + 0.5, 0.0, 1.0) * min(vec2(1.0), 3.0 * halfWidth / w);
        }

        // Tone of the repeating lines: 1 = pale, -1 = dark
        float gridTone(vec2 p, float kind, vec2 pixel) {
          if (kind < 0.5) return 0.0;
          vec2 period = kind < 1.5 ? vec2(5.0, 5.2) : kind < 2.5 ? vec2(5.4) : vec2(6.0, 1e4);
          vec2 pale = strip(p, period, 0.0, 0.15, pixel);
          vec2 dark = max(strip(p, period, 0.2, 0.05, pixel), strip(p, period, -0.2, 0.05, pixel));
          if (kind < 1.5) dark = max(dark, strip(p, period, 0.5 * period.x, 0.05, pixel) * vec2(1.0, 0.0) + strip(p, period, 0.5 * period.y, 0.05, pixel) * vec2(0.0, 1.0));
          if (kind > 2.5) dark = max(dark, vec2(strip(p, period, 3.0, 0.05, pixel).x, strip(p, vec2(3.0), 1.5, 0.05, pixel).y));
          float tone = max(pale.x, pale.y) * 0.5;
          tone = mix(tone, -1.0, max(dark.x, dark.y) * (1.0 - step(0.25, tone)));
          if (kind > 1.5 && kind < 2.5 && p.x < 5.4) {
            // West of the drain the cells have a paler border
            vec2 d = abs(mod(p + period * 0.5, period) - period * 0.5);
            float e = min(d.x, d.y);
            float w = max(pixel.x, pixel.y);
            tone += 0.3 * smoothstep(0.24, 0.26 + w, e) * smoothstep(0.86 + w, 0.84, e);
            tone -= 0.4 * clamp((0.05 - abs(e - 0.9)) / w + 0.5, 0.0, 1.0) * min(1.0, 0.15 / w);
          }
          return tone;
        }`
      )
      .replace(
        '#include <map_fragment>',
        /* glsl */ `
        vec2 sx = dFdx(vSetts), sy = dFdy(vSetts), mx = dFdx(vPlace), my = dFdy(vPlace);
        vec2 pixel = vec2(length(vec2(sx.x, sy.x)), length(vec2(sx.y, sy.y)));
        float footprint = max(length(sx), length(sy));
        // 1 where single stones can be made out
        float near = 1.0 - smoothstep(0.03, 0.08, footprint);
        // The grid is written in the thousands (see square_paving.py); lines sit half a stone off
        float kind = floor(vSetts.x / 1000.0 + 0.5);
        vec2 p = vec2(vSetts.x - kind * 1000.0, vSetts.y);
        float tone = texture2D(patternMap, vPlace).r * 2.0 - 1.0;
        float lines = near < 1.0 ? gridTone(p - 0.05, kind, pixel) : 0.0;
        float shift = 1.0;
        if (near > 0.0) {
          vec2 stone = floor(p * 10.0);
          vec2 centre = (stone + 0.5) * 0.1;
          mat2 toPlace = mat2(mx, my) * inverse(mat2(sx, sy));
          float own = textureLod(patternMap, vPlace + toPlace * (centre - p), 0.0).r * 2.0 - 1.0;
          tone = mix(tone, clamp(own * 1.35, -1.0, 1.0), near);
          lines = mix(lines, gridTone(centre - 0.05, kind, vec2(0.0)), near);
          shift += near * 0.18 * (fract(52.98 * fract(dot(stone, vec2(0.0671, 0.00584)))) - 0.5);
        }
        tone = mix(lines, tone, smoothstep(0.04, 0.3, abs(tone)));
        float relief = texture2D(settsMap, p / 6.4).r / 0.76;
        // The old town hall is drawn in large slabs
        float slab = smoothstep(0.7, 0.95, tone);
        vec2 edge = abs(fract(p / vec2(0.6, 0.4)) - 0.5) * vec2(0.6, 0.4);
        relief = mix(relief, 1.0 - 0.25 * smoothstep(0.012 + footprint, 0.004, min(0.3 - edge.x, 0.2 - edge.y)), slab);
        vec3 stoneColor = mix(vec3(0.5, 0.482, 0.452), vec3(0.76, 0.755, 0.71), max(tone, 0.0));
        stoneColor = mix(stoneColor, vec3(0.16, 0.154, 0.15), max(-tone, 0.0) * 0.85);
        diffuseColor.rgb = stoneColor * relief * shift * texture2D(shadeMap, vPlace).r * 2.0;
        `
      );
  };
  return mat;
}

/** Leaf cards carry normals that round off the whole crown, so both sides must be lit alike. */
function createLeafMaterial(map: THREE.Texture): THREE.MeshLambertMaterial {
  const mat = new THREE.MeshLambertMaterial({
    map,
    vertexColors: true,
    alphaTest: 0.45,
    side: THREE.DoubleSide,
  });
  mat.onBeforeCompile = (shader) => {
    shader.fragmentShader = shader.fragmentShader
      .replace(
        '#include <normal_fragment_begin>',
        'float faceDirection = 1.0;\nvec3 normal = normalize(vNormal);\nvec3 nonPerturbedNormal = normal;'
      )
      .replace(
        '#include <map_fragment>',
        /* glsl */ `
        // A little sharper than usual, or crowns get a smooth outline at a distance
        diffuseColor *= texture2D(map, vMapUv, -0.7);
        // Cards seen from the side would stick out of the crown as thin lines
        vec3 card = normalize(cross(dFdx(vViewPosition), dFdy(vViewPosition)));
        diffuseColor.a *= smoothstep(0.1, 0.3, abs(dot(card, normalize(vViewPosition))));
        `
      );
  };
  return mat;
}

/** Shallow water over the mosaic floor: ripples bend the picture, jets add rings and foam. */
function createWaterMaterial(
  map: THREE.Texture,
  time: { value: number },
  jets: THREE.Object3D[]
): THREE.MeshLambertMaterial {
  const splashes = jets.map((jet) => {
    // An upright jet falls back on its foot, an arc lands at its far end (+X)
    const p = new THREE.Vector3(jet.name.startsWith('JetArc') ? 1 : 0, 0, 0).applyMatrix4(
      jet.matrixWorld
    );
    return new THREE.Vector3(p.x, p.z, jet.name.startsWith('JetArc') ? 0.32 : 0.42);
  });
  const mat = new THREE.MeshLambertMaterial({ map });
  mat.onBeforeCompile = (shader) => {
    shader.uniforms.time = time;
    shader.uniforms.splashes = { value: splashes };
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', '#include <common>\nvarying vec2 vPlace;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvPlace = position.xz;');
    shader.fragmentShader = shader.fragmentShader
      .replace(
        '#include <common>',
        `#include <common>\nuniform float time;\nuniform vec3 splashes[${splashes.length}];\nvarying vec2 vPlace;`
      )
      .replace(
        '#include <map_fragment>',
        /* glsl */ `
        vec2 q = vPlace;
        vec2 slope = vec2(
          sin(dot(q, vec2(5.1, 2.3)) + time * 2.1) + sin(dot(q, vec2(-3.7, 6.1)) - time * 2.7) + 0.7 * sin(dot(q, vec2(11.3, -7.9)) + time * 3.9),
          sin(dot(q, vec2(-1.9, 5.7)) + time * 2.4) + sin(dot(q, vec2(6.7, 3.1)) - time * 1.9) + 0.7 * sin(dot(q, vec2(8.3, 12.1)) - time * 4.3)
        );
        float foam = 0.0;
        for (int i = 0; i < ${splashes.length}; i++) {
          vec2 away = q - splashes[i].xy;
          float d = length(away);
          slope += away / (d + 0.05) * 5.0 * sin(d * 17.0 - time * 10.0) * exp(-d * 1.5);
          foam += smoothstep(splashes[i].z * 1.7, splashes[i].z * 0.3, d + 0.09 * sin(atan(away.y, away.x) * 7.0 + time * 6.0));
        }
        vec3 bed = texture2D(map, vMapUv + slope * 0.0035).rgb;
        float glint = pow(clamp(0.5 + 0.13 * (slope.x + slope.y), 0.0, 1.0), 6.0);
        diffuseColor.rgb = bed * vec3(0.6, 0.93, 0.95) + 0.35 * glint;
        diffuseColor.rgb = mix(diffuseColor.rgb, vec3(1.25), clamp(foam, 0.0, 0.92));
        `
      )
      .replace(
        '#include <opaque_fragment>',
        /* glsl */ `
        // Low over the water the sky shows in it
        vec3 toEye = normalize(vViewPosition);
        float facing = clamp(dot(toEye, normalize(vNormal + (viewMatrix * vec4(slope.x, 0.0, slope.y, 0.0)).xyz * 0.03)), 0.0, 1.0);
        float mirror = 0.05 + 0.6 * pow(1.0 - facing, 4.0);
        outgoingLight = mix(outgoingLight, vec3(0.42, 0.68, 0.92), mirror);
        #include <opaque_fragment>`
      );
  };
  return mat;
}

/** Jets: foaming columns and arcs whose pattern runs with the water, plus loose drops. */
function createSpray(
  jets: THREE.Object3D[],
  level: number,
  time: { value: number },
  noise: THREE.Texture
): THREE.Object3D[] {
  const mat = new THREE.MeshBasicMaterial({ transparent: true, depthWrite: false });
  mat.onBeforeCompile = (shader) => {
    shader.uniforms.time = time;
    shader.uniforms.noiseMap = { value: noise };
    shader.vertexShader = shader.vertexShader
      .replace(
        '#include <common>',
        '#include <common>\nuniform float time;\nvarying vec2 vFlow;\nvarying vec3 vSide;\nvarying vec3 vEye;\nvarying float vPhase;'
      )
      .replace(
        '#include <begin_vertex>',
        /* glsl */ `#include <begin_vertex>
        vFlow = uv;
        vPhase = instanceMatrix[3].x * 3.7 + instanceMatrix[3].z * 1.3;
        float reach = 1.0 - uv.y;
        transformed.y *= 0.93 + 0.05 * sin(time * 2.6 + vPhase) + 0.03 * sin(time * 7.1 + vPhase * 2.0);
        transformed.xz *= 1.0 + 0.12 * reach * sin(time * 9.0 + vPhase + reach * 9.0);
        vSide = normalize(mat3(modelViewMatrix) * mat3(instanceMatrix) * normal);
        vEye = -(modelViewMatrix * instanceMatrix * vec4(transformed, 1.0)).xyz;`
      );
    shader.fragmentShader = shader.fragmentShader
      .replace(
        '#include <common>',
        '#include <common>\nuniform float time;\nuniform sampler2D noiseMap;\nvarying vec2 vFlow;\nvarying vec3 vSide;\nvarying vec3 vEye;\nvarying float vPhase;'
      )
      .replace(
        '#include <map_fragment>',
        /* glsl */ `
        // glTF counts v downwards: 0 is the tip of a jet, 1 its nozzle
        float along = 1.0 - vFlow.y;
        float core = step(1.25, vFlow.x);
        float speed = mix(-1.1, 1.9, core);
        float n = texture2D(noiseMap, vec2(vFlow.x * 2.0 + vPhase, along * 0.9 - time * speed)).r
          + 0.6 * texture2D(noiseMap, vec2(vFlow.x * 3.0 - vPhase, along * 1.7 - time * speed * 1.4)).r;
        float body = mix(0.62 - along * 0.2, 1.25 - along * 0.55, core);
        float rim = smoothstep(0.05, 0.7, abs(dot(normalize(vSide), normalize(vEye))));
        diffuseColor.a = clamp((n - 0.8 + body) * 1.15, 0.0, 1.0) * rim * smoothstep(1.0, 0.8, along) * mix(0.75, 0.95, core);
        diffuseColor.rgb = mix(vec3(0.72, 0.84, 0.9), vec3(0.97), clamp(n * 0.55 + core * 0.35, 0.0, 1.0));
        `
      );
  };

  const out: THREE.Object3D[] = [];
  for (const arcs of [false, true]) {
    const some = jets.filter((j) => j.name.startsWith('JetArc') === arcs);
    if (some.length === 0) continue;
    const mesh = new THREE.InstancedMesh((some[0] as THREE.Mesh).geometry, mat, some.length);
    some.forEach((jet, i) => mesh.setMatrixAt(i, jet.matrixWorld));
    mesh.position.y = level;
    mesh.renderOrder = 3;
    out.push(mesh);
  }
  out.push(createDrops(jets, level, time));
  return out;
}

/** Tiling streaks of white, longer than wide. */
function createSprayNoise(): THREE.DataTexture {
  const w = 64;
  const h = 64;
  const rng = new Rng(50);
  const base = Array.from({ length: w * h }, () => rng.next());
  const data = new Uint8Array(w * h * 4);
  for (let y = 0; y < h; y++) {
    for (let x = 0; x < w; x++) {
      let sum = 0;
      for (let k = -3; k <= 3; k++)
        sum += base[((y + k + h) % h) * w + x] + 0.5 * base[((y + k + h) % h) * w + ((x + 1) % w)];
      const v = Math.min(1, Math.max(0, (sum / 10.5 - 0.5) * 3 + 0.5));
      data.fill(Math.round(v * 255), (y * w + x) * 4, (y * w + x) * 4 + 4);
    }
  }
  const tex = new THREE.DataTexture(data, w, h);
  tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
  tex.magFilter = THREE.LinearFilter;
  tex.minFilter = THREE.LinearMipmapLinearFilter;
  tex.generateMipmaps = true;
  tex.needsUpdate = true;
  return tex;
}

function createDrops(jets: THREE.Object3D[], level: number, time: { value: number }): THREE.Points {
  const rng = new Rng(77);
  const start: number[] = [];
  const speed: number[] = [];
  const life: number[] = [];
  const v = new THREE.Vector3();
  const add = (x: number, y: number, z: number, vx: number, vy: number, vz: number) => {
    start.push(x, level + y, z);
    speed.push(vx, vy, vz);
    // Until it falls back into the water
    life.push((vy + Math.sqrt(vy * vy + 19.6 * y)) / 9.8, rng.next());
  };
  for (const jet of jets) {
    if (jet.name.startsWith('JetArc')) {
      for (let i = 0; i < 12; i++) {
        v.set(1, 0, 0)
          .applyQuaternion(jet.quaternion)
          .multiplyScalar(jet.scale.x * rng.range(1.5, 2.1));
        add(
          jet.position.x,
          0.25,
          jet.position.z,
          v.x + rng.range(-0.3, 0.3),
          jet.scale.x * rng.range(1.7, 2.3),
          v.z + rng.range(-0.3, 0.3)
        );
      }
      continue;
    }
    const height = jet.scale.y;
    for (let i = 0; i < 26; i++) {
      const a = rng.range(0, Math.PI * 2);
      const out = rng.range(0.1, 0.55);
      const y = height * rng.range(0.45, 0.95);
      add(
        jet.position.x,
        y,
        jet.position.z,
        Math.cos(a) * out,
        rng.range(0.4, 1.9),
        Math.sin(a) * out
      );
    }
  }
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.Float32BufferAttribute(start, 3));
  geo.setAttribute('speed', new THREE.Float32BufferAttribute(speed, 3));
  geo.setAttribute('life', new THREE.Float32BufferAttribute(life, 2));
  geo.computeBoundingSphere();
  geo.boundingSphere!.radius += 3;
  const mat = new THREE.PointsMaterial({
    color: 0xf2f9fc,
    size: 0.07,
    transparent: true,
    opacity: 0.85,
    depthWrite: false,
  });
  mat.onBeforeCompile = (shader) => {
    shader.uniforms.time = time;
    shader.vertexShader = shader.vertexShader
      .replace(
        '#include <common>',
        '#include <common>\nuniform float time;\nattribute vec3 speed;\nattribute vec2 life;'
      )
      .replace(
        '#include <begin_vertex>',
        'float t = fract(time / life.x + life.y) * life.x;\nvec3 transformed = position + speed * t - vec3(0.0, 4.9 * t * t, 0.0);'
      );
  };
  const drops = new THREE.Points(geo, mat);
  drops.renderOrder = 4;
  return drops;
}
