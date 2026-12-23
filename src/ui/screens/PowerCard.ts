import { PowerManager } from '../../powers/PowerManager';
import { PowerDef } from '../../powers/PowerTypes';
import { DEFAULT_BASE_STATS, StatKey } from '../../powers/StatSystem';
import { powerPicture } from '../PowerPicture';

const STAT_NAMES: Record<StatKey, string> = {
  'car.topSpeed': 'Top speed',
  'car.accel': 'Acceleration',
  'car.grip': 'Grip',
  'car.handbrakeGrip': 'Handbrake grip',
  'car.steer': 'Steering',
  'car.mass': 'Weight',
  'car.boostForce': 'Boost force',
  'car.brake': 'Brakes',
  'car.airGravity': 'Gravity in the air',
  'car.damageTaken': 'Damage taken',
  'car.damageSlowdown': 'Slowdown from damage',
  'timer.pickupMult': 'Time per pickup',
  'timer.deliveryMult': 'Time per delivery',
  'timer.drainRate': 'Clock speed',
  'score.cashMult': 'Cash',
  'score.tipMult': 'Tips',
  'style.mult': 'Style',
  'style.driftMult': 'Drift style',
  'safety.penaltyMult': 'Penalties',
  'passenger.patienceMult': 'Patience',
  'pickup.maxSpeed': 'Stop speed',
  'pickup.radius': 'Pickup reach',
  'dropoff.radius': 'Drop-off reach',
  'draft.choices': 'Cards per draft',
  'draft.rerolls': 'Rerolls per draft',
  'ability.cooldownMult': 'Cooldowns',
  'traffic.density': 'Traffic',
  'shop.priceMult': 'Shop prices',
  'shop.repairMult': 'Repair prices',
};

function formatStat(key: StatKey, value: number): string {
  switch (key) {
    case 'pickup.maxSpeed':
      return `${Math.round(value * 3.6)} km/h`;
    case 'pickup.radius':
    case 'dropoff.radius':
      return `${Math.round(value)} m`;
    case 'draft.choices':
    case 'draft.rerolls':
      return `${Math.round(value)}`;
    default:
      return `${Math.round((value / DEFAULT_BASE_STATS[key]) * 100)}%`;
  }
}

/** What the car's numbers would become with one more stack of this power. */
function statPreview(power: PowerDef, powers: PowerManager): string {
  const mods = [...(power.statMods ?? []), ...(power.curse?.statMods ?? [])];
  const lines = Object.entries(powers.stats.previewWith(mods))
    .map(([key, value]) => [key as StatKey, value] as const)
    .map(([key, { before, after }]) => [STAT_NAMES[key], formatStat(key, before), formatStat(key, after)])
    .filter(([, before, after]) => before !== after)
    .map(([name, before, after]) => `<div>${name} <b>${before} → ${after}</b></div>`);
  return lines.length > 0 ? `<div class="stat-preview">${lines.join('')}</div>` : '';
}

/** The face of a power card, the same in the draft and in the shop. */
export function powerCardFace(power: PowerDef, powers: PowerManager, label: string): string {
  const owned = powers.getStacks(power.id);
  const stacks =
    power.maxStacks > 1
      ? `<span class="power-card-stacks" title="Stack ${owned} of ${power.maxStacks}">${Array.from(
          { length: power.maxStacks },
          (_, i) => `<i class="${i < owned ? 'owned' : i === owned ? 'next' : ''}"></i>`
        ).join('')}</span>`
      : '';
  const kind = power.active ? ' • ABILITY' : '';
  return `
    <div class="power-card-art">${powerPicture(power)}${stacks}</div>
    <div class="power-card-rarity">${label}${kind}</div>
    <div class="power-card-name">${power.name}</div>
    <div class="power-card-desc">${power.description}</div>
    ${power.curse ? `<div class="power-card-curse">${power.curse.description}</div>` : ''}
    ${statPreview(power, powers)}
    <div class="power-card-tags">${power.tags.map((tag) => `<span class="tag-pill">${tag}</span>`).join('')}</div>
  `;
}
