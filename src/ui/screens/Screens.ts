import { LANGUAGES, Language, getLanguage, t } from '../../i18n';
import garageOwnerUrl from '../../assets/garage-owner.svg';
import { RestrictedAuthState } from '../../auth/RestrictedAuth';
import { BALANCE } from '../../core/config/balance';
import { GRAPHICS_PRESETS } from '../../core/config/graphics';
import { FullscreenState } from '../../core/FullscreenManager';
import { ShiftSummary } from '../../gameplay/Shift';
import { BUILDS, BuildId, PAIRS } from '../../powers/builds';
import { DraftOffer } from '../../powers/Draft';
import { PowerManager } from '../../powers/PowerManager';
import { PowerDef } from '../../powers/PowerTypes';
import { GameSettings, HighScoreEntry, PersistentStats } from '../../save/Storage';
import { Shop } from '../../shop/Shop';
import { CarCondition } from '../../gameplay/CarCondition';
import { Wallet } from '../../gameplay/Wallet';
import { AVAILABLE_MAPS, MapId, getMapMeta } from '../../world/MapRegistry';
import { defaultPowerRegistry } from '../../powers/PowerRegistry';
import { powerPicture } from '../PowerPicture';
import { powerCardFace } from './PowerCard';

const MAP_ICONS: Record<MapId, string> = { mikolow: '⛪', czernica: '🌾' };

export function getMapIcon(mapId: MapId): string {
  return MAP_ICONS[mapId];
}

/** Shows on a map card that its town is being fetched, or that this failed. */
export function markMapLoading(container: HTMLElement, mapId: MapId, state: 'loading' | 'failed'): void {
  const card = container.querySelector<HTMLElement>(`.map-card[data-map-id="${mapId}"]`);
  const top = card?.querySelector('.map-card-top');
  if (!card || !top) return;
  top.querySelector('.map-card-badge')?.remove();
  const badge = document.createElement('span');
  badge.className = `map-card-badge ${state}`;
  badge.textContent = state === 'loading' ? t('LOADING…') : t('FAILED, TRY AGAIN');
  top.append(badge);
  card.setAttribute('aria-busy', String(state === 'loading'));
  const start = container.querySelector<HTMLButtonElement>('[data-act="new"]');
  if (start) start.disabled = state === 'loading';
}

export function buildSpecialPriceBannerHtml(shop: Shop): string {
  if (!shop.specialPriceActive) return '';
  const greeting = shop.getSpecialPriceGreeting();
  return `<div class="shop-special-banner">
        <img class="shop-special-portrait" src="${garageOwnerUrl}" alt="Uśmiechnięty znajomy właściciel garażu z długim nosem" />
        <div class="shop-special-body">
          <div class="shop-special-header">
            <span class="shop-special-name">Znajomy właściciel z długim nosem</span>
            <span class="shop-special-badge">+50% „PO ZNAJOMOŚCI”</span>
          </div>
          <div class="shop-special-quote">${greeting}</div>
        </div>
      </div>`;
}

export interface ScreenCallbacks {
  onNewShift(): void;
  onContinueShift(): void;
  onSelectMap(mapId: MapId): void;
  onResume(): void;
  onRestartShift(): void;
  onQuitToMenu(): void;
  onOpenSettings(from: 'main' | 'pause'): void;
  onOpenHowToPlay(from: 'main' | 'pause'): void;
  onSetLanguage(language: Language): void;
  onOpenHighScores(): void;
  onOpenNotebook(): void;
  onCloseSubscreen(): void;
  onToggleFullscreen(): void;
  onUpdateSettings(patch: Partial<GameSettings>): void;
  onMountRestrictedGoogleButton(container: HTMLElement): void;
  onRestrictedSignOut(): void;
  onPickDraftPower(powerId: string, replaceSlotIndex?: number): void;
  onRerollDraft(): void;
  onSkipDraft(): void;
  onBuyShopOffer(offerId: string, replaceSlotIndex?: number): void;
  onBuyRepair(pct: number): void;
  onBuyCleanse(powerId: string): void;
  onBuyShopReroll(): void;
  onShopLeaveToBreak(): void;
  onShopBackToWork(): void;
}

function powerPill(power: { id: string; name: string; icon: string }, stacks: number, note = ''): string {
  return `<span class="power-pill">${powerPicture(power)}${t(power.name)}${stacks > 1 ? ` ×${stacks}` : ''}${note}</span>`;
}

function slotButton(key: string, power: PowerDef | undefined): string {
  return `<button class="raxi-btn slot-swap">${power ? powerPicture(power) : ''}${t('Replace {key}: {power}', { key, power: t(power?.name ?? 'Empty') })}</button>`;
}

const ABILITY_KEYS = ['Q', 'E', 'F'];

/** Asks which ability has to make room for a new one. `choose` gets the slot, or -1 for none. */
function renderSlotChoice(
  container: HTMLElement,
  power: PowerDef,
  powerManager: PowerManager,
  choose: (slot: number) => void
): HTMLElement[] {
  const slots = powerManager.activeSlots;
  container.innerHTML = `
    <div class="screen-panel cards-panel narrow">
      <h2>${t('REPLACE AN ABILITY')}</h2>
      <div class="raxi-checker"></div>
      <p class="screen-subtitle">${t('There is no room for <b>{power}</b>. Pick which ability has to go:', { power: t(power.name) })}</p>
      <div class="slot-swap-new">${powerPicture(power)}</div>
      <div class="btn-stack">
        ${slots.map((slot, i) => slotButton(ABILITY_KEYS[i], slot?.def)).join('')}
        <button class="raxi-btn danger">${t('Cancel')}</button>
      </div>
    </div>
  `;
  const btns = Array.from(container.querySelectorAll<HTMLElement>('button'));
  btns.forEach((btn, i) => (btn.onclick = () => choose(i < slots.length ? i : -1)));
  return btns;
}

