import * as THREE from 'three';
import { BLOOD_SHAPES, BloodShape, bloodHeights } from './bloodShapes';

/**
 * Blood on the taxi. Its body is unrolled into one picture: across from door to door, and along from the
 * chin over the bonnet and the roof to the boot. The front and the doors stand upright, so there the
 * height above the road is what counts. The shader below unrolls it the same way as `unroll`.
 */
const ACROSS = 256;
const ALONG = 512;
/** Metres that the picture covers, and where it starts. */
const WIDTH = 2.8;
const LENGTH = 5.4;
const START = -2.9;

const { clamp, smoothstep } = THREE.MathUtils;

/** From a place on the car (x right, y above the road, z backwards) to metres in the picture. */
function unroll(at: THREE.Vector3, out: THREE.Vector2): THREE.Vector2 {
  const door = smoothstep(Math.abs(at.x), 0.72, 0.9) * Math.max(1 - at.y, 0) * 0.55;
  const front = 1 - smoothstep(at.z, -2.3, -2);
  return out.set(at.x + Math.sign(at.x) * door + WIDTH / 2, at.z + (at.y - 0.8) * 0.6 * front - START);
}

const middle = new THREE.Vector2();

export class TaxiStains {
  private readonly heights = new Uint8Array(ACROSS * ALONG);
  private readonly texture = new THREE.DataTexture(
    this.heights,
    ACROSS,
    ALONG,
    THREE.RedFormat,
    THREE.UnsignedByteType
  );
  private turn = 0;
  private clean = true;

  constructor() {
    this.texture.magFilter = THREE.LinearFilter;
    this.texture.minFilter = THREE.LinearMipmapLinearFilter;
    this.texture.generateMipmaps = true;
    this.texture.needsUpdate = true;
  }

  /**
   * Leaves a mark of blood.
   * @param at place on the car: x to the right, y above the road, z backwards
   * @param angle which way streaks run in the picture, 0 = backwards
   * @param amount how much of the shape is covered, from 0 to 1
   */
  mark(at: THREE.Vector3, shape: BloodShape, width: number, length: number, angle: number, amount: number): void {
    unroll(at, middle);
    const { data, size, cell, grid } = bloodHeights();
    const cells = BLOOD_SHAPES[shape];
    const index = cells[this.turn++ % cells.length];
    const x0 = (index % grid) * cell;
    const y0 = Math.floor(index / grid) * cell;
    const cos = Math.cos(angle);
    const sin = Math.sin(angle);
    const reach = Math.hypot(width, length) / 2;
    const perX = ACROSS / WIDTH;
    const perY = ALONG / LENGTH;
    const fromX = Math.max(0, Math.floor((middle.x - reach) * perX));
    const toX = Math.min(ACROSS - 1, Math.ceil((middle.x + reach) * perX));
    const fromY = Math.max(0, Math.floor((middle.y - reach) * perY));
    const toY = Math.min(ALONG - 1, Math.ceil((middle.y + reach) * perY));
    for (let j = fromY; j <= toY; j++) {
      for (let i = fromX; i <= toX; i++) {
        const dx = (i + 0.5) / perX - middle.x;
        const dy = (j + 0.5) / perY - middle.y;
        const u = (dx * cos - dy * sin) / width + 0.5;
        const v = (dx * sin + dy * cos) / length + 0.5;
        if (u <= 0 || u >= 1 || v <= 0 || v >= 1) continue;
        const height = data[(y0 + Math.floor(v * cell)) * size + x0 + Math.floor(u * cell)] / 255;
        // In the picture the rim of every mark is at one half
        const value = clamp((0.5 + (height - 1 + amount) * 1.6) * 255, 0, 255);
        const o = j * ACROSS + i;
        if (value > this.heights[o]) this.heights[o] = value;
      }
    }
    this.clean = false;
    this.texture.needsUpdate = true;
  }

  wash(): void {
    if (this.clean) return;
    this.heights.fill(0);
    this.clean = true;
    this.texture.needsUpdate = true;
  }

  /** Lets a material of the car's body show the blood. Its vertices have to be in the car's own space. */
  showOn(material: THREE.Material): void {
    material.onBeforeCompile = (shader) => {
      shader.uniforms.taxiStains = { value: this.texture };
      shader.vertexShader = shader.vertexShader
        .replace('#include <common>', '#include <common>\nvarying vec3 vCarAt;')
        .replace('#include <begin_vertex>', '#include <begin_vertex>\nvCarAt = position;');
      shader.fragmentShader = shader.fragmentShader
        .replace('#include <common>', '#include <common>\nuniform sampler2D taxiStains;\nvarying vec3 vCarAt;')
        .replace(
          '#include <color_fragment>',
          /* glsl */ `#include <color_fragment>
          float door = smoothstep(0.72, 0.9, abs(vCarAt.x)) * max(1.0 - vCarAt.y, 0.0) * 0.55;
          float front = 1.0 - smoothstep(-2.3, -2.0, vCarAt.z);
          vec2 unrolled = vec2(
            (vCarAt.x + sign(vCarAt.x) * door) / ${WIDTH.toFixed(2)} + 0.5,
            (vCarAt.z + (vCarAt.y - 0.8) * 0.6 * front - (${START.toFixed(2)})) / ${LENGTH.toFixed(2)});
          float stain = texture2D(taxiStains, unrolled).r;
          float stained = smoothstep(0.42, 0.56, stain) * mix(0.72, 0.97, smoothstep(0.5, 0.8, stain));
          diffuseColor.rgb = mix(
            diffuseColor.rgb,
            mix(vec3(0.24, 0.008, 0.007), vec3(0.075, 0.0015, 0.002), smoothstep(0.5, 0.95, stain)),
            stained);`
        )
        .replace(
          '#include <emissivemap_fragment>',
          '#include <emissivemap_fragment>\ntotalEmissiveRadiance *= 1.0 - stained;'
        );
    };
    material.needsUpdate = true;
  }

  dispose(): void {
    this.texture.dispose();
  }
}
