import { BALANCE } from '../../core/config/balance';
import { msg, t } from '../../i18n';
import { FullscreenState } from '../../core/FullscreenManager';
import { ActiveDifficultyEvent } from '../../gameplay/Difficulty';
import { ActiveFare, evaluateFareRewards, getFarePatienceFraction, isFareRunningOut } from '../../gameplay/Fare';
import { RulesChecklist } from '../../gameplay/RulesTracker';
import { ComputedRatings } from '../../gameplay/Scoring';
import { Shift, draftProgress } from '../../gameplay/Shift';
import { WaitingPassenger } from '../../gameplay/PassengerSpawner';
import { PowerPair } from '../../powers/builds';
import { NUMBERS, numberMax, numberShows } from '../../powers/numbers';
import { PowerManager } from '../../powers/PowerManager';
import { PowerSense } from '../../powers/PowerTypes';
import type { Police } from '../../police/Police';
import { defaultPowerRegistry } from '../../powers/PowerRegistry';
import { GameSettings } from '../../save/Storage';
import { BlinkerSide } from '../../vehicle/ArcadeVehicle';
import { findPedestrianArea, MapDefinition } from '../../world/mapData';
import { powerPicture } from '../PowerPicture';
import { AbilityFace } from './AbilityFace';
import { Minimap } from './Minimap';
import { Veils } from './Veils';
import { TicketInfo, WantedPanel, ticketHtml } from './WantedPanel';

export interface HUDUpdateData {
  shift: Shift;
  powerManager: PowerManager;
  sense: PowerSense;
  speedMs: number;
  blinker: BlinkerSide;
  blinkerLit: boolean;
  boosting: boolean;
  driftMode: boolean;
  inBreakMode: boolean;
  countdownText: string | null;
  stopProgress: number; // 0..1 when stopping inside pickup/dropoff/garage
  stopLabel: string;
  activeEvent: ActiveDifficultyEvent | null;
  rulesChecklist: RulesChecklist;
  settings: GameSettings;
  map: MapDefinition;
  playerX: number;
  playerZ: number;
  playerYaw: number;
  routeWaypoints: Array<{ x: number; z: number }>;
  waitingPassengers: WaitingPassenger[];
  controlScheme?: 'keyboard' | 'gamepad';
  police: Police;
}

export interface LocationLabel {
  street: string | null;
  landmark: string | null;
}

const DISTRICT_LABELS: Record<string, string> = {
  downtown: msg('Downtown'),
  residential: msg('Residential'),
  docks: msg('Industrial / Docks'),
  park: msg('Park'),
  outskirts: msg('Outskirts'),
};

const EVENT_BANNERS: Record<ActiveDifficultyEvent['kind'], string> = {
  rushHour: msg('🚗 RUSH HOUR (2× TRAFFIC)'),
  rain: msg('🌧️ RAINSTORM (−15% GRIP, +30% STYLE)'),
  roadWorks: msg('🚧 ROAD WORKS (DETOURS ACTIVE)'),
};

/** Keys and what they do, line by line. */
const CONTROL_HINTS: Record<'keyboard' | 'gamepad', Array<Array<[keys: string[], action: string]>>> = {
  keyboard: [
    [[['WASD'], msg('Drive')], [['Space'], msg('Drift')], [['Shift'], msg('Nitro')]],
    [[['Q', 'E', 'F'], msg('Powers')], [['Z', 'X'], msg('Blinkers')], [['H'], msg('Horn')]],
    [
      [['T'], msg('180° Turn (&lt;10 km/h)')],
      [['B'], msg('Shop Break')],
      [['C'], msg('Look Back')],
      [['R'], msg('Reset')],
      [['P'], msg('Pause')],
    ],
  ],
  gamepad: [
    [[['RT', 'LT'], msg('Drive')], [['LS'], msg('Steer')], [['RS'], msg('Camera')], [['A'], msg('Drift')], [['B'], msg('Nitro')]],
    [[['X', 'Y', 'RB'], msg('Powers')], [['D-Pad ←/→'], msg('Blinkers')], [['L3'], msg('Horn')]],
    [
      [['D-Pad ↓'], msg('180° Turn (&lt;10 km/h)')],
      [['D-Pad ↑'], msg('Shop Break')],
      [['R3'], msg('Look Back')],
      [['View'], msg('Reset')],
      [['Menu'], msg('Pause')],
    ],
  ],
};

function controlsHint(scheme: 'keyboard' | 'gamepad'): string {
  return CONTROL_HINTS[scheme]
    .map((line) =>
      line.map(([keys, action]) => `${keys.map((key) => `<kbd>${key}</kbd>`).join('/')} ${t(action)}`).join(' &nbsp;')
    )
    .join('<br/>');
}

/** How much speed, style and safety count, in percent. With several passengers it is their average. */
function rideWeights(weights: ReadonlyArray<ComputedRatings['weights']>): string {
  return (['speed', 'style', 'safety'] as const)
    .map((part) => {
      const share = weights.reduce((sum, w) => sum + w[part], 0) / weights.length;
      return `<span class="${part}">${Math.round(share * 100)}</span>`;
    })
    .join('');
}

/** The rain moves on by the width of one stripe (.fx-rain: 26 px at 102°) in this many seconds and starts again. */
const RAIN_PERIOD = 0.25;
const RAIN_WIDTH = 26 / Math.sin((102 * Math.PI) / 180);
/** The speed lines turn by this many degrees in this many seconds and start again. */
const SPEEDLINES_ANGLE = 15;
const SPEEDLINES_PERIOD = 0.4;

