import { msg, t } from '../i18n';
import { FullscreenState } from '../core/FullscreenManager';
import { InputDevice, InputState } from './Actions';
import { PadCircle, PadZone, ThumbPress, padZoneAt } from './ThumbPad';

type HeldAction = 'resetCar';

type EdgeAction = 'indicatorLeft' | 'indicatorRight' | 'shopBreak' | 'pause';

/** Share of the way to full lock around the center where the taxi goes straight: about 10 px each way */
const STEER_DEADZONE = 0.16;
/** How far beside a button of the thumb pad a touch still counts (px) */
const PAD_MARGIN = 20;
/** The brake becomes the reverse gear below the first speed, and the brake again above the second (m/s) */
const REVERSE_BELOW = 1.2;
const BRAKE_ABOVE = 2;

/**
 * Maps a pointer X coordinate along the touch steering slider track into [-1, 1]
 * (-1 = full left, 0 = straight center, +1 = full right) with a smooth center deadzone.
 */
export function computeTouchSteerFromSlider(
  clientX: number,
  trackLeft: number,
  trackWidth: number,
  thumbWidth = 36
): number {
  const usableWidth = Math.max(1, trackWidth - thumbWidth);
  const centerX = trackLeft + trackWidth * 0.5;
  const raw = Math.max(-1, Math.min(1, (clientX - centerX) / (usableWidth * 0.5)));
  const abs = Math.abs(raw);
  if (abs <= STEER_DEADZONE) {
    return 0;
  }
  const scaled = (abs - STEER_DEADZONE) / (1 - STEER_DEADZONE);
  return Math.sign(raw) * Math.min(1, scaled);
}

/**
 * Bends the slider's response so that small corrections near the center stay small. Full lock is
 * always reached. `sensitivity` runs from 0.5 (calm) over 1 to 1.5 (straight line).
 */
export function shapeTouchSteer(steer: number, sensitivity: number): number {
  return Math.sign(steer) * Math.abs(steer) ** (2.2 - 0.8 * sensitivity);
}

/**
 * Multi-touch mobile driving controls overlay implementing `InputDevice`.
 * Activates automatically on touch-capable devices and stays hidden during menus/pause.
 */
export class TouchDevice implements InputDevice {
  private readonly root: HTMLDivElement | null = null;
  private readonly steerZone: HTMLDivElement | null = null;
  private readonly steerTrack: HTMLDivElement | null = null;
  private readonly steerFill: HTMLDivElement | null = null;
  private readonly steerThumb: HTMLDivElement | null = null;
  private readonly fullscreenBtn: HTMLButtonElement | null = null;
  private readonly moreMenu: HTMLDivElement | null = null;
  private readonly padButtons = new Map<PadZone, HTMLDivElement>();
  /** The buttons of the abilities, for the HUD to draw on */
  public readonly abilityButtons: readonly HTMLElement[] = [];
  private onToggleFullscreen: (() => void) | null = null;

  private readonly activePointers = new Map<number, HeldAction>();
  private readonly thumbs = new Map<number, ThumbPress>();
  private readonly firedPowers: [boolean, boolean, boolean] = [false, false, false];
  private reverseLabel = false;
  /** Writes the words on the buttons in the current language */
  private readonly labels: Array<() => void> = [];
  public steerSensitivity = 1;
  public vibration = true;
  private steerPointerId: number | null = null;
  private steerValue = 0;

  private readonly queuedEdges: Record<EdgeAction, boolean> = {
    indicatorLeft: false,
    indicatorRight: false,
    shopBreak: false,
    pause: false,
  };

  private hasTouch = false;
  private hudVisible = false;

