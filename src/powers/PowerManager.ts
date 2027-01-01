import { t } from '../i18n';
import { BALANCE } from '../core/config/balance';
import { GameEvents } from '../core/EventBus';
import { countBuilds } from './builds';
import { NUMBER_RULES, changeNumber, crashNumbers, numberShows, tickNumbers } from './numbers';
import { PowerRegistry, defaultPowerRegistry } from './PowerRegistry';
import { Crash, CrashRelief, DropoffView, PowerCtx, PowerDef, PowerSense, Tag } from './PowerTypes';
import { StatMod, StatSystem } from './StatSystem';

export interface OwnedPower {
  def: PowerDef;
  stacks: number;
  cleansed: boolean; // For cursed powers: true when Garage Cleanse disabled `curse`
}

export interface ActiveSlotState {
  powerId: string;
  def: PowerDef;
  cooldownRemaining: number;
  activeRemaining: number;
  isActive: boolean;
  /** Spare Battery: a second use waits behind the first */
  spare: boolean;
  /** Echo Chamber: seconds until it goes off once more by itself, or 0 */
  echoIn: number;
}

export interface PowersSave {
  owned: Array<{ id: string; stacks: number; cleansed: boolean }>;
  counters: Array<[string, number]>;
  timeGiven: Array<[string, number]>;
  slots: Array<{ id: string; cooldown: number; spare: boolean } | null>;
  secondShiftConsumed: boolean;
}

/** Seconds between the end of an ability and its echo */
const ECHO_DELAY = 0.35;
/** Tailwind */
export const LONGER_BOOST = 1.5;
const BOOSTS = ['nitro_tank', 'rocket_booster'];
/** An alarm clock that others could wind up again would never let a shift end */
const RELOADS_ALONE = 'snooze_button';

/** Can be used right now, be it with its spare charge. */
export function isReady(slot: ActiveSlotState): boolean {
  return !slot.isActive && (slot.cooldownRemaining <= 0 || slot.spare);
}

/**
 * Manages owned powers, stacks, active ability slots (two, or three with a Glovebox), curse cleansing,
 * StatSystem synchronization, and EventBus hook dispatch (§10).
 */
export class PowerManager {
  private owned = new Map<string, OwnedPower>();
  private readonly counters = new Map<string, number>();
  /** Bonuses in force right now of the powers whose bonuses come and go */
  private readonly liveMods = new Map<string, string>();
  /** Seconds that powers with a limit have given since the last drop-off */
  private readonly timeGiven = new Map<string, number>();
  public activeSlots: Array<ActiveSlotState | null> = [null, null];
  public secondShiftConsumed = false;
  /** On a break powers work, but the numbers that are worth money or time do not rise */
  public onBreak = false;
  /** Called for every ability that goes off, echoes included */
  public onActivated: ((ev: GameEvents['power:activated']) => void) | null = null;

  constructor(
    public readonly stats: StatSystem,
    public readonly registry: PowerRegistry = defaultPowerRegistry
  ) {}

  reset(): void {
    this.owned.clear();
    this.counters.clear();
    this.liveMods.clear();
    this.timeGiven.clear();
    this.activeSlots = [null, null];
    this.secondShiftConsumed = false;
    this.onBreak = false;
    this.stats.clearSources();
  }

  save(): PowersSave {
    return {
      owned: this.getOwnedList().map(({ def, stacks, cleansed }) => ({ id: def.id, stacks, cleansed })),
      counters: [...this.counters],
      timeGiven: [...this.timeGiven],
      slots: this.activeSlots.map((s) => s && { id: s.powerId, cooldown: s.cooldownRemaining, spare: s.spare }),
      secondShiftConsumed: this.secondShiftConsumed,
    };
  }

