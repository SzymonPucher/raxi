import { afterEach, describe, expect, it, vi } from 'vitest';
import { FullscreenManager } from '../src/core/FullscreenManager';
import { DEFAULT_SETTINGS } from '../src/save/Storage';
import { buildSettingsPanelHtml } from '../src/ui/screens/Screens';

describe('FullscreenManager', () => {
  const originalDocument = globalThis.document;

  afterEach(() => {
    if (originalDocument === undefined) {
      delete (globalThis as { document?: Document }).document;
    } else {
      Object.defineProperty(globalThis, 'document', {
        value: originalDocument,
        configurable: true,
        writable: true,
      });
    }
  });

  it('handles environments without document safely', () => {
    delete (globalThis as { document?: Document }).document;
    const manager = new FullscreenManager();
    expect(manager.isSupported()).toBe(false);
    expect(manager.isFullscreen()).toBe(false);
    expect(() => manager.toggle()).not.toThrow();
    manager.dispose();
  });

  it('enters, exits, toggles fullscreen, and notifies onChange with didExit', () => {
    const listeners = new Map<string, Set<() => void>>();
    let fsElement: object | null = null;

    const requestFullscreen = vi.fn(() => {
      fsElement = docEl;
      for (const fn of listeners.get('fullscreenchange') ?? []) fn();
      return Promise.resolve();
    });
    const exitFullscreen = vi.fn(() => {
      fsElement = null;
      for (const fn of listeners.get('fullscreenchange') ?? []) fn();
      return Promise.resolve();
    });

    const docEl = { requestFullscreen };
    const mockDoc = {
      fullscreenEnabled: true,
      get fullscreenElement() {
        return fsElement;
      },
      documentElement: docEl,
      exitFullscreen,
      hidden: false,
      addEventListener: (event: string, fn: () => void) => {
        if (!listeners.has(event)) listeners.set(event, new Set());
        listeners.get(event)!.add(fn);
      },
      removeEventListener: (event: string, fn: () => void) => {
        listeners.get(event)?.delete(fn);
      },
    };

    Object.defineProperty(globalThis, 'document', {
      value: mockDoc,
      configurable: true,
      writable: true,
    });

    const onChange = vi.fn();
    const manager = new FullscreenManager({ onChange });

    expect(manager.isSupported()).toBe(true);
    expect(manager.isFullscreen()).toBe(false);

    manager.toggle();
    expect(requestFullscreen).toHaveBeenCalledWith({ navigationUI: 'hide' });
    expect(manager.isFullscreen()).toBe(true);
    expect(onChange).toHaveBeenLastCalledWith(true, false);

    manager.toggle();
    expect(exitFullscreen).toHaveBeenCalledTimes(1);
    expect(manager.isFullscreen()).toBe(false);
    expect(onChange).toHaveBeenLastCalledWith(false, true);

    manager.dispose();
    expect(listeners.get('fullscreenchange')?.size ?? 0).toBe(0);
  });
});

describe('Settings fullscreen button HTML', () => {
  const lockedAuth = {
    status: 'signed_out' as const,
    email: null,
    name: null,
    expiresAt: null,
    configured: false,
    error: null,
  };

  it('hides fullscreen row when fullscreen is unsupported', () => {
    const html = buildSettingsPanelHtml(DEFAULT_SETTINGS, lockedAuth, {
      isFullscreen: false,
      isSupported: false,
      isStandalone: false,
    });
    expect(html).toContain('class="settings-row hidden" id="s-fullscreen-row"');
    expect(html).toContain('id="btn-menu-fullscreen"');
  });

  it('renders FULLSCREEN and EXIT FULLSCREEN states when supported', () => {
    const inactiveHtml = buildSettingsPanelHtml(DEFAULT_SETTINGS, lockedAuth, {
      isFullscreen: false,
      isSupported: true,
      isStandalone: false,
    });
    expect(inactiveHtml).toContain('class="settings-row" id="s-fullscreen-row"');
    expect(inactiveHtml).toContain('aria-pressed="false"');
    expect(inactiveHtml).toContain('>FULLSCREEN</button>');

    const activeHtml = buildSettingsPanelHtml(DEFAULT_SETTINGS, lockedAuth, {
      isFullscreen: true,
      isSupported: true,
      isStandalone: false,
    });
    expect(activeHtml).toContain('aria-pressed="true"');
    expect(activeHtml).toContain('>EXIT FULLSCREEN</button>');
  });
});
