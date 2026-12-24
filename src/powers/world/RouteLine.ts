import { computeCarLaneOffset } from '../../traffic/TrafficManager';
import { MapDefinition } from '../../world/mapData';

/** A place on the way and the direction of travel there. */
export interface WayPoint {
  x: number;
  z: number;
  dirX: number;
  dirZ: number;
}

/** A line along the streets that can be asked for the place at any distance. */
export class RouteLine {
  private readonly points: Array<{ x: number; z: number; at: number }> = [];

  constructor(points: ReadonlyArray<{ x: number; z: number }>) {
    for (const p of points) {
      const last = this.points[this.points.length - 1];
      const step = last ? Math.hypot(p.x - last.x, p.z - last.z) : 0;
      if (last && step < 0.5) continue;
      this.points.push({ x: p.x, z: p.z, at: last ? last.at + step : 0 });
    }
  }

  get length(): number {
    return this.points.length > 0 ? this.points[this.points.length - 1].at : 0;
  }

  at(distance: number): WayPoint {
    const pts = this.points;
    if (pts.length < 2) return { x: pts[0]?.x ?? 0, z: pts[0]?.z ?? 0, dirX: 0, dirZ: -1 };
    let i = 1;
    while (i < pts.length - 1 && pts[i].at < distance) i++;
    const a = pts[i - 1];
    const b = pts[i];
    const len = b.at - a.at;
    const dirX = (b.x - a.x) / len;
    const dirZ = (b.z - a.z) / len;
    const along = Math.max(0, Math.min(len, distance - a.at));
    return { x: a.x + dirX * along, z: a.z + dirZ * along, dirX, dirZ };
  }

  /** Distance along the line of its closest point to (x, z), and how far off that is. */
  nearest(x: number, z: number): { at: number; off: number } {
    let best = { at: 0, off: Infinity };
    for (let i = 1; i < this.points.length; i++) {
      const a = this.points[i - 1];
      const b = this.points[i];
      const len = b.at - a.at;
      const along = Math.max(
        0,
        Math.min(len, ((x - a.x) * (b.x - a.x) + (z - a.z) * (b.z - a.z)) / len)
      );
      const off = Math.hypot(a.x + ((b.x - a.x) / len) * along - x, a.z + ((b.z - a.z) / len) * along - z);
      if (off < best.off) best = { at: a.at + along, off };
    }
    return best;
  }
}

/** The way from here to the stop, starting right where the taxi is. */
export function lineToStop(
  map: MapDefinition,
  from: { x: number; z: number },
  stop: { x: number; z: number },
  allowShortcuts: boolean
): RouteLine {
  const wayFrom = ({ x, z }: { x: number; z: number }) =>
    map.graph.findRouteBetweenPoints(x, z, stop.x, stop.z, { allowShortcuts }).waypoints;
  // A one-way street is left at its far end, also where the crossing behind the taxi is closer
  const street = map.graph.projectPoint(from.x, from.z, 0, 0, 12);
  if (street?.edge.isOneWay) {
    return new RouteLine([{ x: street.closestX, z: street.closestZ }, ...wayFrom(street.toNode)]);
  }
  const waypoints = wayFrom(from);
  const whole = new RouteLine(waypoints);
  // The route begins at the nearest crossing, which may lie behind the taxi
  const here = whole.nearest(from.x, from.z);
  if (here.off > 15) return new RouteLine([from, ...waypoints]);
  const rest = waypoints.filter((p) => whole.nearest(p.x, p.z).at > here.at + 0.5);
  return new RouteLine([whole.at(here.at), ...rest]);
}

/** Straight on along the street the taxi is on, for when there is no stop to go to. */
export function lineStraightOn(
  map: MapDefinition,
  from: { x: number; z: number; dirX: number; dirZ: number },
  distance: number
): RouteLine {
  const start = map.graph.projectPoint(from.x, from.z, from.dirX, from.dirZ, 25);
  if (!start) {
    return new RouteLine([from, { x: from.x + from.dirX * distance, z: from.z + from.dirZ * distance }]);
  }
  const points = [{ x: start.closestX, z: start.closestZ }];
  let edge = start.edge;
  let node = start.aheadNode;
  let covered = start.distToAheadNode;
  points.push(node);
  while (covered < distance) {
    const before = points[points.length - 2];
    const dx = node.x - before.x;
    const dz = node.z - before.z;
    let next: { to: string; edge: typeof edge } | null = null;
    let straightest = -0.2; // no U-turns
    for (const option of map.graph.adjacency.get(node.id) ?? []) {
      if (option.edge === edge || option.edge.isShortcut || option.edge.blocked) continue;
      const to = map.graph.getNode(option.to)!;
      const ox = to.x - node.x;
      const oz = to.z - node.z;
      const cos = (dx * ox + dz * oz) / Math.max(0.001, Math.hypot(dx, dz) * Math.hypot(ox, oz));
      if (cos > straightest) {
        straightest = cos;
        next = option;
      }
    }
    if (!next) break;
    edge = next.edge;
    node = map.graph.getNode(next.to)!;
    covered += edge.length;
    points.push(node);
  }
  return new RouteLine(points);
}

/** How far to the right of the middle of the road the taxi's own lane runs at this place. */
export function laneOffset(map: MapDefinition, p: WayPoint): number {
  const road = map.graph.projectPoint(p.x, p.z, p.dirX, p.dirZ, 12);
  if (!road || road.edge.isShortcut) return 0;
  const { edge, halfWidth } = road;
  return edge.isOneWay ? computeCarLaneOffset(edge, edge.lanesPerDir - 1) : halfWidth * 0.5;
}