/**
 * Resolves the current street name and nearest landmark (if within proximity)
 * at the player's world position and heading.
 */
export function getLocationLabel(
  map: MapDefinition,
  x: number,
  z: number,
  yaw: number
): LocationLabel {
  const fwdX = -Math.sin(yaw);
  const fwdZ = -Math.cos(yaw);
  const pedestrianArea = findPedestrianArea(map, x, z);
  const proj = pedestrianArea ? null : map.graph.projectPoint(x, z, fwdX, fwdZ, 26);

  let street: string | null = pedestrianArea?.name ?? null;
  if (proj) {
    street = proj.edge.name?.trim() || t(DISTRICT_LABELS[proj.fromNode.district] ?? '') || null;
  }

  let landmark: string | null = null;
  let bestDist = Infinity;
  for (const lm of map.landmarks) {
    const reach = Math.max(58, Math.max(lm.footprintW, lm.footprintD) * 0.75 + 28);
    const dCenter = Math.hypot(x - lm.x, z - lm.z);
    const dCurb = Math.hypot(x - lm.curbX, z - lm.curbZ);
    const d = Math.min(dCenter, dCurb + 12);
    if (d <= reach && d < bestDist) {
      bestDist = d;
      landmark = lm.name;
    }
  }

  return { street, landmark };
}

export class HUD {
  public readonly root: HTMLDivElement;
  public readonly minimap: Minimap;

  /** What to write again when the language changes */
  private readonly labels: Array<() => void> = [];

  private readonly vignetteEl: HTMLDivElement;
  private readonly speedlinesEl: HTMLDivElement;
  private speedlinesTurn = 0;
  private readonly rainEl: HTMLDivElement;
  private rainShift = 0;
  private readonly veils: Veils;

  private readonly timerBox: HTMLDivElement;
  private readonly timerLabel: HTMLDivElement;
  private readonly timerValue: HTMLDivElement;
  private readonly liveFareBox: HTMLDivElement;
  private readonly liveFareValue: HTMLDivElement;
  private readonly liveFareWeights: HTMLDivElement;
  private readonly liveFareSub: HTMLDivElement;
  private readonly numbersEl: HTMLDivElement;
  private lastNumbersHtml = '';
  private readonly timeFloatBox: HTMLDivElement;
  private readonly eventBanner: HTMLDivElement;

  private readonly scoreVal: HTMLSpanElement;
  private readonly walletVal: HTMLSpanElement;
  private readonly comboBadge: HTMLDivElement;
  private readonly draftProgressEl: HTMLDivElement;
  private readonly ownedPowersEl: HTMLDivElement;

  private readonly fareContainer: HTMLDivElement;
  private readonly speechEl: HTMLDivElement;
  private speechTimer = 0;

  private readonly countdownEl: HTMLDivElement;
  private readonly popupContainer: HTMLDivElement;
  private readonly pairBox: HTMLDivElement;
  private readonly stopBarEl: HTMLDivElement;
  private readonly bustBarEl: HTMLDivElement;
  private readonly bustFillEl: HTMLDivElement;
  private readonly ticketEl: HTMLDivElement;
  private readonly wantedPanel = new WantedPanel();

  private readonly controlsHintEl: HTMLDivElement;
  private readonly locationPillEl: HTMLDivElement;
  private readonly locationLandmarkEl: HTMLDivElement;
  private readonly locationStreetEl: HTMLDivElement;
  private lastLocKey = '';
  private lastControlScheme: 'keyboard' | 'gamepad' = 'keyboard';
  private lastDraftDone = '';
  private lastPowersHtml = '';
  private lastFareHtml = '';
  private legendHidden = false;
  private readonly topCenterRow: HTMLDivElement;
  private readonly speedoEl: HTMLDivElement;
  private lastLiveFareKey = '';
  private lastStopHtml = '';
  private lastScoreVal = -1;
  private lastWalletVal = -1;
  private lastCondVal = -1;
  /** Slots 1 to 3, once in the corner of the screen and once more on the touch buttons */
  private readonly abilityFaces: AbilityFace[][] = [[], [], []];
  private readonly speedNumEl: HTMLSpanElement;
  private readonly speedUnitEl: HTMLSpanElement;
  private readonly driftBadgeEl: HTMLSpanElement;
  private readonly blinkLeftEl: HTMLSpanElement;
  private readonly blinkRightEl: HTMLSpanElement;
  private readonly condWrapEl: HTMLDivElement;
  private readonly condTextEl: HTMLSpanElement;
  private readonly condBarEl: HTMLDivElement;

  private readonly mobileFsPromptEl: HTMLDivElement;
  private fsPromptDismissed = false;
  private fsPromptTimeout: number | null = null;
  private fullscreenState: FullscreenState = {
    isFullscreen: false,
    isSupported: false,
    isStandalone: false,
  };

