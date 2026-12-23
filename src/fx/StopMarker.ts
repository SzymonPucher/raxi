import * as THREE from 'three';
import { SignName, paintedModel } from '../world/garageModels';

/**
 * Marks a place to stop at: a passenger, a destination or a garage.
 *
 * - A sign modelled in Blender floats over the place and turns to the taxi. Its picture says what
 *   happens there: somebody hailing, a finish flag or a spanner. It grows with the distance, so that
 *   it can still be read from the far end of the street.
 * - Light on the ground fills exactly the area where stopping counts, and follows the slope.
 * - A beam shows the way over the roofs.
 */
export type MarkerKind = 'pickup' | 'dropoff' | 'garage';

interface MarkerStyle {
  /** Used in the shader to choose the pattern on the ground. */
  pattern: number;
  /** Height of the sign's tip, and its size close by. */
  tip: number;
  size: number;
  curtain: number;
  beamRadius: number;
  beamHeight: number;
  beamStrength: number;
}

const STYLES: Record<MarkerKind, MarkerStyle> = {
  pickup: { pattern: 0, tip: 2.7, size: 0.8, curtain: 1.1, beamRadius: 0.3, beamHeight: 46, beamStrength: 0.5 },
  dropoff: { pattern: 1, tip: 3.0, size: 1.45, curtain: 2.6, beamRadius: 1.5, beamHeight: 170, beamStrength: 0.95 },
  garage: { pattern: 2, tip: 8.7, size: 1.35, curtain: 1.5, beamRadius: 1.2, beamHeight: 120, beamStrength: 0.85 },
};

export const DROPOFF_COLOR = 0x00d26a;
export const GARAGE_COLOR = 0x12c4e8;

/** Signs keep their size up to this distance, then grow up to MAX_GROWTH times. */
const GROW_FROM = 38;
const MAX_GROWTH = 3.2;
const SEGMENTS = 64;
/** Above the road surface. */
const LIFT = 0.17;

const vertexShader = /* glsl */ `
attribute float part;
varying vec2 vUv;
varying float vPart;
varying float vEdge;
void main() {
  vUv = uv;
  vPart = part;
  vEdge = 1.0;
  vec4 world = modelMatrix * vec4(position, 1.0);
  if (part > 1.5) {
    // Never thinner than about two pixels, however far away
    vec3 middle = (modelMatrix * vec4(0.0, position.y, 0.0, 1.0)).xyz;
    vec3 out_ = world.xyz - middle;
    float radius = length(out_);
    out_ /= radius;
    vec2 toEye = normalize(cameraPosition.xz - middle.xz);
    vEdge = abs(dot(out_.xz, toEye));
    world.xyz = middle + out_ * max(radius, distance(cameraPosition.xz, middle.xz) * 0.003);
  }
  gl_Position = projectionMatrix * viewMatrix * world;
}`;

const fragmentShader = /* glsl */ `
uniform vec3 color;
uniform float time;
uniform float pattern;
uniform float radius;
uniform float beam;
uniform float beamHeight;
uniform float inside;
varying vec2 vUv;
varying float vPart;
varying float vEdge;

float above(float edge, float x) {
  float w = fwidth(x) + 1e-5;
  return smoothstep(edge - w, edge + w, x);
}

void main() {
  vec3 c = color;
  float a = 0.0;
  if (vPart < 0.5) {
    // Ground: u runs once around, v is the distance from the rim in metres
    float d = vUv.y;
    float around = 6.28318 * radius;
    float line = 1.0 - above(0.24, d);
    a = 0.07 + 0.2 * exp(-d * 0.75) + 0.16 * inside;
    if (pattern < 0.5) {
      // Arrows that run inwards: stop here
      float n = floor(around / 2.4);
      float x = abs(fract(vUv.x * n) - 0.5) * around / n;
      float t = (d - 0.5) / 1.15;
      float arrow = above(0.0, t) * (1.0 - above(1.0, t)) * (1.0 - above(0.62 * (1.0 - t), x));
      a = max(a, arrow * (0.5 + 0.45 * sin(time * 5.0 - t * 2.0)));
    } else if (pattern < 1.5) {
      // Chequered finish line, slowly turning
      float n = floor(around / 1.3) * 2.0;
      float s = around / n;
      float row = floor((d - 0.36) / s);
      if (row >= 0.0 && row < 2.0) {
        float cell = mod(floor(vUv.x * n + time * 0.35) + row, 2.0);
        c = mix(vec3(0.05, 0.07, 0.09), vec3(1.0), cell);
        a = 0.88;
      }
    } else {
      // Slanting dashes that run round the bay
      float n = floor(around / 1.5);
      float dash = above(0.5, fract(vUv.x * n + d * 0.5 - time * 0.5));
      a = max(a, dash * above(0.42, d) * (1.0 - above(0.95, d)) * 0.8);
    }
    a = max(a, line * 0.95);
  } else if (vPart < 1.5) {
    // Curtain of light around the rim
    float up = 1.0 - vUv.y;
    a = up * up * (0.5 + 0.12 * sin(vUv.x * 50.0 + time * 1.7) + 0.25 * inside);
  } else {
    float wave = fract(vUv.y * beamHeight / 14.0 - time * 0.55);
    float fade = smoothstep(0.0, 0.02, vUv.y) * (1.0 - vUv.y * vUv.y);
    a = beam * vEdge * fade * (0.62 + 0.38 * smoothstep(0.55, 1.0, wave) * (1.0 - smoothstep(0.96, 1.0, wave)));
    c = mix(color, vec3(1.0), 0.3 * vEdge * vEdge);
  }
  if (a < 0.004) discard;
  gl_FragColor = vec4(c, a);
  #include <colorspace_fragment>
}`;

