import { buildWords, msg, t } from '../../i18n';
import { BUILDS, goesWith } from '../../powers/builds';
import { PowerManager } from '../../powers/PowerManager';
import { PowerDef } from '../../powers/PowerTypes';
import { DEFAULT_BASE_STATS, StatKey } from '../../powers/StatSystem';
import { powerPicture } from '../PowerPicture';

const STAT_NAMES: Record<StatKey, string> = {
  'car.topSpeed': msg('Top speed'),
  'car.accel': msg('Acceleration'),
  'car.grip': msg('Grip'),
  'car.handbrakeGrip': msg('Handbrake grip'),
  'car.steer': msg('Steering'),
  'car.mass': msg('Weight'),
  'car.brake': msg('Brakes'),
  'car.airGravity': msg('Gravity in the air'),
  'car.damageTaken': msg('Damage taken'),
  'car.damageSlowdown': msg('Slowdown from damage'),
  'timer.pickupMult': msg('Time per pickup'),
  'timer.deliveryMult': msg('Time per delivery'),
  'timer.drainRate': msg('Clock speed'),
  'score.cashMult': msg('Cash'),
  'score.tipMult': msg('Tips'),
  'style.mult': msg('Style'),
  'style.driftMult': msg('Drift style'),
  'safety.penaltyMult': msg('Penalties'),
  'passenger.patienceMult': msg('Patience'),
  'pickup.maxSpeed': msg('Stop speed'),
  'pickup.radius': msg('Pickup reach'),
  'dropoff.radius': msg('Drop-off reach'),
  'draft.choices': msg('Cards per draft'),
  'draft.rerolls': msg('Rerolls per draft'),
  'ability.cooldownMult': msg('Cooldowns'),
  'traffic.density': msg('Traffic'),
  'shop.priceMult': msg('Shop prices'),
  'shop.repairMult': msg('Repair prices'),
  'police.fine': msg('Fines'),
  'police.patience': msg('Police search'),
  'police.notice': msg('Noticed by patrols from'),
};

function formatStat(key: StatKey, value: number): string {
  switch (key) {
    case 'car.topSpeed':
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
    .map(([key, { before, after }]) => [t(STAT_NAMES[key]), formatStat(key, before), formatStat(key, after)])
    .filter(([, before, after]) => before !== after)
    .map(([name, before, after]) => `<div>${name} <b>${before} → ${after}</b></div>`);
  return lines.length > 0 ? `<div class="stat-preview">${lines.join('')}</div>` : '';
}

/** The text of a card with the words of its builds in their colours. */
export function highlightWords(power: PowerDef): string {
  return (power.builds ?? []).reduce((text, id) => {
    const { words, color } = BUILDS[id];
    return text.replace(buildWords(id, words), `<b style="color:${color}">$1</b>`);
  }, t(power.description));
}

/** The face of a power card, the same in the draft and in the shop. */
export function powerCardFace(power: PowerDef, powers: PowerManager, label: string): string {
  const owned = powers.getStacks(power.id);
  const stacks =
    power.maxStacks > 1
      ? `<span class="power-card-stacks" title="${t('Stack {owned} of {max}', { owned, max: power.maxStacks })}">${Array.from(
          { length: power.maxStacks },
          (_, i) => `<i class="${i < owned ? 'owned' : i === owned ? 'next' : ''}"></i>`
        ).join('')}</span>`
      : '';
  const partner = goesWith(power, powers.getOwnedList());
  const builds = (power.builds ?? []).map((id) => BUILDS[id]);
  const kind = power.active ? ` • ${t('ABILITY')}` : '';
  return `
    <div class="power-card-art">${powerPicture(power)}${stacks}<span class="power-card-builds">${builds
      .map(({ icon, color }) => `<i style="--build:${color}">${icon}</i>`)
      .join('')}</span></div>
    <div class="power-card-rarity">${label}${kind}</div>
    <div class="power-card-name">${t(power.name)}</div>
    <div class="power-card-desc">${highlightWords(power)}</div>
    ${partner ? `<div class="power-card-partner">${t('Goes with your {power}', { power: t(partner.name) })}</div>` : ''}
    ${power.curse ? `<div class="power-card-curse">${t(power.curse.description)}</div>` : ''}
    ${statPreview(power, powers)}
  `;
}