  constructor() {
    if (typeof document === 'undefined' || typeof window === 'undefined') {
      return;
    }

    this.hasTouch =
      'ontouchstart' in window || (navigator.maxTouchPoints ?? 0) > 0;
    document.body.classList.toggle('touch-mode', this.hasTouch);

    const root = document.createElement('div');
    root.className = 'touch-controls-layer';
    root.style.display = 'none';

    // Top-left: what a trip needs. Top-right: pause, and a menu with the rest
    const topBar = document.createElement('div');
    topBar.className = 'touch-util-row';
    const fullscreenBtn = document.createElement('button');
    fullscreenBtn.type = 'button';
    fullscreenBtn.id = 'btn-hud-fullscreen';
    fullscreenBtn.className = 'touch-btn touch-btn-menu touch-btn-fs hidden';
    this.label(() => (fullscreenBtn.textContent = t('⛶ FULLSCREEN')));
    this.label(() => this.setFullscreenTitle());
    fullscreenBtn.setAttribute('aria-pressed', 'false');
    fullscreenBtn.addEventListener('click', (e) => {
      e.preventDefault();
      e.stopPropagation();
      this.setMenuOpen(false);
      this.onToggleFullscreen?.();
    });
    topBar.append(this.makeEdgeBtn('🛒', msg('Shop break'), 'shopBreak'));

    const corner = document.createElement('div');
    corner.className = 'touch-corner';
    const moreBtn = this.makeBtn('⋯', msg('More'), 'touch-btn-sm');
    const moreMenu = document.createElement('div');
    moreMenu.className = 'touch-more-menu hidden';
    const blinkers = document.createElement('div');
    blinkers.className = 'touch-more-row';
    blinkers.append(
      this.makeEdgeBtn('◀', msg('Left blinker'), 'indicatorLeft'),
      this.makeEdgeBtn('▶', msg('Right blinker'), 'indicatorRight')
    );
    blinkers.addEventListener('pointerdown', () => this.setMenuOpen(false));
    moreMenu.append(
      blinkers,
      this.makeHeldBtn(msg('↺ HOLD TO RESET'), msg('Hold to reset the car'), 'resetCar', 'touch-btn-menu touch-btn-reset'),
      fullscreenBtn
    );
    moreBtn.addEventListener('pointerdown', (e) => {
      e.preventDefault();
      this.setMenuOpen(moreMenu.classList.contains('hidden'));
    });
    corner.append(this.makeEdgeBtn('⏸', msg('Pause'), 'pause'), moreBtn, moreMenu);

    // Bottom-left: compact self-centering racing-wheel steering slider
    const steerZone = document.createElement('div');
    steerZone.className = 'touch-steer-zone';
    steerZone.setAttribute('role', 'slider');
    this.label(() => steerZone.setAttribute('aria-label', t('Steering wheel')));
    steerZone.setAttribute('aria-valuemin', '-1');
    steerZone.setAttribute('aria-valuemax', '1');
    steerZone.setAttribute('aria-valuenow', '0');

    const steerTrack = document.createElement('div');
    steerTrack.className = 'touch-steer-track';

    const centerMark = document.createElement('div');
    centerMark.className = 'touch-steer-center-mark';

    const steerFill = document.createElement('div');
    steerFill.className = 'touch-steer-fill';

    const steerThumb = document.createElement('div');
    steerThumb.className = 'touch-steer-thumb';
    steerThumb.innerHTML = '<span class="touch-steer-grip" aria-hidden="true"></span>';

    steerTrack.append(centerMark, steerFill, steerThumb);
    steerZone.appendChild(steerTrack);

    this.bindSteerZone(steerZone, steerTrack, steerFill, steerThumb);

    // Bottom-right: gas in the corner, the other buttons around it (see ThumbPad.ts)
    const pad = document.createElement('div');
    pad.className = 'touch-pad';
    const padButton = (zone: PadZone, label: string, title: string, cls: string): HTMLDivElement => {
      const btn = this.makeBtn(label, title, cls);
      this.padButtons.set(zone, btn);
      pad.appendChild(btn);
      return btn;
    };
    padButton('gas', msg('GAS'), msg('Gas'), 'touch-btn-gas');
    padButton('brake', msg('BRAKE'), msg('Brake and reverse'), 'touch-btn-brake');
    padButton('drift', msg('DRIFT'), msg('Drift'), 'touch-btn-drift');
    padButton('horn', '📣', msg('Horn'), 'touch-btn-horn');
    this.abilityButtons = [
      padButton('power1', '', msg('Power 1'), 'touch-btn-power touch-btn-power1'),
      padButton('power2', '', msg('Power 2'), 'touch-btn-power touch-btn-power2'),
      padButton('power3', '', msg('Power 3'), 'touch-btn-power touch-btn-power3'),
    ];
    this.bindPad(pad);

    root.append(topBar, corner, steerZone, pad);
    document.body.appendChild(root);

    this.root = root;
    this.steerZone = steerZone;
    this.steerTrack = steerTrack;
    this.steerFill = steerFill;
    this.steerThumb = steerThumb;
    this.fullscreenBtn = fullscreenBtn;
    this.moreMenu = moreMenu;

    window.addEventListener('touchstart', this.onFirstTouch, { passive: true });
    this.syncVisibility();
  }