let signMaterial: THREE.MeshLambertMaterial | undefined;

/** Lit by the sun, but bright enough to read in the shade as well. */
function getSignMaterial(): THREE.MeshLambertMaterial {
  if (!signMaterial) {
    signMaterial = new THREE.MeshLambertMaterial({ vertexColors: true });
    signMaterial.onBeforeCompile = (shader) => {
      shader.fragmentShader = shader.fragmentShader.replace(
        '#include <emissivemap_fragment>',
        '#include <emissivemap_fragment>\n  totalEmissiveRadiance += diffuseColor.rgb * 0.55;'
      );
    };
  }
  return signMaterial;
}

export class StopMarker {
  public readonly group = new THREE.Group();
  private readonly style: MarkerStyle;
  private readonly light: THREE.Mesh<THREE.BufferGeometry, THREE.ShaderMaterial>;
  private readonly sign: THREE.Mesh | null;
  private radius = 0;
  private placed = '';

  constructor(
    kind: MarkerKind,
    signName: SignName,
    colorHex: number,
    private readonly heightAt: (x: number, z: number) => number
  ) {
    this.style = STYLES[kind];
    this.light = new THREE.Mesh(
      new THREE.BufferGeometry(),
      new THREE.ShaderMaterial({
        vertexShader,
        fragmentShader,
        uniforms: {
          color: { value: new THREE.Color(colorHex) },
          time: { value: 0 },
          pattern: { value: this.style.pattern },
          radius: { value: 1 },
          beam: { value: this.style.beamStrength },
          beamHeight: { value: this.style.beamHeight },
          inside: { value: 0 },
        },
        transparent: true,
        depthWrite: false,
        side: THREE.DoubleSide,
        polygonOffset: true,
        polygonOffsetFactor: -4,
        polygonOffsetUnits: -4,
      })
    );
    const geometry = paintedModel(signName, colorHex);
    this.sign = geometry ? new THREE.Mesh(geometry, getSignMaterial()) : null;
    this.group.add(this.light);
    if (this.sign) this.group.add(this.sign);
  }

  /** Puts the marker on the ground; the light covers the area within `radius`. */
  place(x: number, y: number, z: number, radius: number): void {
    const key = `${x}_${z}_${radius}`;
    if (this.placed === key) return;
    this.placed = key;
    this.radius = radius;
    this.group.position.set(x, y, z);
    this.light.geometry.dispose();
    this.light.geometry = buildLight(this.style, radius, (dx, dz) => this.heightAt(x + dx, z + dz) - y);
    this.light.material.uniforms.radius.value = radius;
  }

  /**
   * `open` is false while stopping here does nothing: only a small sign stays. `beam` dims the beam.
   */
  update(timeSec: number, viewerX: number, viewerZ: number, open = true, beam = 1): void {
    const { uniforms } = this.light.material;
    const dx = viewerX - this.group.position.x;
    const dz = viewerZ - this.group.position.z;
    const away = Math.hypot(dx, dz);
    this.light.visible = open;
    uniforms.time.value = timeSec % 1000;
    uniforms.beam.value = this.style.beamStrength * beam;
    uniforms.inside.value = away < this.radius ? 1 : 0;
    if (!this.sign) return;
    const growth = Math.min(MAX_GROWTH, Math.max(1, away / GROW_FROM));
    this.sign.scale.setScalar(this.style.size * growth * (open ? 1 : 0.6));
    this.sign.position.y = this.style.tip + Math.sin(timeSec * 2.6) * 0.16;
    if (away > 0.5) this.sign.rotation.y = Math.atan2(dx, dz) + Math.sin(timeSec * 1.7) * 0.22;
  }

  dispose(): void {
    this.light.geometry.dispose();
    this.light.material.dispose();
  }
}

/** Ground, curtain and beam in one mesh; `part` tells the shader which is which. */
function buildLight(
  style: MarkerStyle,
  radius: number,
  heightAt: (x: number, z: number) => number
): THREE.BufferGeometry {
  const position: number[] = [];
  const uv: number[] = [];
  const part: number[] = [];
  const index: number[] = [];
  const addRows = (
    kind: number,
    segments: number,
    rows: number,
    at: (sin: number, cos: number, row: number) => [number, number, number, number]
  ): void => {
    const base = position.length / 3;
    for (let row = 0; row < rows; row++) {
      for (let i = 0; i <= segments; i++) {
        const angle = (i / segments) * Math.PI * 2;
        const [x, y, z, v] = at(Math.sin(angle), Math.cos(angle), row);
        position.push(x, y, z);
        uv.push(i / segments, v);
        part.push(kind);
        if (row === 0 || i === segments) continue;
        const a = base + row * (segments + 1) + i;
        const b = a - segments - 1;
        index.push(b, b + 1, a, a, b + 1, a + 1);
      }
    }
  };

  const steps = [0, 0.35, 0.65, 0.85, 1];
  addRows(0, SEGMENTS, steps.length, (sin, cos, row) => {
    const r = radius * steps[row];
    return [sin * r, heightAt(sin * r, cos * r) + LIFT, cos * r, radius - r];
  });
  addRows(1, SEGMENTS, 2, (sin, cos, row) => {
    const x = sin * radius;
    const z = cos * radius;
    return [x, heightAt(x, z) + LIFT + row * style.curtain, z, row];
  });
  const from = style.tip + 2 * style.size;
  addRows(2, 12, 9, (sin, cos, row) => [
    sin * style.beamRadius,
    from + (style.beamHeight * row) / 8,
    cos * style.beamRadius,
    row / 8,
  ]);

  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(position, 3));
  geometry.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  geometry.setAttribute('part', new THREE.Float32BufferAttribute(part, 1));
  geometry.setIndex(index);
  geometry.computeBoundingSphere();
  return geometry;
}
