import type { FenceDef, MapDefinition } from '../mapData';

type Point = [number, number];

/** Tells whether a place lies in one of the areas of the modelled streets, such as where the generated scenery has to go. */
export function createAreaTest(areas: Point[][]): (x: number, z: number) => boolean {
  const boxed = areas.map((ring) => {
    const xs = ring.map(([x]) => x);
    const zs = ring.map(([, z]) => z);
    return { ring, minX: Math.min(...xs), maxX: Math.max(...xs), minZ: Math.min(...zs), maxZ: Math.max(...zs) };
  });
  return (x, z) => boxed.some((a) => x > a.minX && x < a.maxX && z > a.minZ && z < a.maxZ && contains(a.ring, x, z));
}

function contains(ring: Point[], x: number, z: number): boolean {
  let inside = false;
  for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
    const [xi, zi] = ring[i];
    const [xj, zj] = ring[j];
    if (zi > z !== zj > z && x < ((xj - xi) * (z - zi)) / (zj - zi) + xi) inside = !inside;
  }
  return inside;
}

/** The map without the buildings and fences that the modelled streets bring along themselves. */
export function withoutReplaced(map: MapDefinition, isReplaced: (x: number, z: number) => boolean): MapDefinition {
  return {
    ...map,
    customBuildings: map.customBuildings?.filter((b) => !isReplaced(b.x, b.z)),
    fences: map.fences?.flatMap((fence) => fencesOutside(fence, isReplaced)),
  };
}

/** What is left of a fence outside the replaced areas, to within a metre. */
function fencesOutside(fence: FenceDef, isReplaced: (x: number, z: number) => boolean): FenceDef[] {
  const kept: Point[][] = [];
  let run: Point[] = [];
  let cut = false;
  const finish = () => {
    if (run.length > 1) kept.push(run);
    run = [];
  };
  fence.points.forEach((start, i) => {
    const end = fence.points[i + 1];
    if (!isReplaced(...start)) run.push(start);
    else {
      cut = true;
      finish();
    }
    if (!end) return;
    const steps = Math.ceil(Math.hypot(end[0] - start[0], end[1] - start[1]));
    for (let k = 1; k < steps; k++) {
      const at: Point = [start[0] + ((end[0] - start[0]) * k) / steps, start[1] + ((end[1] - start[1]) * k) / steps];
      const gone = isReplaced(...at);
      if (gone && run.length > 0) {
        run.push(at);
        finish();
      } else if (!gone && run.length === 0) {
        run.push(at);
      }
      cut ||= gone;
    }
  });
  if (!cut) return [fence];
  finish();
  return kept.map((points) => ({ ...fence, points }));
}