/** Best score of every build played so far, best first. */
function buildWall(bests: Readonly<Partial<Record<BuildId, number>>>): string {
  const rows = (Object.entries(bests) as Array<[BuildId, number]>).sort((a, b) => b[1] - a[1]);
  if (rows.length === 0) return '';
  const plates = rows.map(([id, score]) => {
    const { icon, name, color } = BUILDS[id];
    return `<div class="build-plate" style="--build:${color}"><span>${icon} ${t(name)}</span><b>$${score.toLocaleString()}</b></div>`;
  });
  return `<div class="shop-section-title">${t('BEST SHIFTS ON THE GARAGE WALL')}</div><div class="build-wall">${plates.join('')}</div>`;
}

/** The pairs of powers found so far, and a blank page for each one that is still out there. */
export function renderNotebook(
  container: HTMLElement,
  found: readonly string[],
  bests: Readonly<Partial<Record<BuildId, number>>>,
  cb: ScreenCallbacks
): HTMLElement[] {
  const pages = PAIRS.map((pair) => {
    if (!found.includes(pair.id)) return '<div class="notebook-page blank"><span>?</span></div>';
    const powers = pair.powers.map((id) => defaultPowerRegistry.get(id)!);
    return `
      <div class="notebook-page">
        <div class="notebook-pictures">${powers.map((p) => powerPicture(p)).join('')}</div>
        <div class="notebook-name">${t(pair.name)}</div>
        <div class="notebook-powers">${powers.map((p) => t(p.name)).join(' + ')}</div>
        <div class="notebook-text">${t(pair.text)}</div>
      </div>`;
  });
  const count = PAIRS.filter((p) => found.includes(p.id)).length;
  container.innerHTML = `
    <div class="screen-panel cards-panel">
      <h2 style="text-align:center">${t('📓 NOTEBOOK')}</h2>
      <div class="raxi-checker"></div>
      <p class="screen-subtitle" style="text-align:center">${t('Some powers do more together. You have found <b>{count} of {all}</b> pairs.', { count, all: PAIRS.length })}</p>
      <div class="notebook">${pages.join('')}</div>
      ${buildWall(bests)}
      <div class="btn-row"><button class="raxi-btn primary">${t('BACK')}</button></div>
    </div>
  `;
  const btns = Array.from(container.querySelectorAll<HTMLElement>('button'));
  btns[0].onclick = () => cb.onCloseSubscreen();
  return btns;
}

const DEFAULT_FULLSCREEN_STATE: FullscreenState = {
  isFullscreen: false,
  isSupported: false,
  isStandalone: false,
};

export function updateScreenFullscreenButtons(
  container: HTMLElement,
  state: FullscreenState
): void {
  const homeBtn = container.querySelector<HTMLButtonElement>('#btn-home-fullscreen');
  if (homeBtn) {
    homeBtn.classList.toggle('hidden', !state.isSupported || state.isStandalone);
    homeBtn.classList.toggle('active-fs', state.isFullscreen);
    homeBtn.setAttribute('aria-pressed', state.isFullscreen ? 'true' : 'false');
    homeBtn.textContent = state.isFullscreen ? t('⛶ EXIT FULLSCREEN') : t('⛶ ENABLE FULLSCREEN');
  }

  const pauseBtn = container.querySelector<HTMLButtonElement>('#btn-pause-fullscreen');
  if (pauseBtn) {
    pauseBtn.classList.toggle('hidden', !state.isSupported);
    pauseBtn.setAttribute('aria-pressed', state.isFullscreen ? 'true' : 'false');
    pauseBtn.textContent = state.isFullscreen ? t('⛶ EXIT FULLSCREEN') : t('⛶ FULLSCREEN');
  }

  const menuRow = container.querySelector<HTMLElement>('#s-fullscreen-row');
  if (menuRow) {
    menuRow.classList.toggle('hidden', !state.isSupported);
  }
  const menuBtn = container.querySelector<HTMLButtonElement>('#btn-menu-fullscreen');
  if (menuBtn) {
    menuBtn.classList.toggle('hidden', !state.isSupported);
    menuBtn.setAttribute('aria-pressed', state.isFullscreen ? 'true' : 'false');
    menuBtn.textContent = state.isFullscreen ? t('EXIT FULLSCREEN') : t('FULLSCREEN');
  }
}

