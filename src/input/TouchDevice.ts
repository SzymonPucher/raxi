import { FullscreenState } from '../core/FullscreenManager';
import { InputDevice, InputState } from './Actions';

type HeldAction =
  | 'throttle'
  | 'brake'
  | 'handbrake'
  | 'boost'
  | 'ability1'
  | 'ability2'
  | 'horn'
  | 'resetCar';

type EdgeAction = 'indicatorLeft' | 'indicatorRight' | 'shopBreak' | 'pause';

const STEER_DEADZONE = 0.06;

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
  /** The buttons of the two abilities, for the HUD to draw on */
  public readonly abilityButtons: readonly HTMLElement[] = [];
  private onToggleFullscreen: (() => void) | null = null;

  private readonly activePointers = new Map<number, HeldAction>();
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

    // Top-right/center compact utility row (Blinkers, Horn, Shop Break, Reset, Pause, Fullscreen)
    const topBar = document.createElement('div');
    topBar.className = 'touch-util-row';
    const fullscreenBtn = document.createElement('button');
    fullscreenBtn.type = 'button';
    fullscreenBtn.id = 'btn-hud-fullscreen';
    fullscreenBtn.className = 'touch-btn touch-btn-sm touch-btn-fs hidden';
    fullscreenBtn.textContent = '⛶';
    fullscreenBtn.title = 'Enter Fullscreen';
    fullscreenBtn.setAttribute('aria-pressed', 'false');
    fullscreenBtn.addEventListener('click', (e) => {
      e.preventDefault();
      e.stopPropagation();
      this.onToggleFullscreen?.();
    });
    topBar.append(
      this.makeEdgeBtn('◀', 'indicatorLeft', 'touch-btn-sm'),
      this.makeEdgeBtn('▶', 'indicatorRight', 'touch-btn-sm'),
      this.makeHeldBtn('📣', 'horn', 'touch-btn-sm'),
      this.makeEdgeBtn('🛒', 'shopBreak', 'touch-btn-sm'),
      this.makeHeldBtn('↺', 'resetCar', 'touch-btn-sm'),
      this.makeEdgeBtn('⏸', 'pause', 'touch-btn-sm'),
      fullscreenBtn
    );

    // Bottom-left: compact self-centering racing-wheel steering slider
    const steerZone = document.createElement('div');
    steerZone.className = 'touch-steer-zone';
    steerZone.setAttribute('role', 'slider');
    steerZone.setAttribute('aria-label', 'Steering wheel');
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

    // Bottom-right: Pedals + Drift + Nitro + Powers (Q/E)
    const rightCluster = document.createElement('div');
    rightCluster.className = 'touch-right-cluster';

    const powerRow = document.createElement('div');
    powerRow.className = 'touch-power-row';
    this.abilityButtons = [
      this.makeHeldBtn('Q', 'ability1', 'touch-btn-power'),
      this.makeHeldBtn('E', 'ability2', 'touch-btn-power'),
    ];
    powerRow.append(
      ...this.abilityButtons,
      this.makeHeldBtn('⚡', 'boost', 'touch-btn-nitro'),
      this.makeHeldBtn('DRIFT', 'handbrake', 'touch-btn-drift')
    );

    const pedalRow = document.createElement('div');
    pedalRow.className = 'touch-pedal-row';
    pedalRow.append(
      this.makeHeldBtn('BRAKE', 'brake', 'touch-btn-brake'),
      this.makeHeldBtn('GAS', 'throttle', 'touch-btn-gas')
    );

    rightCluster.append(powerRow, pedalRow);
    root.append(topBar, steerZone, rightCluster);
    document.body.appendChild(root);

    this.root = root;
    this.steerZone = steerZone;
    this.steerTrack = steerTrack;
    this.steerFill = steerFill;
    this.steerThumb = steerThumb;
    this.fullscreenBtn = fullscreenBtn;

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
    this.fullscreenBtn.title = state.isFullscreen ? 'Exit Fullscreen' : 'Enter Fullscreen';
  }

  setVisible(visible: boolean): void {
    this.hudVisible = visible;
    if (!visible) {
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
    this.root.style.display = this.hasTouch && this.hudVisible ? 'block' : 'none';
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

  private makeHeldBtn(label: string, action: HeldAction, cls: string): HTMLDivElement {
    const btn = document.createElement('div');
    btn.className = `touch-btn ${cls}`;
    btn.textContent = label;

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

  private makeEdgeBtn(label: string, action: EdgeAction, cls: string): HTMLDivElement {
    const btn = document.createElement('div');
    btn.className = `touch-btn ${cls}`;
    btn.textContent = label;

    btn.addEventListener('pointerdown', (e) => {
      e.preventDefault();
      this.hasTouch = true;
      this.queuedEdges[action] = true;
      btn.classList.add('active');
      setTimeout(() => btn.classList.remove('active'), 140);
    });

    return btn;
  }

  poll(): Partial<InputState> {
    let throttle = 0;
    let brake = 0;
    let handbrake = false;
    let boost = false;
    let ability1 = false;
    let ability2 = false;
    let horn = false;
    let resetCar = false;

    for (const action of this.activePointers.values()) {
      if (action === 'throttle') throttle = 1;
      else if (action === 'brake') brake = 1;
      else if (action === 'handbrake') handbrake = true;
      else if (action === 'boost') boost = true;
      else if (action === 'ability1') ability1 = true;
      else if (action === 'ability2') ability2 = true;
      else if (action === 'horn') horn = true;
      else if (action === 'resetCar') resetCar = true;
    }

    const indicatorLeft = this.queuedEdges.indicatorLeft;
    const indicatorRight = this.queuedEdges.indicatorRight;
    const shopBreak = this.queuedEdges.shopBreak;
    const pause = this.queuedEdges.pause;

    this.queuedEdges.indicatorLeft = false;
    this.queuedEdges.indicatorRight = false;
    this.queuedEdges.shopBreak = false;
    this.queuedEdges.pause = false;

    return {
      throttle,
      brake,
      steer: this.steerValue,
      handbrake,
      boost,
      ability1,
      ability2,
      horn,
      resetCar,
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
