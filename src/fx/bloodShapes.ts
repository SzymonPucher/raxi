import * as THREE from 'three';
import { Rng } from '../core/Rng';

/**
 * The outlines of blood on the ground, drawn once into one small texture of 4 × 4 cells. A cell holds
 * heights from 0 to 1, not a picture: what is higher than a threshold is covered, so one pool can grow
 * and one drop can be big or small with edges that stay sharp.
 */
const CELL = 128;
const GRID = 4;
const SIZE = CELL * GRID;

/** Cells of each kind, counted row by row. */
export const BLOOD_SHAPES = {
  /** Thrown down hard: a ragged middle with rays and drops around it. */
  splat: [0, 1, 2, 3],
  /** Flung along: narrow drops with tails, all the same way (upwards in the cell). */
  streak: [4, 5, 6],
  /** Fallen straight down. */
  drops: [7, 8, 9],
  /** Lower and lower towards an uneven rim, so that it can grow. */
  pool: [10, 11, 12],
  /** Dragged along by cloth, with ragged ends. */
  smear: [13, 14],
  /** What the profile of a tyre prints; repeats upwards. */
  tread: [15],
} as const;
export type BloodShape = keyof typeof BLOOD_SHAPES;

type Painter = (set: (x: number, y: number, value: number) => void, rng: Rng) => void;

/** Smooth noise that repeats after `period` along both ways. */
function makeNoise(rng: Rng, period: number): (x: number, y: number) => number {
  const grid = Array.from({ length: period * period }, () => rng.next());
  const at = (x: number, y: number) =>
    grid[(((y % period) + period) % period) * period + (((x % period) + period) % period)];
  return (x, y) => {
    const ix = Math.floor(x);
    const iy = Math.floor(y);
    const sx = THREE.MathUtils.smoothstep(x - ix, 0, 1);
    const sy = THREE.MathUtils.smoothstep(y - iy, 0, 1);
    return THREE.MathUtils.lerp(
      THREE.MathUtils.lerp(at(ix, iy), at(ix + 1, iy), sx),
      THREE.MathUtils.lerp(at(ix, iy + 1), at(ix + 1, iy + 1), sx),
      sy
    );
  };
}

/** Calls `paint` for every point of a cell, both ways from -1 to 1. */
function everywhere(set: (x: number, y: number, value: number) => void, paint: (x: number, y: number) => number): void {
  for (let j = 0; j < CELL; j++) {
    for (let i = 0; i < CELL; i++) {
      set(i, j, paint(((i + 0.5) / CELL) * 2 - 1, ((j + 0.5) / CELL) * 2 - 1));
    }
  }
}

/** Height of a drop with a sharp rim at 0.5: 1 in the middle, 0 at twice its size. */
const drop = (distance: number, radius: number) => THREE.MathUtils.clamp(1 - distance / (2 * radius), 0, 1);

