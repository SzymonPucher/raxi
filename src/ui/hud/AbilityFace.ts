import { t } from '../../i18n';
import { ActiveSlotState, isReady } from '../../powers/PowerManager';
import { powerPicture } from '../PowerPicture';

/** The picture of an ability with a clock that runs down while it recharges, in the HUD or on a touch button. */
export class AbilityFace {
  private powerId: string | null | undefined;
  private rarity = 'rarity-common';
  private seconds = '';
  private clock = '';
  private label!: HTMLElement;

  constructor(
    private readonly host: HTMLElement,
    private readonly key: string
  ) {
    host.classList.add('ability', this.rarity);
    this.draw(null);
  }

  /** `undefined` is a slot the taxi does not have. */
  update(slot: ActiveSlotState | null | undefined, cooldownMult: number): void {
    if (this.host.hidden !== (slot === undefined)) this.host.hidden = slot === undefined;
    if (this.powerId !== (slot?.powerId ?? null)) this.draw(slot ?? null);
    if (!slot) return;
    const cooldown = Math.max(0.1, (slot.def.active?.cooldown ?? 1) * cooldownMult);
    const wait = slot.isActive ? 0 : Math.min(1, slot.cooldownRemaining / cooldown);
    const state = slot.isActive ? 'running' : isReady(slot) ? 'ready' : 'waiting';
    // A small lamp for the second use that waits behind the first
    const spare = String(slot.spare);
    if (this.host.dataset.spare !== spare) this.host.dataset.spare = spare;
    if (this.host.dataset.state !== state) this.host.dataset.state = state;
    const clock = `${state === 'waiting' ? Math.round(wait * 100) : 0}%`;
    if (clock !== this.clock) this.host.style.setProperty('--wait', (this.clock = clock));
    const seconds =
      state === 'running'
        ? `${slot.activeRemaining.toFixed(1)}s`
        : state === 'waiting'
          ? `${Math.ceil(slot.cooldownRemaining)}s`
          : t(slot.def.name);
    if (seconds !== this.seconds) this.label.textContent = this.seconds = seconds;
  }

  /** Draws it again on the next update, for a new language. */
  refresh(): void {
    this.powerId = undefined;
  }

  private draw(slot: ActiveSlotState | null): void {
    this.powerId = slot?.powerId ?? null;
    this.host.dataset.state = slot ? 'ready' : 'empty';
    this.host.classList.remove(this.rarity);
    this.rarity = `rarity-${slot?.def.rarity ?? 'common'}`;
    this.host.classList.add(this.rarity);
    this.host.innerHTML =
      `${slot ? powerPicture(slot.def) : ''}<span class="ability-clock"></span>` +
      `<span class="ability-key">${this.key}${this.key && this.powerId === 'nitro_tank' ? '<i>/SHFT</i>' : ''}</span>` +
      '<span class="ability-name"></span>';
    this.label = this.host.querySelector('.ability-name')!;
    this.label.textContent = this.seconds = t(slot ? slot.def.name : 'Empty');
  }
}