  constructor(parent: HTMLElement, onToggleFullscreen?: () => void) {
    this.vignetteEl = document.createElement('div');
    this.vignetteEl.className = 'fx-vignette';
    this.speedlinesEl = document.createElement('div');
    this.speedlinesEl.className = 'fx-speedlines';
    this.rainEl = document.createElement('div');
    this.rainEl.className = 'fx-rain';
    parent.append(this.vignetteEl, this.speedlinesEl, this.rainEl);
    this.veils = new Veils(parent);

    this.root = document.createElement('div');
    this.root.className = 'hud-layer';
    parent.appendChild(this.root);

    // Top Center
    const topCenter = document.createElement('div');
    topCenter.className = 'hud-top-center';
    const topCenterRow = document.createElement('div');
    topCenterRow.className = 'hud-top-center-row';

    this.timerBox = document.createElement('div');
    this.timerBox.className = 'hud-timer-box';
    this.timerLabel = document.createElement('div');
    this.timerLabel.className = 'hud-timer-label';
    this.timerLabel.textContent = t('SHIFT TIME');
    this.timerValue = document.createElement('div');
    this.timerValue.className = 'hud-timer-value';
    this.timerValue.textContent = '90.0';
    this.timerBox.append(this.timerLabel, this.timerValue);

    this.liveFareBox = document.createElement('div');
    this.liveFareBox.className = 'hud-live-fare-box';
    this.liveFareBox.style.display = 'none';
    const liveFareLabel = document.createElement('div');
    liveFareLabel.className = 'hud-live-fare-label';
    this.label(liveFareLabel, msg('FARE CASH'));
    this.liveFareValue = document.createElement('div');
    this.liveFareValue.className = 'hud-live-fare-value';
    this.liveFareValue.textContent = '$0';
    this.liveFareWeights = document.createElement('div');
    this.liveFareWeights.className = 'hud-live-fare-weights';
    this.liveFareSub = document.createElement('div');
    this.liveFareSub.className = 'hud-live-fare-sub';
    this.liveFareBox.append(liveFareLabel, this.liveFareValue, this.liveFareWeights, this.liveFareSub);

    topCenterRow.append(this.timerBox, this.liveFareBox);

    this.timeFloatBox = document.createElement('div');
    this.timeFloatBox.className = 'hud-time-float-container';

    this.eventBanner = document.createElement('div');
    this.eventBanner.className = 'hud-banner hud-banner-event';
    this.eventBanner.style.display = 'none';

    this.topCenterRow = topCenterRow;
    this.numbersEl = document.createElement('div');
    this.numbersEl.className = 'hud-numbers';
    topCenter.append(topCenterRow, this.wantedPanel.el, this.numbersEl, this.eventBanner, this.timeFloatBox);
    this.root.appendChild(topCenter);

    // Top Right
    const topRight = document.createElement('div');
    topRight.className = 'hud-top-right';
    const scoreCard = document.createElement('div');
    scoreCard.className = 'hud-score-card';
    scoreCard.innerHTML = `
      <div class="hud-score-row"><span class="hud-score-label"></span><span class="hud-score-val" id="hud-score">$0</span></div>
      <div class="hud-score-row"><span class="hud-score-label"></span><span class="hud-wallet-val" id="hud-wallet">$0</span></div>
      <div class="hud-combo-badge" id="hud-combo" style="display:none"></div>
      <div class="hud-draft-progress" id="hud-draft-prog"></div>
    `;
    const [scoreLabel, walletLabel] = scoreCard.querySelectorAll<HTMLElement>('.hud-score-label');
    this.label(scoreLabel, msg('SCORE'));
    this.label(walletLabel, msg('WALLET'));
    this.scoreVal = scoreCard.querySelector('#hud-score')!;
    this.walletVal = scoreCard.querySelector('#hud-wallet')!;
    this.comboBadge = scoreCard.querySelector('#hud-combo')!;
    this.draftProgressEl = scoreCard.querySelector('#hud-draft-prog')!;
    this.ownedPowersEl = document.createElement('div');
    this.ownedPowersEl.className = 'hud-owned-powers';
    topRight.append(scoreCard, this.ownedPowersEl);
    this.root.appendChild(topRight);

    // Top Left (Fare Panel + Speech)
    const topLeft = document.createElement('div');
    topLeft.className = 'hud-top-left';
    this.fareContainer = document.createElement('div');
    this.fareContainer.addEventListener('click', (e) => {
      if ((e.target as HTMLElement).closest('.hud-legend-close')) this.legendHidden = true;
    });
    this.speechEl = document.createElement('div');
    this.speechEl.className = 'hud-speech-bubble';
    this.speechEl.style.display = 'none';
    topLeft.append(this.fareContainer, this.speechEl);
    this.root.appendChild(topLeft);

    // Center
    const center = document.createElement('div');
    center.className = 'hud-center';
    this.countdownEl = document.createElement('div');
    this.countdownEl.className = 'hud-countdown';
    this.countdownEl.style.display = 'none';
    this.popupContainer = document.createElement('div');
    this.stopBarEl = document.createElement('div');
    this.stopBarEl.className = 'hud-stop-bar';
    this.stopBarEl.style.display = 'none';
    this.bustBarEl = document.createElement('div');
    this.bustBarEl.className = 'hud-stop-bar hud-bust-bar';
    this.bustBarEl.hidden = true;
    this.bustBarEl.innerHTML = '<div></div><div class="hud-bar-track"><div class="hud-bar-fill"></div></div>';
    this.bustFillEl = this.bustBarEl.querySelector('.hud-bar-fill')!;
    this.label(this.bustBarEl.querySelector('div')!, msg('🚔 THEY HAVE YOU — DRIVE!'));
    this.ticketEl = document.createElement('div');
    this.ticketEl.className = 'hud-ticket';
    this.ticketEl.hidden = true;
    center.append(this.countdownEl, this.popupContainer, this.stopBarEl, this.bustBarEl, this.ticketEl);
    this.pairBox = document.createElement('div');
    this.pairBox.className = 'hud-pairs';
    this.root.append(center);
    topCenter.append(this.pairBox);

    // Bottom Left
    const bottomLeft = document.createElement('div');
    bottomLeft.className = 'hud-bottom-left';
    const minimapCol = document.createElement('div');
    minimapCol.className = 'hud-minimap-col';

    this.locationPillEl = document.createElement('div');
    this.locationPillEl.className = 'hud-location-pill';
    this.locationPillEl.style.display = 'none';
    this.locationLandmarkEl = document.createElement('div');
    this.locationLandmarkEl.className = 'hud-location-landmark';
    this.locationStreetEl = document.createElement('div');
    this.locationStreetEl.className = 'hud-location-street';
    this.locationPillEl.append(this.locationLandmarkEl, this.locationStreetEl);

    this.minimap = new Minimap();
    minimapCol.append(this.locationPillEl, this.minimap.canvas);

    this.controlsHintEl = document.createElement('div');
    this.controlsHintEl.className = 'hud-controls-hint';
    this.labels.push(() => (this.controlsHintEl.innerHTML = controlsHint(this.lastControlScheme)));
    bottomLeft.append(minimapCol, this.controlsHintEl);
    this.root.appendChild(bottomLeft);

    // Bottom Right
    const bottomRight = document.createElement('div');
    bottomRight.className = 'hud-bottom-right';
    const abilitiesRow = document.createElement('div');
    abilitiesRow.className = 'hud-abilities-row';
    const slots = [0, 1, 2].map(() => {
      const slot = document.createElement('div');
      slot.className = 'hud-ability-slot';
      return slot;
    });
    abilitiesRow.append(...slots);
    this.showAbilitiesOn(slots);

    const speedo = document.createElement('div');
    speedo.className = 'hud-speedo-card';
    speedo.innerHTML = `
      <div class="hud-speedo-top">
        <div><span class="hud-speedo-num" id="hud-spd">0</span> <span class="hud-speedo-unit" id="hud-spd-unit">KM/H</span></div>
        <div class="hud-speedo-indicators">
          <span class="hud-drift-badge" id="hud-drift-badge"></span>
          <div class="hud-blinkers"><span id="blk-l">◀</span><span id="blk-r">▶</span></div>
        </div>
      </div>
      <div class="hud-cond-wrap" id="hud-cond-wrap">
        <div class="hud-cond-label"><span id="hud-cond-label"></span><span id="hud-cond-txt">100%</span></div>
        <div class="hud-bar-track"><div class="hud-bar-fill" id="hud-cond-bar" style="width:100%;background:#00e676"></div></div>
      </div>
    `;
    this.speedoEl = speedo;
    this.speedNumEl = speedo.querySelector('#hud-spd')!;
    this.speedUnitEl = speedo.querySelector('#hud-spd-unit')!;
    this.driftBadgeEl = speedo.querySelector('#hud-drift-badge')!;
    this.blinkLeftEl = speedo.querySelector('#blk-l')!;
    this.blinkRightEl = speedo.querySelector('#blk-r')!;
    this.condWrapEl = speedo.querySelector('#hud-cond-wrap')!;
    this.condTextEl = speedo.querySelector('#hud-cond-txt')!;
    this.condBarEl = speedo.querySelector('#hud-cond-bar')!;
    this.label(this.driftBadgeEl, msg('DRIFT'));
    this.label(speedo.querySelector<HTMLElement>('#hud-cond-label')!, msg('CAR CONDITION'));

    bottomRight.append(abilitiesRow, speedo);
    this.root.appendChild(bottomRight);

    // Mobile Fullscreen Available Prompt (matching PodMania)
    this.mobileFsPromptEl = document.createElement('div');
    this.mobileFsPromptEl.id = 'hud-mobile-fs-prompt';
    this.mobileFsPromptEl.className = 'mobile-fs-prompt hidden';
    this.mobileFsPromptEl.setAttribute('role', 'region');
    this.mobileFsPromptEl.innerHTML = `
      <button type="button" class="mobile-fs-prompt-btn" id="btn-hud-fs-prompt-enter">
        <span class="mobile-fs-prompt-icon" aria-hidden="true">⛶</span>
        <span class="mobile-fs-prompt-text">
          <strong></strong>
          <span></span>
        </span>
      </button>
      <button type="button" class="mobile-fs-prompt-dismiss" id="btn-hud-fs-prompt-dismiss">✕</button>
    `;
    const enterBtn = this.mobileFsPromptEl.querySelector<HTMLButtonElement>('#btn-hud-fs-prompt-enter');
    const dismissBtn = this.mobileFsPromptEl.querySelector<HTMLButtonElement>('#btn-hud-fs-prompt-dismiss');
    this.label(this.mobileFsPromptEl.querySelector<HTMLElement>('strong')!, msg('Fullscreen Available'));
    this.label(this.mobileFsPromptEl.querySelector<HTMLElement>('strong + span')!, msg('Tap for full-screen view'));
    this.labels.push(() => {
      this.mobileFsPromptEl.setAttribute('aria-label', t('Fullscreen option'));
      dismissBtn?.setAttribute('aria-label', t('Dismiss fullscreen prompt'));
      if (dismissBtn) dismissBtn.title = t('Dismiss');
    });
    enterBtn?.addEventListener('click', () => {
      this.hideMobileFullscreenPrompt();
      onToggleFullscreen?.();
    });
    dismissBtn?.addEventListener('click', () => {
      this.fsPromptDismissed = true;
      this.hideMobileFullscreenPrompt();
    });
    this.root.appendChild(this.mobileFsPromptEl);
    this.refreshLanguage();
  }