  private onFirstTouch = (): void => {
    if (!this.hasTouch) {
      this.hasTouch = true;
      if (typeof document !== 'undefined') {
        document.body.classList.add('touch-mode');
      }
      this.syncVisibility();
    }
  };

  setFullscreenHandler(handler: () => void): void {
    this.onToggleFullscreen = handler;
  }

  setFullscreenState(state: FullscreenState): void {
    if (!this.fullscreenBtn) return;
    this.fullscreenBtn.classList.toggle('hidden', !state.isSupported);
    this.fullscreenBtn.setAttribute('aria-pressed', state.isFullscreen ? 'true' : 'false');
    this.fullscreenBtn.classList.toggle('active-fs', state.isFullscreen);
    this.fullscreenBtn.classList.toggle(
      'fs-available',
      !state.isFullscreen && state.isSupported && !state.isStandalone
    );
    this.setFullscreenTitle();
  }

  private setFullscreenTitle(): void {
    const btn = this.fullscreenBtn;
    if (btn) btn.title = btn.classList.contains('active-fs') ? t('Exit Fullscreen') : t('Enter Fullscreen');
  }

  private label(write: () => void): void {
    write();
    this.labels.push(write);
  }

  refreshLanguage(): void {
    for (const write of this.labels) write();
    this.labelBrake();
  }

  /** Tells the brake button whether it brakes or reverses. */
  setForwardSpeed(speed: number): void {
    const reverse = speed <= (this.reverseLabel ? BRAKE_ABOVE : REVERSE_BELOW);
    if (reverse === this.reverseLabel) return;
    this.reverseLabel = reverse;
    this.labelBrake();
  }

  private labelBrake(): void {
    const btn = this.padButtons.get('brake');
    if (btn) btn.textContent = this.reverseLabel ? 'R' : t('BRAKE');
  }

  /** A short buzz, on phones that can, while the touch controls are in use. */
  buzz(pattern: number | number[]): void {
    if (!this.vibration || !this.inUse) return;
    if (typeof navigator !== 'undefined') navigator.vibrate?.(pattern);
  }

  /** Whether the controls are on the screen of a device with touch. */
  get inUse(): boolean {
    return this.hasTouch && this.hudVisible;
  }

  private setMenuOpen(open: boolean): void {
    this.moreMenu?.classList.toggle('hidden', !open);
  }

  setVisible(visible: boolean): void {
    this.hudVisible = visible;
    if (!visible) {
      this.setMenuOpen(false);
      this.thumbs.clear();
      this.firedPowers.fill(false);
      this.syncPadButtons();
      this.root?.querySelectorAll('.touch-btn.active').forEach((btn) => btn.classList.remove('active'));
      this.activePointers.clear();
      this.steerPointerId = null;
      this.steerValue = 0;
      this.steerZone?.classList.remove('dragging');
      this.updateSteerSliderVisual(0);
    }
    this.syncVisibility();
  }

  private syncVisibility(): void {
    if (!this.root) return;
    this.root.style.display = this.inUse ? 'block' : 'none';
  }

