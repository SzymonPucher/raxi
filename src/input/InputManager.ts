import { InputDevice, InputState, createEmptyInputState } from './Actions';
import { AutoGas } from './AutoGas';
import { GamepadDevice } from './GamepadDevice';
import { KeyboardDevice } from './KeyboardDevice';
import { TouchDevice } from './TouchDevice';
import { KeyBindings } from './bindings';

export class InputManager {
  public readonly keyboard: KeyboardDevice;
  public readonly gamepad: GamepadDevice;
  public readonly touch: TouchDevice;
  public readonly autoGas = new AutoGas();
  /** Set by the game before each update (m/s) */
  public forwardSpeed = 0;
  /** Whether the last thing pressed was on a keyboard or gamepad, where the taxi never drives by itself */
  private otherDeviceInUse = false;
  private readonly devices: InputDevice[];
  private current: InputState = createEmptyInputState();
  public lastActiveDevice: 'keyboard' | 'gamepad' | 'touch' = 'keyboard';

  constructor(bindings?: KeyBindings) {
    this.keyboard = new KeyboardDevice(bindings);
    this.gamepad = new GamepadDevice();
    this.touch = new TouchDevice();
    this.devices = [this.keyboard, this.gamepad, this.touch];
  }

  private hasAnyInput(partial: Partial<InputState>): boolean {
    if (
      (partial.throttle !== undefined && Math.abs(partial.throttle) > 0.01) ||
      (partial.brake !== undefined && Math.abs(partial.brake) > 0.01) ||
      (partial.steer !== undefined && Math.abs(partial.steer) > 0.01)
    ) {
      return true;
    }
    return Boolean(
      partial.handbrake ||
        partial.boost ||
        partial.ability1 ||
        partial.ability2 ||
        partial.ability3 ||
        partial.horn ||
        partial.indicatorLeft ||
        partial.indicatorRight ||
        partial.shopBreak ||
        partial.lookBack ||
        partial.cameraLeft ||
        partial.cameraRight ||
        partial.resetCar ||
        partial.turnAround ||
        partial.pause ||
        partial.uiUp ||
        partial.uiDown ||
        partial.uiLeft ||
        partial.uiRight ||
        partial.uiConfirm ||
        partial.uiBack ||
        partial.slot1 ||
        partial.slot2 ||
        partial.slot3 ||
        partial.slot4 ||
        partial.slot5
    );
  }

  update(dt: number): InputState {
    const merged = createEmptyInputState();
    for (const dev of this.devices) {
      const partial = dev.poll(dt);
      if (this.hasAnyInput(partial)) {
        if (dev === this.gamepad) this.lastActiveDevice = 'gamepad';
        else if (dev === this.touch) this.lastActiveDevice = 'touch';
        else if (dev === this.keyboard) this.lastActiveDevice = 'keyboard';
        this.otherDeviceInUse = dev !== this.touch;
      }
      if (partial.throttle !== undefined && Math.abs(partial.throttle) > Math.abs(merged.throttle)) {
        merged.throttle = partial.throttle;
      }
      if (partial.brake !== undefined && Math.abs(partial.brake) > Math.abs(merged.brake)) {
        merged.brake = partial.brake;
      }
      if (partial.steer !== undefined && Math.abs(partial.steer) > Math.abs(merged.steer)) {
        merged.steer = partial.steer;
      }
      merged.handbrake = merged.handbrake || Boolean(partial.handbrake);
      merged.boost = merged.boost || Boolean(partial.boost);
      merged.ability1 = merged.ability1 || Boolean(partial.ability1);
      merged.ability2 = merged.ability2 || Boolean(partial.ability2);
      merged.ability3 = merged.ability3 || Boolean(partial.ability3);
      merged.horn = merged.horn || Boolean(partial.horn);
      merged.indicatorLeft = merged.indicatorLeft || Boolean(partial.indicatorLeft);
      merged.indicatorRight = merged.indicatorRight || Boolean(partial.indicatorRight);
      merged.shopBreak = merged.shopBreak || Boolean(partial.shopBreak);
      merged.lookBack = merged.lookBack || Boolean(partial.lookBack);
      merged.cameraLeft = merged.cameraLeft || Boolean(partial.cameraLeft);
      merged.cameraRight = merged.cameraRight || Boolean(partial.cameraRight);
      merged.resetCar = merged.resetCar || Boolean(partial.resetCar);
      merged.turnAround = merged.turnAround || Boolean(partial.turnAround);
      merged.pause = merged.pause || Boolean(partial.pause);
      merged.uiUp = merged.uiUp || Boolean(partial.uiUp);
      merged.uiDown = merged.uiDown || Boolean(partial.uiDown);
      merged.uiLeft = merged.uiLeft || Boolean(partial.uiLeft);
      merged.uiRight = merged.uiRight || Boolean(partial.uiRight);
      merged.uiConfirm = merged.uiConfirm || Boolean(partial.uiConfirm);
      merged.uiBack = merged.uiBack || Boolean(partial.uiBack);
      merged.slot1 = merged.slot1 || Boolean(partial.slot1);
      merged.slot2 = merged.slot2 || Boolean(partial.slot2);
      merged.slot3 = merged.slot3 || Boolean(partial.slot3);
      merged.slot4 = merged.slot4 || Boolean(partial.slot4);
      merged.slot5 = merged.slot5 || Boolean(partial.slot5);
    }
    if (
      this.autoGas.update(merged.throttle, merged.brake, this.forwardSpeed) &&
      this.touch.inUse &&
      !this.otherDeviceInUse
    ) {
      merged.throttle = 1;
    }
    this.current = merged;
    return merged;
  }

  get state(): InputState {
    return this.current;
  }

  dispose(): void {
    for (const dev of this.devices) {
      dev.dispose?.();
    }
  }
}
