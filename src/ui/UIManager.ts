import { RestrictedAuthState } from '../auth/RestrictedAuth';
import { FullscreenState } from '../core/FullscreenManager';
import { CarCondition } from '../gameplay/CarCondition';
import { ShiftSummary } from '../gameplay/Shift';
import { Wallet } from '../gameplay/Wallet';
import { InputState } from '../input/Actions';
import { BuildId } from '../powers/builds';
import { DraftOffer } from '../powers/Draft';
import { PowerManager } from '../powers/PowerManager';
import { PowerDef } from '../powers/PowerTypes';
import { Language } from '../i18n';
import { GameSettings, HighScoreEntry, PersistentStats } from '../save/Storage';
import { Shop } from '../shop/Shop';
import { MapId } from '../world/MapRegistry';
import { HUD } from './hud/HUD';
import { HowToPlay } from './howto/HowToPlay';
import {
  ScreenCallbacks,
  markMapLoading,
  renderDraftScreen,
  renderHighScores,
  renderHowToOffer,
  renderMainMenu,
  renderNotebook,
  renderPauseMenu,
  renderSettings,
  renderShiftOver,
  renderShopScreen,
  updateScreenFullscreenButtons,
} from './screens/Screens';

export type ActiveScreen =
  | 'none'
  | 'main'
  | 'pause'
  | 'howToOffer'
  | 'howToPlay'
  | 'highScores'
  | 'notebook'
  | 'settings'
  | 'draft'
  | 'shop'
  | 'shiftOver';

/**
 * Coordinates HUD + full keyboard-navigable overlay screens (§11).
 */
export class UIManager {
  public readonly hud: HUD;
  public activeScreen: ActiveScreen = 'none';
  private readonly screenOverlay: HTMLDivElement;
  private howTo: HowToPlay | null = null;
  private focusables: HTMLElement[] = [];
  private focusIdx = 0;
  private fullscreenState: FullscreenState = {
    isFullscreen: false,
    isSupported: false,
    isStandalone: false,
  };

  constructor(
    root: HTMLElement,
    private readonly callbacks: ScreenCallbacks
  ) {
    this.hud = new HUD(root, () => this.callbacks.onToggleFullscreen());
    this.screenOverlay = document.createElement('div');
    this.screenOverlay.className = 'screen-overlay';
    this.screenOverlay.style.display = 'none';
    root.appendChild(this.screenOverlay);
  }

  setFullscreenState(state: FullscreenState): void {
    this.fullscreenState = state;
    this.hud.setFullscreenState(state);
    updateScreenFullscreenButtons(this.screenOverlay, state);
  }

  hideScreen(): void {
    this.activeScreen = 'none';
    this.screenOverlay.style.display = 'none';
    this.screenOverlay.classList.remove('menu-backdrop');
    this.screenOverlay.innerHTML = '';
    this.focusables = [];
    this.focusIdx = 0;
  }

  private mountScreen(name: ActiveScreen, focusables: HTMLElement[], initialFocusIdx = 0): void {
    this.activeScreen = name;
    this.screenOverlay.style.display = 'flex';
    this.screenOverlay.classList.toggle('menu-backdrop', name === 'main');
    this.focusables = focusables.filter((el) => {
      if ((el as HTMLButtonElement).disabled) return false;
      if (el.classList.contains('hidden')) return false;
      if (typeof window !== 'undefined' && typeof window.getComputedStyle === 'function') {
        if (window.getComputedStyle(el).display === 'none') return false;
      }
      return true;
    });
    this.focusIdx =
      this.focusables.length > 0
        ? Math.max(0, Math.min(this.focusables.length - 1, initialFocusIdx))
        : 0;
    // A new screen opens at its top. Only the menu is about its first button, which phones show further down
    this.applyFocusVisual(name === 'main');
  }

  showMainMenu(
    stats: PersistentStats,
    selectedMap: MapId,
    savedScore: number | null,
    focusMapId?: MapId,
    focusLanguage?: Language
  ): void {
    this.hud.setVisible(false);
    const focusables = renderMainMenu(
      this.screenOverlay,
      stats,
      selectedMap,
      savedScore,
      this.callbacks,
      this.fullscreenState
    );
    let initialIdx = focusables.findIndex((el) => el.dataset.act === (savedScore === null ? 'new' : 'continue'));
    if (focusMapId) {
      const cardIdx = focusables.findIndex((el) => el.dataset.mapId === focusMapId);
      if (cardIdx >= 0) initialIdx = cardIdx;
    }
    if (focusLanguage) initialIdx = focusables.findIndex((el) => el.dataset.lang === focusLanguage);
    this.mountScreen('main', focusables, initialIdx >= 0 ? initialIdx : 0);
  }

  setMapLoading(mapId: MapId, state: 'loading' | 'failed'): void {
    if (this.activeScreen === 'main') markMapLoading(this.screenOverlay, mapId, state);
  }

  showPause(): void {
    this.mountScreen(
      'pause',
      renderPauseMenu(this.screenOverlay, this.callbacks, this.fullscreenState)
    );
  }

  showHowToPlay(): void {
    this.howTo = new HowToPlay(this.screenOverlay, () => this.callbacks.onCloseSubscreen());
    this.mountScreen('howToPlay', []); // It has its own way around with keys and pad
  }