  private updateSteerSliderVisual(steer: number): void {
    if (!this.steerThumb || !this.steerFill || !this.steerZone) return;
    const clamped = Math.max(-1, Math.min(1, steer));
    const trackW = this.steerTrack?.clientWidth || 156;
    const thumbW = this.steerThumb.offsetWidth || 36;
    const maxOffset = Math.max(0, (trackW - thumbW) * 0.5);
    const offsetPx = clamped * maxOffset;
    const tiltDeg = clamped * 26;

    this.steerThumb.style.transform = `translate(calc(-50% + ${offsetPx.toFixed(1)}px), -50%) rotate(${tiltDeg.toFixed(1)}deg)`;
    this.steerThumb.classList.toggle('active', Math.abs(clamped) > 0.01);

    const fillPct = Math.abs(clamped) * 50;
    this.steerFill.style.width = `${fillPct.toFixed(1)}%`;
    if (clamped < 0) {
      this.steerFill.style.left = `${(50 - fillPct).toFixed(1)}%`;
    } else {
      this.steerFill.style.left = '50%';
    }
    this.steerZone.setAttribute('aria-valuenow', clamped.toFixed(2));
  }

  private bindSteerZone(
    zone: HTMLDivElement,
    track: HTMLDivElement,
    _fill: HTMLDivElement,
    thumb: HTMLDivElement
  ): void {
    const updateSteer = (clientX: number) => {
      const rect = track.getBoundingClientRect();
      const thumbW = thumb.offsetWidth || 36;
      this.steerValue = computeTouchSteerFromSlider(clientX, rect.left, rect.width, thumbW);
      this.updateSteerSliderVisual(this.steerValue);
    };

    zone.addEventListener('pointerdown', (e) => {
      e.preventDefault();
      this.hasTouch = true;
      this.steerPointerId = e.pointerId;
      zone.setPointerCapture(e.pointerId);
      zone.classList.add('dragging');
      updateSteer(e.clientX);
    });

    zone.addEventListener('pointermove', (e) => {
      if (e.pointerId !== this.steerPointerId) return;
      e.preventDefault();
      updateSteer(e.clientX);
    });

    const release = (e: PointerEvent) => {
      if (e.pointerId !== this.steerPointerId) return;
      this.steerPointerId = null;
      this.steerValue = 0;
      zone.classList.remove('dragging');
      this.updateSteerSliderVisual(0);
    };

    zone.addEventListener('pointerup', release);
    zone.addEventListener('pointercancel', release);
    zone.addEventListener('lostpointercapture', release);
  }

  /** The pad as a whole takes the touches, because a thumb slides from button to button. */
  private bindPad(pad: HTMLDivElement): void {
    let circles: PadCircle[] = [];
    const measure = (): PadCircle[] => {
      const found: PadCircle[] = [];
      const box = pad.getBoundingClientRect();
      for (const [zone, btn] of this.padButtons) {
        // Offsets, unlike getBoundingClientRect(), ignore that a pressed button shrinks. Hidden: width 0
        if (btn.offsetWidth === 0) continue;
        const radius = btn.offsetWidth / 2;
        found.push({ zone, x: box.left + btn.offsetLeft + radius, y: box.top + btn.offsetTop + radius, radius });
      }
      return found;
    };

    pad.addEventListener('pointerdown', (e) => {
      e.preventDefault();
      this.hasTouch = true;
      circles = measure();
      const zone = padZoneAt(e.clientX, e.clientY, circles, PAD_MARGIN);
      if (!zone) return;
      pad.setPointerCapture(e.pointerId);
      this.thumbs.set(
        e.pointerId,
        new ThumbPress(e.clientX, e.clientY, zone, (slot) => (this.firedPowers[slot] = true))
      );
      this.syncPadButtons();
    });

    pad.addEventListener('pointermove', (e) => {
      const thumb = this.thumbs.get(e.pointerId);
      if (!thumb) return;
      e.preventDefault();
      thumb.moveTo(e.clientX, e.clientY, circles);
      this.syncPadButtons();
    });

    const release = (e: PointerEvent) => {
      if (this.thumbs.delete(e.pointerId)) this.syncPadButtons();
    };
    pad.addEventListener('pointerup', release);
    pad.addEventListener('pointercancel', release);
    pad.addEventListener('lostpointercapture', release);
  }

