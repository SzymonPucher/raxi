import { t } from '../../i18n';
import { Rng } from '../../core/Rng';
import { PowerDef } from '../PowerTypes';

export const NITRO_NORMAL_DURATION = 3;
export const NITRO_RANDOM_MIN_DURATION = 1;
export const NITRO_RANDOM_MAX_DURATION = 5;

/**
 * Rolls Nitro Tank active duration:
 * - 50% normal duration (3 s)
 * - 50% random duration between 1 s and 5 s
 */
export function rollNitroDuration(rng: Rng): number {
  if (rng.chance(0.5)) {
    return NITRO_NORMAL_DURATION;
  }
  return rng.range(NITRO_RANDOM_MIN_DURATION, NITRO_RANDOM_MAX_DURATION);
}

export const ACTIVE_POWERS: PowerDef[] = [
  {
    id: 'nitro_tank',
    name: 'Nitro Tank',
    description:
      'Active: Nitro boost (+63 km/h top speed, 3× the standard acceleration) — usually lasts 3 s, or sometimes randomly 1–5 s. 12 s cooldown.',
    rarity: 'uncommon',
    tags: ['speed'],
    builds: ['flat', 'button'],
    role: 'fuel',
    starter: true,
    maxStacks: 1,
    icon: '💨',
    active: {
      cooldown: 12,
      duration: NITRO_NORMAL_DURATION,
      getDuration: (ctx) => rollNitroDuration(ctx.rng),
      onActivate(ctx) {
        ctx.setNitroActive(true);
        ctx.showPopup(t('NITRO BOOST!'), '#00e5ff');
      },
      onEnd(ctx) {
        ctx.setNitroActive(false);
        ctx.playNitroGrunt?.();
      },
    },
  },
  {
    id: 'hydraulics',
    name: 'Hydraulics',
    description: 'Active: Hop 4 m into the air anywhere! 6 s cooldown.',
    rarity: 'uncommon',
    tags: ['style'],
    builds: ['air', 'button'],
    role: 'fuel',
    starter: true,
    maxStacks: 1,
    icon: '🦘',
    active: {
      cooldown: 6,
      duration: 0.25,
      onActivate(ctx) {
        ctx.hopCar(4.0);
        ctx.showPopup(t('HYDRAULIC HOP!'), '#ffd600');
      },
    },
  },
  {
    id: 'ghost_cab',
    name: 'Ghost Cab',
    description:
      'Active: 4 s phase through traffic, props & pedestrians with zero damage, unseen by the police. 25 s cooldown.',
    rarity: 'rare',
    tags: ['safety', 'chaos'],
    builds: ['button', 'shave', 'wanted'],
    role: 'fuel',
    maxStacks: 1,
    icon: '👻',
    active: {
      cooldown: 25,
      duration: 4,
      onActivate(ctx) {
        ctx.setGhost(true);
        ctx.showPopup(t('GHOST CAB!'), '#b388ff');
      },
      onEnd(ctx) {
        ctx.setGhost(false);
      },
    },
  },
  {
    id: 'shockwave',
    name: 'Shockwave',
    description: 'Active: Blast all traffic within 25 m away (+30 style per car). 18 s cooldown.',
    rarity: 'rare',
    tags: ['chaos', 'style'],
    builds: ['wreck', 'button'],
    role: 'fuel',
    maxStacks: 1,
    icon: '🌊',
    active: {
      cooldown: 18,
      duration: 0.35,
      onActivate(ctx) {
        const hitCount = ctx.pushTrafficAround(25, 36);
        if (hitCount > 0) {
          ctx.addStyle(hitCount * 30, t('SHOCKWAVE ×{hitCount}', { hitCount }));
        } else {
          ctx.showPopup(t('SHOCKWAVE!'), '#00e5ff');
        }
      },
    },
  },
  {
    id: 'flux_capacitor',
    name: 'Flux Capacitor',
    description: 'Active: for 4 s the world and the clock run at 40%, but your taxi does not. 30 s cooldown.',
    rarity: 'legendary',
    tags: ['time'],
    builds: ['last', 'button', 'shave'],
    role: 'payoff',
    maxStacks: 1,
    icon: '⚡',
    active: {
      cooldown: 30,
      duration: 4,
      onActivate(ctx) {
        ctx.setWorldPace(0.4);
        ctx.showPopup(t('BULLET TIME!'), '#00e5ff', true);
      },
      onEnd(ctx) {
        ctx.setWorldPace(1.0);
      },
    },
  },
  {
    id: 'barrel_roll',
    name: 'Barrel Roll',
    description: 'Active: roll sideways, untouchable. Every car you roll past is a near miss. 5 s cooldown.',
    rarity: 'uncommon',
    tags: ['style', 'safety'],
    builds: ['air', 'shave', 'button'],
    role: 'fuel',
    starter: true,
    keywords: ['nerve'],
    maxStacks: 1,
    icon: '🛢️',
    active: {
      cooldown: 5,
      duration: 0.7,
      onActivate(ctx) {
        ctx.world.barrelRoll();
        ctx.playSound('whoosh');
        ctx.addStyle(25, t('BARREL ROLL'));
      },
    },
  },
  {
    id: 'pocket_ramp',
    name: 'Pocket Ramp',
    description: 'Active: throws a ramp onto the road ahead. 9 s cooldown.',
    rarity: 'uncommon',
    tags: ['style'],
    builds: ['air', 'button'],
    role: 'fuel',
    starter: true,
    maxStacks: 1,
    icon: '📐',
    active: {
      cooldown: 9,
      duration: 0.4,
      onActivate(ctx) {
        ctx.world.dropRamp();
        ctx.playSound('spring');
        ctx.showPopup(t('RAMP AHEAD!'), '#ffab40');
      },
    },
  },
  {
    id: 'borrowed_siren',
    name: 'Borrowed Siren',
    description:
      'Active: 6 s of blue lights. Everyone pulls over and stops, and patrols take you for police. 18 s cooldown.',
    rarity: 'uncommon',
    tags: ['safety', 'chaos'],
    builds: ['button', 'wanted'],
    role: 'fuel',
    maxStacks: 1,
    icon: '🚨',
    active: {
      cooldown: 18,
      duration: 6,
      onActivate(ctx) {
        ctx.world.setSiren(true);
        ctx.playSound('siren');
        ctx.showPopup(t('MAKE WAY!'), '#448aff');
      },
      onEnd(ctx) {
        ctx.world.setSiren(false);
      },
    },
  },
  {
    id: 'yoink_magnet',
    name: 'Yoink Magnet',
    description: 'Active: flings the car ahead over your roof for $5 and style. 8 s cooldown.',
    rarity: 'rare',
    tags: ['chaos', 'style'],
    builds: ['wreck', 'button'],
    role: 'fuel',
    maxStacks: 1,
    icon: '🧲',
    active: {
      cooldown: 8,
      duration: 0.7,
      onActivate(ctx) {
        if (!ctx.world.yoinkCarAhead()) {
          ctx.showPopup(t('NO CAR AHEAD'), '#cfd8dc');
          return false;
        }
        ctx.playSound('zap');
        ctx.addCash(5);
        ctx.addStyle(40, t('YOINK!'));
        return true;
      },
    },
  },
  {
    id: 'bowling_ball',
    name: 'Bowling Ball',
    description: 'Active: rolls a giant ball down the road. $3 per car, and $25 more for a strike of 4. 15 s cooldown.',
    rarity: 'rare',
    tags: ['chaos', 'cash'],
    builds: ['wreck', 'button'],
    role: 'fuel',
    maxStacks: 1,
    icon: '🎳',
    active: {
      cooldown: 15,
      duration: 0.5,
      onActivate(ctx) {
        ctx.world.bowl();
        ctx.playSound('roll');
        ctx.showPopup(t('BOWLING!'), '#b39ddb');
      },
    },
  },
  {
    id: 'deep_freeze',
    name: 'Deep Freeze',
    description: 'Active: freezes all traffic within 90 m for 5 s. Smash the ice for $3 each. 22 s cooldown.',
    rarity: 'rare',
    tags: ['chaos', 'safety'],
    builds: ['wreck', 'button'],
    role: 'fuel',
    maxStacks: 1,
    icon: '🧊',
    active: {
      cooldown: 22,
      duration: 5,
      onActivate(ctx) {
        const frozen = ctx.world.freezeTraffic(90, 5);
        ctx.playSound('freeze');
        ctx.showPopup(frozen > 0 ? t('DEEP FREEZE ×{frozen}', { frozen }) : t('DEEP FREEZE!'), '#80deea', true);
      },
    },
  },
  {
    id: 'snooze_button',
    name: 'Snooze Button',
    description: 'Active: the shift clock stops for 5 s. 32 s cooldown.',
    rarity: 'rare',
    tags: ['time'],
    builds: ['last', 'button'],
    role: 'fuel',
    starter: true,
    maxStacks: 1,
    icon: '⏰',
    active: {
      cooldown: 32,
      duration: 5,
      onActivate(ctx) {
        ctx.setClockStopped(true);
        ctx.playSound('alarm');
        ctx.showPopup(t('5 MORE SECONDS…'), '#b3e5fc', true);
      },
      onEnd(ctx) {
        ctx.setClockStopped(false);
      },
    },
  },
  {
    id: 'rocket_booster',
    name: 'Rocket Booster',
    description: 'Active: 2.5 s of rocket, +190 km/h top speed and 5× the standard acceleration. Everything flies out of the way and nothing hurts. 26 s cooldown.',
    rarity: 'legendary',
    tags: ['speed', 'chaos'],
    builds: ['wreck', 'flat', 'button'],
    role: 'payoff',
    maxStacks: 1,
    icon: '🧨',
    softenCrash: (ctx) =>
      ctx.counter('rocket_booster') ? { damage: 0, penalty: 0, shrugOff: true } : null,
    active: {
      cooldown: 26,
      duration: 2.5,
      onActivate(ctx) {
        ctx.setCounter('rocket_booster', 1);
        ctx.world.setRocket(true);
        ctx.playSound('rocket');
        ctx.showPopup(t('LIFT-OFF!'), '#ff6e40', true);
      },
      onEnd(ctx) {
        ctx.setCounter('rocket_booster', 0);
        ctx.world.setRocket(false);
      },
    },
  },
  {
    id: 'wormhole',
    name: 'Wormhole',
    description: 'Active: jump 150 m ahead along your route. 22 s cooldown.',
    rarity: 'legendary',
    tags: ['speed', 'time'],
    builds: ['flat', 'button'],
    role: 'payoff',
    maxStacks: 1,
    icon: '🌀',
    active: {
      cooldown: 22,
      duration: 0.6,
      onActivate(ctx) {
        if (!ctx.world.wormhole(150)) {
          ctx.showPopup(t('ALREADY THERE'), '#cfd8dc');
          return false;
        }
        ctx.playSound('whoosh');
        ctx.showPopup(t('WORMHOLE!'), '#b388ff', true);
        return true;
      },
    },
  },
  {
    id: 'monster_raxi',
    name: 'Monster Raxi',
    description: 'Active: 8 s on giant wheels. Flatten cars for $3 and style each. 28 s cooldown.',
    rarity: 'legendary',
    tags: ['chaos', 'style'],
    builds: ['wreck', 'button'],
    role: 'payoff',
    maxStacks: 1,
    icon: '🦖',
    liveMods: (_sense, _stacks, big) => (big ? [{ stat: 'car.accel', mul: 0.25 }] : null),
    softenCrash: (ctx, crash) =>
      ctx.counter('monster_raxi') && crash.kind !== 'wall' ? { damage: 0, penalty: 0, shrugOff: true } : null,
    active: {
      cooldown: 28,
      duration: 8,
      onActivate(ctx) {
        ctx.setCounter('monster_raxi', 1);
        ctx.world.setMonster(true);
        ctx.playSound('boom');
        ctx.showPopup(t('MONSTER RAXI!'), '#76ff03', true);
      },
      onEnd(ctx) {
        ctx.setCounter('monster_raxi', 0);
        ctx.world.setMonster(false);
      },
    },
  },
];