  /**
   * Takes over the powers of a saved shift. They are not picked again, so nothing they give at once is given
   * twice, and an ability that was at work has ended.
   */
  restore(saved: PowersSave): void {
    this.reset();
    for (const { id, stacks, cleansed } of saved.owned) {
      const def = this.registry.get(id);
      if (def) this.owned.set(id, { def, stacks: Math.min(stacks, def.maxStacks), cleansed });
    }
    for (const [key, value] of saved.counters) this.counters.set(key, value);
    for (const [key, value] of saved.timeGiven) this.timeGiven.set(key, value);
    this.activeSlots = saved.slots.map((slot) => {
      const def = slot && this.owned.get(slot.id)?.def;
      if (!def) return null;
      const { cooldown, spare } = slot;
      return { powerId: def.id, def, cooldownRemaining: cooldown, activeRemaining: 0, isActive: false, spare, echoIn: 0 };
    });
    this.secondShiftConsumed = saved.secondShiftConsumed;
    for (const entry of this.owned.values()) this.syncStatsFor(entry);
  }

  getOwnedList(): OwnedPower[] {
    return Array.from(this.owned.values());
  }

  getStacks(powerId: string): number {
    return this.owned.get(powerId)?.stacks ?? 0;
  }

  has(powerId: string): boolean {
    return this.getStacks(powerId) > 0;
  }

  /** A number a power remembers for the rest of the shift: ducks in tow, coins left, stars and so on. */
  getCounter(key: string): number {
    return this.counters.get(key) ?? 0;
  }

  setCounter(key: string, value: number): void {
    this.counters.set(key, value);
  }

  isCurseActive(powerId: string): boolean {
    const o = this.owned.get(powerId);
    return Boolean(o && o.def.curse && !o.cleansed);
  }

  getOwnedCursedUncleansed(): OwnedPower[] {
    return this.getOwnedList().filter((o) => Boolean(o.def.curse && !o.cleansed));
  }

  getOwnedTags(): Set<Tag> {
    const tags = new Set<Tag>();
    for (const o of this.owned.values()) {
      for (const t of o.def.tags) tags.add(t);
    }
    return tags;
  }

  /** How much of a curse is left: 0 without it, half with the Fine Print. */
  curseBite(powerId: string): number {
    return this.isCurseActive(powerId) ? this.bite : 0;
  }

  /** Share of their harm that curses do. */
  get bite(): number {
    return this.has('fine_print') ? 0.5 : 1;
  }

  /** Curses on board, cleansed ones included: they still count for the Devil's Tail. */
  get curseCount(): number {
    return this.getOwnedList().filter((o) => o.def.rarity === 'cursed').length;
  }

  isMaxed(powerId: string): boolean {
    const def = this.registry.get(powerId);
    if (!def) return true;
    return this.getStacks(powerId) >= def.maxStacks;
  }

  needsActiveSlotReplacement(powerId: string): boolean {
    const def = this.registry.get(powerId);
    if (!def?.active) return false;
    if (this.activeSlots.some((s) => s?.powerId === powerId)) return false;
    return this.activeSlots.every((s) => s !== null);
  }

  acquire(
    powerId: string,
    ctx?: PowerCtx,
    replaceSlotIndex?: number
  ): { ok: boolean; stacks: number; error?: string } {
    const def = this.registry.get(powerId);
    if (!def) return { ok: false, stacks: 0, error: `Unknown power ${powerId}` };

    const existing = this.owned.get(powerId);
    if (existing && existing.stacks >= def.maxStacks) {
      return { ok: false, stacks: existing.stacks, error: 'Already maxed' };
    }

    if (powerId === 'glovebox') this.activeSlots.push(null);

    if (def.active && !this.activeSlots.some((s) => s?.powerId === powerId)) {
      let slotIdx = this.activeSlots.findIndex((s) => s === null);
      if (slotIdx === -1) {
        slotIdx =
          replaceSlotIndex !== undefined && replaceSlotIndex >= 0 && replaceSlotIndex < this.activeSlots.length
            ? replaceSlotIndex
            : 0;
        const replaced = this.activeSlots[slotIdx];
        if (replaced) {
          if (replaced.isActive && ctx) {
            replaced.def.active?.onEnd?.(ctx);
          }
          this.forget(replaced.powerId);
        }
      }
      this.activeSlots[slotIdx] = {
        powerId: def.id,
        def,
        cooldownRemaining: 0,
        activeRemaining: 0,
        isActive: false,
        spare: false,
        echoIn: 0,
      };
    }

    const newStacks = (existing?.stacks ?? 0) + 1;
    const entry: OwnedPower = existing
      ? { ...existing, stacks: newStacks }
      : { def, stacks: newStacks, cleansed: false };
    this.owned.set(powerId, entry);

    this.syncStatsFor(entry);
    if (powerId === 'fine_print') for (const o of this.owned.values()) this.syncStatsFor(o);
    if (ctx && def.onAcquire) {
      def.onAcquire(ctx, newStacks);
    }
    return { ok: true, stacks: newStacks };
  }