export function renderMainMenu(
  container: HTMLElement,
  stats: PersistentStats,
  selectedMap: MapId,
  /** Score of a shift that can be continued */
  savedScore: number | null,
  cb: ScreenCallbacks,
  fullscreenState: FullscreenState = DEFAULT_FULLSCREEN_STATE
): HTMLElement[] {
  const fs = fullscreenState;
  const hideHomeFs = !fs.isSupported || fs.isStandalone;
  const mapCardsHtml = AVAILABLE_MAPS.map((m) => {
    const active = m.id === selectedMap;
    return `
      <button
        type="button"
        class="map-card${active ? ' active' : ''}"
        data-map-id="${m.id}"
        aria-pressed="${active ? 'true' : 'false'}"
      >
        <div class="map-card-top">
          <span class="map-card-title">${getMapIcon(m.id)} ${t(m.name)}</span>
          ${active ? `<span class="map-card-badge">${t('SELECTED')}</span>` : ''}
        </div>
        <div class="map-card-sub">${t(m.subtitle)}</div>
      </button>
    `;
  }).join('');

  const languages = LANGUAGES.map(({ id, label }) => {
    const active = id === getLanguage();
    return `<button type="button" class="lang-btn${active ? ' active' : ''}" data-lang="${id}" lang="${id}" title="${label}" aria-pressed="${active}">${id.toUpperCase()}</button>`;
  }).join('');

  container.innerHTML = `
    <div class="screen-panel narrow main-menu-panel">
      <div class="lang-switch" role="group" aria-label="${t('Language')}">${languages}</div>
      <h1 class="raxi-logo">RAXI</h1>
      <div class="raxi-checker"></div>
      <p class="screen-subtitle">${t('Roguelike Arcade Taxi • Pick up, drift, draft powers, survive the shift!')}</p>
      <div class="map-selector-section">
        <div class="map-selector-label">${t('SELECT CITY MAP')}</div>
        <div class="map-selector-grid">${mapCardsHtml}</div>
      </div>
      <div class="btn-stack">
        ${savedScore === null ? '' : `<button class="raxi-btn primary" data-act="continue">${t('▶ CONTINUE SHIFT (${score})', { score: savedScore.toLocaleString() })}</button>`}
        <button class="raxi-btn${savedScore === null ? ' primary' : ''}" data-act="new">${t('🚖 NEW SHIFT')}</button>
        <button type="button" class="raxi-btn btn-home-fullscreen${fs.isFullscreen ? ' active-fs' : ''}${hideHomeFs ? ' hidden' : ''}" id="btn-home-fullscreen" data-act="fullscreen" aria-pressed="${fs.isFullscreen ? 'true' : 'false'}">${fs.isFullscreen ? t('⛶ EXIT FULLSCREEN') : t('⛶ ENABLE FULLSCREEN')}</button>
        <button class="raxi-btn" data-act="how">${t('📖 HOW TO PLAY')}</button>
        <button class="raxi-btn" data-act="notebook">${t('📓 NOTEBOOK')}</button>
        <button class="raxi-btn" data-act="scores">${t('🏆 HIGH SCORES')}</button>
        <button class="raxi-btn" data-act="settings">${t('⚙️ SETTINGS')}</button>
      </div>
      <div class="screen-subtitle" style="margin-top:16px;font-size:12px">
        ${t('Best Score: <b>${score}</b> • Shifts: {shifts} • Deliveries: {deliveries}', {
          score: stats.bestScore.toLocaleString(),
          shifts: stats.shifts,
          deliveries: stats.totalDeliveries,
        })}
      </div>
    </div>
  `;

  const mapCards = Array.from(container.querySelectorAll<HTMLElement>('.map-card'));
  mapCards.forEach((card) => {
    card.onclick = () => cb.onSelectMap(card.dataset.mapId as MapId);
  });

  const continueBtn = container.querySelector<HTMLElement>('[data-act="continue"]');
  if (continueBtn) continueBtn.onclick = () => cb.onContinueShift();
  const newBtn = container.querySelector<HTMLElement>('[data-act="new"]')!;
  const fsBtn = container.querySelector<HTMLElement>('#btn-home-fullscreen')!;
  const howBtn = container.querySelector<HTMLElement>('[data-act="how"]')!;
  const scoresBtn = container.querySelector<HTMLElement>('[data-act="scores"]')!;
  const settingsBtn = container.querySelector<HTMLElement>('[data-act="settings"]')!;
  const notebookBtn = container.querySelector<HTMLElement>('[data-act="notebook"]')!;
  notebookBtn.onclick = () => cb.onOpenNotebook();
  newBtn.onclick = () => cb.onNewShift();
  fsBtn.onclick = () => cb.onToggleFullscreen();
  howBtn.onclick = () => cb.onOpenHowToPlay('main');
  const langBtns = Array.from(container.querySelectorAll<HTMLElement>('.lang-btn'));
  langBtns.forEach((btn) => (btn.onclick = () => cb.onSetLanguage(btn.dataset.lang as Language)));
  scoresBtn.onclick = () => cb.onOpenHighScores();
  settingsBtn.onclick = () => cb.onOpenSettings('main');

  return [...mapCards, ...(continueBtn ? [continueBtn] : []), newBtn, ...(hideHomeFs ? [] : [fsBtn]), howBtn, notebookBtn, scoresBtn, settingsBtn, ...langBtns];
}

export function renderPauseMenu(
  container: HTMLElement,
  cb: ScreenCallbacks,
  fullscreenState: FullscreenState = DEFAULT_FULLSCREEN_STATE
): HTMLElement[] {
  const fs = fullscreenState;
  container.innerHTML = `
    <div class="screen-panel narrow">
      <h2 style="font-family:var(--font-display);font-size:40px;color:var(--taxi-yellow);margin:0">${t('PAUSED')}</h2>
      <div class="raxi-checker"></div>
      <div class="btn-stack">
        <button class="raxi-btn primary" data-act="resume">${t('▶ RESUME')}</button>
        <button class="raxi-btn" data-act="restart">${t('🔄 RESTART SHIFT')}</button>
        <button type="button" class="raxi-btn${!fs.isSupported ? ' hidden' : ''}" id="btn-pause-fullscreen" data-act="fullscreen" aria-pressed="${fs.isFullscreen ? 'true' : 'false'}">${fs.isFullscreen ? t('⛶ EXIT FULLSCREEN') : t('⛶ FULLSCREEN')}</button>
        <button class="raxi-btn" data-act="how">${t('📖 HOW TO PLAY')}</button>
        <button class="raxi-btn" data-act="settings">${t('⚙️ SETTINGS')}</button>
        <button class="raxi-btn danger" data-act="quit">${t('🚪 MAIN MENU')}</button>
      </div>
    </div>
  `;
  const resumeBtn = container.querySelector<HTMLElement>('[data-act="resume"]')!;
  const restartBtn = container.querySelector<HTMLElement>('[data-act="restart"]')!;
  const fsBtn = container.querySelector<HTMLElement>('#btn-pause-fullscreen')!;
  const settingsBtn = container.querySelector<HTMLElement>('[data-act="settings"]')!;
  const quitBtn = container.querySelector<HTMLElement>('[data-act="quit"]')!;
  resumeBtn.onclick = () => cb.onResume();
  restartBtn.onclick = () => cb.onRestartShift();
  fsBtn.onclick = () => cb.onToggleFullscreen();
  const howBtn = container.querySelector<HTMLElement>('[data-act="how"]')!;
  howBtn.onclick = () => cb.onOpenHowToPlay('pause');
  settingsBtn.onclick = () => cb.onOpenSettings('pause');
  quitBtn.onclick = () => cb.onQuitToMenu();
  return [resumeBtn, restartBtn, ...(fs.isSupported ? [fsBtn] : []), howBtn, settingsBtn, quitBtn];
}