  private label(el: HTMLElement, source: string): void {
    this.labels.push(() => (el.textContent = t(source)));
  }

  /** Writes everything again that is only written when it changes. */
  refreshLanguage(): void {
    for (const write of this.labels) write();
    this.lastDraftDone = this.lastNumbersHtml = this.lastPowersHtml = this.lastFareHtml = this.lastLocKey = '';
    for (const face of this.abilityFaces.flat()) face.refresh();
  }

  private get isTouchMode(): boolean {
    return document.body.classList.contains('touch-mode');
  }

  private isMobileDevice(): boolean {
    if (typeof document === 'undefined' || typeof window === 'undefined') {
      return false;
    }
    return (
      document.body.classList.contains('touch-mode') ||
      (typeof window.matchMedia === 'function' &&
        window.matchMedia('(hover: none) and (pointer: coarse)').matches)
    );
  }

  setFullscreenState(state: FullscreenState): void {
    this.fullscreenState = state;
    if (state.isFullscreen || !state.isSupported || state.isStandalone) {
      this.hideMobileFullscreenPrompt();
    }
  }

  showMobileFullscreenPromptIfNeeded(): void {
    if (
      !this.fullscreenState.isSupported ||
      this.fullscreenState.isFullscreen ||
      this.fullscreenState.isStandalone ||
      this.fsPromptDismissed ||
      !this.isMobileDevice()
    ) {
      this.hideMobileFullscreenPrompt();
      return;
    }

    this.mobileFsPromptEl.classList.remove('hidden');
    if (this.fsPromptTimeout !== null) {
      window.clearTimeout(this.fsPromptTimeout);
    }
    this.fsPromptTimeout = window.setTimeout(() => {
      this.hideMobileFullscreenPrompt();
    }, 7500);
  }

