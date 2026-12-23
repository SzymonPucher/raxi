/** A vehicle seen from above: a rectangle that points along (dirX, dirZ). */
export interface Footprint {
  x: number;
  z: number;
  dirX: number;
  dirZ: number;
  halfWidth: number;
  halfLength: number;
}

/** Do two rectangles overlap, or come closer than `margin`? (separating axes) */
export function footprintsTouch(a: Footprint, b: Footprint, margin = 0): boolean {
  const dx = b.x - a.x;
  const dz = b.z - a.z;
  const reach = a.halfLength + a.halfWidth + b.halfLength + b.halfWidth + margin;
  if (dx * dx + dz * dz > reach * reach) return false;
  const along = Math.abs(a.dirX * b.dirX + a.dirZ * b.dirZ);
  const across = Math.abs(a.dirX * b.dirZ - a.dirZ * b.dirX);
  const apart = (box: Footprint, other: Footprint) =>
    Math.abs(dx * box.dirX + dz * box.dirZ) >
      box.halfLength + other.halfLength * along + other.halfWidth * across + margin ||
    Math.abs(dz * box.dirX - dx * box.dirZ) >
      box.halfWidth + other.halfWidth * along + other.halfLength * across + margin;
  return !apart(a, b) && !apart(b, a);
}
