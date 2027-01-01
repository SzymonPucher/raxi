import { isReady as canUse } from '../../powers/PowerManager';
import type { Moment } from './PowerParts';
import { Joint, Rig } from './Rig';

/** Moves the pieces of one part for the current frame, starting from where they rest. */
export type Move = (rig: Rig, now: Moment) => void;

export const TURN = Math.PI * 2;

/** 1 right after something happened, 0 once `seconds` have passed. */
export function fresh(age: number, seconds: number): number {
  return Math.max(0, 1 - age / seconds);
}

/** Shakes that die down after `seconds`. */
export function tremble(age: number, seconds: number, perSecond: number): number {
  return fresh(age, seconds) ** 2 * Math.sin(age * perSecond * TURN);
}

export function clamp01(value: number): number {
  return Math.max(0, Math.min(1, value));
}

/** Sets off fast and comes to rest gently. */
export function easeOut(t: number): number {
  return 1 - (1 - clamp01(t)) ** 3;
}

/** An ability that can be used right now. */
export function isReady(now: Moment, id: string): boolean {
  const slot = now.powers.getSlot(id);
  return Boolean(slot && canUse(slot));
}

export function isOn(now: Moment, id: string): boolean {
  return now.powers.getSlot(id)?.isActive ?? false;
}

/** What has been thrown on the road comes back once the ability is ready again. */
export function showWhenReady(rig: Rig, now: Moment, id: string, name: string): void {
  const joint = rig.at(name);
  const ready = isReady(now, id);
  if (!ready && joint.shown) joint.vanish();
  joint.shown = ready;
}

/** Turns towards `angle` the short way round. */
export function turnTowards(rig: Rig, name: string, angle: number, rate: number, dt: number): number {
  const current = rig.memory[name] ?? angle;
  const way = Math.atan2(Math.sin(angle - current), Math.cos(angle - current));
  return (rig.memory[name] = current + way * (1 - Math.exp(-rate * dt)));
}

/** A flag, a wing or a sock in the wind: back and forth, faster and further with speed. */
export function flutter(now: Moment, phase: number): number {
  const wind = Math.min(1, now.sense.speedKmh / 90);
  return Math.sin(now.time * (4 + wind * 22) + phase) * (0.12 + wind * 0.22);
}

export function hangLoose(joint: Joint, now: Moment, share = 1): void {
  joint.rotation.x = now.sway.dangle.x.value * share;
  joint.rotation.z = now.sway.dangle.z.value * share;
}

export function bendLikeAntenna(joint: Joint, now: Moment, share: number): void {
  joint.rotation.x = now.sway.whip.x.value * share;
  joint.rotation.z = now.sway.whip.z.value * share;
}

export function sizeOf(joint: Joint, size: number): void {
  joint.stretch.setScalar(size);
}

/** Runs on the ground through the wheels: all four at once. */
export function widen(rig: Rig, name: string, width: number, size: number): void {
  for (const wheel of rig.onWheels(name)) wheel.stretch.set(width, size, size);
}