/** Asked once, before the first shift ever. */
export function renderHowToOffer(container: HTMLElement, cb: ScreenCallbacks): HTMLElement[] {
  container.innerHTML = `
    <div class="screen-panel narrow">
      <h2 class="screen-title">${t('FIRST SHIFT?')}</h2>
      <div class="raxi-checker"></div>
      <p class="screen-subtitle">${t('Eight short moving pictures show how to drive, earn, stay on the clock and lose the police. You can find them in the menu later, too.')}</p>
      <div class="btn-stack">
        <button class="raxi-btn primary" data-act="how">${t('📖 SHOW ME HOW')}</button>
        <button class="raxi-btn" data-act="new">${t('🚖 JUST DRIVE')}</button>
      </div>
    </div>
  `;
  const [howBtn, newBtn] = Array.from(container.querySelectorAll<HTMLElement>('button'));
  howBtn.onclick = () => cb.onOpenHowToPlay('main');
  newBtn.onclick = () => cb.onNewShift();
  return [howBtn, newBtn];
}

export function renderHighScores(
  container: HTMLElement,
  scores: readonly HighScoreEntry[],
  cb: ScreenCallbacks
): HTMLElement[] {
  const rows =
    scores.length === 0
      ? `<tr><td colspan="6" style="text-align:center;color:var(--text-muted)">${t('No completed shifts yet — hit the road!')}</td></tr>`
      : scores
          .map((s, i) => {
            const mapId: MapId = s.mapId ?? 'mikolow';
            const meta = getMapMeta(mapId);
            return `<tr><td>#${i + 1}</td><td>${getMapIcon(mapId)} ${t(meta.name)}</td><td style="color:var(--taxi-yellow);font-weight:800">$${s.score.toLocaleString()}</td><td>${s.deliveries}</td><td>${s.timeSurvived}s</td><td><code>${s.seed}</code> (${s.date})</td></tr>`;
          })
          .join('');
  container.innerHTML = `
    <div class="screen-panel">
      <h2 style="font-family:var(--font-display);font-size:34px;color:var(--taxi-yellow);margin:0">${t('🏆 HIGH SCORES')}</h2>
      <div class="raxi-checker"></div>
      <table class="raxi-table">
        <thead><tr><th>${t('Rank')}</th><th>${t('Map')}</th><th>${t('Score')}</th><th>${t('Deliveries')}</th><th>${t('Time')}</th><th>${t('Seed / Date')}</th></tr></thead>
        <tbody>${rows}</tbody>
      </table>
      <div class="btn-row"><button class="raxi-btn primary">${t('BACK')}</button></div>
    </div>
  `;
  const btns = Array.from(container.querySelectorAll<HTMLElement>('button'));
  btns[0].onclick = () => cb.onCloseSubscreen();
  return btns;
}