/** Distance to a line that gets thinner from `wide` to nothing, as the height of a drop. */
function tail(x: number, y: number, ax: number, ay: number, bx: number, by: number, wide: number): number {
  const dx = bx - ax;
  const dy = by - ay;
  const t = THREE.MathUtils.clamp(((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy), 0, 1);
  const width = wide * (1 - t * 0.85);
  return drop(Math.hypot(x - ax - dx * t, y - ay - dy * t), width);
}

const paintSplat: Painter = (set, rng) => {
  const noise = makeNoise(rng, 12);
  const blobs = Array.from({ length: 7 }, () => {
    const a = rng.range(0, Math.PI * 2);
    const r = rng.range(0, 0.2);
    return { x: Math.cos(a) * r, y: Math.sin(a) * r, size: rng.range(0.1, 0.24) };
  });
  const rays = Array.from({ length: 17 }, () => {
    const a = rng.range(0, Math.PI * 2);
    const start = rng.range(0.12, 0.26);
    const end = rng.range(0.36, 0.86);
    return { ax: Math.cos(a) * start, ay: Math.sin(a) * start, bx: Math.cos(a) * end, by: Math.sin(a) * end, wide: rng.range(0.025, 0.07) };
  });
  const spots = Array.from({ length: 34 }, () => {
    const a = rng.range(0, Math.PI * 2);
    const r = 0.3 + 0.62 * Math.sqrt(rng.next());
    return { x: Math.cos(a) * r, y: Math.sin(a) * r, size: rng.range(0.012, 0.045) * (1.3 - r * 0.6) };
  });
  everywhere(set, (x, y) => {
    const wx = x + (noise(x * 6 + 6, y * 6 + 6) - 0.5) * 0.12;
    const wy = y + (noise(y * 6 + 3, x * 6 + 9) - 0.5) * 0.12;
    let h = 0;
    for (const b of blobs) h = Math.max(h, drop(Math.hypot(wx - b.x, wy - b.y), b.size));
    for (const r of rays) h = Math.max(h, tail(wx, wy, r.ax, r.ay, r.bx, r.by, r.wide));
    for (const s of spots) h = Math.max(h, drop(Math.hypot(x - s.x, y - s.y), s.size));
    return h;
  });
};

const paintStreak: Painter = (set, rng) => {
  const drops = Array.from({ length: 15 }, () => {
    const length = rng.range(0.12, 0.7);
    const y = rng.range(-0.85, 0.85 - length);
    return { x: rng.range(-0.8, 0.8), y, length, wide: rng.range(0.02, 0.075), lean: rng.range(-0.05, 0.05) };
  });
  // The heavy end lands last: the head is at the top and the tail points back to where it came from
  everywhere(set, (x, y) => {
    let h = 0;
    for (const d of drops) h = Math.max(h, tail(x, y, d.x + d.lean, d.y + d.length, d.x, d.y, d.wide));
    return h;
  });
};

const paintDrops: Painter = (set, rng) => {
  const noise = makeNoise(rng, 16);
  const drops = Array.from({ length: 9 }, () => ({
    x: rng.range(-0.72, 0.72),
    y: rng.range(-0.72, 0.72),
    size: rng.range(0.02, 0.085),
  }));
  drops.push({ x: rng.range(-0.15, 0.15), y: rng.range(-0.15, 0.15), size: rng.range(0.13, 0.19) });
  everywhere(set, (x, y) => {
    const wobble = (noise(x * 8 + 8, y * 8 + 8) - 0.5) * 0.05;
    let h = 0;
    for (const d of drops) h = Math.max(h, drop(Math.hypot(x - d.x, y - d.y) + wobble, d.size));
    return h;
  });
};

const paintPool: Painter = (set, rng) => {
  const broad = makeNoise(rng, 8);
  const fine = makeNoise(rng, 16);
  const lobes = Array.from({ length: 5 }, () => {
    const a = rng.range(0, Math.PI * 2);
    return { x: Math.cos(a) * 0.28, y: Math.sin(a) * 0.28, size: rng.range(0.4, 0.66) };
  });
  everywhere(set, (x, y) => {
    let h = 1 - Math.hypot(x, y) / 0.78;
    for (const l of lobes) h = Math.max(h, 1 - (Math.hypot(x - l.x, y - l.y) + 0.3) / (l.size + 0.3));
    h += (broad(x * 4 + 4, y * 4 + 4) - 0.5) * 0.24 + (fine(x * 8 + 8, y * 8 + 8) - 0.5) * 0.07;
    // Nothing touches the edge of the cell
    const rim = 1 - THREE.MathUtils.smoothstep(Math.max(Math.abs(x), Math.abs(y)), 0.86, 0.98);
    return THREE.MathUtils.clamp(h, 0, 1) * rim;
  });
};

const paintSmear: Painter = (set, rng) => {
  const bristles = makeNoise(rng, 32);
  const patches = makeNoise(rng, 8);
  everywhere(set, (x, y) => {
    const u = (x + 1) * 16;
    const v = (y + 1) * 2;
    // Wavy sides, and ends where only single threads of the cloth still touch
    const middle = (patches(1.5, v) - 0.5) * 0.3;
    const across = 1 - THREE.MathUtils.smoothstep(Math.abs(x - middle), 0.3, 0.82);
    const end = THREE.MathUtils.smoothstep(Math.abs(y), 0.35, 1);
    const threads = bristles(u, v * 0.7) * 0.6 + bristles(u * 0.5 + 9, v * 1.5) * 0.4;
    const h = across * (0.42 + threads * 0.62 + (patches(u / 8 + 3, v * 1.5) - 0.5) * 0.4) - end * 0.6;
    return h * (1 - THREE.MathUtils.smoothstep(Math.abs(y), 0.9, 0.99));
  });
};

const paintTread: Painter = (set, rng) => {
  const grit = makeNoise(rng, 32);
  everywhere(set, (x, y) => {
    const ribs = [-0.62, -0.2, 0.2, 0.62];
    let h = 0;
    ribs.forEach((rib, k) => {
      const outer = k === 0 || k === 3;
      const inside = 0.5 + ((outer ? 0.2 : 0.14) - Math.abs(x - rib)) * 5;
      // Grooves cut across the outer ribs, slanting backwards
      const slant = ((y + Math.abs(x) * 0.35) * 5 + 100) % 1;
      const groove = outer ? THREE.MathUtils.clamp((Math.abs(slant - 0.5) - 0.12) * 12, 0, 1) : 1;
      h = Math.max(h, THREE.MathUtils.clamp(inside, 0, 1) * groove);
    });
    return h * (0.45 + 0.75 * grit((x + 1) * 16, (y + 1) * 16));
  });
};

const PAINTERS: Record<BloodShape, Painter> = {
  splat: paintSplat,
  streak: paintStreak,
  drops: paintDrops,
  pool: paintPool,
  smear: paintSmear,
  tread: paintTread,
};

let heights: Uint8Array<ArrayBuffer> | null = null;

/** All cells, one byte per point, row by row from the bottom. */
export function bloodHeights(): { data: Uint8Array<ArrayBuffer>; size: number; cell: number; grid: number } {
  if (!heights) {
    const data = (heights = new Uint8Array(SIZE * SIZE));
    const rng = new Rng('blood');
    for (const [shape, cells] of Object.entries(BLOOD_SHAPES)) {
      for (const cell of cells) {
        const x0 = (cell % GRID) * CELL;
        const y0 = Math.floor(cell / GRID) * CELL;
        PAINTERS[shape as BloodShape]((x, y, value) => {
          data[(y0 + y) * SIZE + x0 + x] = Math.round(THREE.MathUtils.clamp(value, 0, 1) * 255);
        }, rng);
      }
    }
  }
  return { data: heights, size: SIZE, cell: CELL, grid: GRID };
}

export function createBloodTexture(): THREE.DataTexture {
  const { data, size } = bloodHeights();
  const texture = new THREE.DataTexture(data, size, size, THREE.RedFormat, THREE.UnsignedByteType);
  texture.magFilter = THREE.LinearFilter;
  texture.minFilter = THREE.LinearMipmapLinearFilter;
  texture.generateMipmaps = true;
  texture.anisotropy = 4;
  texture.needsUpdate = true;
  return texture;
}