  hideMobileFullscreenPrompt(): void {
    if (this.fsPromptTimeout !== null) {
      window.clearTimeout(this.fsPromptTimeout);
      this.fsPromptTimeout = null;
    }
    this.mobileFsPromptEl.classList.add('hidden');
  }

  /** Puts the pictures of the abilities on these elements as well. */
  showAbilitiesOn(hosts: readonly HTMLElement[], keys = 'QEF'): void {
    hosts.forEach((host, slot) => this.abilityFaces[slot].push(new AbilityFace(host, keys[slot] ?? '')));
  }

  /** The legend is back at the start of every shift. */
  showLegend(): void {
    this.legendHidden = false;
  }

  setVisible(visible: boolean): void {
    // The touch controls need the bottom of the screen, so speed and condition go under the clock
    if (this.isTouchMode && this.speedoEl.parentElement !== this.topCenterRow.parentElement) {
      this.topCenterRow.after(this.speedoEl);
    }
    this.root.classList.toggle('visible', visible);
    if (!visible) {
      this.veils.update(null);
      this.hideMobileFullscreenPrompt();
    }
  }

  setVignette(on: boolean): void {
    this.vignetteEl.classList.toggle('on', on);
  }

  showTimeFloat(seconds: number): void {
    if (Math.abs(seconds) < 0.2) return;
    const el = document.createElement('div');
    el.className = 'hud-time-float';
    el.style.color = seconds >= 0 ? '#00e676' : '#ff3d57';
    el.textContent = `${seconds >= 0 ? '+' : ''}${seconds.toFixed(1)}s`;
    this.timeFloatBox.appendChild(el);
    setTimeout(() => el.remove(), 1250);
  }

  showPopup(text: string, color = '#ffcc00', big = false): void {
    const el = document.createElement('div');
    el.className = `hud-popup-item${big ? ' big' : ''}`;
    el.style.color = color;
    el.textContent = text;
    this.popupContainer.appendChild(el);
    if (this.popupContainer.children.length > 5) {
      this.popupContainer.firstChild?.remove();
    }
    setTimeout(() => el.remove(), 1450);
  }

  /** The ticket after the police have stopped the taxi, until it is taken away again with `null`. */
  showTicket(ticket: TicketInfo | null): void {
    this.ticketEl.hidden = !ticket;
    this.ticketEl.classList.toggle('unpaid', ticket?.paid === false);
    this.ticketEl.innerHTML = ticket ? ticketHtml(ticket) : '';
    if (ticket) this.popupContainer.replaceChildren();
  }

  /** Two or more powers that do something together, big and with a line of explanation the first time. */
  showPair(pair: PowerPair, isNew: boolean): void {
    if (this.pairBox.childElementCount > 0) {
      // One after the other, so that the road stays in view
      setTimeout(() => this.showPair(pair, isNew), 400);
      return;
    }
    const el = document.createElement('div');
    el.className = `hud-pair${isNew ? ' new' : ''}`;
    const pictures = pair.powers.map((id) => powerPicture(defaultPowerRegistry.get(id)!)).join('');
    el.innerHTML =
      `<div class="hud-pair-pictures">${pictures}</div><div>` +
      (isNew ? '<div class="hud-pair-label">' + t('📓 NEW IN YOUR NOTEBOOK') + '</div>' : '') +
      `<div class="hud-pair-name">${t(pair.name)}</div>${isNew ? `<div class="hud-pair-text">${t(pair.text)}</div>` : ''}</div>`;
    this.pairBox.appendChild(el);
    setTimeout(() => el.remove(), isNew ? 5200 : 2200);
  }

  showSpeech(text: string): void {
    // Touch screens are too small for it
    if (this.isTouchMode) return;
    this.speechEl.textContent = `"${text}"`;
    this.speechEl.style.display = 'block';
    this.speechTimer = 3.2;
  }