  private get held(): { gas: boolean; brake: boolean; drift: boolean; horn: boolean } {
    const thumbs = [...this.thumbs.values()];
    return {
      gas: thumbs.some((t) => t.pedal === 'gas'),
      brake: thumbs.some((t) => t.pedal === 'brake'),
      drift: thumbs.some((t) => t.drift),
      horn: thumbs.some((t) => t.horn),
    };
  }

  private syncPadButtons(): void {
    const held = this.held;
    for (const zone of ['gas', 'brake', 'drift', 'horn'] as const) {
      this.padButtons.get(zone)?.classList.toggle('active', held[zone]);
    }
  }

  private makeBtn(label: string, title: string, cls: string): HTMLDivElement {
    const btn = document.createElement('div');
    btn.className = `touch-btn ${cls}`;
    btn.setAttribute('role', 'button');
    this.label(() => {
      if (label) btn.textContent = t(label); // The faces of the abilities draw themselves
      btn.setAttribute('aria-label', t(title));
    });
    return btn;
  }

  private makeHeldBtn(label: string, title: string, action: HeldAction, cls: string): HTMLDivElement {
    const btn = this.makeBtn(label, title, cls);

    btn.addEventListener('pointerdown', (e) => {
      e.preventDefault();
      this.hasTouch = true;
      btn.setPointerCapture(e.pointerId);
      this.activePointers.set(e.pointerId, action);
      btn.classList.add('active');
    });

    const release = (e: PointerEvent) => {
      if (this.activePointers.delete(e.pointerId)) {
        btn.classList.remove('active');
      }
    };

    btn.addEventListener('pointerup', release);
    btn.addEventListener('pointercancel', release);
    return btn;
  }

  private makeEdgeBtn(label: string, title: string, action: EdgeAction): HTMLDivElement {
    const btn = this.makeBtn(label, title, 'touch-btn-sm');

    btn.addEventListener('pointerdown', (e) => {
      e.preventDefault();
      this.hasTouch = true;
      this.queuedEdges[action] = true;
      btn.classList.add('active');
      setTimeout(() => btn.classList.remove('active'), 140);
    });

    return btn;
  }

  poll(dt: number): Partial<InputState> {
    if (this.thumbs.size > 0) {
      for (const thumb of this.thumbs.values()) thumb.tick(dt);
      this.syncPadButtons();
    }
    const held = this.held;
    const [ability1, ability2, ability3] = this.firedPowers;
    this.firedPowers.fill(false);

    const indicatorLeft = this.queuedEdges.indicatorLeft;
    const indicatorRight = this.queuedEdges.indicatorRight;
    const shopBreak = this.queuedEdges.shopBreak;
    const pause = this.queuedEdges.pause;

    this.queuedEdges.indicatorLeft = false;
    this.queuedEdges.indicatorRight = false;
    this.queuedEdges.shopBreak = false;
    this.queuedEdges.pause = false;

    return {
      throttle: held.gas && !held.brake ? 1 : 0,
      brake: held.brake ? 1 : 0,
      steer: shapeTouchSteer(this.steerValue, this.steerSensitivity),
      handbrake: held.drift,
      ability1,
      ability2,
      ability3,
      horn: held.horn,
      resetCar: this.activePointers.size > 0,
      indicatorLeft,
      indicatorRight,
      shopBreak,
      pause,
    };
  }

  dispose(): void {
    if (typeof window !== 'undefined') {
      window.removeEventListener('touchstart', this.onFirstTouch);
    }
    this.root?.remove();
    void this.steerZone;
  }
}