  private forget(powerId: string): void {
    this.owned.delete(powerId);
    this.counters.delete(powerId);
    this.liveMods.delete(powerId);
    this.stats.removeSource(`power:${powerId}`);
    this.stats.removeSource(`live:${powerId}`);
  }

  /** Garage Cleanse (§8.7, §10.1): disables curse downside while preserving upside. */
  cleanseCurse(powerId: string): boolean {
    const entry = this.owned.get(powerId);
    if (!entry || !entry.def.curse || entry.cleansed) return false;
    entry.cleansed = true;
    // What a curse was counting, such as the fuse of the bomb, stops here
    this.counters.delete(powerId);
    this.syncStatsFor(entry);
    return true;
  }

  private syncStatsFor(entry: OwnedPower): void {
    const upsideMods = entry.def.statMods ?? [];
    const curseMods = !entry.cleansed && entry.def.curse?.statMods ? entry.def.curse.statMods : [];
    const bitten = curseMods.map(({ stat, add, mul }) => ({
      stat,
      ...(add === undefined ? {} : { add: add * this.bite }),
      ...(mul === undefined ? {} : { mul: mul * this.bite }),
    }));
    const combined = [...upsideMods, ...bitten];
    this.stats.setSource(`power:${entry.def.id}`, combined, entry.stacks);
  }

  /** Dispatch a GameEvent to all owned powers' hooks (and active curse hooks). */
  dispatch<E extends keyof GameEvents>(event: E, payload: GameEvents[E], ctx: PowerCtx): void {
    for (const entry of this.owned.values()) {
      const hook = entry.def.hooks?.[event];
      if (hook) {
        hook(ctx, payload, entry.stacks);
      }
      if (!entry.cleansed && entry.def.curse?.hooks?.[event]) {
        entry.def.curse.hooks[event]!(ctx, payload, entry.stacks);
      }
    }
  }

  /** Lets the owned powers take the sting out of a crash before it does any harm. */
  softenCrash(crash: Crash, ctx: PowerCtx): CrashRelief {
    const total: CrashRelief = { damage: 1, penalty: 1, shrugOff: false };
    // A running rocket or monster takes everything first; the rest in the order they were picked
    const owned = this.getOwnedList();
    const inOrder = [...owned.filter((o) => o.def.active), ...owned.filter((o) => !o.def.active)];
    for (const entry of inOrder) {
      const relief = entry.def.softenCrash?.(ctx, crash, entry.stacks);
      if (!relief) continue;
      total.damage *= relief.damage;
      total.penalty *= relief.penalty;
      // Enough powers have dealt with it: a second one should not use itself up on the same crash
      if (relief.shrugOff) return { damage: total.damage, penalty: total.penalty, shrugOff: true };
    }
    return crash.kind !== 'landing' && this.popWrap(ctx) ? { damage: 0, penalty: 0, shrugOff: true } : total;
  }

  /** The last layer between a crash and the car: goes only when nothing else took the crash for free. */
  private popWrap(ctx: PowerCtx): boolean {
    const left = this.getCounter('wrap');
    if (left < 1 || !numberShows(this, 'wrap')) return false;
    changeNumber(this, 'wrap', -1);
    ctx.playSound('pop');
    ctx.showPopup(left > 1 ? t('POP! {n} WRAP LEFT', { n: left - 1 }) : t('POP! NO WRAP LEFT'), '#b3e5fc');
    this.dispatch('wrap:pop', { left: left - 1 }, ctx);
    return true;
  }