  update(data: HUDUpdateData, dt: number): void {
    const { shift, powerManager, settings } = data;

    // Speedlines & Rain overlays
    const rushing = data.boosting || data.speedMs > 38;
    this.speedlinesEl.classList.toggle('on', rushing);
    if (rushing) {
      this.speedlinesTurn = (this.speedlinesTurn + dt / SPEEDLINES_PERIOD) % 1;
      this.speedlinesEl.style.transform = `rotate(${(this.speedlinesTurn * SPEEDLINES_ANGLE).toFixed(2)}deg) scale(1.1)`;
    }
    const raining = data.activeEvent?.kind === 'rain';
    this.rainEl.classList.toggle('on', raining);
    if (raining) {
      this.rainShift = (this.rainShift + dt / RAIN_PERIOD) % 1;
      this.rainEl.style.transform = `translateX(${(-this.rainShift * RAIN_WIDTH).toFixed(2)}px)`;
    }
    this.veils.update(powerManager);

    // Timer
    const rem = shift.timer.remaining;
    this.timerValue.textContent = rem.toFixed(1);
    this.timerBox.classList.toggle('low', !data.inBreakMode && rem <= BALANCE.lowTimeWarningSeconds);
    const snoozing = powerManager.getSlot('snooze_button')?.isActive === true;
    this.timerBox.classList.toggle('frozen', data.inBreakMode || snoozing);
    this.timerLabel.textContent = data.inBreakMode
      ? t('FROZEN (BREAK)')
      : snoozing
        ? t('😴 SNOOZING…')
        : t('TIER {tier} • SHIFT TIME', { tier: shift.tier });

    // Banners
    if (data.activeEvent) {
      this.eventBanner.textContent = `${t(EVENT_BANNERS[data.activeEvent.kind])} • ${Math.ceil(data.activeEvent.remaining)}s`;
      this.eventBanner.style.display = 'block';
    } else {
      this.eventBanner.style.display = 'none';
    }

    // Score & Wallet & Combo & Draft Dots
    if (shift.score !== this.lastScoreVal) {
      this.lastScoreVal = shift.score;
      this.scoreVal.textContent = `$${shift.score.toLocaleString()}`;
    }
    if (shift.wallet.balance !== this.lastWalletVal) {
      this.lastWalletVal = shift.wallet.balance;
      this.walletVal.textContent = `$${shift.wallet.balance.toLocaleString()}`;
    }
    if (shift.deliveryComboMult > 1.01) {
      this.comboBadge.style.display = 'inline-block';
      this.comboBadge.textContent = t('DELIVERY COMBO ×{mult}', { mult: shift.deliveryComboMult.toFixed(2) });
    } else if (shift.style.comboCount > 1) {
      this.comboBadge.style.display = 'inline-block';
      this.comboBadge.textContent = t('STYLE COMBO ×{mult}', { mult: shift.style.comboMult.toFixed(1) });
    } else {
      this.comboBadge.style.display = 'none';
    }

    const draft = draftProgress(shift.deliveries);
    const draftKey = `${draft.done}/${draft.of}`;
    if (draftKey !== this.lastDraftDone) {
      this.lastDraftDone = draftKey;
      let dotsHtml = '';
      for (let i = 0; i < draft.of; i++) {
        dotsHtml += `<span class="draft-dot${i < draft.done ? ' filled' : ''}"></span>`;
      }
      this.draftProgressEl.innerHTML = `${dotsHtml} <span>${t('next power')}</span>`;
    }

    // The numbers that the powers on the taxi talk about
    const numbersHtml = NUMBERS.filter(({ id }) => numberShows(powerManager, id))
      .map(({ id, name, icon, color, text }) => {
        const value = Math.floor(powerManager.getCounter(id));
        const state = value === 0 ? ' none' : value >= numberMax(powerManager, id) ? ' full' : '';
        return `<span class="hud-number${state}" style="--build:${color}" title="${t(name)}: ${t(text)}">${icon}<b>${value}</b><small>${t(name)}</small></span>`;
      })
      .join('');
    if (numbersHtml !== this.lastNumbersHtml) this.numbersEl.innerHTML = this.lastNumbersHtml = numbersHtml;

    // Owned powers: picture, stacks, and the counter of those that count something
    const owned = powerManager.getOwnedList();
    const powersHtml = owned
      .map(({ def, stacks }) => {
        const badge = def.badge?.(powerManager.getCounter(def.id));
        return (
          `<span class="hud-power-chip rarity-${def.rarity}" title="${t(def.name)}">${powerPicture(def)}` +
          `${stacks > 1 ? `<i class="stacks">×${stacks}</i>` : ''}${badge ? `<i class="badge">${badge}</i>` : ''}</span>`
        );
      })
      .join('');
    if (powersHtml !== this.lastPowersHtml) {
      this.lastPowersHtml = powersHtml;
      this.ownedPowersEl.innerHTML = powersHtml;
      this.ownedPowersEl.classList.toggle('many', owned.length > 14);
    }

    // Fare panel(s)
    this.renderFarePanels(shift.activeFares, data, powerManager);

    // Speech timeout
    if (this.speechTimer > 0) {
      this.speechTimer -= dt;
      if (this.speechTimer <= 0) this.speechEl.style.display = 'none';
    }

    // Countdown
    if (data.countdownText) {
      this.countdownEl.style.display = 'block';
      this.countdownEl.textContent = data.countdownText;
    } else {
      this.countdownEl.style.display = 'none';
    }

    // Police: fine and search, and how close they are to stopping the taxi for good
    const { police } = data;
    this.wantedPanel.update(police, shift.wallet.balance, settings.speedUnits === 'mph');
    this.bustBarEl.hidden = police.bust < 0.04;
    if (!this.bustBarEl.hidden) this.bustFillEl.style.width = `${Math.min(100, Math.round(police.bust * 100))}%`;

    // Stop progress bar (pickup / dropoff / garage)
    if (data.stopProgress > 0.01) {
      this.stopBarEl.style.display = 'block';
      const pct = Math.min(100, Math.round(data.stopProgress * 100));
      const stopHtml = `<div>${data.stopLabel}</div><div class="hud-bar-track" style="margin-top:4px"><div class="hud-bar-fill" style="width:${pct}%;background:#00e676"></div></div>`;
      if (stopHtml !== this.lastStopHtml) {
        this.lastStopHtml = stopHtml;
        this.stopBarEl.innerHTML = stopHtml;
      }
    } else {
      this.stopBarEl.style.display = 'none';
    }

    // Speedo
    const speedDisplay =
      settings.speedUnits === 'mph'
        ? Math.round(data.speedMs * 2.23694)
        : Math.round(data.speedMs * 3.6);
    this.speedNumEl.textContent = String(speedDisplay);
    this.speedUnitEl.textContent = settings.speedUnits === 'mph' ? 'MPH' : 'KM/H';

    this.driftBadgeEl.classList.toggle('active', data.driftMode);
    this.blinkLeftEl.classList.toggle('lit', data.blinker === 'left' && data.blinkerLit);
    this.blinkRightEl.classList.toggle('lit', data.blinker === 'right' && data.blinkerLit);

    // Car condition
    const cond = Math.round(shift.condition.condition);
    if (cond !== this.lastCondVal) {
      this.lastCondVal = cond;
      this.condTextEl.textContent = `${cond}%`;
      this.condBarEl.style.width = `${cond}%`;
      this.condBarEl.style.background =
        cond < 30 ? '#ff3d57' : cond < 60 ? '#ffab00' : '#00e676';
      this.condWrapEl.classList.toggle('critical', cond < 30);
    }

    // Active ability slots
    const cooldownMult = powerManager.stats.get('ability.cooldownMult');
    this.abilityFaces.forEach((faces, slot) => {
      for (const face of faces) face.update(powerManager.activeSlots[slot], cooldownMult);
    });

    // Controls hint
    this.controlsHintEl.style.display = settings.showControls ? 'block' : 'none';
    const scheme = data.controlScheme ?? 'keyboard';
    if (scheme !== this.lastControlScheme) {
      this.lastControlScheme = scheme;
      this.controlsHintEl.innerHTML = controlsHint(scheme);
    }

    // Street & Landmark indicator
    const loc = getLocationLabel(data.map, data.playerX, data.playerZ, data.playerYaw);
    const locKey = `${loc.landmark ?? ''}|${loc.street ?? ''}`;
    if (locKey !== this.lastLocKey) {
      this.lastLocKey = locKey;
      if (!loc.landmark && !loc.street) {
        this.locationPillEl.style.display = 'none';
      } else {
        this.locationPillEl.style.display = 'flex';
        if (loc.landmark) {
          this.locationLandmarkEl.textContent = `📍 ${loc.landmark}`;
          this.locationLandmarkEl.style.display = 'block';
        } else {
          this.locationLandmarkEl.style.display = 'none';
        }
        if (loc.street) {
          this.locationStreetEl.textContent = loc.street;
          this.locationStreetEl.style.display = 'block';
        } else {
          this.locationStreetEl.style.display = 'none';
        }
      }
    }

    // Minimap
    this.minimap.render({
      map: data.map,
      playerX: data.playerX,
      playerZ: data.playerZ,
      playerYaw: data.playerYaw,
      routeWaypoints: data.routeWaypoints,
      waitingPassengers: data.waitingPassengers,
      destinations: shift.activeFares.map((f) => ({ x: f.destinationX, z: f.destinationZ })),
      inBreakMode: data.inBreakMode,
      police,
      patrolsEverywhere: powerManager.getStacks('police_scanner') > 0,
      // The Fine Print brings it back half of the time
      hiddenByCurse: powerManager.isCurseActive('lone_wolf') && (powerManager.bite === 1 || shift.timer.elapsed % 12 < 6),
    });
  }