  showHowToOffer(): void {
    this.mountScreen('howToOffer', renderHowToOffer(this.screenOverlay, this.callbacks));
  }

  showHighScores(scores: readonly HighScoreEntry[]): void {
    this.mountScreen('highScores', renderHighScores(this.screenOverlay, scores, this.callbacks));
  }

  showNotebook(found: readonly string[], bests: Readonly<Partial<Record<BuildId, number>>>): void {
    this.mountScreen('notebook', renderNotebook(this.screenOverlay, found, bests, this.callbacks));
  }

  showSettings(settings: GameSettings, authState: RestrictedAuthState): void {
    this.mountScreen(
      'settings',
      renderSettings(this.screenOverlay, settings, authState, this.callbacks, this.fullscreenState)
    );
  }

  showDraft(
    offer: DraftOffer,
    powerManager: PowerManager,
    rerollsRemaining: number,
    pendingReplacePower: PowerDef | null
  ): void {
    this.hud.setVisible(false);
    this.mountScreen(
      'draft',
      renderDraftScreen(
        this.screenOverlay,
        offer,
        powerManager,
        rerollsRemaining,
        pendingReplacePower,
        this.callbacks
      )
    );
  }

  showShop(params: {
    garageName: string;
    shop: Shop;
    runSeed: number;
    deliveryCount: number;
    tier: number;
    wallet: Wallet;
    condition: CarCondition;
    powerManager: PowerManager;
    town: readonly BuildId[];
    buildBests: Readonly<Partial<Record<BuildId, number>>>;
    pendingReplaceOfferId: string | null;
    pendingReplacePower: PowerDef | null;
  }): void {
    this.hud.setVisible(false);
    this.mountScreen('shop', renderShopScreen(this.screenOverlay, params, this.callbacks));
  }

  showShiftOver(
    summary: ShiftSummary,
    isNewBest: boolean,
    highScores: readonly HighScoreEntry[],
    activeMapId: MapId
  ): void {
    this.hud.setVisible(false);
    this.mountScreen(
      'shiftOver',
      renderShiftOver(this.screenOverlay, summary, isNewBest, highScores, activeMapId, this.callbacks)
    );
  }

  /** Keyboard & Gamepad UI navigation via InputState `ui*` actions (§4, §11). */
  handleMenuInput(input: InputState): void {
    if (this.activeScreen === 'none') return;

    // Draft card hotkeys 1..5
    if (this.activeScreen === 'draft') {
      const cards = Array.from(this.screenOverlay.querySelectorAll<HTMLElement>('.power-card'));
      if (input.slot1 && cards[0]) { cards[0].click(); return; }
      if (input.slot2 && cards[1]) { cards[1].click(); return; }
      if (input.slot3 && cards[2]) { cards[2].click(); return; }
      if (input.slot4 && cards[3]) { cards[3].click(); return; }
      if (input.slot5 && cards[4]) { cards[4].click(); return; }
    }

    if (input.uiBack) {
      if (this.activeScreen === 'pause') this.callbacks.onResume();
      else if (this.activeScreen === 'notebook' || this.activeScreen === 'settings' || this.activeScreen === 'howToPlay' || this.activeScreen === 'highScores') {
        this.callbacks.onCloseSubscreen();
      } else if (this.activeScreen === 'howToOffer') {
        this.callbacks.onQuitToMenu();
      } else if (this.activeScreen === 'shop') {
        this.callbacks.onShopLeaveToBreak();
      }
      return;
    }

    if (this.activeScreen === 'howToPlay') {
      this.howTo?.handleInput(input);
      return;
    }

    if (this.focusables.length === 0) return;

    const focused = this.focusables[this.focusIdx];

    if (focused instanceof HTMLInputElement && focused.type === 'range') {
      if (input.uiLeft || input.uiRight) {
        const min = Number(focused.min || 0);
        const max = Number(focused.max || 100);
        const step = Number(focused.step || 5);
        const cur = Number(focused.value);
        const next = Math.max(min, Math.min(max, cur + (input.uiRight ? step : -step)));
        focused.value = String(next);
        focused.dispatchEvent(new Event('input', { bubbles: true }));
        return;
      }
    }

    if (focused instanceof HTMLSelectElement) {
      if (input.uiLeft || input.uiRight || input.uiConfirm) {
        const len = focused.options.length;
        if (len > 0) {
          const delta = input.uiLeft ? -1 : 1;
          focused.selectedIndex = (focused.selectedIndex + delta + len) % len;
          focused.dispatchEvent(new Event('change', { bubbles: true }));
        }
        return;
      }
    }

    if (input.uiDown || input.uiRight) {
      this.focusIdx = (this.focusIdx + 1) % this.focusables.length;
      this.applyFocusVisual();
    } else if (input.uiUp || input.uiLeft) {
      this.focusIdx = (this.focusIdx - 1 + this.focusables.length) % this.focusables.length;
      this.applyFocusVisual();
    } else if (input.uiConfirm) {
      focused?.click();
    }
  }

  private applyFocusVisual(scroll = true): void {
    this.focusables.forEach((el, idx) => {
      const isFocused = idx === this.focusIdx;
      el.classList.toggle('focused', isFocused);
      if (isFocused && scroll && typeof el.scrollIntoView === 'function') {
        el.scrollIntoView({ block: 'nearest' });
      }
    });
  }
}