  /** How much of these seconds a power may still give before the next drop-off. */
  rationTime(powerId: string, seconds: number): number {
    const given = this.timeGiven.get(powerId) ?? 0;
    const granted = Math.max(0, Math.min(seconds, BALANCE.powerTimeCap - given));
    this.timeGiven.set(powerId, given + granted);
    return granted;
  }

  /** What only counts for one ride starts again. */
  onDropoff(): void {
    this.timeGiven.clear();
    this.setCounter('miles', 0);
    this.setCounter('charge', 0);
    if (!this.has('packing_peanuts')) this.setCounter('wrap', 0);
  }

  /** What a crash that got through does to the numbers. */
  onCrash(): void {
    crashNumbers(this);
  }

  /** The numbers and payoffs of the builds, multiplied into one factor on the cash of a delivery. */
  dropoffFactor(sense: PowerSense, others: number): number {
    const view: DropoffView = {
      counter: (key) => this.getCounter(key),
      sense,
      others,
      curses: this.curseCount,
      biggestBuild: Math.max(0, ...countBuilds(this.owned.values()).values()),
    };
    const { cashPerPoint, chargeCashMax } = NUMBER_RULES;
    let factor = 1;
    if (numberShows(this, 'nerve')) factor *= 1 + cashPerPoint * Math.floor(view.counter('nerve'));
    if (numberShows(this, 'charge')) factor *= 1 + cashPerPoint * Math.min(chargeCashMax, view.counter('charge'));
    for (const { def, stacks } of this.owned.values()) factor *= def.atDropoff?.(view, stacks) ?? 1;
    return factor;
  }

  /** Try activating slot 0 (Q), 1 (E) or 2 (F), or Nitro via Shift key. */
  tryActivateSlot(slotIndex: number, ctx: PowerCtx): { activated: boolean; powerId?: string; duration?: number } {
    const slot = this.activeSlots[slotIndex];
    if (!slot || !slot.def.active) return { activated: false };
    if (!isReady(slot)) return { activated: false };

    let duration = slot.def.active.getDuration ? slot.def.active.getDuration(ctx) : slot.def.active.duration;
    if (slot.def.active.onActivate(ctx) === false) return { activated: false };
    const echo = this.has('echo_chamber');
    // What lasts a while lasts twice as long, and what happens at once happens again
    if (echo && slot.def.active.onEnd) duration *= 2;
    else if (echo) slot.echoIn = ECHO_DELAY;
    if (BOOSTS.includes(slot.powerId) && this.has('tailwind')) {
      duration *= LONGER_BOOST;
      changeNumber(this, 'momentum', 1);
    }
    slot.isActive = true;
    slot.activeRemaining = duration;
    if (slot.cooldownRemaining > 0) slot.spare = false;
    else slot.cooldownRemaining = this.cooldownOf(slot);
    this.announce(slot, slotIndex, duration, ctx);
    return { activated: true, powerId: slot.powerId, duration };
  }

  /** Every ability that is at work ends here and now. */
  stopAbilities(ctx: PowerCtx): void {
    for (const slot of this.activeSlots) {
      if (!slot) continue;
      slot.echoIn = 0;
      if (!slot.isActive) continue;
      slot.isActive = false;
      slot.activeRemaining = 0;
      slot.def.active?.onEnd?.(ctx);
    }
  }

  cooldownOf(slot: ActiveSlotState): number {
    return (slot.def.active?.cooldown ?? 1) * this.stats.get('ability.cooldownMult');
  }

  private announce(slot: ActiveSlotState, slotIndex: number, duration: number, ctx: PowerCtx): void {
    const ev = { powerId: slot.powerId, slot: slotIndex, duration };
    changeNumber(this, 'charge', 1);
    this.dispatch('power:activated', ev, ctx);
    this.onActivated?.(ev);
  }

  /** The slot of an ability, or null if it is not owned. */
  getSlot(powerId: string): ActiveSlotState | null {
    return this.activeSlots.find((s) => s?.powerId === powerId) ?? null;
  }

