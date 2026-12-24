import { ArcadeVehicle, MONSTER } from '../vehicle/ArcadeVehicle';

/** The outline of the taxi seen from above: half its length and width, with rounded corners. */
const HALF_LENGTH = 2.43;
const HALF_WIDTH = 0.93;
const CORNER = 0.42;
/** On monster wheels it is this much wider on each side. */
const MONSTER_WIDER = MONSTER.wheelX + MONSTER.halfTyre - HALF_WIDTH;

/** How much room someone on foot takes up. */
export const PERSON_RADIUS = 0.2;

/** Whether the taxi will touch someone standing at (x, z) within the next `dt` seconds. */
export function taxiTouches(
  taxi: Pick<ArcadeVehicle, 'currPosition' | 'forwardDir' | 'velocity'> & { isMonster?: boolean },
  x: number,
  z: number,
  radius: number,
  dt: number
): boolean {
  const { currPosition, forwardDir, velocity } = taxi;
  const dx = x - currPosition.x - velocity.x * dt;
  const dz = z - currPosition.z - velocity.z * dt;
  const length = Math.hypot(forwardDir.x, forwardDir.z) || 1;
  const along = Math.abs(dx * forwardDir.x + dz * forwardDir.z) / length - (HALF_LENGTH - CORNER);
  const halfWidth = HALF_WIDTH + (taxi.isMonster ? MONSTER_WIDER : 0);
  const beside = Math.abs(dx * forwardDir.z - dz * forwardDir.x) / length - (halfWidth - CORNER);
  const distance =
    Math.hypot(Math.max(along, 0), Math.max(beside, 0)) + Math.min(Math.max(along, beside), 0) - CORNER;
  return distance < radius;
}
