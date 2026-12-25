import { InputDevice, InputState } from './Actions';

interface StickNavState {
  up: boolean;
  down: boolean;
  left: boolean;
  right: boolean;
}

const EMPTY_STICK_NAV: StickNavState = {
  up: false,
  down: false,
  left: false,
  right: false,
};

/**
 * Controller-ready GamepadDevice (§4).
 * Polls standard W3C Gamepad API (Xbox 360 / One / Series X|S & compatible controllers);
 * returns empty state when no controller is connected.
 */
export class GamepadDevice implements InputDevice {
  private prevButtons: boolean[] = [];
  private prevStickNav: StickNavState = { ...EMPTY_STICK_NAV };
  private activePadIndex: number | null = null;
  private readonly stickDeadzone = 0.15;
  private readonly triggerDeadzone = 0.05;
  private readonly cameraDeadzone = 0.25;
  private readonly menuStickThreshold = 0.55;

  private readonly onGamepadDisconnected = (e: GamepadEvent) => {
    if (this.activePadIndex === e.gamepad.index) {
      this.activePadIndex = null;
      this.resetEdgeState();
    }
  };

  constructor() {
    if (typeof window !== 'undefined') {
      window.addEventListener('gamepaddisconnected', this.onGamepadDisconnected);
    }
  }

  private resetEdgeState(): void {
    this.prevButtons = [];
    this.prevStickNav = { ...EMPTY_STICK_NAV };
  }

  private applyStickDeadzone(v: number): number {
    const abs = Math.abs(v);
    if (abs < this.stickDeadzone) return 0;
    const norm = (abs - this.stickDeadzone) / (1 - this.stickDeadzone);
    return Math.sign(v) * norm * norm;
  }

  private applyTriggerDeadzone(v: number): number {
    const clamped = Math.max(0, Math.min(1, v));
    if (clamped < this.triggerDeadzone) return 0;
    return (clamped - this.triggerDeadzone) / (1 - this.triggerDeadzone);
  }

  private hasPadActivity(pad: Gamepad): boolean {
    for (let i = 0; i < pad.buttons.length; i++) {
      const b = pad.buttons[i];
      if (b && (b.pressed || b.value > 0.2)) return true;
    }
    for (let i = 0; i < Math.min(4, pad.axes.length); i++) {
      if (Math.abs(pad.axes[i] ?? 0) > 0.25) return true;
    }
    return false;
  }

  private selectPad(pads: (Gamepad | null)[]): Gamepad | null {
    let activePad: Gamepad | null = null;
    let firstStandard: Gamepad | null = null;
    let firstConnected: Gamepad | null = null;
    let activityPad: Gamepad | null = null;

    for (let i = 0; i < pads.length; i++) {
      const p = pads[i];
      if (!p || !p.connected) continue;
      if (!firstConnected) firstConnected = p;
      if (p.mapping === 'standard' && !firstStandard) firstStandard = p;
      if (p.index === this.activePadIndex) activePad = p;
      if (!activityPad && this.hasPadActivity(p)) activityPad = p;
    }

    // Switch to whichever pad currently has user input, otherwise keep active, else prefer standard mapping
    const chosen =
      (activityPad && activityPad.mapping === 'standard' ? activityPad : null) ??
      activePad ??
      activityPad ??
      firstStandard ??
      firstConnected;

    if (!chosen) {
      this.activePadIndex = null;
      return null;
    }

    if (this.activePadIndex !== chosen.index) {
      this.activePadIndex = chosen.index;
      this.resetEdgeState();
    }
    return chosen;
  }

  isConnected(): boolean {
    if (typeof navigator === 'undefined' || !navigator.getGamepads) return false;
    const pads = navigator.getGamepads();
    for (let i = 0; i < pads.length; i++) {
      if (pads[i]?.connected) return true;
    }
    return false;
  }

  poll(_dt: number): Partial<InputState> {
    if (typeof navigator === 'undefined' || !navigator.getGamepads) {
      return {};
    }
    const pads = Array.from(navigator.getGamepads());
    const pad = this.selectPad(pads);
    if (!pad) {
      this.resetEdgeState();
      return {};
    }

    const btn = (idx: number) => Boolean(pad.buttons[idx]?.pressed);
    const triggerVal = (idx: number) => {
      const b = pad.buttons[idx];
      if (!b) return 0;
      const raw = b.value > 0 ? b.value : b.pressed ? 1 : 0;
      return this.applyTriggerDeadzone(raw);
    };
    const edge = (idx: number) => btn(idx) && !this.prevButtons[idx];

    const lsX = pad.axes[0] ?? 0;
    const lsY = pad.axes[1] ?? 0;
    const rsX = pad.axes[2] ?? 0;

    const stickNav: StickNavState = {
      up: lsY < -this.menuStickThreshold,
      down: lsY > this.menuStickThreshold,
      left: lsX < -this.menuStickThreshold,
      right: lsX > this.menuStickThreshold,
    };

    const state: Partial<InputState> = {
      throttle: triggerVal(7), // RT
      brake: triggerVal(6), // LT
      steer: this.applyStickDeadzone(lsX), // Left Stick X
      handbrake: btn(0), // A
      boost: btn(1), // B
      ability1: edge(2) || edge(4), // X or LB
      ability2: edge(3), // Y
      ability3: edge(5), // RB
      horn: btn(10), // L3
      lookBack: btn(11), // R3
      cameraLeft: rsX < -this.cameraDeadzone, // Right Stick Left
      cameraRight: rsX > this.cameraDeadzone, // Right Stick Right
      indicatorLeft: edge(14), // D-pad Left
      indicatorRight: edge(15), // D-pad Right
      shopBreak: edge(12), // D-pad Up
      turnAround: edge(13), // D-pad Down (180° turn <10 km/h)
      resetCar: btn(8), // View / Back
      pause: edge(9), // Menu / Start
      uiUp: edge(12) || (stickNav.up && !this.prevStickNav.up),
      uiDown: edge(13) || (stickNav.down && !this.prevStickNav.down),
      uiLeft: edge(14) || (stickNav.left && !this.prevStickNav.left),
      uiRight: edge(15) || (stickNav.right && !this.prevStickNav.right),
      uiConfirm: edge(0), // A
      uiBack: edge(1), // B
    };

    this.prevButtons = pad.buttons.map((b) => Boolean(b?.pressed));
    this.prevStickNav = stickNav;
    return state;
  }

  rumble(durationMs: number, strong = 0.5, weak = 0.3): void {
    if (typeof navigator === 'undefined' || !navigator.getGamepads) return;
    const pads = Array.from(navigator.getGamepads());
    const ordered =
      this.activePadIndex !== null
        ? [pads.find((p) => p?.index === this.activePadIndex), ...pads]
        : pads;

    for (const pad of ordered) {
      if (!pad || !pad.connected) continue;
      const actuator = (
        pad as unknown as {
          vibrationActuator?: { playEffect?: (...args: unknown[]) => Promise<void> };
        }
      ).vibrationActuator;
      if (actuator?.playEffect) {
        actuator
          .playEffect('dual-rumble', {
            duration: durationMs,
            strongMagnitude: Math.min(1, Math.max(0, strong)),
            weakMagnitude: Math.min(1, Math.max(0, weak)),
          })
          .catch(() => {});
        break;
      }
    }
  }

  dispose(): void {
    if (typeof window !== 'undefined') {
      window.removeEventListener('gamepaddisconnected', this.onGamepadDisconnected);
    }
  }
}