  private renderFarePanels(
    fares: ActiveFare[],
    data: HUDUpdateData,
    pm: PowerManager
  ): void {
    let html: string;
    const touch = this.isTouchMode;
    let liveFareKey = 'hidden';

    if (fares.length === 0) {
      const close = `<button type="button" class="hud-legend-close touch-only" aria-label="${t('Hide for this shift')}">✕</button>`;
      html = this.legendHidden
        ? ''
        : data.inBreakMode
          ? `<div class="hud-fare-card">${close}<div class="hud-fare-dest">${t('🔧 GARAGE BREAK')}</div><div class="hud-fare-sub">${
              touch
                ? t('Follow the cyan GPS route to any Raxi Garage, or tap 🛒 to resume shift.')
                : t('Follow the cyan GPS route to any Raxi Garage, or press B to resume shift.')
            }</div></div>`
          : `<div class="hud-fare-card">${close}<div class="hud-fare-dest">${t('🚖 LOOKING FOR FARE')}</div><div class="hud-fare-sub">${t(
              'Stop in a colored ring: 🟢 Short • 🟡 Med • 🔴 Long'
            )}<br/>${
              touch
                ? t('Tap 🛒 anytime (empty cab) for Garage Break.')
                : t('Press <b>B</b> anytime (empty cab) for Garage Break.')
            }</div></div>`;
    } else {
      let totalLiveCash = 0;
      let totalLiveTime = 0;
      const previews = fares.map((fare, idx) => {
        const preview = evaluateFareRewards({
          fare,
          tier: data.shift.tier,
          deliveriesCompleted: data.shift.deliveries,
          deliveryComboMult: data.shift.deliveryComboMult,
          powers: pm,
          sense: data.sense,
          others: fares.length - 1 - idx,
          deliveryOrderOffset: idx,
        });
        totalLiveCash += preview.rewards.cash;
        totalLiveTime += preview.rewards.deliveryTimeBonus;
        return { fare, preview };
      });

      if (!data.inBreakMode) {
        const cashStr = `$${totalLiveCash.toLocaleString()}`;
        const subStr =
          previews.length > 1
            ? t('{count} FARES • +{seconds}s', { count: previews.length, seconds: totalLiveTime.toFixed(1) })
            : `${previews[0].preview.midasTriple ? '👑 ×3 • ' : ''}${t('GRADE {grade} • +{seconds}s', {
                grade: previews[0].preview.ratings.grade,
                seconds: totalLiveTime.toFixed(1),
              })}`;
        // Touch screens have no room for the fare card, only for what this ride is judged by
        const weightsHtml = touch ? rideWeights(previews.map(({ preview }) => preview.ratings.weights)) : '';
        liveFareKey = `${cashStr}|${weightsHtml}|${subStr}`;
        if (liveFareKey !== this.lastLiveFareKey) {
          this.liveFareBox.style.display = 'flex';
          this.liveFareValue.textContent = cashStr;
          this.liveFareWeights.innerHTML = weightsHtml;
          this.liveFareSub.textContent = subStr;
        }
      }

      html = touch ? '' : previews
        .map(({ fare, preview }) => {
          const { ratings, rewards } = preview;
          const dist = Math.round(Math.hypot(fare.destinationX - data.playerX, fare.destinationZ - data.playerZ));
          const pat = Math.round(getFarePatienceFraction(fare) * 100);
          const w = fare.passenger.weights;
          const isGrandma = fare.passenger.id === 'grandma';

          const rulesHtml = isGrandma
            ? `<div class="hud-rules-checklist">
              <span class="${data.rulesChecklist.redLights === 0 ? 'rule-ok' : 'rule-fail'}">🚦 ${t('Lights')} ${data.rulesChecklist.redLights === 0 ? '✓' : `✗${data.rulesChecklist.redLights}`}</span>
              <span class="${fare.accidents === 0 ? 'rule-ok' : 'rule-fail'}">🛡️ ${t('Safe')} ${fare.accidents === 0 ? '✓' : `✗${fare.accidents}`}</span>
            </div>`
            : '';

          return `
          <div class="hud-fare-card">
            <div class="hud-fare-header">
              <div class="hud-fare-emoji">${fare.passenger.emoji}</div>
              <div style="min-width:0;flex:1">
                <div class="hud-fare-dest">${fare.destinationName} (${dist} m)</div>
                <div class="hud-fare-sub">${t(fare.passenger.name)} • ${t(fare.passenger.tagline)}</div>
              </div>
              <div class="hud-fare-payout">$${rewards.cash.toLocaleString()}</div>
            </div>
            <div class="hud-bar-row">
              <span>⚡ ${t('SPD')} ${Math.round(w.speed * 100)}%</span>
              <div class="hud-bar-track"><div class="hud-bar-fill" style="width:${Math.round(ratings.speedRating * 100)}%;background:#29b6f6"></div></div>
              <span>${Math.round(ratings.speedRating * 100)}%</span>
            </div>
            <div class="hud-bar-row">
              <span>🔥 ${t('STY')} ${Math.round(w.style * 100)}%</span>
              <div class="hud-bar-track"><div class="hud-bar-fill" style="width:${Math.round(ratings.styleRating * 100)}%;background:#ffab00"></div></div>
              <span>${Math.round(ratings.styleRating * 100)}%</span>
            </div>
            <div class="hud-bar-row">
              <span>🛡️ ${t('SAF')} ${Math.round(w.safety * 100)}%</span>
              <div class="hud-bar-track"><div class="hud-bar-fill" style="width:${Math.round(ratings.safetyRating * 100)}%;background:#00e676"></div></div>
              <span>${Math.round(ratings.safetyRating * 100)}%</span>
            </div>
            <div class="hud-bar-row">
              <span>⌛ ${t('PAT')}</span>
              <div class="hud-bar-track"><div class="hud-bar-fill" style="width:${pat}%;background:${pat < 25 ? '#ff3d57' : '#cfd8dc'}"></div></div>
              <span>${ratings.grade}</span>
            </div>
            ${rulesHtml}
          </div>
        `;
        })
        .join('');
    }

    this.liveFareBox.classList.toggle('leaving', fares.some(isFareRunningOut));
    if (liveFareKey === 'hidden' && this.lastLiveFareKey !== 'hidden') {
      this.liveFareBox.style.display = 'none';
    }
    this.lastLiveFareKey = liveFareKey;

    if (html !== this.lastFareHtml) {
      this.lastFareHtml = html;
      this.fareContainer.innerHTML = html;
    }
  }
}
