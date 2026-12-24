import { BALANCE } from '../core/config/balance';
import { GameEvents } from '../core/EventBus';
import { PowerRegistry, defaultPowerRegistry } from './PowerRegistry';
import { Crash, CrashRelief, PowerCtx, PowerDef, PowerSense, Tag } from './PowerTypes';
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
}

/**
 * Manages owned powers, stacks, active ability slots (max 2), curse cleansing,
 * StatSystem synchronization, and EventBus hook dispatch (§10).
 */
export class PowerManager {
  private owned = new Map<string, OwnedPower>();
  private readonly counters = new Map<string, number>();
  /** Bonuses in force right now of the powers whose bonuses come and go */
  private readonly liveMods = new Map<string, string>();
  public activeSlots: Array<ActiveSlotState | null> = [null, null];
  public secondShiftConsumed = false;

  constructor(
    public readonly stats: StatSystem,
    public readonly registry: PowerRegistry = defaultPowerRegistry
  ) {}

  reset(): void {
    this.owned.clear();
    this.counters.clear();
    this.liveMods.clear();
    this.activeSlots = [null, null];
    this.secondShiftConsumed = false;
    this.stats.clearSources();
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

    // Active ability slot assignment (max 2)
    if (def.active && !this.activeSlots.some((s) => s?.powerId === powerId)) {
      let slotIdx = this.activeSlots.findIndex((s) => s === null);
      if (slotIdx === -1) {
        slotIdx =
          replaceSlotIndex !== undefined && replaceSlotIndex >= 0 && replaceSlotIndex < BALANCE.maxActiveSlots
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
      };
    }

    const newStacks = (existing?.stacks ?? 0) + 1;
    const entry: OwnedPower = existing
      ? { ...existing, stacks: newStacks }
      : { def, stacks: newStacks, cleansed: false };
    this.owned.set(powerId, entry);

    this.syncStatsFor(entry);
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
    const combined = [...upsideMods, ...curseMods];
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
    for (const entry of this.owned.values()) {
      const relief = entry.def.softenCrash?.(ctx, crash, entry.stacks);
      if (!relief) continue;
      total.damage *= relief.damage;
      total.penalty *= relief.penalty;
      // Enough powers have dealt with it: a second one should not use itself up on the same crash
      if (relief.shrugOff) return { damage: total.damage, penalty: total.penalty, shrugOff: true };
    }
    return total;
  }

  /** Try activating slot 0 (Q) or slot 1 (E), or Nitro via Shift key. */
  tryActivateSlot(slotIndex: number, ctx: PowerCtx): { activated: boolean; powerId?: string; duration?: number } {
    const slot = this.activeSlots[slotIndex];
    if (!slot || !slot.def.active) return { activated: false };
    if (slot.isActive || slot.cooldownRemaining > 0) return { activated: false };

    const duration = slot.def.active.getDuration ? slot.def.active.getDuration(ctx) : slot.def.active.duration;
    if (slot.def.active.onActivate(ctx) === false) return { activated: false };
    slot.isActive = true;
    slot.activeRemaining = duration;
    slot.cooldownRemaining = slot.def.active.cooldown * this.stats.get('ability.cooldownMult');
    this.dispatch('power:activated', { powerId: slot.powerId, slot: slotIndex, duration }, ctx);
    return { activated: true, powerId: slot.powerId, duration };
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
      if (slot) slot.cooldownRemaining = 0;
    }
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
  tick(dt: number, ctx: PowerCtx, frozen: boolean): void {
    if (frozen) return;
    this.tickAbilities(dt, ctx);
    for (const entry of this.owned.values()) {
      entry.def.onTick?.(ctx, dt, entry.stacks);
      if (!entry.cleansed) entry.def.curse?.onTick?.(ctx, dt);
    }
    this.syncLiveMods(ctx.sense);
  }

  private tickAbilities(dt: number, ctx: PowerCtx): void {
    for (const slot of this.activeSlots) {
      if (!slot || !slot.def.active) continue;
      if (slot.isActive) {
        slot.def.active.onTick?.(ctx, dt);
        slot.activeRemaining -= dt;
        if (slot.activeRemaining <= 0) {
          slot.isActive = false;
          slot.activeRemaining = 0;
          slot.def.active.onEnd?.(ctx);
        }
      } else if (slot.cooldownRemaining > 0) {
        slot.cooldownRemaining = Math.max(0, slot.cooldownRemaining - dt);
      }
    }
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