  /** Find nitro slot if Shift boost is pressed. */
  tryActivateNitroByBoostKey(ctx: PowerCtx): { activated: boolean; duration?: number } {
    const idx = this.activeSlots.findIndex((s) => s?.powerId === 'nitro_tank');
    return idx < 0 ? { activated: false } : this.tryActivateSlot(idx, ctx);
  }

  reduceAllCooldowns(seconds: number): void {
    for (const slot of this.activeSlots) {
      if (slot && !slot.isActive && slot.cooldownRemaining > 0) {
        slot.cooldownRemaining = Math.max(0, slot.cooldownRemaining - seconds);
      }
    }
  }

  /** All abilities are ready again, also those still at work. */
  rechargeAll(): void {
    for (const slot of this.activeSlots) {
      if (!slot || slot.powerId === RELOADS_ALONE) continue;
      slot.cooldownRemaining = 0;
      if (this.has('spare_battery')) slot.spare = true;
    }
  }

  /** A bonus that does not come from a single power. An empty list takes it away. */
  setBonus(id: string, mods: StatMod[]): void {
    const key = mods.map((m) => `${m.stat}:${m.add ?? ''}:${m.mul ?? ''}`).join('|');
    if ((this.liveMods.get(`#${id}`) ?? '') === key) return;
    this.liveMods.set(`#${id}`, key);
    this.stats.setSource(`number:${id}`, mods);
  }

  private syncLiveMods(sense: PowerSense): void {
    for (const { def, stacks } of this.owned.values()) {
      if (!def.liveMods) continue;
      const mods: StatMod[] = def.liveMods(sense, stacks, this.getCounter(def.id)) ?? [];
      const key = mods.map((m) => `${m.stat}:${m.add ?? ''}:${m.mul ?? ''}`).join('|');
      if (this.liveMods.get(def.id) === key) continue;
      this.liveMods.set(def.id, key);
      this.stats.setSource(`live:${def.id}`, mods);
    }
  }

  /**
   * Ticks active abilities & cooldowns (use realDt so bullet time lasts 4 real seconds), then the
   * powers that keep an eye on the situation all the time.
   */
  tick(dt: number, ctx: PowerCtx): void {
    tickNumbers(this, ctx.sense, dt);
    this.tickAbilities(dt, ctx);
    for (const entry of this.owned.values()) {
      entry.def.onTick?.(ctx, dt, entry.stacks);
      if (!entry.cleansed) entry.def.curse?.onTick?.(ctx, dt);
    }
    this.syncLiveMods(ctx.sense);
  }

  private tickAbilities(dt: number, ctx: PowerCtx): void {
    this.activeSlots.forEach((slot, index) => {
      if (!slot?.def.active) return;
      const { active } = slot.def;
      if (slot.isActive) {
        active.onTick?.(ctx, dt);
        slot.activeRemaining -= dt;
        if (slot.activeRemaining <= 0) {
          slot.isActive = false;
          slot.activeRemaining = 0;
          active.onEnd?.(ctx);
        }
        return;
      }
      if (slot.echoIn > 0) {
        slot.echoIn = Math.max(0, slot.echoIn - dt);
        if (slot.echoIn === 0 && active.onActivate(ctx) !== false) this.announce(slot, index, 0, ctx);
      }
      // Nothing reloads in the air, or a taxi with the right springs would never come down
      if (slot.cooldownRemaining > 0 && !ctx.sense.airborne) {
        slot.cooldownRemaining = Math.max(0, slot.cooldownRemaining - dt);
      }
      if (slot.cooldownRemaining <= 0 && !slot.spare && this.has('spare_battery')) {
        slot.spare = true;
        slot.cooldownRemaining = this.cooldownOf(slot);
      }
    });
  }

  /** Second Shift (#25): called when timer hits 0. Returns seconds restored (20) or 0. */
  tryTriggerSecondShift(): number {
    if (this.has('second_shift') && !this.secondShiftConsumed) {
      this.secondShiftConsumed = true;
      return 20;
    }
    return 0;
  }
}
