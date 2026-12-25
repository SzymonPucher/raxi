import { t } from '../../i18n';
import { BALANCE } from '../../core/config/balance';
import { PowerDef } from '../PowerTypes';

export const TRIGGER_POWERS: PowerDef[] = [
  {
    id: 'coffee_thermos',
    name: 'Coffee Thermos',
    description: '+8 s right now, and +1 s on every delivery per stack.',
    rarity: 'common',
    tags: ['time'],
    role: 'tool',
    maxStacks: 3,
    icon: '☕',
    onAcquire(ctx) {
      ctx.addTime(8, 'Coffee Thermos');
    },
    hooks: {
      'fare:delivered': (ctx, _ev, stacks) => {
        ctx.addTime(1 * stacks, 'Coffee Thermos');
      },
    },
  },
  {
    id: 'drift_king',
    name: 'Drift King',
    description: 'While you drift, abilities reload twice as fast and the clock gains 0.05 s per Heat every second.',
    rarity: 'uncommon',
    tags: ['style', 'time'],
    builds: ['sideways', 'button'],
    role: 'payoff',
    starter: true,
    keywords: ['heat'],
    maxStacks: 1,
    icon: '🔥',
    hooks: {
      'style:driftTick': (ctx, ev) => {
        ctx.reduceActiveCooldowns(ev.dt); // extra 1x on top of base 1x = 2x cooldown speed
        ctx.addCappedTime('drift_king', 0.05 * ctx.counter('heat') * ev.dt);
      },
    },
  },
  {
    id: 'frequent_flyer',
    name: 'Frequent Flyer',
    description: 'The clock stands still while you are in the air.',
    rarity: 'uncommon',
    tags: ['style', 'time'],
    builds: ['air'],
    role: 'payoff',
    starter: true,
    keywords: ['miles'],
    maxStacks: 1,
    icon: '✈️',
  },
  {
    id: 'rush_hour_hero',
    name: 'Rush Hour Hero',
    description: 'A near miss gives +0.3 s, and 0.1 s more for each Nerve you have.',
    rarity: 'uncommon',
    tags: ['style', 'time'],
    builds: ['shave'],
    role: 'payoff',
    starter: true,
    keywords: ['nerve'],
    maxStacks: 1,
    icon: '⚡',
    hooks: {
      'style:nearMiss': (ctx) => {
        ctx.addCappedTime('rush_hour_hero', 0.3 + 0.1 * ctx.counter('nerve'), 'Near Miss');
        ctx.addStyleRating(BALANCE.styleNearMissRatingBonus, t('RUSH HERO'));
      },
    },
  },
  {
    id: 'time_bank',
    name: 'Time Bank',
    description: 'Seconds delivered under par time are added to your timer at 50%.',
    rarity: 'rare',
    tags: ['time', 'speed'],
    builds: ['flat'],
    role: 'payoff',
    maxStacks: 1,
    icon: '🏦',
    hooks: {
      'fare:delivered': (ctx, ev) => {
        const saved = ev.parTime - ev.actualTime;
        if (saved > 0.5) {
          const bonus = ctx.addTime(saved * 0.5, 'Time Bank');
          ctx.showPopup(t('TIME BANK +{bonus}s', { bonus: bonus.toFixed(1) }), '#00e5ff');
        }
      },
    },
  },
  {
    id: 'second_shift',
    name: 'Second Shift',
    description: 'First time the timer hits 0, restore +20 s (consumed).',
    rarity: 'rare',
    tags: ['time'],
    builds: ['last'],
    role: 'booster',
    maxStacks: 1,
    icon: '⏳',
  },
  {
    id: 'stunt_show',
    name: 'Stunt Show',
    description: 'Each jump makes Miles and style count ×1.5 for 5 s. Miles up to ×2, style up to ×3.',
    rarity: 'rare',
    tags: ['style'],
    builds: ['air'],
    role: 'booster',
    keywords: ['miles'],
    maxStacks: 1,
    icon: '🎪',
    hooks: {
      'style:jumpLand': (ctx) => {
        ctx.activateStuntBoost();
        ctx.showPopup(t('STUNT SHOW ×1.5!'), '#ffea00');
      },
    },
  },
];
