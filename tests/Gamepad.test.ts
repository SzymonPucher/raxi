import { afterEach, describe, expect, it, vi } from 'vitest';
import { GamepadDevice } from '../src/input/GamepadDevice';
import { InputManager } from '../src/input/InputManager';

function makeButton(pressed = false, value?: number): GamepadButton {
  return {
    pressed,
    touched: pressed,
    value: value ?? (pressed ? 1 : 0),
  };
}

function makeXboxPad(overrides?: {
  index?: number;
  connected?: boolean;
  mapping?: GamepadMappingType;
  axes?: number[];
  buttons?: Partial<Record<number, { pressed?: boolean; value?: number }>>;
  playEffect?: ReturnType<typeof vi.fn>;
}): Gamepad {
  const buttons: GamepadButton[] = Array.from({ length: 17 }, () => makeButton(false, 0));
  if (overrides?.buttons) {
    for (const [k, v] of Object.entries(overrides.buttons)) {
      if (v) {
        buttons[Number(k)] = makeButton(Boolean(v.pressed), v.value);
      }
    }
  }
  const pad = {
    id: 'Xbox Wireless Controller (STANDARD GAMEPAD Vendor: 045e Product: 0b13)',
    index: overrides?.index ?? 0,
    connected: overrides?.connected ?? true,
    mapping: overrides?.mapping ?? 'standard',
    timestamp: performance.now(),
    axes: overrides?.axes ?? [0, 0, 0, 0],
    buttons,
    hapticActuators: [],
    vibrationActuator: overrides?.playEffect
      ? { playEffect: overrides.playEffect }
      : undefined,
  };
  return pad as unknown as Gamepad;
}

describe('Xbox GamepadDevice', () => {
  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it('returns empty state when navigator.getGamepads is unavailable or no pad is connected', () => {
    const dev = new GamepadDevice();
    expect(dev.poll(1 / 60)).toEqual({});
    expect(dev.isConnected()).toBe(false);

    vi.stubGlobal('navigator', { getGamepads: () => [null, null] });
    expect(dev.poll(1 / 60)).toEqual({});
    expect(dev.isConnected()).toBe(false);
    dev.dispose();
  });

  it('maps Xbox triggers, sticks, face buttons, bumpers, and D-pad accurately', () => {
    const pad = makeXboxPad({
      axes: [0.8, 0, -0.7, 0], // Left Stick right, Right Stick left
      buttons: {
        7: { pressed: true, value: 0.525 }, // RT throttle
        6: { pressed: false, value: 0.02 }, // LT within 0.05 trigger deadzone -> 0
        0: { pressed: true }, // A -> handbrake + uiConfirm
        1: { pressed: true }, // B -> boost + uiBack
        2: { pressed: true }, // X -> ability1
        5: { pressed: true }, // RB -> ability2
        10: { pressed: true }, // L3 -> horn
        11: { pressed: true }, // R3 -> lookBack
        12: { pressed: true }, // D-pad Up -> shopBreak
        13: { pressed: true }, // D-pad Down -> turnAround
        14: { pressed: true }, // D-pad Left -> indicatorLeft
        8: { pressed: true }, // View -> resetCar
        9: { pressed: true }, // Menu -> pause
      },
    });
    vi.stubGlobal('navigator', { getGamepads: () => [pad] });

    const dev = new GamepadDevice();
    const s = dev.poll(1 / 60);

    expect(dev.isConnected()).toBe(true);
    expect(s.throttle).toBeCloseTo((0.525 - 0.05) / 0.95, 4);
    expect(s.brake).toBe(0);
    expect(s.steer).toBeGreaterThan(0.5);
    expect(s.handbrake).toBe(true);
    expect(s.boost).toBe(true);
    expect(s.ability1).toBe(true);
    expect(s.ability2).toBe(true);
    expect(s.horn).toBe(true);
    expect(s.lookBack).toBe(true);
    expect(s.cameraLeft).toBe(true);
    expect(s.cameraRight).toBe(false);
    expect(s.shopBreak).toBe(true);
    expect(s.turnAround).toBe(true);
    expect(s.indicatorLeft).toBe(true);
    expect(s.indicatorRight).toBe(false);
    expect(s.resetCar).toBe(true);
    expect(s.pause).toBe(true);
    expect(s.uiConfirm).toBe(true);
    expect(s.uiBack).toBe(true);

    // Second poll while buttons remain held: edge-triggered actions must clear
    const s2 = dev.poll(1 / 60);
    expect(s2.handbrake).toBe(true);
    expect(s2.boost).toBe(true);
    expect(s2.resetCar).toBe(true);
    expect(s2.ability1).toBe(false);
    expect(s2.ability2).toBe(false);
    expect(s2.shopBreak).toBe(false);
    expect(s2.turnAround).toBe(false);
    expect(s2.indicatorLeft).toBe(false);
    expect(s2.pause).toBe(false);
    expect(s2.uiConfirm).toBe(false);
    expect(s2.uiBack).toBe(false);
    dev.dispose();
  });

  it('supports edge-triggered Left Stick menu navigation without repeating while held', () => {
    let axes = [0, -0.8, 0, 0];
    vi.stubGlobal('navigator', {
      getGamepads: () => [makeXboxPad({ axes })],
    });

    const dev = new GamepadDevice();
    const s1 = dev.poll(1 / 60);
    expect(s1.uiUp).toBe(true);
    expect(s1.uiDown).toBe(false);

    const s2 = dev.poll(1 / 60);
    expect(s2.uiUp).toBe(false);

    // Release stick to center, then push right
    axes = [0, 0, 0, 0];
    dev.poll(1 / 60);
    axes = [0.9, 0, 0, 0];
    const s3 = dev.poll(1 / 60);
    expect(s3.uiRight).toBe(true);
    dev.dispose();
  });

  it('selects active Xbox pad when another idle device is at index 0 and rumbles active pad', () => {
    const rumble0 = vi.fn().mockResolvedValue(undefined);
    const rumble1 = vi.fn().mockResolvedValue(undefined);
    const idleNonStandard = makeXboxPad({
      index: 0,
      mapping: '' as GamepadMappingType,
      playEffect: rumble0,
    });
    const activeXbox = makeXboxPad({
      index: 1,
      mapping: 'standard',
      buttons: { 7: { pressed: true, value: 1 } },
      playEffect: rumble1,
    });

    vi.stubGlobal('navigator', {
      getGamepads: () => [idleNonStandard, activeXbox],
    });

    const dev = new GamepadDevice();
    const s = dev.poll(1 / 60);
    expect(s.throttle).toBe(1);

    dev.rumble(200, 1.5, -0.2);
    expect(rumble0).not.toHaveBeenCalled();
    expect(rumble1).toHaveBeenCalledWith('dual-rumble', {
      duration: 200,
      strongMagnitude: 1,
      weakMagnitude: 0,
    });
    dev.dispose();
  });

  it('updates InputManager.lastActiveDevice to gamepad when Xbox input is received', () => {
    vi.stubGlobal('navigator', {
      getGamepads: () => [
        makeXboxPad({
          buttons: { 7: { pressed: true, value: 0.8 } },
        }),
      ],
    });

    const mgr = new InputManager();
    expect(mgr.lastActiveDevice).toBe('keyboard');
    const state = mgr.update(1 / 60);
    expect(state.throttle).toBeGreaterThan(0.7);
    expect(mgr.lastActiveDevice).toBe('gamepad');
    mgr.dispose();
  });
});