function escapeHtml(value: string): string {
  return value
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

export function buildRestrictedSettingsHtml(
  settings: GameSettings,
  authState: RestrictedAuthState
): string {
  const badge =
    authState.status === 'authorized'
      ? `<span class="restricted-badge unlocked">${t('UNLOCKED')}</span>`
      : authState.status === 'unauthorized'
        ? `<span class="restricted-badge denied">${t('ACCESS DENIED')}</span>`
        : `<span class="restricted-badge locked">${t('LOCKED')}</span>`;

  let bodyHtml = '';
  if (authState.status === 'authorized') {
    const emailHtml = escapeHtml(authState.email ?? '');
    bodyHtml = `
      <div class="restricted-account-row">
        <span class="restricted-account-email">${t('Signed in as <b>{email}</b>', { email: emailHtml })}</span>
        <button type="button" class="raxi-btn restricted-mini-btn" id="s-restricted-signout">${t('SIGN OUT')}</button>
      </div>
      <div class="settings-row restricted-setting-row">
        <label>${t('Special Fare Sounds')}</label>
        <button type="button" class="raxi-btn" id="s-special-sounds" style="padding:6px 14px;font-size:14px">${settings.specialFareSounds ? t('ON') : t('OFF')}</button>
      </div>
      <div class="settings-row restricted-setting-row">
        <label>${t('Tani Armani Garage Sign')}</label>
        <button type="button" class="raxi-btn" id="s-tani-armani" style="padding:6px 14px;font-size:14px">${settings.taniArmaniSign ? t('ON') : t('OFF')}</button>
      </div>
    `;
  } else if (authState.status === 'unauthorized') {
    const emailHtml = escapeHtml(authState.email ?? '');
    bodyHtml = `
      <div class="restricted-denied">
        ${t('Access denied for <b>{email}</b>. Only authorized Google accounts can access this section.', { email: emailHtml })}
      </div>
      <div class="restricted-actions">
        <button type="button" class="raxi-btn danger restricted-mini-btn" id="s-restricted-signout">${t('SIGN OUT / SWITCH ACCOUNT')}</button>
      </div>
    `;
  } else {
    const errorHtml = authState.error
      ? `<div class="restricted-error">${escapeHtml(t(authState.error))}</div>`
      : '';
    const loginHtml = authState.configured
      ? '<div id="s-google-signin-slot" class="restricted-google-slot"></div>'
      : '<div class="restricted-error">' + t('Google Sign-In is not configured (missing VITE_GOOGLE_CLIENT_ID).') + '</div>';
    bodyHtml = `
      <div class="restricted-hint">${t('Sign in with an authorized Google account to access restricted settings.')}</div>
      ${errorHtml}
      ${loginHtml}
    `;
  }

  return `
    <div class="settings-restricted" data-auth-status="${authState.status}">
      <div class="settings-restricted-header">
        <span class="settings-restricted-title">${t('🔒 RESTRICTED')}</span>
        ${badge}
      </div>
      ${bodyHtml}
    </div>
  `;
}

export function buildSettingsPanelHtml(
  settings: GameSettings,
  authState: RestrictedAuthState,
  fullscreenState: FullscreenState = DEFAULT_FULLSCREEN_STATE
): string {
  const fs = fullscreenState;
  return `
    <div class="screen-panel narrow" style="text-align:left;max-width:560px">
      <h2 style="font-family:var(--font-display);font-size:34px;color:var(--taxi-yellow);margin:0;text-align:center">${t('⚙️ SETTINGS')}</h2>
      <div class="raxi-checker"></div>
      <div class="settings-row">
        <label>${t('Master Volume')} (<span id="v-master">${Math.round(settings.masterVolume * 100)}%</span>)</label>
        <input id="s-master" type="range" min="0" max="100" value="${Math.round(settings.masterVolume * 100)}" />
      </div>
      <div class="settings-row">
        <label>${t('SFX Volume')} (<span id="v-sfx">${Math.round(settings.sfxVolume * 100)}%</span>)</label>
        <input id="s-sfx" type="range" min="0" max="100" value="${Math.round(settings.sfxVolume * 100)}" />
      </div>
      <div class="settings-row">
        <label>${t('Graphics Preset')}<small>${t('Edge smoothing changes when the game is loaded again')}</small></label>
        <select id="s-gfx">
          <option value="low" ${settings.graphicsPreset === 'low' ? 'selected' : ''}>${t('Low (No Shadows, 0.75×)')}</option>
          <option value="medium" ${settings.graphicsPreset === 'medium' ? 'selected' : ''}>${t('Medium (Balanced)')}</option>
          <option value="high" ${settings.graphicsPreset === 'high' ? 'selected' : ''}>${t('High (2048 Shadows + Vignette)')}</option>
        </select>
      </div>
      <div class="settings-row">
        <label>${t('Resolution Scale')} (<span id="v-res">${Math.round(settings.resolutionScale * 100)}%</span>)</label>
        <input id="s-res" type="range" min="50" max="100" step="5" value="${Math.round(settings.resolutionScale * 100)}" />
      </div>
      <div class="settings-row">
        <label>${t('Adjust Resolution')}<small>${t('A slightly softer picture while the game runs slowly')}</small></label>
        <button type="button" class="raxi-btn" id="s-adaptive" style="padding:6px 14px;font-size:14px">${settings.adaptiveResolution ? t('ON') : t('OFF')}</button>
      </div>
      <div class="settings-row">
        <label>${t('Camera Shake')}</label>
        <button class="raxi-btn" id="s-shake" style="padding:6px 14px;font-size:14px">${settings.cameraShake ? t('ON') : t('OFF')}</button>
      </div>
      <div class="settings-row">
        <label>${t('Speed Units')}</label>
        <button class="raxi-btn" id="s-units" style="padding:6px 14px;font-size:14px">${settings.speedUnits.toUpperCase()}</button>
      </div>
      <div class="settings-row">
        <label>${t('Show Controls Hint')}</label>
        <button class="raxi-btn" id="s-ctrl" style="padding:6px 14px;font-size:14px">${settings.showControls ? t('ON') : t('OFF')}</button>
      </div>
      <div class="settings-row touch-only">
        <label>${t('Steering Sensitivity')} (<span id="v-touch-steer">${Math.round(settings.touchSensitivity * 100)}%</span>)</label>
        <input id="s-touch-steer" type="range" min="50" max="150" step="5" value="${Math.round(settings.touchSensitivity * 100)}" />
      </div>
      <div class="settings-row touch-only">
        <label>${t('Auto-Gas')}<small>${t('After you brake to a stop, tap GAS to drive on')}</small></label>
        <button type="button" class="raxi-btn" id="s-touch-gas" style="padding:6px 14px;font-size:14px">${settings.touchAutoGas ? t('ON') : t('OFF')}</button>
      </div>
      <div class="settings-row touch-only">
        <label>${t('Vibration')}</label>
        <button type="button" class="raxi-btn" id="s-touch-buzz" style="padding:6px 14px;font-size:14px">${settings.touchVibration ? t('ON') : t('OFF')}</button>
      </div>
      <div class="settings-row${!fs.isSupported ? ' hidden' : ''}" id="s-fullscreen-row">
        <label>${t('Fullscreen')}</label>
        <button type="button" class="raxi-btn" id="btn-menu-fullscreen" aria-pressed="${fs.isFullscreen ? 'true' : 'false'}" style="padding:6px 14px;font-size:14px">${fs.isFullscreen ? t('EXIT FULLSCREEN') : t('FULLSCREEN')}</button>
      </div>
      ${buildRestrictedSettingsHtml(settings, authState)}
      <div class="btn-row"><button class="raxi-btn primary" id="s-back">${t('DONE')}</button></div>
    </div>
  `;
}

export function renderSettings(
  container: HTMLElement,
  settings: GameSettings,
  authState: RestrictedAuthState,
  cb: ScreenCallbacks,
  fullscreenState: FullscreenState = DEFAULT_FULLSCREEN_STATE
): HTMLElement[] {
  container.innerHTML = buildSettingsPanelHtml(settings, authState, fullscreenState);

  const bindRange = (id: string, lbl: string, key: 'masterVolume' | 'sfxVolume' | 'resolutionScale' | 'touchSensitivity') => {
    const inp = container.querySelector<HTMLInputElement>(id)!;
    const sp = container.querySelector<HTMLSpanElement>(lbl)!;
    inp.oninput = () => {
      const v = Number(inp.value) / 100;
      sp.textContent = `${inp.value}%`;
      cb.onUpdateSettings({ [key]: v } as Partial<GameSettings>);
    };
  };
  bindRange('#s-master', '#v-master', 'masterVolume');
  bindRange('#s-sfx', '#v-sfx', 'sfxVolume');
  bindRange('#s-res', '#v-res', 'resolutionScale');
  bindRange('#s-touch-steer', '#v-touch-steer', 'touchSensitivity');

  const gfxSel = container.querySelector<HTMLSelectElement>('#s-gfx')!;
  gfxSel.onchange = () => {
    const val = gfxSel.value as GameSettings['graphicsPreset'];
    const { resolutionScale } = GRAPHICS_PRESETS[val];
    container.querySelector<HTMLInputElement>('#s-res')!.value = String(resolutionScale * 100);
    container.querySelector('#v-res')!.textContent = `${resolutionScale * 100}%`;
    cb.onUpdateSettings({ graphicsPreset: val, resolutionScale });
  };

  const shakeBtn = container.querySelector<HTMLButtonElement>('#s-shake')!;
  shakeBtn.onclick = () => {
    const next = !settings.cameraShake;
    shakeBtn.textContent = next ? t('ON') : t('OFF');
    cb.onUpdateSettings({ cameraShake: next });
  };

  const unitsBtn = container.querySelector<HTMLButtonElement>('#s-units')!;
  unitsBtn.onclick = () => {
    const next = settings.speedUnits === 'kmh' ? 'mph' : 'kmh';
    unitsBtn.textContent = next.toUpperCase();
    cb.onUpdateSettings({ speedUnits: next });
  };

  const ctrlBtn = container.querySelector<HTMLButtonElement>('#s-ctrl')!;
  ctrlBtn.onclick = () => {
    const next = !settings.showControls;
    ctrlBtn.textContent = next ? t('ON') : t('OFF');
    cb.onUpdateSettings({ showControls: next });
  };

  const bindSwitch = (id: string, key: 'touchAutoGas' | 'touchVibration' | 'adaptiveResolution') => {
    const btn = container.querySelector<HTMLButtonElement>(id)!;
    btn.onclick = () => {
      const next = btn.textContent !== t('ON');
      btn.textContent = next ? t('ON') : t('OFF');
      cb.onUpdateSettings({ [key]: next } as Partial<GameSettings>);
    };
    return btn;
  };
  const touchBtns = [bindSwitch('#s-touch-gas', 'touchAutoGas'), bindSwitch('#s-touch-buzz', 'touchVibration')];

  const focusables: HTMLElement[] = [bindSwitch('#s-adaptive', 'adaptiveResolution'), shakeBtn, unitsBtn, ctrlBtn];
  if (document.body.classList.contains('touch-mode')) focusables.push(...touchBtns);

  const fsBtn = container.querySelector<HTMLButtonElement>('#btn-menu-fullscreen');
  if (fsBtn) {
    fsBtn.onclick = () => cb.onToggleFullscreen();
    if (fullscreenState.isSupported) {
      focusables.push(fsBtn);
    }
  }

  const specialSoundsBtn = container.querySelector<HTMLButtonElement>('#s-special-sounds');
  if (specialSoundsBtn && authState.status === 'authorized') {
    specialSoundsBtn.onclick = () => {
      const next = !settings.specialFareSounds;
      specialSoundsBtn.textContent = next ? t('ON') : t('OFF');
      cb.onUpdateSettings({ specialFareSounds: next });
    };
    focusables.push(specialSoundsBtn);
  }

  const taniArmaniBtn = container.querySelector<HTMLButtonElement>('#s-tani-armani');
  if (taniArmaniBtn && authState.status === 'authorized') {
    taniArmaniBtn.onclick = () => {
      const next = !settings.taniArmaniSign;
      taniArmaniBtn.textContent = next ? t('ON') : t('OFF');
      cb.onUpdateSettings({ taniArmaniSign: next });
    };
    focusables.push(taniArmaniBtn);
  }

  const signOutBtn = container.querySelector<HTMLButtonElement>('#s-restricted-signout');
  if (signOutBtn) {
    signOutBtn.onclick = () => cb.onRestrictedSignOut();
    focusables.push(signOutBtn);
  }

  const googleSlot = container.querySelector<HTMLElement>('#s-google-signin-slot');
  if (googleSlot) {
    cb.onMountRestrictedGoogleButton(googleSlot);
  }

  const backBtn = container.querySelector<HTMLButtonElement>('#s-back')!;
  backBtn.onclick = () => cb.onCloseSubscreen();
  focusables.push(backBtn);

  return focusables;
}

export function renderDraftScreen(
  container: HTMLElement,
  offer: DraftOffer,
  powerManager: PowerManager,
  rerollsRemaining: number,
  pendingReplacePower: PowerDef | null,
  cb: ScreenCallbacks
): HTMLElement[] {
  if (pendingReplacePower) {
    return renderSlotChoice(container, pendingReplacePower, powerManager, (slot) =>
      cb.onPickDraftPower(slot < 0 ? '' : pendingReplacePower.id, slot)
    );
  }

  const allCards: PowerDef[] = [...offer.cards];
  if (offer.curseCard) allCards.push(offer.curseCard);

  const cardsHtml = allCards
    .map((p, idx) => {
      const label = p.rarity === 'cursed' ? t("😈 DEVIL'S DEAL") : t(p.rarity);
      return `
        <button class="power-card rarity-${p.rarity}" data-power-id="${p.id}" style="--deal:${idx}">
          ${powerCardFace(p, powerManager, label)}
          <span class="power-card-key">${idx + 1}</span>
        </button>
      `;
    })
    .join('');

  container.innerHTML = `
    <div class="screen-panel cards-panel${allCards.length > 4 ? ' wide' : ''}">
      <h2 style="text-align:center">${t('⚡ POWER DRAFT #{number}', { number: offer.draftNumber })}</h2>
      <div class="raxi-checker"></div>
      <p class="screen-subtitle" style="text-align:center">${t('Choose 1 power')}<span class="keys-hint"> ${t('(Keys 1–{count} or ←/→ + Enter)', { count: allCards.length })}</span></p>
      <div class="draft-grid deal">${cardsHtml}</div>
      <div class="btn-row">
        <button class="raxi-btn" id="draft-reroll" ${rerollsRemaining <= 0 ? 'disabled' : ''}>${t('🎲 REROLL ({count} left)', { count: rerollsRemaining })}</button>
        <button class="raxi-btn" id="draft-skip">${t('⏭️ SKIP (+{seconds}s TIME)', { seconds: BALANCE.draftSkipTimeBonus })}</button>
      </div>
    </div>
  `;

  const cardEls = Array.from(container.querySelectorAll<HTMLElement>('.power-card'));
  cardEls.forEach((el) => {
    el.onclick = () => cb.onPickDraftPower(el.dataset.powerId!);
  });
  const rerollBtn = container.querySelector<HTMLButtonElement>('#draft-reroll')!;
  rerollBtn.onclick = () => cb.onRerollDraft();
  const skipBtn = container.querySelector<HTMLButtonElement>('#draft-skip')!;
  skipBtn.onclick = () => cb.onSkipDraft();

  return [...cardEls, rerollBtn, skipBtn];
}

export function renderShopScreen(
  container: HTMLElement,
  params: {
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
  },
  cb: ScreenCallbacks
): HTMLElement[] {
  const { shop, wallet, condition, powerManager } = params;

  if (params.pendingReplaceOfferId && params.pendingReplacePower) {
    const offerId = params.pendingReplaceOfferId;
    return renderSlotChoice(container, params.pendingReplacePower, powerManager, (slot) =>
      cb.onBuyShopOffer(slot < 0 ? '' : offerId, slot)
    );
  }

  const stock = shop.getStock({
    runSeed: params.runSeed,
    deliveryCount: params.deliveryCount,
    tier: params.tier,
    powerManager,
    town: params.town,
  });

  const rep25Cost = shop.getRepairCost(condition, 25, powerManager);
  const repFullCost = shop.getRepairCost(condition, 100, powerManager);
  const rerollCost = shop.getRerollCost(powerManager);
  const cursedOwned = powerManager.getOwnedCursedUncleansed();
  const cleanseCost = shop.getCleanseCost(params.tier, powerManager);

  const offersHtml = stock.offers
    .map((o) => {
      const price = shop.getEffectiveOfferPrice(o);
      const disabled = o.purchased || !wallet.canAfford(price) || powerManager.isMaxed(o.power.id);
      const label = `${o.isBlackMarket ? `${t('🕶️ BLACK MARKET')} • ` : ''}${t(o.power.rarity)}`;
      const mood = o.purchased ? 'sold' : shop.specialPriceActive ? 'raised' : '';
      return `
        <button class="power-card rarity-${o.power.rarity}" data-offer="${o.offerId}" ${disabled ? 'disabled' : ''}>
          ${powerCardFace(o.power, powerManager, label)}
          <div class="power-card-price ${mood}">${o.purchased ? t('SOLD') : `$${price}`}</div>
        </button>
      `;
    })
    .join('');

  const cleanseHtml = cursedOwned
    .map(
      (c) =>
        `<button class="raxi-btn danger" data-cleanse="${c.def.id}" ${!wallet.canAfford(cleanseCost) ? 'disabled' : ''}>${t('✨ CLEANSE {power} (${cost})', { power: t(c.def.name), cost: cleanseCost })}</button>`
    )
    .join('');

  const ownedHtml = powerManager
    .getOwnedList()
    .map((o) => powerPill(o.def, o.stacks, o.cleansed ? ` ${t('(Cleansed)')}` : ''))
    .join('');

  const specialPriceBanner = buildSpecialPriceBannerHtml(shop);

  container.innerHTML = `
    <div class="screen-panel cards-panel">
      <div class="shop-header">
        <div>
          <h2>🔧 ${params.garageName}</h2>
          <div style="font-size:12px;color:var(--text-muted)">${t('Stock refreshes after each completed delivery')}</div>
        </div>
        <div style="text-align:right">
          <div style="font-family:var(--font-display);font-size:28px;color:var(--accent-green)">${t('WALLET')}: $${wallet.balance}</div>
          <div style="font-size:13px;color:${condition.condition < 50 ? '#ff5252' : '#cfd8dc'}">${t('CAR CONDITION')}: <b>${Math.round(condition.condition)}%</b></div>
        </div>
      </div>
      <div class="raxi-checker"></div>
      ${specialPriceBanner}

      <div class="shop-section-title">${t('POWER OFFERS')}</div>
      <div class="draft-grid shop-offers">${offersHtml}</div>

      <div class="shop-section-title">${t('GARAGE SERVICES')}</div>
      <div class="shop-services">
        <button class="raxi-btn" id="shop-rep-25" ${condition.missing < 0.5 || !wallet.canAfford(rep25Cost) ? 'disabled' : ''}>${t('🔧 REPAIR +25% (${cost})', { cost: rep25Cost })}</button>
        <button class="raxi-btn" id="shop-rep-full" ${condition.missing < 0.5 || !wallet.canAfford(repFullCost) ? 'disabled' : ''}>${t('🛠️ REPAIR FULL (${cost})', { cost: repFullCost })}</button>
        <button class="raxi-btn" id="shop-reroll" ${!wallet.canAfford(rerollCost) ? 'disabled' : ''}>${t('🎲 REROLL STOCK (${cost})', { cost: rerollCost })}</button>
        ${cleanseHtml}
      </div>

      ${ownedHtml ? `<div class="shop-section-title">${t('ON YOUR TAXI')}</div><div class="power-pills">${ownedHtml}</div>` : ''}
      ${buildWall(params.buildBests)}

      <div class="btn-row">
        <button class="raxi-btn" id="shop-leave">${t('🚗 LEAVE GARAGE (STAY IN BREAK)')}</button>
        <button class="raxi-btn primary" id="shop-work">${t('🚖 BACK TO WORK (1s)')}</button>
      </div>
    </div>
  `;

  const focusables: HTMLElement[] = [];
  container.querySelectorAll<HTMLElement>('[data-offer]').forEach((el) => {
    el.onclick = () => cb.onBuyShopOffer(el.dataset.offer!);
    focusables.push(el);
  });

  const rep25 = container.querySelector<HTMLButtonElement>('#shop-rep-25')!;
  rep25.onclick = () => cb.onBuyRepair(25);
  const repFull = container.querySelector<HTMLButtonElement>('#shop-rep-full')!;
  repFull.onclick = () => cb.onBuyRepair(100);
  const reroll = container.querySelector<HTMLButtonElement>('#shop-reroll')!;
  reroll.onclick = () => cb.onBuyShopReroll();
  focusables.push(rep25, repFull, reroll);

  container.querySelectorAll<HTMLElement>('[data-cleanse]').forEach((el) => {
    el.onclick = () => cb.onBuyCleanse(el.dataset.cleanse!);
    focusables.push(el);
  });

  const leaveBtn = container.querySelector<HTMLButtonElement>('#shop-leave')!;
  leaveBtn.onclick = () => cb.onShopLeaveToBreak();
  const workBtn = container.querySelector<HTMLButtonElement>('#shop-work')!;
  workBtn.onclick = () => cb.onShopBackToWork();
  focusables.push(leaveBtn, workBtn);

  return focusables;
}

export function renderShiftOver(
  container: HTMLElement,
  summary: ShiftSummary,
  isNewBest: boolean,
  highScores: readonly HighScoreEntry[],
  activeMapId: MapId,
  cb: ScreenCallbacks
): HTMLElement[] {
  const activeMeta = getMapMeta(activeMapId);
  const powersHtml =
    summary.powersTaken.map((p) => powerPill(p, p.stacks)).join('') ||
    `<span style="color:var(--text-muted)">${t('None')}</span>`;

  const build = summary.build && BUILDS[summary.build];
  const pairsHtml = summary.pairsFound
    .map((p) => `<div class="build-plate" style="--build:var(--taxi-yellow)"><span>📓 ${t(p.name)}</span><small>${t(p.text)}</small></div>`)
    .join('');

  const top5 = highScores
    .slice(0, 5)
    .map((h, i) => {
      const mId: MapId = h.mapId ?? 'mikolow';
      const meta = getMapMeta(mId);
      return `<tr><td>#${i + 1}</td><td>${getMapIcon(mId)} ${t(meta.name)}</td><td style="color:var(--taxi-yellow);font-weight:800">$${h.score.toLocaleString()}</td><td>${h.deliveries}</td><td><code>${h.seed}</code></td></tr>`;
    })
    .join('');

  container.innerHTML = `
    <div class="screen-panel">
      <div style="text-align:center">
        <h2 style="font-family:var(--font-display);font-size:46px;color:var(--taxi-yellow);margin:0">${t('SHIFT OVER!')}</h2>
        ${summary.arrested ? `<div class="shift-arrested">${t('🚔 ARRESTED: the fine was more than you had.')}</div>` : ''}
        ${isNewBest ? '<div style="color:#00e676;font-weight:900;font-size:16px;margin-top:4px">' + t('🏆 NEW HIGH SCORE!') + '</div>' : ''}
        <div style="margin-top:6px"><span class="map-pill">${getMapIcon(activeMapId)} ${t(activeMeta.name)}</span></div>
        <div style="font-family:var(--font-display);font-size:56px;color:#fff;margin:6px 0">$${summary.score.toLocaleString()}</div>
        ${build ? `<div class="shift-build" style="--build:${build.color}">${build.icon} ${t('A {build} SHIFT', { build: t(build.name).toUpperCase() })}</div>` : ''}
        <div style="font-size:12px;color:var(--text-muted)">${t('Run Seed: <code>{seed}</code> • Time Survived: {seconds}s', { seed: summary.seed, seconds: Math.round(summary.timeSurvived) })}</div>
      </div>
      <div class="raxi-checker"></div>

      <div class="stats-grid">
        <div class="stat-box"><div class="stat-box-val">${summary.deliveries}</div><div class="stat-box-label">${t('Deliveries')}</div></div>
        <div class="stat-box"><div class="stat-box-val">${summary.grades.S}/${summary.grades.A}/${summary.grades.B}/${summary.grades.C}/${summary.grades.D}</div><div class="stat-box-label">${t('Grades S/A/B/C/D')}</div></div>
        <div class="stat-box"><div class="stat-box-val">×${summary.bestDeliveryCombo.toFixed(2)}</div><div class="stat-box-label">${t('Best Delivery Combo')}</div></div>
        <div class="stat-box"><div class="stat-box-val">${summary.longestDrift.toFixed(1)}s</div><div class="stat-box-label">${t('Longest Drift')}</div></div>
        <div class="stat-box"><div class="stat-box-val">${summary.maxAirtime.toFixed(1)}s</div><div class="stat-box-label">${t('Max Airtime')}</div></div>
        <div class="stat-box"><div class="stat-box-val">${(summary.distanceDriven / 1000).toFixed(2)} km</div><div class="stat-box-label">${t('Distance Driven')}</div></div>
        <div class="stat-box"><div class="stat-box-val">$${summary.cashSpent} (${summary.itemsBought})</div><div class="stat-box-label">${t('Shop Spent (Items)')}</div></div>
        <div class="stat-box"><div class="stat-box-val">${summary.pedestriansHit} / ${summary.ruleViolations}</div><div class="stat-box-label">${t('Run Over / Rule Hits')}</div></div>
        <div class="stat-box"><div class="stat-box-val">${summary.chasesEscaped} / ${summary.chases}</div><div class="stat-box-label">${t('Police Lost / Chases')}</div></div>
        <div class="stat-box"><div class="stat-box-val">$${summary.finesPaid}</div><div class="stat-box-label">${t('Fines Paid')}</div></div>
      </div>

      ${pairsHtml ? `<div class="shop-section-title">${t('NEW IN YOUR NOTEBOOK')}</div><div class="build-wall">${pairsHtml}</div>` : ''}
      <div class="shop-section-title">${t('POWERS TAKEN')}</div>
      <div class="power-pills">${powersHtml}</div>

      <table class="raxi-table">
        <thead><tr><th>${t('Top Shifts')}</th><th>${t('Map')}</th><th>${t('Score')}</th><th>${t('Deliveries')}</th><th>${t('Seed')}</th></tr></thead>
        <tbody>${top5}</tbody>
      </table>

      <div class="btn-row always-in-view">
        <button class="raxi-btn primary">${t('🚖 NEW SHIFT')}</button>
        <button class="raxi-btn">${t('🏠 MAIN MENU')}</button>
      </div>
    </div>
  `;

  const btns = Array.from(container.querySelectorAll<HTMLElement>('button'));
  btns[0].onclick = () => cb.onNewShift();
  btns[1].onclick = () => cb.onQuitToMenu();
  return btns;
}
