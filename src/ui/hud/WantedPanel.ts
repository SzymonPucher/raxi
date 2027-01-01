import { t } from '../../i18n';
import { CRIME_NAMES, TicketLine } from '../../police/crimes';
import type { Police } from '../../police/Police';

export interface TicketInfo {
  lines: TicketLine[];
  fine: number;
  /** What is left in the wallet, or was in there if it was not enough */
  wallet: number;
  paid: boolean;
}

/**
 * Under the clock. Near a patrol car it says how fast one may go past it. During a chase it wears a star, which
 * flashes while the police have to search, and shows what the ticket has come to and how long they still look.
 */
export class WantedPanel {
  public readonly el = document.createElement('div');
  private readonly line: HTMLElement;
  private readonly bar: HTMLElement;
  private lastLine = '';
  private lastBar = '';

  constructor() {
    this.el.className = 'hud-wanted';
    this.el.hidden = true;
    this.el.innerHTML =
      '<div class="hud-wanted-star">★</div><div class="hud-wanted-line"></div><div class="hud-wanted-track"><i></i></div>';
    this.line = this.el.querySelector('.hud-wanted-line')!;
    this.bar = this.el.querySelector('i')!;
  }

  update(police: Police, wallet: number, mph: boolean): void {
    const { wanted, warning } = police;
    const state = wanted.phase !== 'clear' ? wanted.phase : warning ? 'patrol' : 'none';
    this.el.hidden = state === 'none';
    if (state === 'none') return;
    if (this.el.dataset.state !== state) this.el.dataset.state = state;

    let text: string;
    let alarm: boolean;
    if (state === 'patrol') {
      const speed = warning!.allowed * (mph ? 2.23694 : 3.6);
      text = t('🚓 PATROL CAR • MAX {speed}', { speed: `${Math.floor(speed)} ${mph ? 'MPH' : 'KM/H'}` });
      alarm = warning!.tooFast;
    } else {
      const { fine } = police;
      alarm = fine > wallet;
      text = alarm ? t('FINE ${fine} — TOO MUCH FOR YOU!', { fine }) : t('FINE ${fine}', { fine });
    }
    if (text !== this.lastLine) this.line.textContent = this.lastLine = text;
    this.el.classList.toggle('alarm', alarm);

    const left = state === 'search' ? `${Math.round(wanted.searchLeft * 100)}%` : '0%';
    if (left !== this.lastBar) this.bar.style.width = this.lastBar = left;
  }
}

/** The ticket that the officer hands through the window. */
export function ticketHtml({ lines, fine, wallet, paid }: TicketInfo): string {
  const rows = lines.map(({ crime, count, dollars }) => {
    const often = crime === 'fleeing' ? ` ${count} s` : count > 1 ? ` ×${count}` : '';
    return `<li><span>${t(CRIME_NAMES[crime])}${often}</span><b>$${dollars}</b></li>`;
  });
  return `
    <header><span>${t('POLICE')}</span><span>🚓</span></header>
    <h3>${t('PENALTY TICKET')}</h3>
    <ul>${rows.join('')}</ul>
    <div class="ticket-total"><span>${t('TO PAY')}</span><b>$${fine}</b></div>
    <div class="ticket-wallet">${paid ? t('Left in your wallet: ${money}', { money: wallet }) : t('In your wallet: ${money}', { money: wallet })}</div>
    <div class="ticket-stamp">${paid ? t('PAID') : t('ARRESTED')}</div>`;
}
