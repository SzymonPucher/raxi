import { ActiveSlotState } from '../../powers/PowerManager';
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

  update(slot: ActiveSlotState | null, cooldownMult: number): void {
    if (this.powerId !== (slot?.powerId ?? null)) this.draw(slot);
    if (!slot) return;
    const cooldown = Math.max(0.1, (slot.def.active?.cooldown ?? 1) * cooldownMult);
    const wait = slot.isActive ? 0 : Math.min(1, slot.cooldownRemaining / cooldown);
    const state = slot.isActive ? 'running' : wait > 0 ? 'waiting' : 'ready';
    if (this.host.dataset.state !== state) this.host.dataset.state = state;
    const clock = `${Math.round(wait * 100)}%`;
    if (clock !== this.clock) this.host.style.setProperty('--wait', (this.clock = clock));
    const seconds =
      state === 'running'
        ? `${slot.activeRemaining.toFixed(1)}s`
        : state === 'waiting'
          ? `${Math.ceil(slot.cooldownRemaining)}s`
          : slot.def.name;
    if (seconds !== this.seconds) this.label.textContent = this.seconds = seconds;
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
    this.label.textContent = this.seconds = slot ? slot.def.name : 'Empty';
  }
}
