import { Language, msg, setLanguage, t } from '../i18n';
import * as THREE from 'three';
import { AudioManager } from '../audio/AudioManager';
import { SIREN_KINDS } from '../audio/Sirens';
import { RestrictedAuthManager } from '../auth/RestrictedAuth';
import { ChaseCamera } from '../camera/ChaseCamera';
import { AdaptiveResolution } from './AdaptiveResolution';
import { BALANCE } from './config/balance';
import { POLICE } from './config/police';
import { GRAPHICS_PRESETS, SUN_OFFSET, reachAtSpeed } from './config/graphics';
import { CrashTime } from './CrashTime';
import { EventBus, GameState } from './EventBus';
import { FullscreenManager } from './FullscreenManager';
import { Loop } from './Loop';
import { Rng } from './Rng';
import { DebugPanel } from '../debug/DebugPanel';
import { applyShaderTweaks } from './ShaderTweaks';
import { GARAGE_COLOR, StopMarker } from '../fx/StopMarker';
import { Blood } from '../fx/Blood';
import { Beacons } from '../fx/Beacons';
import { CrashFx } from '../fx/CrashFx';
import { EffectsManager } from '../fx/EffectsManager';
import { PowerFx } from '../fx/PowerFx';
import { TaxiFx } from '../fx/TaxiFx';
import { warmUp } from '../fx/warmUp';
import {
  ActiveFare,
  addFareStyleFraction,
  createActiveFare,
  evaluateFareRewards,
  isFareRunningOut,
} from '../gameplay/Fare';
import { CornerWatch } from '../gameplay/CornerWatch';
import { PassengerTypeId } from '../gameplay/Passenger';
import { PassengerSpawner } from '../gameplay/PassengerSpawner';
import {
  computeDecay,
  computePickupBonus,
  computeSpeedStyleFractionPerSec,
  computeStyleTarget,
} from '../gameplay/Scoring';
import { DifficultyEventKind } from '../gameplay/Difficulty';
import { Shift, ShiftSummary } from '../gameplay/Shift';
import { InputManager } from '../input/InputManager';
import { ramp } from '../physics/crash';
import { CollisionContactEvent, PhysicsWorld } from '../physics/PhysicsWorld';
import { CRIME_NAMES } from '../police/crimes';
import { Police, PoliceNews } from '../police/Police';
import { escapeBonus } from '../police/Wanted';
import { BuildId, PAIRS, PowerPair, pairsWith, pickTown, strongestBuild } from '../powers/builds';
import { DraftOffer, generateDraftOffer } from '../powers/Draft';
import { NUMBER_RULES, changeNumber, numberShows } from '../powers/numbers';
import { LONGER_BOOST, PowerManager } from '../powers/PowerManager';
import { PowerPicker, eligiblePowers } from '../powers/PowerOdds';
import { IDLE_SENSE, PowerCtx, PowerDef, PowerSense } from '../powers/PowerTypes';
import { StatSystem } from '../powers/StatSystem';
import { PowerWorld } from '../powers/world/PowerWorld';
import {
  ShiftSave,
  clearShift,
  loadShift,
  restoreProgress,
  restoreScalars,
  saveProgress,
  scalarsOf,
  storeShift,
} from '../save/ShiftSave';
import { GameSettings, Storage } from '../save/Storage';
import { Shop } from '../shop/Shop';
import type { Blow, Striker } from '../traffic/Casualties';
import { Collision, CrashReport, Crashes, Scrape } from '../traffic/Crashes';
import { PedestriansManager } from '../traffic/Pedestrians';
import { TrafficLights } from '../traffic/TrafficLights';
import { TrafficManager } from '../traffic/TrafficManager';
import { preloadPowerPictures } from '../ui/PowerPicture';
import { UIManager } from '../ui/UIManager';
import { ArcadeVehicle } from '../vehicle/ArcadeVehicle';
import { Rumble } from '../vehicle/Rumble';
import { VehicleStats } from '../vehicle/VehicleStats';
import { VehicleVisual } from '../vehicle/VehicleVisual';
import { buildWorld, loadWorldAssets } from '../world/buildWorld';
import { setGarageName } from '../world/Garages';
import { CityBuildResult, SkyLight } from '../world/CityBuilder';
import { MapDefinition } from '../world/mapData';
import { MapId, createMapById } from '../world/MapRegistry';

function disposeObject3D(root: THREE.Object3D): void {
  const geometries = new Set<THREE.BufferGeometry>();
  const materials = new Set<THREE.Material>();
  const textures = new Set<THREE.Texture>();

  root.traverse((obj) => {
    const mesh = obj as THREE.Mesh | THREE.LineSegments | THREE.Points;
    if (mesh.geometry) {
      geometries.add(mesh.geometry);
    }
    const mat = mesh.material;
    if (Array.isArray(mat)) {
      for (const m of mat) materials.add(m);
    } else if (mat) {
      materials.add(mat);
    }
  });

  for (const m of materials) {
    for (const val of Object.values(m)) {
      if (val && typeof val === 'object' && 'isTexture' in val && (val as THREE.Texture).isTexture) {
        textures.add(val as THREE.Texture);
      }
    }
    m.dispose();
  }
  for (const tex of textures) tex.dispose();
  for (const geo of geometries) geo.dispose();
}

/** Unless the map brings a sky of its own. */
/** Fits between the walls; stopping counts a little further out as well (BALANCE.garageRadius). */
const GARAGE_MARKER_RADIUS = 3.7;
/** The clock can stop, but whatever slows it down leaves it at least this much */
const SLOWEST_CLOCK = 0.4;
const SLOW_WORLD = 0.4;
/** km/h at which a car that gets hit is a wreck */
const WRECK_KMH = 50;
/** Metres from the taxi */
const CRASHES_SHOWN_WITHIN = 110;
/** Metres that the hardest crash dents a car in, and the taxi */
const CAR_DENT = 0.5;
const TAXI_DENT = 0.2;
/** What it takes to hold the picture for a moment: m/s that the taxi loses at once, or how hard the other car is hit */
const SLOW_MOTION_JOLT = 11;
const SLOW_MOTION_SHOW = 0.75;
/** A Party Bus picks up everyone within this many metres */
const PARTY_RADIUS = 60;
const BORROWED_TIME = { above: 45, perSecond: 3 };
const POLICE_BLUE = '#4d8dff';
const TROUBLE_RED = '#ff3d57';
/** Time Is Money: dollars per second, how much dearer every ten seconds bought make it, and the smallest wallet it takes */
const TIME_SHOP = { price: 4, growth: 1.25, seconds: 5, minWallet: 25 };
const EVENT_STARTS: Record<DifficultyEventKind, string> = {
  rushHour: msg('EVENT: RUSH HOUR!'),
  rain: msg('EVENT: RAIN!'),
  roadWorks: msg('EVENT: ROAD WORKS!'),
};
const DEFAULT_FOG_COLOR = 0x9bd4f8;
const DEFAULT_SKY_LIGHT: SkyLight = { sky: 0xd9f2ff, ground: 0x5c6b4d, strength: 0.85 };

/**
 * Top-level Raxi game engine & state machine (§3.1–3.2).
 */
export class Game {
  public state: GameState = 'Boot';
  public readonly events = new EventBus();
  public readonly storage = new Storage();
  public readonly restrictedAuth = new RestrictedAuthManager();
  public readonly stats = new StatSystem();
  public readonly powerManager = new PowerManager(this.stats);
  public readonly shift = new Shift();
  public readonly spawner = new PassengerSpawner();
  public readonly shop = new Shop();
  public readonly audio = new AudioManager();

  private readonly renderer: THREE.WebGLRenderer;
  private readonly scene = new THREE.Scene();
  private readonly camera: THREE.PerspectiveCamera;
  private readonly sunLight: THREE.DirectionalLight;
  private readonly skyLight = new THREE.HemisphereLight();
  private readonly fog: THREE.Fog;
  /** Share of the draw distance in use, see reachAtSpeed */
  private reach = 1;

  public activeMapId: MapId = 'mikolow';
  private loadingMapId: MapId | null = null;

  private physics!: PhysicsWorld;
  private map!: MapDefinition;
  private city!: CityBuildResult;
  private readonly input: InputManager;
  private readonly vehicleStats: VehicleStats;
  public vehicle!: ArcadeVehicle;
  private readonly rumble = new Rumble();
  private vehicleVisual!: VehicleVisual;
  private chaseCam!: ChaseCamera;
  private readonly fx: EffectsManager;
  private readonly powerFx = new PowerFx();
  private powerWorld!: PowerWorld;
  private taxiFx!: TaxiFx;
  private readonly blood = new Blood();
  private lights!: TrafficLights;
  private traffic!: TrafficManager;
  private crashes!: Crashes;
  private police!: Police;
  private readonly crashFx: CrashFx;
  private readonly beacons = new Beacons();
  private readonly crashTime = new CrashTime();
  /** Seconds that the taxi has been sliding along something */
  private scraping = 0;
  private peds!: PedestriansManager;
  private readonly ui: UIManager;
  private readonly fullscreen: FullscreenManager;
  private fullscreenResizeTimer: number | null = null;
  private debugPanel!: DebugPanel;
  private readonly loop: Loop;
  private worldLoaded = false;

  private rng = new Rng(1);
  private specialFareRng = new Rng(1);
  private timeSec = 0;
  private garageMarkers: StopMarker[] = [];
  private stateTimer = 0;
  /** What goes on after the pause */
  private pausedFrom: GameState = 'Driving';
  /** Seconds left of the countdown after a pause */
  private resumeTimer = 0;
  private readonly adaptive = new AdaptiveResolution();
  private lowTimeTickAccum = 0;
  private blinkerTickAccum = 0;
  private nitroActive = false;
  /** Seconds left of a push from a power other than nitro */
  private surgeTimer = 0;
  private clockStopped = false;
  /** How fast the town and the clock run while the taxi keeps its pace */
  private worldPace = 1;
  /** Seconds left of a moment in which the town is slow */
  private slowTimer = 0;
  /** Seconds bought with Time Is Money in this shift */
  private secondsBought = 0;
  private readonly corners = new CornerWatch();
  /** Builds whose powers are dealt in this shift */
  private town: BuildId[] = [];
  private pairsFound: PowerPair[] = [];
  /** Pairs completed on a menu screen, to be shown once the taxi drives again */
  private pairsToShow: Array<{ pair: PowerPair; isNew: boolean }> = [];
  private readonly sense: PowerSense = { ...IDLE_SENSE };

  // Draft & shop UI state
  private currentDraftOffer: DraftOffer | null = null;
  private draftCountThisShift = 0;
  private draftRerollsRemaining = 1;
  private draftOnlyRare = false;
  private currentGarageName = 'Raxi Garage';
  private pendingShopReplaceOfferId: string | null = null;
  private pendingShopReplacePower: PowerDef | null = null;
  private garageStopTimer = 0;
  private garageCooldown = 0;
  /** The taxi was stopped by the police, and the wallet was too thin for the ticket */
  private arrested = false;
  private subscreenReturnTo: 'main' | 'pause' = 'main';

  // Route caching (§8.4: recompute every 0.5s for GPS minimap)
  private routeWaypoints: Array<{ x: number; y: number; z: number }> = [];
  private routeRecomputeTimer = 0;
  /** Where the route leads */
  private goal: { x: number; z: number } | null = null;

  // Stop progress HUD display
  private stopProgress = 0;
  private stopLabel = '';

  constructor(canvas: HTMLCanvasElement, uiRoot: HTMLElement) {
    applyShaderTweaks();
    // 1. Renderer & fixed daytime lighting (§6.3)
    const preset = GRAPHICS_PRESETS[this.storage.settings.graphicsPreset];
    this.renderer = new THREE.WebGLRenderer({
      canvas,
      antialias: preset.antialias,
      powerPreference: 'high-performance',
    });
    this.renderer.setSize(window.innerWidth, window.innerHeight);
    this.renderer.shadowMap.enabled = preset.shadows;
    this.renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    this.renderer.outputColorSpace = THREE.SRGBColorSpace;

    this.scene.background = new THREE.Color(0x82c8f5);
    this.fog = new THREE.Fog(DEFAULT_FOG_COLOR, preset.fogNear, preset.fogFar);
    this.scene.fog = this.fog;

    this.camera = new THREE.PerspectiveCamera(65, window.innerWidth / window.innerHeight, 0.3, 1100);

    this.scene.add(this.skyLight);

    this.sunLight = new THREE.DirectionalLight(0xfff6dc, 1.35);
    this.sunLight.position.set(120, 190, 90);
    this.sunLight.castShadow = preset.shadows;
    this.sunLight.shadow.mapSize.set(preset.shadowMapSize, preset.shadowMapSize);
    this.sunLight.shadow.camera.near = 20;
    this.sunLight.shadow.camera.far = 420;
    this.sunLight.shadow.bias = -0.0005;
    this.scene.add(this.sunLight);
    this.scene.add(this.sunLight.target);

    // 2. Persistent Input, Vehicle Stats, FX, and UI Manager
    this.input = new InputManager(this.storage.bindings);
    this.vehicleStats = new VehicleStats(this.stats);
    this.fx = new EffectsManager();
    this.crashFx = new CrashFx(this.fx, this.powerFx, (x, z) => this.map.heightMap.sample(x, z));
    this.scene.add(this.fx.group, this.powerFx.group, this.blood.group, this.crashFx.group, this.beacons.group);

    this.ui = new UIManager(uiRoot, {
      onNewShift: () => {
        if (this.loadingMapId) return;
        this.audio.unlock();
        this.audio.playClick();
        if (this.storage.offerHowTo) {
          this.storage.markHowToOffered();
          this.ui.showHowToOffer();
          return;
        }
        this.startNewShift();
      },
      onSelectMap: (mapId) => {
        void this.selectMap(mapId);
      },
      onResume: () => {
        this.audio.playClick();
        this.resume();
      },
      onContinueShift: () => {
        this.audio.unlock();
        this.audio.playClick();
        void this.continueShift();
      },
      onRestartShift: () => {
        this.audio.playClick();
        this.startNewShift();
      },
      onQuitToMenu: () => {
        this.audio.playClick();
        this.returnToMainMenu();
      },
      onOpenSettings: (from) => {
        this.audio.playClick();
        this.subscreenReturnTo = from;
        this.ui.showSettings(this.storage.settings, this.restrictedAuth.getState());
      },
      onOpenHowToPlay: (from) => {
        this.audio.playClick();
        this.subscreenReturnTo = from;
        this.storage.markHowToOffered();
        this.ui.showHowToPlay();
      },
      onOpenHighScores: () => {
        this.audio.playClick();
        this.ui.showHighScores(this.storage.highScores);
      },
      onOpenNotebook: () => {
        this.audio.playClick();
        this.ui.showNotebook(this.storage.pairs, this.storage.buildBests);
      },
      onCloseSubscreen: () => {
        this.audio.playClick();
        if (this.state === 'Paused' && this.subscreenReturnTo === 'pause') {
          this.ui.showPause();
        } else {
          this.showMainMenu();
        }
      },
      onToggleFullscreen: () => {
        this.audio.unlock();
        this.fullscreen.toggle();
      },
      onSetLanguage: (language) => {
        this.audio.playClick();
        this.storage.updateSettings({ language });
        setLanguage(language);
        this.ui.hud.refreshLanguage();
        this.input.touch.refreshLanguage();
        this.showMainMenu(undefined, language);
      },
      onUpdateSettings: (patch) => {
        this.applySettings(patch);
      },
      onMountRestrictedGoogleButton: (container) => {
        void this.restrictedAuth.mountGoogleSignInButton(container);
      },
      onRestrictedSignOut: () => {
        this.audio.playClick();
        this.restrictedAuth.signOut();
      },
      onPickDraftPower: (powerId, replaceSlotIndex) => {
        this.handleDraftPick(powerId, replaceSlotIndex);
      },
      onRerollDraft: () => {
        this.handleDraftReroll();
      },
      onSkipDraft: () => {
        this.handleDraftSkip();
      },
      onBuyShopOffer: (offerId, replaceSlotIndex) => {
        this.handleShopBuyOffer(offerId, replaceSlotIndex);
      },
      onBuyRepair: (pct) => {
        this.handleShopRepair(pct);
      },
      onBuyCleanse: (powerId) => {
        this.handleShopCleanse(powerId);
      },
      onBuyShopReroll: () => {
        this.handleShopReroll();
      },
      onShopLeaveToBreak: () => {
        this.audio.playClick();
        this.garageCooldown = 3.0;
        this.setState('Break');
      },
      onShopBackToWork: () => {
        this.audio.playClick();
        this.beginExitBreak();
      },
    });

    this.fullscreen = new FullscreenManager({
      onChange: (_isFullscreen, didExit) => {
        const fsState = this.fullscreen.getState();
        this.ui.setFullscreenState(fsState);
        this.input.touch.setFullscreenState(fsState);
        this.onResize();
        if (this.fullscreenResizeTimer !== null) {
          window.clearTimeout(this.fullscreenResizeTimer);
        }
        // Catch delayed mobile browser system bar animations
        this.fullscreenResizeTimer = window.setTimeout(() => {
          this.fullscreenResizeTimer = null;
          this.onResize();
        }, 160);

        if (didExit) this.pauseIfPlaying();
      },
    });
    this.input.touch.setFullscreenHandler(() => {
      this.audio.unlock();
      this.fullscreen.toggle();
    });
    const initialFsState = this.fullscreen.getState();
    this.ui.setFullscreenState(initialFsState);
    this.input.touch.setFullscreenState(initialFsState);
    this.ui.hud.showAbilitiesOn(this.input.touch.abilityButtons, '');
    this.events.on('power:activated', () => this.input.touch.buzz(35));
    this.events.on('car:repaired', ({ amount }) => this.mendDents(amount));
    this.powerManager.onActivated = (ev) => this.events.emit('power:activated', ev);

    // 3. Build initial selected map world, physics, vehicle, traffic, peds, & debug panel
    this.loadMap(this.storage.settings.selectedMap);

    // 4. Apply saved graphics & audio settings and sync restricted auth changes
    this.applySettings(this.storage.settings);
    this.restrictedAuth.subscribe((authState) => {
      this.audio.setSpecialSoundsEnabled(this.isSpecialFareSoundsActive());
      this.updateGarageName();
      if (this.ui.activeScreen === 'settings') {
        this.ui.showSettings(this.storage.settings, authState);
      }
    });

    // 8. Wire window events (resize + F11 fullscreen + audio unlock)
    window.addEventListener('resize', () => this.onResize());
    window.addEventListener('keydown', (e) => {
      this.audio.unlock();
      if (e.code === 'F11') {
        e.preventDefault();
        this.fullscreen.toggle();
      }
    });
    window.addEventListener('pointerdown', () => this.audio.unlock());
    // A call, another app or another tab: nobody is driving any more, and the phone may close the page
    document.addEventListener('visibilitychange', () => {
      if (document.hidden) this.leavePage();
    });
    window.addEventListener('pagehide', () => this.leavePage());

    // 9. Expose debug handle on window
    if (typeof window !== 'undefined') {
      (window as unknown as { __RAXI__: Game }).__RAXI__ = this;
    }

    // 10. Start main loop & show Main Menu
    this.loop = new Loop({
      fixedUpdate: (dt) => this.fixedUpdate(dt),
      render: (alpha, dt, realDt) => this.renderFrame(alpha, dt, realDt),
    });

    this.returnToMainMenu();
    this.loop.start();
  }

  private getMapSpawn(): { x: number; y: number; z: number; yaw: number } {
    const s = this.map.spawn ?? { x: 0, z: 65, yaw: 0 };
    const groundY = this.map.heightMap.sample(s.x, s.z);
    return { x: s.x, y: groundY + 1.0, z: s.z, yaw: s.yaw };
  }

  public async selectMap(mapId: MapId): Promise<void> {
    this.audio.unlock();
    this.audio.playClick();
    if (this.loadingMapId) return;
    if (this.activeMapId !== mapId) {
      this.loadingMapId = mapId;
      this.ui.setMapLoading(mapId, 'loading');
      try {
        await loadWorldAssets(mapId);
        this.loadMap(mapId);
        this.storage.updateSettings({ selectedMap: mapId });
      } catch (err) {
        console.error(`Could not load the map "${mapId}"`, err);
        this.ui.setMapLoading(mapId, 'failed');
        return;
      } finally {
        this.loadingMapId = null;
      }
    }
    if (this.state === 'MainMenu' && this.ui.activeScreen === 'main') this.showMainMenu(mapId);
  }

  public loadMap(mapId: MapId): void {
    if (this.worldLoaded) {
      this.scene.remove(this.city.root);
      disposeObject3D(this.city.root);
      for (const tex of Object.values(this.city.textures)) {
        tex.dispose();
      }
      this.city.dispose?.();

      this.scene.remove(this.lights.group);
      disposeObject3D(this.lights.group);

      this.scene.remove(this.traffic.group);
      disposeObject3D(this.traffic.group);

      this.scene.remove(this.peds.group);
      disposeObject3D(this.peds.group);
      this.peds.dispose();

      this.taxiFx.dispose();
      this.scene.remove(this.taxiFx.group);
      disposeObject3D(this.taxiFx.group);

      this.vehicleVisual.dispose();
      this.scene.remove(this.vehicleVisual.root);
      disposeObject3D(this.vehicleVisual.root);

      this.powerWorld.reset();
      this.scene.remove(this.powerWorld.group);
      disposeObject3D(this.powerWorld.group);

      this.fx.clearSkids();
      this.spawner.reset();
      this.physics.dispose();
    }

    this.activeMapId = mapId;
    this.physics = new PhysicsWorld();
    this.map = createMapById(mapId);
    this.city = buildWorld(this.map, this.physics);
    this.updateGarageName();
    this.garageMarkers = this.map.garages.map((g) => {
      const { heightMap } = this.map;
      const marker = new StopMarker('garage', 'Repair', GARAGE_COLOR, (x, z) => heightMap.sample(x, z));
      marker.place(g.x, heightMap.sample(g.x, g.z), g.z, GARAGE_MARKER_RADIUS);
      this.city.root.add(marker.group);
      return marker;
    });
    this.scene.add(this.city.root);
    this.fog.color.set(this.city.fogColor ?? DEFAULT_FOG_COLOR);
    const light = this.city.skyLight ?? DEFAULT_SKY_LIGHT;
    this.skyLight.color.set(light.sky);
    this.skyLight.groundColor.set(light.ground);
    this.skyLight.intensity = light.strength;

    const spawn = this.getMapSpawn();
    this.vehicle = new ArcadeVehicle(
      this.physics,
      this.vehicleStats,
      this.map.heightMap,
      new THREE.Vector3(spawn.x, spawn.y + 0.2, spawn.z),
      spawn.yaw
    );
    const { paved } = this.city;
    this.vehicle.isPavedAt = (x, z) => paved.isPaved(x, z);
    this.vehicle.isOffRoadCar = this.powerManager.has('local_knowledge');
    this.blood.moveTo(this.map.heightMap);
    this.vehicleVisual = new VehicleVisual(this.vehicle, this.events, this.blood.stains);
    this.vehicleVisual.rumble = this.rumble;
    this.scene.add(this.vehicleVisual.root);
    // Only static colliders around the taxi need to be live in the physics broad phase.
    const streamBody = this.vehicle.body;
    this.physics.setStreamingFocus(() => streamBody.translation());

    this.chaseCam = new ChaseCamera(this.camera, this.physics);
    this.chaseCam.shakeEnabled = this.storage.settings.cameraShake;
    this.chaseCam.rumble = this.rumble;
    this.chaseCam.snapToVehicle(this.vehicle);

    this.lights = new TrafficLights(this.map);
    this.scene.add(this.lights.group);

    this.traffic = new TrafficManager(this.map, this.physics, this.lights);
    this.scene.add(this.traffic.group);
    this.crashes = new Crashes(this.physics, this.vehicle, this.traffic);
    this.police = new Police(this.map, this.physics, this.traffic, this.vehicle);
    this.crashFx.clear();

    this.peds = new PedestriansManager(this.map, this.physics);
    this.peds.seatPeople(this.city.benchSeats ?? []);
    this.vehicle.liftAt = (x, z) => this.peds.casualties?.liftAt(x, z) ?? 0;
    this.traffic.peopleLying = this.peds.casualties?.lying ?? [];
    this.scene.add(this.peds.group);

    const { heightMap } = this.map;
    this.powerFx.setGround((x, z) => heightMap.sample(x, z));
    this.powerWorld = new PowerWorld({
      map: this.map,
      physics: this.physics,
      vehicle: this.vehicle,
      traffic: this.traffic,
      police: this.police,
      powers: this.powerManager,
      fx: this.powerFx,
      nextStop: () => {
        const fare = this.nearestFare();
        return fare && { x: fare.destinationX, z: fare.destinationZ };
      },
      steering: () => this.input.state.steer,
      locatePart: (powerId, piece, into) => this.vehicleVisual.locatePart(powerId, piece, into),
      shake: (intensity, seconds) => this.chaseCam.addShake(intensity, seconds),
      onWreck: (car) => this.onCarWrecked(car),
      snapCamera: () => this.chaseCam.snapToVehicle(this.vehicle),
    });
    this.scene.add(this.powerWorld.group);
    this.taxiFx = new TaxiFx({
      events: this.events,
      effects: this.fx,
      fx: this.powerFx,
      powers: this.powerManager,
      shift: this.shift,
      sense: this.sense,
      vehicle: this.vehicle,
      visual: this.vehicleVisual,
      groundAt: (x, z) => heightMap.sample(x, z),
    });
    this.scene.add(this.taxiFx.group);

    if (this.debugPanel) {
      this.debugPanel.rebuildForMap(this.physics, this.map);
    } else {
      this.debugPanel = new DebugPanel(
        this.scene,
        this.physics,
        this.map,
        this.vehicleStats.config,
        {
          addTime: (s) => this.grantTime(s, 'Debug'),
          addCash: (n) => this.grantCash(n),
          setCondition: (pct) => {
            this.shift.condition.setCondition(pct);
            this.vehicleStats.perfMult = this.shift.condition.performanceMult;
          },
          toggleBreak: () => this.handleBreakToggle(),
          givePower: (id) => {
            const res = this.powerManager.acquire(id, this.makePowerCtx());
            if (res.ok) {
              this.syncPowerFlags();
              this.notePairs(id, res.stacks);
              this.ui.hud.showPopup(`GIVEN: ${id.toUpperCase()}`, '#00e5ff');
            }
          },
          spawnPassenger: (type) => this.debugSpawnPassenger(type),
          teleportTo: (x, y, z) => {
            this.vehicle.setPositionAndYaw(x, y, z, 0);
            this.chaseCam.snapToVehicle(this.vehicle);
          },
          setTier: (t) => {
            this.shift.difficulty.tier = t;
            this.ui.hud.showPopup(`TIER SET TO ${t}`, '#ffcc00');
          },
          openDraft: () => this.openPowerDraft(),
          callPolice: () => this.police.call(),
          startShiftWithSeed: (seed) => this.startNewShift(seed),
        }
      );
    }

    this.routeWaypoints = [];
    this.routeRecomputeTimer = 0;
    this.worldLoaded = true;
  }

  private onResize(): void {
    const w = window.innerWidth;
    const h = window.innerHeight;
    this.camera.aspect = w / h;
    this.camera.updateProjectionMatrix();
    this.renderer.setSize(w, h);
  }

  private isSpecialFareSoundsActive(): boolean {
    return this.restrictedAuth.isAuthorized() && this.storage.settings.specialFareSounds;
  }

  private updateGarageName(): void {
    setGarageName(
      this.city.root,
      this.restrictedAuth.isAuthorized() && this.storage.settings.taniArmaniSign
    );
  }

  private applySettings(patch: Partial<GameSettings>): void {
    const safePatch: Partial<GameSettings> = { ...patch };
    if ('specialFareSounds' in safePatch && !this.restrictedAuth.isAuthorized()) {
      delete safePatch.specialFareSounds;
    }
    if ('taniArmaniSign' in safePatch && !this.restrictedAuth.isAuthorized()) {
      delete safePatch.taniArmaniSign;
    }
    this.storage.updateSettings(safePatch);
    const s = this.storage.settings;
    const preset = GRAPHICS_PRESETS[s.graphicsPreset];

    this.audio.setVolumes(s.masterVolume, s.sfxVolume);
    this.audio.setSpecialSoundsEnabled(this.isSpecialFareSoundsActive());
    this.updateGarageName();
    this.chaseCam.shakeEnabled = s.cameraShake;
    this.input.touch.steerSensitivity = s.touchSensitivity;
    this.input.touch.vibration = s.touchVibration;
    this.input.autoGas.enabled = s.touchAutoGas;
    this.ui.hud.setVignette(preset.vignette);
    this.fx.setMaxParticles(preset.maxParticles);
    const particles = preset.maxParticles / GRAPHICS_PRESETS.high.maxParticles;
    this.powerFx.glow.setLimit(particles);
    this.crashFx.amount = Math.max(0.3, Math.min(1, particles));

    if (!s.adaptiveResolution || 'graphicsPreset' in patch || 'resolutionScale' in patch) this.adaptive.reset();
    this.syncPixelRatio();
    const { shadow } = this.sunLight;
    if (shadow.mapSize.x !== preset.shadowMapSize) {
      shadow.mapSize.set(preset.shadowMapSize, preset.shadowMapSize);
      shadow.map?.dispose(); // three.js makes a new one of the right size
      shadow.map = null;
    }
    this.renderer.shadowMap.enabled = preset.shadows;
    this.sunLight.castShadow = preset.shadows;

    const r = preset.shadowRange;
    const sc = shadow.camera;
    sc.left = -r;
    sc.right = r;
    sc.top = r;
    sc.bottom = -r;
    sc.updateProjectionMatrix();
  }

  private syncPixelRatio(): void {
    const { resolutionScale } = this.storage.settings;
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2) * resolutionScale * this.adaptive.scale);
  }

  private showMainMenu(focusMapId?: MapId, focusLanguage?: Language): void {
    const { stats } = this.storage;
    this.ui.showMainMenu(stats, this.activeMapId, loadShift()?.score ?? null, focusMapId, focusLanguage);
  }

  private pauseIfPlaying(): void {
    // The shift is as good as over
    if (this.arrested) return;
    if (['ShiftIntro', 'Driving', 'Break', 'BreakEnding', 'Resuming', 'Busted'].includes(this.state)) this.setState('Paused');
  }

  private leavePage(): void {
    this.pauseIfPlaying();
    this.saveShift();
  }

  /** Goes on where the pause began. Whoever was driving gets a countdown to find the controls again. */
  private resume(): void {
    const { pausedFrom } = this;
    if (pausedFrom === 'Driving' || pausedFrom === 'Break') {
      this.resumeTimer = BALANCE.resumeCountdownSeconds;
      this.setState('Resuming');
    } else {
      this.setState(pausedFrom);
    }
  }

  private setState(next: GameState): void {
    const prev = this.state;
    this.state = next;
    if (next === 'Paused' && prev !== 'Resuming') this.pausedFrom = prev;
    this.events.emit('state:change', { from: prev, to: next });

    const drivingHud =
      next === 'ShiftIntro' ||
      next === 'Resuming' ||
      next === 'Driving' ||
      next === 'Break' ||
      next === 'BreakEnding' ||
      next === 'Busted' ||
      next === 'ShiftEnding';

    if (drivingHud) {
      this.ui.hideScreen();
      this.ui.hud.setVisible(true);
      this.input.touch.setVisible(true);
      if (next === 'ShiftIntro') {
        this.input.autoGas.reset();
        this.ui.hud.showLegend();
        this.ui.hud.showMobileFullscreenPromptIfNeeded();
      }
    } else if (next === 'Paused') {
      this.input.touch.setVisible(false);
      this.saveShift();
      this.ui.showPause();
    } else if (next === 'MainMenu') {
      this.input.touch.setVisible(false);
      this.showMainMenu();
    } else {
      this.input.touch.setVisible(false);
    }

    this.fullscreen.setWakeLockActive(drivingHud);

  }

  public returnToMainMenu(): void {
    this.stopPowerEffects();
    this.audio.stopSpecialSounds();
    this.setState('MainMenu');
  }

  /** Everything a power has switched on goes back to normal, and what it put on the road goes away. */
  private stopPowerEffects(): void {
    this.worldPace = 1;
    this.slowTimer = 0;
    this.corners.reset();
    this.nitroActive = false;
    this.surgeTimer = 0;
    this.clockStopped = false;
    this.vehicle.cancelStunts();
    this.powerWorld.reset();
    this.powerFx.clear();
    this.taxiFx.clear();
  }

  /** Keeps the shift for after a reload. Before the first passenger there is nothing to keep. */
  private saveShift(draftWaits = false): void {
    const inShift = ['Driving', 'Break', 'BreakEnding', 'Shop', 'Resuming', 'Paused', 'Busted'].includes(this.state);
    if (!inShift || !this.shift.firstPickupMade || this.arrested) return;
    const { x, y, z } = this.vehicle.currPosition;
    const { longestDrift, maxAirtime } = this.vehicle.drift;
    storeShift({
      version: 1,
      mapId: this.activeMapId,
      seed: this.shift.seed,
      score: this.shift.score,
      progress: saveProgress(this.shift),
      powers: this.powerManager.save(),
      shop: this.shop.save(),
      rng: scalarsOf(this.rng),
      specialFareRng: scalarsOf(this.specialFareRng),
      spawner: scalarsOf(this.spawner),
      taxi: { x, y, z, yaw: this.vehicle.getYaw(), distanceDriven: this.vehicle.distanceDriven, longestDrift, maxAirtime },
      secondsBought: this.secondsBought,
      draftCount: this.draftCountThisShift,
      draftRerolls: this.draftRerollsRemaining,
      pairsFound: this.pairsFound.map((pair) => pair.id),
      onBreak: this.shift.breakMode.active,
      draftWaits,
      wanted: this.police.save(),
    });
  }

  private async continueShift(): Promise<void> {
    const save = loadShift();
    if (!save || this.loadingMapId) return;
    if (save.mapId !== this.activeMapId) {
      await this.selectMap(save.mapId);
      if (this.activeMapId !== save.mapId || this.state !== 'MainMenu') return;
    }
    try {
      this.startNewShift(save.seed, save);
    } catch (err) {
      console.error('Could not continue the saved shift', err);
      clearShift();
      this.returnToMainMenu();
    }
  }

  /** The part of a saved shift that has to be there before the taxi is put on the road. */
  private restoreShift(save: ShiftSave): void {
    restoreProgress(this.shift, save.progress);
    this.powerManager.restore(save.powers);
    this.shop.restore(save.shop);
    restoreScalars(this.rng, save.rng);
    restoreScalars(this.specialFareRng, save.specialFareRng);
    restoreScalars(this.spawner, save.spawner);
    this.secondsBought = save.secondsBought;
    this.draftCountThisShift = save.draftCount;
    this.draftRerollsRemaining = save.draftRerolls;
    this.pairsFound = PAIRS.filter((pair) => save.pairsFound.includes(pair.id));
    const { distanceDriven, longestDrift, maxAirtime } = save.taxi;
    this.vehicle.distanceDriven = distanceDriven;
    Object.assign(this.vehicle.drift, { longestDrift, maxAirtime });
    this.vehicleStats.perfMult = this.shift.condition.performanceMult;
    if (save.onBreak) this.shift.breakMode.start();
    const blocked = this.shift.difficulty.activeEvent?.blockedEdgeIds ?? [];
    for (const id of blocked) this.map.graph.setEdgeBlocked(id, true);
    this.city.setRoadWorksVisible(blocked);
  }

  public startNewShift(forcedSeed?: number, save?: ShiftSave): void {
    const seed = forcedSeed ?? Math.floor(Math.random() * 899999 + 100000);
    this.rng = new Rng(seed);
    this.specialFareRng = this.rng.fork('special_fare');
    this.audio.stopSpecialSounds();
    // Takes a tenth of a second the first time, which would show in the middle of a drive
    this.audio.bodies.prepare();
    this.shift.reset(seed);
    this.powerManager.reset();
    this.shop.reset();
    this.spawner.reset();
    this.police.reset();
    this.arrested = false;
    this.ui.hud.showTicket(null);
    this.traffic.reset();
    this.crashes.reset();
    this.crashFx.clear();
    this.crashTime.reset();
    this.scraping = 0;
    this.vehicleVisual.mendDents(0);
    this.peds.reset();
    this.lights.reset();
    this.fx.clearSkids();
    this.blood.clear();
    this.map.graph.clearAllBlocked();
    this.city.setRoadWorksVisible([]);

    this.stopPowerEffects();
    Object.assign(this.sense, IDLE_SENSE);
    this.town = pickTown(this.rng.fork('town'));
    this.pairsFound = [];
    this.pairsToShow = [];
    this.secondsBought = 0;
    this.draftCountThisShift = 0;
    this.draftRerollsRemaining = Math.round(this.stats.get('draft.rerolls'));
    this.draftOnlyRare = false;
    this.currentDraftOffer = null;
    this.pendingShopReplaceOfferId = null;
    this.pendingShopReplacePower = null;
    this.garageStopTimer = 0;
    this.garageCooldown = 0;
    this.routeWaypoints = [];
    this.routeRecomputeTimer = 0;

    this.vehicle.drift.reset();
    this.vehicle.distanceDriven = 0;
    this.vehicle.cancelBlinker();
    this.vehicleStats.perfMult = 1.0;
    this.vehicleStats.rainGripMult = 1.0;
    if (save) this.restoreShift(save);
    this.syncPowerFlags();

    // Spawn taxi at active map's starting road position, or where it was left
    const spawn = save?.taxi ?? this.getMapSpawn();
    this.vehicle.setPositionAndYaw(spawn.x, spawn.y, spawn.z, spawn.yaw);
    this.vehicle.park();
    this.chaseCam.snapToVehicle(this.vehicle);
    this.police.restore(save?.wanted);

    // Spawn initial batch of waiting passengers around downtown
    this.spawner.update({
      dt: 0,
      playerX: spawn.x,
      playerZ: spawn.z,
      tier: this.shift.tier,
      map: this.map,
      rng: this.rng,
      celebrityChauffeurOwned: this.powerManager.has('celebrity_chauffeur'),
      allowShortcuts: this.powerManager.has('local_knowledge'),
      paused: this.shift.breakMode.active,
    });

    // The shift clock waits for the first passenger pickup.
    this.shift.timer.setFrozen(!this.shift.firstPickupMade || this.shift.breakMode.active);

    // The countdown hides the pause this takes
    preloadPowerPictures();
    warmUp(this.renderer, this.scene, this.camera);

    this.stateTimer = BALANCE.shiftIntroSeconds;
    this.events.emit('shift:start', { seed });
    this.setState('ShiftIntro');
    this.audio.startEngine();
    if (save?.draftWaits) this.openPowerDraft();
  }

  private makePowerCtx(): PowerCtx {
    return {
      addTime: (s, reason) => this.grantPowerTime(s, reason),
      addCappedTime: (powerId, s, reason) => this.grantPowerTime(this.powerManager.rationTime(powerId, s), reason),
      subtractTime: (s) => {
        this.shift.timer.subtract(s);
        this.ui.hud.showTimeFloat(-s);
      },
      addCash: (n) => this.grantCash(n),
      lendCash: (n) => {
        const lent = this.shift.wallet.lend(n);
        this.emitWalletChange(lent);
      },
      takeCash: (n) => {
        const taken = this.shift.wallet.deductPenalty(n);
        if (taken > 0) this.emitWalletChange(-taken);
        return taken;
      },
      damageCar: (pct) => this.applyCarDamage(pct, 'power'),
      repairCar: (pct) => {
        const rep = this.shift.condition.repair(pct);
        this.vehicleStats.perfMult = this.shift.condition.performanceMult;
        this.events.emit('car:repaired', { amount: rep, condition: this.shift.condition.condition });
      },
      addStyle: (pts, label) => {
        const mult = this.stats.get('style.mult') * this.shift.difficulty.rainStyleMultiplier;
        const award = this.shift.style.addEvent('power', pts, mult, label ?? t('BONUS'));
        for (const f of this.shift.activeFares) f.stylePoints += award.points;
        this.ui.hud.showPopup(award.label, '#00e5ff');
      },
      addStyleRating: (ratingFraction, label) => {
        if (ratingFraction <= 0) return;
        const mult =
          this.stats.get('style.mult') *
          this.shift.difficulty.rainStyleMultiplier *
          this.shift.style.comboMult *
          this.shift.style.activeStuntMult;
        let displayPts = Math.round(BALANCE.styleNearMissPoints * mult);
        if (this.shift.activeFares.length > 0) {
          displayPts = Math.round(
            addFareStyleFraction(this.shift.activeFares[0], ratingFraction * mult)
          );
          for (let i = 1; i < this.shift.activeFares.length; i++) {
            addFareStyleFraction(this.shift.activeFares[i], ratingFraction * mult);
          }
        }
        this.shift.style.addPassivePoints(displayPts);
        if (label) {
          this.ui.hud.showPopup(`${label} +${displayPts}`, '#00e5ff');
        }
      },
      activateStuntBoost: () => this.shift.style.activateStuntBoost(),
      showPopup: (text, color, big) => this.ui.hud.showPopup(text, color, big),
      pushTrafficAround: (radius, force) => {
        const p = this.vehicle.currPosition;
        this.powerFx.shockwave(p.x, p.y, p.z, radius);
        this.chaseCam.addShake(0.8, 0.35);
        this.audio.playPower('boom');
        const blasted = this.traffic.pushTrafficAround(p.x, p.z, radius, force);
        this.powerWorld.wreckAll(blasted);
        return blasted.length;
      },
      setGhost: (enabled) => this.vehicle.setGhost(enabled),
      setWorldPace: (pace) => {
        this.worldPace = pace;
      },
      slowWorld: (powerId, seconds) => {
        const saved = 1 - SLOW_WORLD;
        this.slowTimer = Math.max(this.slowTimer, this.powerManager.rationTime(powerId, seconds * saved) / saved);
      },
      setNitroActive: (enabled) => {
        this.nitroActive = enabled;
        this.events.emit('vehicle:boost', { active: enabled });
      },
      playNitroGrunt: () => this.audio.playGrunt(),
      hopCar: (heightMeters) => {
        this.vehicle.hop(heightMeters);
        this.audio.playPower('hydraulics');
      },
      surge: (seconds) => this.surge(seconds),
      bounceOff: () => this.vehicle.bounceOff(),
      setClockStopped: (stopped) => {
        this.clockStopped = stopped;
      },
      reduceActiveCooldowns: (seconds) => {
        this.powerManager.reduceAllCooldowns(seconds);
      },
      rechargeAbilities: () => this.powerManager.rechargeAll(),
      addDraftRerolls: (count) => {
        this.draftRerollsRemaining += count;
      },
      grantRandomPowers: (count) => this.grantRandomPowers(count),
      playSound: (sound) => this.audio.playPower(sound),
      counter: (key) => this.powerManager.getCounter(key),
      setCounter: (key, value) => this.powerManager.setCounter(key, value),
      gain: (number, amount) => changeNumber(this.powerManager, number, amount),
      curseBite: this.powerManager.bite,
      curses: this.powerManager.curseCount,
      sense: this.sense,
      world: this.powerWorld,
      rng: this.rng,
    };
  }

  private surge(seconds: number): void {
    if (this.powerManager.has('tailwind')) {
      seconds *= LONGER_BOOST;
      changeNumber(this.powerManager, 'momentum', 1);
      // A small push is lost behind a big one, so it makes the big one last longer instead
      const big = ['rocket_booster', 'nitro_tank'].map((id) => this.powerManager.getSlot(id)).find((s) => s?.isActive);
      if (big) {
        big.activeRemaining += seconds;
        return;
      }
    }
    this.surgeTimer = Math.max(this.surgeTimer, seconds);
  }

  /** Powers give a little less time with every tier, like the passengers do. */
  private grantPowerTime(seconds: number, reason = ''): number {
    const granted = Math.max(0, seconds) * computeDecay(this.shift.tier);
    this.grantTime(granted, reason);
    return granted;
  }

  private onCarWrecked({ x, y, z }: { x: number; y: number; z: number }): void {
    // On a break nothing counts
    if (this.state !== 'Driving') return;
    changeNumber(this.powerManager, 'scrap', 1);
    this.grantCash(BALANCE.wreckCash);
    this.events.emit('car:wrecked', { x, y, z });
    this.powerManager.dispatch('car:wrecked', { x, y, z }, this.makePowerCtx());
  }

  /** What powers get to know about the shift, looked at once per step. */
  private updateSense(): void {
    const { vehicle, shift, sense } = this;
    sense.speedKmh = vehicle.speed * 3.6;
    sense.throttle = this.input.state.throttle;
    sense.braking = vehicle.isBraking;
    sense.drifting = vehicle.drift.isDrifting;
    sense.airborne = vehicle.drift.isAirborne;
    sense.timeLeft = shift.timer.remaining;
    sense.wallet = shift.wallet.balance;
    sense.condition = shift.condition.condition;
    sense.fares = shift.activeFares.length;
    sense.parUsed = shift.activeFares.reduce((most, f) => Math.max(most, f.elapsed / f.parTime), 0);
    sense.event = shift.difficulty.activeEvent?.kind ?? null;
    sense.stunt = shift.style.activeStuntMult;
    sense.wanted = this.police.wanted.phase !== 'clear';
    sense.hunted = this.police.wanted.phase === 'chase';
    sense.onBreak = this.state === 'Break';
    // Only looked at while the taxi is at work
    if (sense.onBreak) sense.oncoming = false;
  }

  /** Mystery Crate: gear only, because an ability would need a free slot. */
  private grantRandomPowers(count: number): PowerDef[] {
    const pool = eligiblePowers(this.powerManager.registry, this.powerManager, this.shift.tier, this.town).filter(
      (p) => !p.active && p.id !== 'mystery_crate'
    );
    const picker = new PowerPicker(this.rng, this.powerManager, this.shift.tier);
    const found: PowerDef[] = [];
    for (let i = 0; i < count; i++) {
      const power = picker.pick(pool, picker.leaning(null));
      if (power) found.push(power);
    }
    for (const power of found) {
      const { stacks } = this.powerManager.acquire(power.id, this.makePowerCtx());
      this.notePairs(power.id, stacks);
    }
    this.syncPowerFlags();
    return found;
  }

  /** Remembers the pairs that a new power completes. */
  private notePairs(powerId: string, stacks: number): void {
    if (stacks !== 1) return;
    for (const pair of pairsWith(powerId, (id) => this.powerManager.has(id))) {
      const isNew = this.storage.addPair(pair.id);
      if (isNew) this.pairsFound.push(pair);
      this.pairsToShow.push({ pair, isNew });
    }
  }

  private showPairs(): void {
    for (const { pair, isNew } of this.pairsToShow) {
      this.ui.hud.showPair(pair, isNew);
      this.audio.playPower(isNew ? 'page' : 'ding');
    }
    this.pairsToShow = [];
  }

  /** Tells the other systems about powers that change how they work. */
  private syncPowerFlags(): void {
    this.vehicle.hasRollCage = this.powerManager.has('roll_cage');
    this.vehicle.isOffRoadCar = this.powerManager.has('local_knowledge');
    this.vehicle.hasBulldozer = this.powerManager.has('bulldozer_bumper');
    this.vehicle.hasPaddedBumper = this.powerManager.has('blast_shield');
    // Higher on its new legs, so that they show in the wheel arches
    this.vehicle.stance = this.powerManager.has('moon_springs') ? 0.15 : this.powerManager.has('hydraulics') ? 0.07 : 0;
    const disco = this.powerManager.has('disco_ball');
    this.shift.style.comboWindow = BALANCE.styleComboWindow * (disco ? BALANCE.discoComboWindowMult : 1);
    this.shift.style.comboMax = disco ? BALANCE.discoComboMax : BALANCE.styleComboMax;
    this.vehicleVisual.parts.setOwned(this.powerManager);
  }

  private grantTime(seconds: number, reason: string): void {
    if (seconds <= 0) return;
    this.shift.timer.add(seconds);
    if (seconds >= 0.4) {
      this.ui.hud.showTimeFloat(seconds);
    }
    this.events.emit('timer:bonus', { seconds, reason });
  }

  private grantCash(amount: number): void {
    this.emitWalletChange(this.shift.wallet.earn(amount));
  }

  private emitWalletChange(delta: number): void {
    this.events.emit('wallet:change', {
      wallet: this.shift.wallet.balance,
      score: this.shift.score,
      delta,
    });
  }

  private fixedUpdate(dt: number): void {
    this.input.forwardSpeed = this.vehicle.forwardSpeed;
    const input = this.input.update(dt);
    this.input.touch.setForwardSpeed(this.vehicle.forwardSpeed);
    this.timeSec += dt;

    // Menu navigation when paused/menu/draft/shop/shiftOver
    if (
      this.state === 'MainMenu' ||
      this.state === 'Paused' ||
      this.state === 'Draft' ||
      this.state === 'Shop' ||
      this.state === 'ShiftOver'
    ) {
      if (this.state === 'Paused' && input.pause) {
        this.resume();
        return;
      }
      this.ui.handleMenuInput(input);
      return;
    }

    // Nothing moves until the countdown after a pause is over
    if (this.state === 'Resuming') {
      this.resumeTimer -= dt;
      if (input.pause) this.setState('Paused');
      else if (this.resumeTimer <= 0) this.setState(this.pausedFrom);
      return;
    }

    this.traffic.rememberPoses();

    // ShiftIntro (3-2-1): keep suspension active with controls locked so car sits planted
    if (this.state === 'ShiftIntro') {
      this.stateTimer -= dt;
      this.coast(dt);
      if (this.stateTimer <= 0) {
        this.vehicle.drift.reset();
        this.audio.playPickupChime();
        this.ui.hud.showPopup(t('GO!!'), '#00e676', true);
        if (!this.shift.firstPickupMade) {
          this.ui.hud.showPopup(t('Pick up a passenger to start the clock'), '#00e5ff');
        }
        this.setState(this.shift.breakMode.active ? 'Break' : 'Driving');
      }
      return;
    }

    // BreakEnding (1s Back to work countdown)
    if (this.state === 'BreakEnding') {
      this.coast(dt);
      if (this.shift.breakMode.tickExit(dt)) this.backToWork();
      return;
    }

    // Stopped by the police: they write the ticket
    if (this.state === 'Busted') {
      this.stateTimer -= dt;
      this.coast(dt);
      if (input.pause && !this.arrested) this.setState('Paused');
      else if (this.stateTimer <= 0) this.afterTicket();
      return;
    }

    // ShiftEnding (2s car coasts to stop before Shift Over)
    if (this.state === 'ShiftEnding') {
      this.stateTimer -= dt;
      this.coast(dt);
      if (this.stateTimer <= 0) {
        this.finishShift();
      }
      return;
    }

    // Active play states: Driving or Break
    const inBreak = this.state === 'Break';

    if (input.pause) {
      this.setState('Paused');
      return;
    }

    // Toggle Shop Break (B)
    if (input.shopBreak) {
      this.handleBreakToggle();
      if (this.state !== 'Driving' && this.state !== 'Break') return;
    }

    // On a break powers work as usual, but there is nothing to earn with them
    const powerCtx = inBreak ? this.withoutPay(this.makePowerCtx()) : this.makePowerCtx();
    if (this.pairsToShow.length > 0) this.showPairs();

    // Blinkers (Z / X)
    if (input.indicatorLeft) {
      const side = this.vehicle.toggleBlinker('left');
      this.audio.playBlinkerTick();
      this.events.emit('vehicle:blinker', { side });
    }
    if (input.indicatorRight) {
      const side = this.vehicle.toggleBlinker('right');
      this.audio.playBlinkerTick();
      this.events.emit('vehicle:blinker', { side });
    }
    if (this.vehicle.blinker !== 'off') {
      this.blinkerTickAccum += dt;
      if (this.blinkerTickAccum >= 0.45) {
        this.blinkerTickAccum = 0;
        this.audio.playBlinkerTick();
      }
    }

    // Horn (H)
    if (input.horn) {
      const loud = this.powerManager.has('loud_horn');
      this.audio.playHorn(loud);
      this.traffic.reactToHorn(
        this.vehicle.currPosition.x,
        this.vehicle.currPosition.z,
        this.vehicle.forwardDir.x,
        this.vehicle.forwardDir.z,
        loud
      );
      if (loud) {
        const horns = this.vehicle.currPosition.clone().addScaledVector(this.vehicle.forwardDir, 1.4);
        horns.y += 0.8;
        this.powerFx.honk(horns, this.vehicle.forwardDir, this.vehicle.speed);
      }
      this.events.emit('vehicle:horn', { loud });
    }

    // Active abilities (Q / E / F / Shift for Nitro)
    this.updateSense();
    this.powerManager.onBreak = inBreak;
    [input.ability1, input.ability2, input.ability3].forEach((pressed, slot) => {
      if (pressed) this.powerManager.tryActivateSlot(slot, powerCtx);
    });
    if (input.boost) this.powerManager.tryActivateNitroByBoostKey(powerCtx);

    // 1. Powers tick (at the taxi's pace, so bullet time lasts 4 real seconds)
    const recharging = this.powerManager.activeSlots.map((slot) => (slot && slot.cooldownRemaining > 0 ? slot : null));
    this.powerManager.tick(dt, powerCtx);
    if (recharging.some((slot) => slot && slot.cooldownRemaining <= 0)) this.input.touch.buzz([12, 60, 12]);
    this.surgeTimer = Math.max(0, this.surgeTimer - dt);
    this.slowTimer = Math.max(0, this.slowTimer - dt);
    // Bullet time holds back the town and the clock, not the taxi
    const pace = Math.min(this.worldPace, this.slowTimer > 0 ? SLOW_WORLD : 1);
    const townDt = dt * pace;

    // 2. Vehicle step
    this.vehicleStats.perfMult = this.shift.condition.performanceMult;
    this.vehicleStats.rainGripMult = this.shift.difficulty.rainGripMultiplier;
    if (input.turnAround) {
      this.vehicle.turnAround180();
    }
    const brick = input.brake < 0.1 ? this.powerManager.curseBite('brick_on_pedal') : 0;
    const pedals = brick > input.throttle ? { ...input, throttle: brick } : input;
    const { driftOut, autoReset, manualReset } = this.vehicle.step(dt, pedals, {
      allowControl: true,
      boost: this.powerWorld.rocketOn ? 'rocket' : this.nitroActive ? 'nitro' : this.surgeTimer > 0 ? 'surge' : null,
    });

    if (autoReset || manualReset) {
      this.audio.playImpact('medium');
      this.events.emit('vehicle:reset', { manual: manualReset });
      if (manualReset && !inBreak) {
        this.shift.timer.subtract(BALANCE.resetTimePenalty);
        this.ui.hud.showTimeFloat(-BALANCE.resetTimePenalty);
      }
      this.applyCarDamage(BALANCE.damageFlipReset, 'flip');
      this.ui.hud.showPopup(t('CAR RESET!'), '#ff9100');
    }

    // 3. Traffic lights & Traffic AI step
    this.lights.update(townDt);
    const targetTraffic =
      BALANCE.trafficBaseCount *
      this.shift.difficulty.trafficDensityMultiplier *
      this.stats.get('traffic.density') *
      (this.map.trafficScale ?? 1);
    const nearMisses = this.traffic.update(townDt, this.vehicle, targetTraffic, this.rng, !inBreak);
    this.powerWorld.update(dt, powerCtx);
    const policeNews = this.police.update(dt, {
      pace,
      disguised: this.powerWorld.sirenOn,
      traits: {
        fine: this.stats.get('police.fine'),
        patience: this.stats.get('police.patience'),
        notice: this.stats.get('police.notice'),
      },
    });

    // 4. Physics step + contacts (wake the kinematic traffic it is about to hit & clamp catapult spikes)
    this.crashes.beforeStep(dt);
    this.peds.beforeStep(this.vehicle, dt);
    const contacts: CollisionContactEvent[] = [];
    this.physics.step(dt, (ev) => contacts.push(ev));
    this.vehicle.clampPostStepVelocity(contacts);
    this.vehicle.syncFromBody();
    this.police.afterStep(dt);

    // 5. Process contacts (breakable props, traffic hits, wall hits)
    this.processContacts(contacts, inBreak, powerCtx);
    const crashes = this.crashes.afterStep(contacts, this.powerManager.has('bulldozer_bumper'));
    this.processCollisions(crashes, dt, inBreak, powerCtx);

    // 6. Pedestrians (hitting one damages the car in Break mode too §8.5!)
    this.showBlows(this.peds.afterStep(this.vehicle, dt), dt);
    const pedRes = this.peds.update(
      townDt,
      this.vehicle,
      inBreak ? [] : this.spawner.waiting,
      inBreak
        ? []
        : this.shift.activeFares.map((f) => ({
            x: f.destinationX,
            y: f.destinationY,
            z: f.destinationZ,
            radius: this.stats.get('dropoff.radius'),
          })),
      this.rng,
      this.timeSec,
      !inBreak,
      {
        radius: this.stats.get('pickup.radius'),
        open: this.shift.activeFares.length < this.maxFares(),
      }
    );
    this.processPedestrianImpacts(pedRes, inBreak, powerCtx);

    // 7. Gameplay systems
    if (inBreak) {
      if (driftOut.landed) this.landOn(driftOut.landed, powerCtx);
      this.updateBreakGarageCheck(dt);
    } else {
      this.updateDrivingGameplay(dt, pace, driftOut, nearMisses, powerCtx);
    }
    this.hearPolice(policeNews, powerCtx);

    // 8. Navigation route update
    this.updateNavigation(dt, inBreak);
  }

  /** A step in which nobody is at the wheel: the taxi rolls to a halt, and everybody else waits. */
  private coast(dt: number): void {
    this.vehicle.step(dt, this.input.state, { allowControl: false, boost: null });
    this.police.hold(dt);
    this.peds.beforeStep(this.vehicle, dt);
    this.physics.step(dt);
    this.vehicle.syncFromBody();
    this.police.afterStep(dt);
    this.showBlows(this.peds.afterStep(this.vehicle, dt), dt);
  }

  // --- The police ---

  private hearPolice(news: PoliceNews[], powerCtx: PowerCtx): void {
    const { hud } = this.ui;
    for (const item of news) {
      if (item.kind === 'chase') {
        this.shift.chases += 1;
        hud.showPopup(`🚨 ${t(CRIME_NAMES[item.crime])}!`, POLICE_BLUE, true);
        this.audio.playWhoop();
        this.speakPassenger('chase');
        this.events.emit('police:chase', { crime: item.crime });
        this.powerManager.dispatch('police:chase', { crime: item.crime }, powerCtx);
      } else if (item.kind === 'crime') {
        if (item.crime !== 'vandalism') hud.showPopup(`🚨 ${t(CRIME_NAMES[item.crime])} +$${item.dollars}`, TROUBLE_RED);
      } else if (item.kind === 'joined') {
        hud.showPopup(t('🚓 ANOTHER PATROL JOINS IN!'), TROUBLE_RED);
        this.audio.playWhoop();
      } else if (item.kind === 'lostSight') {
        hud.showPopup(t('OUT OF SIGHT — STAY HIDDEN'), '#b3c7ff');
      } else if (item.kind === 'spotted') {
        hud.showPopup(t('THEY SEE YOU!'), TROUBLE_RED);
      } else if (item.kind === 'roadblock') {
        hud.showPopup(t('🚧 ROAD BLOCK AHEAD!'), TROUBLE_RED);
      } else if (item.kind === 'escaped') {
        const { seconds } = item;
        this.shift.chasesEscaped += 1;
        this.audio.playPower('ding');
        hud.showPopup(t('YOU LOST THE POLICE!'), '#00e676', true);
        if (!this.shift.breakMode.active) this.grantTime(escapeBonus(seconds), 'Escape');
        this.speakPassenger('happy');
        this.events.emit('police:escaped', { seconds });
        this.powerManager.dispatch('police:escaped', { seconds }, powerCtx);
      } else if (item.kind === 'busted') {
        // Not when a stop has just opened the cards, or the clock has run out
        if (this.state === 'Driving' || this.state === 'Break') this.getTicket(powerCtx);
      }
    }
  }

  /** Blue light on the street, and the noise that goes with it. */
  private showSirens(dt: number, inWorld: boolean): void {
    const units = this.police.cars.filter((unit) => unit.lit);
    this.beacons.update(
      inWorld ? dt : 0,
      units.map(({ car }) => car)
    );
    if (!inWorld) return;
    for (const { car, drive } of units) if (drive.slides && Math.random() < dt * 45) this.fx.tyreSmoke(car);
    const { position: ear, matrixWorld } = this.camera;
    const { velocity: v } = this.vehicle;
    const [rightX, , rightZ] = matrixWorld.elements;
    const heard = units
      .filter(({ siren }) => siren)
      .map(({ car, drive }) => {
        const dx = car.x - ear.x;
        const dz = car.z - ear.z;
        const distance = Math.max(1, Math.hypot(dx, dz));
        return {
          id: car.id,
          kind: SIREN_KINDS[car.id % SIREN_KINDS.length],
          distance,
          side: (dx * rightX + dz * rightZ) / distance,
          approach: ((v.x - drive.velocity.x) * dx + (v.z - drive.velocity.z) * dz) / distance,
        };
      });
    this.audio.sirens.update(heard);
  }

  /** Stopped for good: whatever the police have seen is paid on the spot, or the shift is over. */
  private getTicket(powerCtx: PowerCtx): void {
    const { police, shift } = this;
    const { fine } = police;
    const lines = police.wanted.ticket.list(this.stats.get('police.fine'));
    const paid = shift.wallet.spend(fine);
    shift.timesBusted += 1;
    if (paid) {
      shift.finesPaid += fine;
      this.emitWalletChange(-fine);
    }
    this.arrested = !paid;
    this.events.emit('police:busted', { fine, paid });
    this.powerManager.dispatch('police:busted', { fine, paid }, powerCtx);
    police.letGo();
    // Coins on the road and ducks in tow wait for the officer to finish, if the shift goes on
    this.powerManager.stopAbilities(powerCtx);
    this.surgeTimer = 0;
    this.slowTimer = 0;
    if (!paid) this.stopPowerEffects();
    this.stateTimer = POLICE.ticketSeconds;
    this.ui.hud.showTicket({ lines, fine, wallet: shift.wallet.balance, paid });
    this.audio.playPower('tape');
    this.setState('Busted');
    if (paid) this.saveShift();
    else clearShift();
  }

  private afterTicket(): void {
    this.ui.hud.showTicket(null);
    if (this.arrested) {
      this.finishShift();
      return;
    }
    this.setState(this.shift.breakMode.active ? 'Break' : 'Driving');
  }

  private processContacts(
    contacts: CollisionContactEvent[],
    inBreak: boolean,
    powerCtx: PowerCtx
  ): void {
    for (const c of contacts) {
      const a = c.tagA;
      const b = c.tagB;
      if (!a || !b) continue;
      if (a.kind !== 'player' && b.kind !== 'player') {
        // What the police run over has to be put up again some day as well
        if (a.kind === 'prop') this.city.props.markSmashed(a.id);
        if (b.kind === 'prop') this.city.props.markSmashed(b.id);
        continue;
      }
      const other = a.kind === 'player' ? b : a;

      if (other.kind === 'prop') {
        if (this.city.props.markSmashed(other.id)) {
          const { x, y, z } = this.vehicle.currPosition;
          this.police.smashed(x, y, z);
          this.audio.playImpact('light');
          if (!inBreak) {
            this.events.emit('style:propSmash', { x, y, z });
            this.powerManager.dispatch('style:propSmash', { x, y, z }, powerCtx);
            const mult = this.stats.get('style.mult') * this.shift.difficulty.rainStyleMultiplier;
            const award = this.shift.style.addEvent('prop', BALANCE.styleBreakPropPoints, mult, t('SMASH'));
            for (const f of this.shift.activeFares) f.stylePoints += award.points;
            this.ui.hud.showPopup(award.label, '#ffd600');
            this.maybePlaySpecialAccident();
          }
        }
        continue;
      }

      if (other.kind === 'ground' && c.totalForceMagnitude > 1200 && !inBreak) this.maybePlaySpecialAccident();
    }
  }

  /** Everything that hit the taxi, and everything that the cars it hit ran into. */
  private processCollisions({ collisions, scrapes }: CrashReport, dt: number, inBreak: boolean, powerCtx: PowerCtx): void {
    const { vehicle, audio } = this;
    const { currPosition: p } = vehicle;
    const bulldozer = this.powerManager.has('bulldozer_bumper');
    const strict = inBreak ? 0 : this.shift.highestStrictness;

    for (const hit of collisions) {
      const { by, car, x, z, joltA, joltB } = hit;
      const distance = Math.hypot(x - p.x, z - p.z);
      if (distance < CRASHES_SHOWN_WITHIN) {
        this.crashFx.collision(hit);
        const side = ((x - p.x) * vehicle.rightDir.x + (z - p.z) * vehicle.rightDir.z) / Math.max(4, distance);
        audio.bodies.crash(car?.isCyclist ? joltA * 2 : Math.max(joltA, joltB), by ? distance : 0, by ? side : 0);
      }
      if (by) {
        by.dent(x, hit.y, z, -hit.nx, -hit.nz, CAR_DENT * ramp(joltA, 2, 18));
        car?.dent(x, hit.y, z, hit.nx, hit.nz, CAR_DENT * ramp(joltB, 2, 18));
        // A wreck of its own, which does not knock over the next one with a Domino Effect
        if (car && hit.pileUp > 1 && this.powerWorld.wreck(car, false) && !inBreak) {
          this.ui.hud.showPopup(t('PILE-UP ×{count}', { count: hit.pileUp }), '#ff9100');
        }
        continue;
      }

      if (car) {
        car.dent(x, hit.y, z, hit.nx, hit.nz, CAR_DENT * ramp(joltB, 2, 18));
        this.police.hit(hit);
        // A police car on a chase takes more than one blow
        const wrecked = bulldozer || vehicle.preImpactVelocity.length() * 3.6 >= WRECK_KMH;
        if (wrecked && !car.driver) this.powerWorld.wreck(car);
      }
      // A cyclist hardly slows the taxi down, but it is an accident all the same
      const jolt = car?.isCyclist ? Math.max(joltA, joltB * 0.5) : joltA;
      const cost = car
        ? this.shift.safety.recordTrafficHit(jolt, strict, bulldozer)
        : this.shift.safety.recordWallHit(jolt, strict);
      if (cost) this.onVehicleCrash(car ? 'traffic' : 'wall', jolt, cost.penalty, cost.carDamage, inBreak, powerCtx, hit);
    }

    // Sliding along something costs nothing at first. Who keeps at it pays as for the gentlest crash
    let fastest: Scrape | null = null;
    for (const scrape of scrapes) {
      this.crashFx.scrape(scrape, vehicle.velocity.x, vehicle.velocity.z, dt);
      if (!fastest || scrape.pace > fastest.pace) fastest = scrape;
    }
    audio.bodies.grind(fastest?.pace ?? 0);
    this.scraping = Math.max(0, this.scraping + (fastest ? dt : -dt * 2));
    if (fastest && this.scraping >= BALANCE.scrapeSeconds) {
      this.scraping = 0;
      const { kind } = fastest;
      const jolt = BALANCE.crashMinJolt;
      const cost =
        kind === 'traffic'
          ? this.shift.safety.recordTrafficHit(jolt, strict, bulldozer)
          : this.shift.safety.recordWallHit(jolt, strict);
      if (cost) this.onVehicleCrash(kind, jolt, cost.penalty, cost.carDamage, inBreak, powerCtx);
    }
  }

  /** @param jolt by how many m/s it changed the speed of the taxi */
  private onVehicleCrash(
    kind: 'traffic' | 'wall',
    jolt: number,
    penalty: number,
    carDamage: number,
    inBreak: boolean,
    powerCtx: PowerCtx,
    hit?: Collision
  ): void {
    const relief = this.powerManager.softenCrash({ kind, speedKmh: this.vehicle.preImpactVelocity.length() * 3.6 }, powerCtx);
    if (relief.shrugOff) {
      this.audio.playImpact('light');
      this.chaseCam.addShake(0.3, 0.2);
      return;
    }
    penalty *= relief.penalty;
    carDamage *= relief.damage;
    const hard = ramp(jolt, BALANCE.crashMinJolt, BALANCE.crashMaxJolt);
    this.chaseCam.addShake(0.2 + 0.7 * hard, 0.2 + 0.16 * hard);
    this.input.gamepad.rumble(130 + 200 * hard, 0.35 + 0.65 * hard, 0.25 + 0.35 * hard);
    this.input.touch.buzz(Math.round(20 + 70 * hard));
    if (hit) {
      // Everyone in the taxi is thrown the way it was going
      this.chaseCam.kick(hit.nx, hit.nz, hard);
      this.vehicleVisual.dent(hit.x, hit.y, hit.z, -hit.nx, -hit.nz, TAXI_DENT * ramp(jolt, 2, 15));
      if (this.storage.settings.cameraShake && (jolt > SLOW_MOTION_JOLT || hit.show > SLOW_MOTION_SHOW)) this.crashTime.hold();
    }

    // Car damage applies in BOTH Driving & Break modes (§8.5)
    this.applyCarDamage(carDamage, kind);

    if (!inBreak) {
      this.powerManager.onCrash();
      this.corners.reset();
      const lostCombo = this.shift.style.breakCombo();
      if (lostCombo > 1) this.events.emit('style:comboBreak', { lostCombo });

      for (const f of this.shift.activeFares) {
        f.safetyPenalties += penalty;
        f.accidents += 1;
      }
      this.speakPassenger('angry');
      this.maybePlaySpecialAccident();
      const ev = { kind, jolt, penalty };
      this.events.emit('safety:collision', ev);
      this.powerManager.dispatch('safety:collision', ev, powerCtx);
    }
  }

  /** The dents go out with the damage. */
  private mendDents(repaired: number): void {
    const left = BALANCE.carConditionMax - this.shift.condition.condition;
    this.vehicleVisual.mendDents(left <= 0 ? 0 : left / (left + repaired));
  }

  /** During a break the clock stands still, so powers still help but earn nothing, and repairs are up to the garage. */
  private withoutPay(ctx: PowerCtx): PowerCtx {
    const nothing = () => {};
    const none = () => 0;
    return {
      ...ctx,
      addCash: nothing,
      addStyle: nothing,
      addStyleRating: nothing,
      repairCar: nothing,
      addTime: none,
      addCappedTime: none,
    };
  }

  /** The taxi comes down hard after a long fall. */
  private landOn(landing: { dropHeight: number; clean: boolean }, powerCtx: PowerCtx): void {
    if (landing.dropHeight <= BALANCE.safetyHardLandingDropMeters || landing.clean) return;
    const relief = this.powerManager.softenCrash({ kind: 'landing', speedKmh: this.vehicle.speed * 3.6 }, powerCtx);
    if (relief.shrugOff) return;
    this.applyCarDamage(BALANCE.damageHardLanding * relief.damage, 'landing');
    this.maybePlaySpecialAccident();
  }

  private processPedestrianImpacts(
    pedRes: ReturnType<PedestriansManager['update']>,
    inBreak: boolean,
    powerCtx: PowerCtx
  ): void {
    const strict = inBreak ? 0 : this.shift.highestStrictness;

    for (const hit of pedRes.hits) {
      const speed = this.vehicle.speed;
      this.vehicle.loseMomentumTo(BALANCE.pedestrianMass);

      if (hit.bonusTimeSeconds && hit.bonusTimeSeconds > 0) {
        if (!inBreak) {
          this.grantTime(hit.bonusTimeSeconds, 'OneWheel Bonus');
          this.audio.playPickupChime();
          this.ui.hud.showPopup(t('🛞 ONEWHEEL BONUS! +{seconds}s!', { seconds: hit.bonusTimeSeconds }), '#00e676', true);
        }
        continue;
      }

      this.shift.pedestriansHit += 1;
      this.police.ranOver(hit.x, hit.y, hit.z);

      // Damage −3% max (×0.25 with the Padded Bumper #33), but nothing hurts a rocket or monster wheels
      if (!this.powerWorld.rocketOn && !this.vehicle.isMonster) {
        const paddedMult = this.powerManager.has('blast_shield') ? 0.25 : 1.0;
        this.applyCarDamage(
          BALANCE.damagePedestrianHit * paddedMult,
          'pedestrian',
          BALANCE.damagePedestrianHit
        );
      }

      if (!inBreak) {
        const pen = this.shift.safety.recordPedestrianHit(strict);
        for (const f of this.shift.activeFares) {
          f.safetyPenalties += pen;
          f.accidents += 1;
        }
        this.shift.style.breakCombo();
        this.ui.hud.showPopup(hit.wasPassenger ? t('YOU RAN OVER YOUR FARE') : t('PEDESTRIAN RUN OVER'), '#ff3d57');
        this.speakPassenger('angry');
        this.maybePlaySpecialAccident();
      }
      if (hit.passengerId) {
        this.spawner.removeById(hit.passengerId);
      }
      const ev = { x: hit.x, y: hit.y, z: hit.z, speed, wasPassenger: hit.wasPassenger };
      this.events.emit('ped:hit', ev);
      this.powerManager.dispatch('ped:hit', ev, powerCtx);
    }

    // Pedestrian near-miss scares no longer reduce safety score (only collisions count)
  }

  /** What the blows that people took in the last physics step look and sound like. */
  private showBlows(blows: readonly Blow[], dt: number): void {
    const { vehicle, audio } = this;
    const casualties = this.peds.casualties?.all ?? [];
    const loudest = new Map<Striker, Blow>();
    for (const blow of blows) {
      this.blood.strike(blow, vehicle);
      if (blow.force > (loudest.get(blow.by)?.force ?? 0)) loudest.set(blow.by, blow);
    }
    for (const [by, blow] of loudest) {
      const { force, at } = blow;
      const dx = at.x - vehicle.currPosition.x;
      const dz = at.z - vehicle.currPosition.z;
      const distance = Math.hypot(dx, dz);
      const side = (dx * vehicle.rightDir.x + dz * vehicle.rightDir.z) / Math.max(4, distance);
      audio.bodies.strike(blow, distance, side);
      // The driver feels a blow against the body of the car, and the bump of a wheel
      if (by === 'taxi') {
        this.chaseCam.addShake(Math.min(0.55, force * 0.032), 0.2);
        this.input.gamepad.rumble(90 + force * 6, Math.min(0.9, force * 0.045), Math.min(0.6, force * 0.03));
      } else if (by === 'wheel') {
        this.chaseCam.addShake(0.26, 0.16);
        this.input.gamepad.rumble(110, 0.55, 0.15);
      }
    }
    let sliding = 0;
    let far = 0;
    for (const { limp, sliding: pace } of casualties) {
      const distance = Math.hypot(limp.now[0] - vehicle.currPosition.x, limp.now[2] - vehicle.currPosition.z);
      if (pace / (8 + distance) > sliding / (8 + far)) [sliding, far] = [pace, distance];
    }
    audio.bodies.slide(sliding, far);
    this.blood.update(dt, vehicle, casualties);
  }

  private applyCarDamage(rawPct: number, source: string, maxPct?: number): void {
    const mult = this.stats.get('car.damageTaken');
    const dmg = this.shift.condition.applyDamage(rawPct, mult, maxPct);
    this.vehicleStats.perfMult = this.shift.condition.performanceMult;
    this.events.emit('car:damaged', {
      amount: dmg,
      source,
      condition: this.shift.condition.condition,
    });
  }

  private updateDrivingGameplay(
    dt: number,
    /** How fast the town runs compared to the taxi */
    pace: number,
    driftOut: ReturnType<ArcadeVehicle['step']>['driftOut'],
    nearMisses: ReturnType<TrafficManager['update']>,
    powerCtx: PowerCtx
  ): void {
    const styleMult = this.stats.get('style.mult') * this.shift.difficulty.rainStyleMultiplier;
    const townDt = dt * pace;

    // 1. Style & Safety & Delivery combo ticks
    this.shift.style.tick(dt);
    this.shift.safety.tick(dt);
    this.shift.tickDeliveryCombo(dt);

    // 2. Drift / Airtime / Landing / Two-Wheels style events
    if (driftOut.isDrifting) {
      const spdFactor = Math.min(2.2, this.vehicle.speed / 15);
      const award = this.shift.style.addContinuous(
        'drift',
        BALANCE.styleDriftPerSec * spdFactor * dt,
        styleMult * this.stats.get('style.driftMult'),
        dt
      );
      if (award) {
        for (const f of this.shift.activeFares) f.stylePoints += award.points;
        this.ui.hud.showPopup(award.label, '#ffab00');
      }
      const ev = { dt, speed: this.vehicle.speed, slipDeg: driftOut.slipDeg };
      this.powerManager.dispatch('style:driftTick', ev, powerCtx);
    }

    if (driftOut.isAirborne) {
      const { style } = this.shift;
      style.addContinuous('air', BALANCE.styleAirPerSec * dt, styleMult, dt);
      const points = BALANCE.styleAirPerSec * dt * styleMult * style.comboMult * style.activeStuntMult;
      for (const f of this.shift.activeFares) f.stylePoints += points;
      this.powerManager.dispatch('style:airTick', { dt, height: this.vehicle.currPosition.y }, powerCtx);
    }

    if (driftOut.landed) {
      const l = driftOut.landed;
      this.audio.playLandingThump();
      this.chaseCam.addShake(Math.min(0.65, l.dropHeight * 0.14), 0.22);

      if (l.clean) {
        const award = this.shift.style.addEvent(
          'landing',
          BALANCE.styleCleanLandingBonus,
          styleMult,
          t('AIRTIME {airtime}s', { airtime: l.airtime.toFixed(1) })
        );
        for (const f of this.shift.activeFares) f.stylePoints += award.points;
        this.ui.hud.showPopup(award.label, '#ffd600');
      }
      if (l.bigJump) {
        const award = this.shift.style.addEvent('bigJump', BALANCE.styleBigJumpPoints, styleMult, t('BIG JUMP'));
        for (const f of this.shift.activeFares) f.stylePoints += award.points;
        this.ui.hud.showPopup(award.label, '#00e5ff');
        this.speakPassenger('happy');
      }
      if (l.spun360) {
        const award = this.shift.style.addEvent('spin360', BALANCE.styleSpin360Points, styleMult, t('360 SPIN'));
        for (const f of this.shift.activeFares) f.stylePoints += award.points;
        this.ui.hud.showPopup(award.label, '#ff4081');
      }
      this.landOn(l, powerCtx);

      const ev = { airtime: l.airtime, clean: l.clean, dropHeight: l.dropHeight };
      this.events.emit('style:jumpLand', ev);
      this.powerManager.dispatch('style:jumpLand', ev, powerCtx);
    }

    if (driftOut.twoWheelAwarded) {
      const award = this.shift.style.addEvent('twoWheels', BALANCE.styleTwoWheelsPoints, styleMult, t('TWO WHEELS'));
      for (const f of this.shift.activeFares) f.stylePoints += award.points;
      this.ui.hud.showPopup(award.label, '#ffea00');
    }

    // A bend at speed, close to what the tires can hold
    const { x: vx, z: vz } = this.vehicle.velocity;
    const cornerKmh = this.corners.tick(dt, vx, vz, !driftOut.isAirborne);
    if (cornerKmh !== null) {
      const ev = { speedKmh: cornerKmh };
      powerCtx.addStyleRating(BALANCE.cornerStyleRating, t('CORNER {speed} KM/H', { speed: Math.round(cornerKmh) }));
      changeNumber(this.powerManager, 'momentum', NUMBER_RULES.momentumPerCorner);
      this.events.emit('style:corner', ev);
      this.powerManager.dispatch('style:corner', ev, powerCtx);
    }

    // 3. Near misses (+5% style rating per near miss)
    for (const nm of nearMisses) {
      this.audio.playNearMiss();
      const baseRefPoints =
        this.shift.activeFares.length > 0
          ? Math.round(
              BALANCE.styleNearMissRatingBonus *
                computeStyleTarget(this.shift.activeFares[0].routeLength)
            )
          : BALANCE.styleNearMissPoints;
      const award = this.shift.style.addEvent('nearMiss', baseRefPoints, styleMult, t('NEAR MISS'));
      const nearMissMult = styleMult * this.shift.style.comboMult * this.shift.style.activeStuntMult;
      for (const f of this.shift.activeFares) {
        addFareStyleFraction(f, BALANCE.styleNearMissRatingBonus * nearMissMult);
      }
      this.ui.hud.showPopup(award.label, '#00e5ff');
      changeNumber(this.powerManager, 'nerve', 1);
      this.events.emit('style:nearMiss', nm);
      this.powerManager.dispatch('style:nearMiss', nm, powerCtx);
    }

    // 3b. Speed-based style (>= 100 km/h: (0.25 * (v_kmh - 100) + 1)% per 5 s)
    const speedStyleFraction = computeSpeedStyleFractionPerSec(this.vehicle.speed) * dt * styleMult;
    if (speedStyleFraction > 0) {
      if (this.shift.activeFares.length > 0) {
        const pts0 = addFareStyleFraction(this.shift.activeFares[0], speedStyleFraction);
        for (let i = 1; i < this.shift.activeFares.length; i++) {
          addFareStyleFraction(this.shift.activeFares[i], speedStyleFraction);
        }
        this.shift.style.addPassivePoints(pts0);
      } else {
        this.shift.style.addPassivePoints(speedStyleFraction * computeStyleTarget(600));
      }
    }

    // 4. Road projection: Oncoming style, Residential speeding, Traffic Rules (Grandma/Tourist)
    const proj = this.map.graph.projectPoint(
      this.vehicle.currPosition.x,
      this.vehicle.currPosition.z,
      this.vehicle.forwardDir.x,
      this.vehicle.forwardDir.z
    );

    const moving = this.vehicle.speed > 10;
    const oncoming = moving && Boolean(proj?.isOncoming);
    const upOneWayStreet =
      moving && Boolean(proj?.edge.isOneWay) && proj!.headingDot < -0.35 && proj!.distFromCenter < proj!.halfWidth;
    this.sense.oncoming = oncoming || upOneWayStreet;
    if (oncoming) {
      const award = this.shift.style.addContinuous(
        'oncoming',
        BALANCE.styleOncomingPerSec * dt,
        styleMult,
        dt
      );
      if (award) {
        for (const f of this.shift.activeFares) f.stylePoints += award.points;
        this.ui.hud.showPopup(award.label, '#ffab00');
      }
    }

    // RulesTracker (§9.5 & §8.2a)
    const upcomingRed = proj
      ? this.lights.isRedForDirection(
          proj.aheadNode.id,
          this.vehicle.forwardDir.x,
          this.vehicle.forwardDir.z
        )
      : false;
    const ruleRes = this.shift.rules.update({
      dt,
      speed: this.vehicle.speed,
      projection: proj,
      blinker: this.vehicle.blinker,
      blinkerOnTime: this.vehicle.blinkerOnTime,
      upcomingLightRed: upcomingRed,
      ruleStrictness: this.shift.highestStrictness,
    });

    if (ruleRes.shouldCancelBlinker) {
      this.vehicle.cancelBlinker();
    }
    if (ruleRes.blinkerTurnStyleBonus) {
      const award = this.shift.style.addEvent(
        'blinkerTurn',
        BALANCE.styleBlinkerTurnBonus,
        styleMult,
        t('SIGNAL TURN')
      );
      for (const f of this.shift.activeFares) f.stylePoints += award.points;
      this.ui.hud.showPopup(award.label, '#00e676');
    }
    for (const v of ruleRes.violations) {
      for (const f of this.shift.activeFares) {
        if (v.label) f.ruleViolations += 1;
      }
      if (v.label) {
        this.ui.hud.showPopup(`⚠️ ${t(v.label)}`, '#ff3d57');
        this.speakPassenger('ruleBreak');
        this.events.emit('rule:violation', v);
      }
    }

    // 5. Waiting passenger spawner
    this.spawner.update({
      dt: townDt,
      inGroups: this.powerManager.has('party_bus'),
      playerX: this.vehicle.currPosition.x,
      playerZ: this.vehicle.currPosition.z,
      tier: this.shift.tier,
      map: this.map,
      rng: this.rng,
      celebrityChauffeurOwned: this.powerManager.has('celebrity_chauffeur'),
      allowShortcuts: this.powerManager.has('local_knowledge'),
      paused: false,
    });

    // 6. Pickup & Drop-off checks (§8.3)
    this.stopProgress = 0;
    this.stopLabel = '';
    const maxStopSpd = this.stats.get('pickup.maxSpeed');
    const maxFares = this.maxFares();
    const beam = this.powerManager.has('tractor_beam');
    const ejector = this.powerManager.has('ejector_seat');
    const flyover = this.powerManager.has('first_class') && this.sense.airborne;
    const inPassing = flyover || (this.powerManager.has('slide_in_service') && this.sense.drifting);
    const pickupHold = beam || inPassing ? BALANCE.flyingStopHoldDuration : BALANCE.stopHoldDuration;
    const dropoffHold = ejector || inPassing ? BALANCE.flyingStopHoldDuration : BALANCE.stopHoldDuration;

    // Check pickups if cab has room
    if (this.shift.activeFares.length < maxFares) {
      const pickupRad = this.stats.get('pickup.radius');
      for (const wp of this.spawner.waiting) {
        const dist = Math.hypot(wp.x - this.vehicle.currPosition.x, wp.z - this.vehicle.currPosition.z);
        if (dist <= pickupRad && (beam || inPassing || this.vehicle.speed <= maxStopSpd)) {
          wp.stopHoldTimer += dt;
          this.stopProgress = Math.min(1, wp.stopHoldTimer / pickupHold);
          this.stopLabel = t('PICKING UP {who}...', { who: `${wp.type.emoji} ${t(wp.type.name).toUpperCase()}` });
          if (wp.stopHoldTimer >= pickupHold) {
            if (beam || inPassing) this.powerWorld.beamUp(wp.x, wp.y, wp.z);
            this.pickupPassenger(wp.id, powerCtx);
            if (this.powerManager.has('party_bus')) this.boardNearby(wp, powerCtx);
            break;
          }
        } else {
          wp.stopHoldTimer = 0;
        }
      }
    }

    // Check active fares (patience + drop-off)
    for (let i = this.shift.activeFares.length - 1; i >= 0; i--) {
      const fare = this.shift.activeFares[i];
      fare.elapsed += townDt;

      // Check patience expiry (§8.2)
      if (fare.elapsed >= fare.patienceMax) {
        this.shift.activeFares.splice(i, 1);
        this.shift.wallet.deductPenalty(BALANCE.abandonCashPenalty);
        this.audio.playImpact('light');
        this.ui.hud.showPopup(t('PASSENGER BAILED!'), '#ff3d57', true);
        this.events.emit('fare:expired', { fareId: fare.id, passengerType: fare.passenger.id });
        continue;
      }
      if (!fare.hasWarned && isFareRunningOut(fare)) {
        fare.hasWarned = true;
        this.speakPassenger('panic', fare);
      }

      const dist = Math.hypot(
        fare.destinationX - this.vehicle.currPosition.x,
        fare.destinationZ - this.vehicle.currPosition.z
      );
      if (dist <= this.stats.get('dropoff.radius') && (ejector || inPassing || this.vehicle.speed <= maxStopSpd)) {
        fare.stopHoldTimer += dt;
        this.stopProgress = Math.min(1, fare.stopHoldTimer / dropoffHold);
        this.stopLabel = t('DROPPING OFF AT {place}...', { place: fare.destinationName.toUpperCase() });
        if (fare.stopHoldTimer >= dropoffHold) {
          if (ejector || inPassing) this.powerWorld.eject(fare.destinationX, fare.destinationZ);
          if (ejector) {
            this.powerManager.setCounter('ejector_seat', this.powerManager.getCounter('ejector_seat') + 1);
          }
          this.powerManager.setCounter('first_class', flyover ? 1 : 0);
          this.deliverFare(i, powerCtx);
          this.powerManager.setCounter('first_class', 0);
          if (this.state !== 'Driving') return; // Draft opened!
        }
      } else {
        fare.stopHoldTimer = 0;
      }
    }

    // 7. Difficulty dynamic events (tier 3+: Rush Hour, Rain, Road Works §9.6)
    const roadWorksCandidates = this.map.graph.edges
      .filter((e) => e.roadType === 'street' && !e.isShortcut)
      .map((e) => e.id);
    const evChange = this.shift.difficulty.tick(townDt, this.rng, roadWorksCandidates);
    if (evChange.started) {
      const ev = evChange.started;
      if (ev.kind === 'roadWorks') {
        for (const id of ev.blockedEdgeIds) this.map.graph.setEdgeBlocked(id, true);
        this.city.setRoadWorksVisible(ev.blockedEdgeIds);
      }
      this.ui.hud.showPopup(t(EVENT_STARTS[ev.kind]), '#ff9100', true);
      this.events.emit('event:start', { kind: ev.kind, duration: ev.duration });
    }
    if (evChange.ended) {
      if (evChange.ended.kind === 'roadWorks') {
        this.map.graph.clearAllBlocked();
        this.city.setRoadWorksVisible([]);
      }
      this.events.emit('event:end', { kind: evChange.ended.kind });
    }

    // 8. Shift Timer tick (§8.1, §9)
    const stopped = this.clockStopped || (this.powerManager.has('frequent_flyer') && this.sense.airborne);
    const drain = stopped ? 0 : Math.max(SLOWEST_CLOCK, this.stats.get('timer.drainRate') * pace);
    const hitZero = this.shift.timer.tick(dt, drain);

    // Low timer warning tick
    if (this.shift.timer.remaining <= BALANCE.lowTimeWarningSeconds && this.shift.timer.remaining > 0) {
      this.lowTimeTickAccum += dt;
      if (this.lowTimeTickAccum >= 1.0) {
        this.lowTimeTickAccum = 0;
        this.audio.playTimerTick();
      }
    }

    if (hitZero) {
      // Second Shift (#25) check!
      const restored = this.powerManager.tryTriggerSecondShift();
      if (restored > 0) {
        this.grantTime(restored, 'Second Shift');
        this.audio.playPickupChime();
        this.ui.hud.showPopup(t('⏳ SECOND SHIFT +20s!'), '#00e5ff', true);
        this.events.emit('timer:zero', { prevented: true });
      } else if (this.buyTime()) {
        this.events.emit('timer:zero', { prevented: true });
      } else {
        this.events.emit('timer:zero', { prevented: false });
        this.stopPowerEffects();
        this.stateTimer = BALANCE.shiftEndingSeconds;
        this.ui.hud.showPopup(t("TIME'S UP!"), '#ff3d57', true);
        this.setState('ShiftEnding');
        clearShift();
      }
    }
  }

  /** Time Is Money: the wallet pays for a few more seconds. False when it is too thin. */
  private buyTime(): boolean {
    const { wallet } = this.shift;
    if (!this.powerManager.has('time_is_money') || wallet.balance < TIME_SHOP.minWallet) return false;
    const price = TIME_SHOP.price * TIME_SHOP.growth ** (this.secondsBought / 10);
    const seconds = Math.min(TIME_SHOP.seconds, wallet.balance / price);
    const cost = Math.max(1, Math.round(seconds * price));
    if (!wallet.spend(cost)) return false;
    this.secondsBought += seconds;
    this.emitWalletChange(-cost);
    this.grantTime(seconds, 'Time Is Money');
    this.audio.playPower('cash');
    this.ui.hud.showPopup(t('⌛ +{seconds}s FOR ${cost}', { seconds: seconds.toFixed(1), cost }), '#c5e1a5');
    return true;
  }

  /** Party Bus: the others who wait close by get on as well. */
  private boardNearby(at: { x: number; z: number }, powerCtx: PowerCtx): void {
    const nearby = this.spawner.waiting.filter((w) => Math.hypot(w.x - at.x, w.z - at.z) <= PARTY_RADIUS);
    for (const wp of nearby.slice(0, this.maxFares() - this.shift.activeFares.length)) {
      this.powerWorld.beamUp(wp.x, wp.y, wp.z);
      this.pickupPassenger(wp.id, powerCtx);
    }
  }

  private pickupPassenger(waitingId: string, powerCtx: PowerCtx): void {
    const idx = this.spawner.waiting.findIndex((w) => w.id === waitingId);
    if (idx < 0) return;
    const wp = this.spawner.waiting[idx];
    this.spawner.waiting.splice(idx, 1);

    const hasSpecialAudio = this.shift.specialFare.rollForPickup(
      this.isSpecialFareSoundsActive(),
      this.specialFareRng
    );

    const fare = createActiveFare({
      id: wp.id,
      passenger: wp.type,
      destinationName: wp.destName,
      destinationX: wp.destX,
      destinationY: wp.destY,
      destinationZ: wp.destZ,
      tripCategory: wp.tripCategory,
      routeLength: wp.routeLength,
      tier: this.shift.tier,
      patienceStatMult: this.stats.get('passenger.patienceMult'),
      hasSpecialAudio,
    });

    if (this.shift.activeFares.length === 0) {
      this.shift.rules.resetFare();
      this.shift.safety.resetFare();
      this.shift.style.resetFare();
    }
    this.shift.activeFares.push(fare);
    this.shift.onPickupStarted(this.powerManager.has('chain_reaction'));
    const isFirst = !this.shift.firstPickupMade;
    if (isFirst) {
      this.shift.firstPickupMade = true;
      this.shift.timer.setFrozen(false);
    }

    const pickupBonus = computePickupBonus(
      fare.routeLength,
      this.shift.tier,
      this.stats.get('timer.pickupMult'),
      fare.passenger.pickupBonusMult
    );
    this.grantTime(pickupBonus, 'Pickup');
    this.audio.playPickupChime();

    const line = this.rng.pick(fare.passenger.lines.pickup);
    this.ui.hud.showSpeech(`${fare.passenger.emoji} ${t(line)}`);
    this.audio.playSpeechBlip('neutral');
    this.routeRecomputeTimer = 0;

    const ev = {
      fareId: fare.id,
      passengerType: fare.passenger.id,
      destinationName: fare.destinationName,
      routeLength: fare.routeLength,
      pickupBonus,
    };
    const { powerManager } = this;
    changeNumber(powerManager, 'wrap', 1 + powerManager.getStacks('bubble_wrap') + powerManager.getStacks('extra_layer'));
    this.events.emit('fare:pickup', ev);
    this.powerManager.dispatch('fare:pickup', ev, powerCtx);
    if (isFirst) this.saveShift();
  }

  private deliverFare(fareIndex: number, powerCtx: PowerCtx): void {
    const fare = this.shift.activeFares.splice(fareIndex, 1)[0];
    if (!fare) return;

    const { ratings, rewards, perfectDrive, midasTriple } = evaluateFareRewards({
      fare,
      tier: this.shift.tier,
      deliveriesCompleted: this.shift.deliveries,
      deliveryComboMult: this.shift.deliveryComboMult,
      powers: this.powerManager,
      sense: this.sense,
      others: this.shift.activeFares.length,
    });

    this.grantCash(rewards.cash);
    this.grantTime(rewards.deliveryTimeBonus, 'Delivery');
    this.audio.playDeliveryCashRegister();
    this.audio.playGradeStamp(ratings.grade);
    if (fare.hasSpecialAudio && this.isSpecialFareSoundsActive()) {
      this.audio.playSpecialClientExit();
    }

    const isGrandmaPerfect = fare.passenger.id === 'grandma' && perfectDrive;
    const stampText = isGrandmaPerfect
      ? t('GRADE {grade}! PERFECT DRIVE! +${cash}', { grade: ratings.grade, cash: rewards.cash })
      : midasTriple
        ? t('👑 MIDAS ×3! GRADE {grade}! +${cash}', { grade: ratings.grade, cash: rewards.cash })
        : t('GRADE {grade}! +${cash}', { grade: ratings.grade, cash: rewards.cash });
    this.ui.hud.showPopup(
      stampText,
      ratings.grade === 'S' ? '#ffd600' : ratings.grade === 'A' ? '#00e676' : '#ffffff',
      true
    );

    const triggerDraft = this.shift.onDeliveryCompleted(
      ratings.grade,
      rewards.deliveryTimeBonus,
      this.powerManager.has('chain_reaction')
    );

    const ev = {
      fareId: fare.id,
      passengerType: fare.passenger.id,
      destinationName: fare.destinationName,
      grade: ratings.grade,
      quality: ratings.quality,
      cash: rewards.cash,
      tip: rewards.tip,
      timeBonus: rewards.deliveryTimeBonus,
      parTime: fare.parTime,
      actualTime: fare.elapsed,
      routeLength: fare.routeLength,
      deliveryNumber: this.shift.deliveries,
      perfectDrive,
    };
    this.events.emit('fare:delivered', ev);
    this.powerManager.dispatch('fare:delivered', ev, powerCtx);
    this.settleNumbers();
    this.payOutSpareTime();

    this.routeRecomputeTimer = 0;

    // Not again while the cards are on the table: after a reload they are dealt from here
    this.saveShift(triggerDraft);
    if (triggerDraft) {
      this.openPowerDraft();
    }
  }

  /** What the numbers are worth at a drop-off by themselves; then those of a single ride start again. */
  private settleNumbers(): void {
    const { powerManager } = this;
    const count = (id: 'miles' | 'wrap') => (numberShows(powerManager, id) ? Math.floor(powerManager.getCounter(id)) : 0);
    const { milesCashMax, wrapSeconds, wrapSecondsMax } = NUMBER_RULES;
    const miles = Math.min(milesCashMax, count('miles'));
    if (miles > 0) {
      this.grantCash(miles);
      this.ui.hud.showPopup(t('🪽 {miles} MILES +${dollars}', { miles: count('miles'), dollars: miles }), '#4fc3f7');
    }
    this.grantPowerTime(wrapSeconds * Math.min(wrapSecondsMax, count('wrap')), 'Wrap');
    powerManager.onDropoff();
  }

  /** Nobody can hoard time for ever: what is too much for the clock turns into money. */
  private payOutSpareTime(): void {
    const borrowed = this.powerManager.has('borrowed_time');
    const above = borrowed ? BORROWED_TIME.above : BALANCE.payOutTimeAbove;
    const dollars = Math.floor(
      (this.shift.timer.remaining - above) * (borrowed ? BORROWED_TIME.perSecond : BALANCE.payOutPerSecond)
    );
    if (dollars < 1) return;
    this.shift.timer.subtract(this.shift.timer.remaining - above);
    this.grantCash(dollars);
    this.ui.hud.showPopup(t('⏱️ SPARE TIME +${dollars}', { dollars }), '#ffe082');
  }

  private hasSpecialAudioFareOnBoard(): boolean {
    return (
      this.isSpecialFareSoundsActive() &&
      this.shift.activeFares.some((f) => f.hasSpecialAudio)
    );
  }

  private maybePlaySpecialAccident(): void {
    if (!this.hasSpecialAudioFareOnBoard()) return;
    this.audio.playSpecialAccident(() => this.specialFareRng.next());
  }

  private speakPassenger(
    kind: 'happy' | 'angry' | 'ruleBreak' | 'panic' | 'chase',
    fare: ActiveFare | undefined = this.shift.activeFares[0]
  ): void {
    if (!fare) return;
    const lines = fare.passenger.lines[kind];
    if (!lines || lines.length === 0) return;
    const text = this.rng.pick(lines);
    this.ui.hud.showSpeech(`${fare.passenger.emoji} ${t(text)}`);
    this.audio.playSpeechBlip(kind === 'ruleBreak' ? 'angry' : kind === 'chase' ? 'panic' : kind);
  }

  // --- Power Draft (§10.2) ---
  private openPowerDraft(): void {
    this.draftCountThisShift += 1;
    const ticket = this.powerManager.getCounter('golden_ticket');
    this.draftOnlyRare = ticket > 0;
    if (ticket > 0) this.powerManager.setCounter('golden_ticket', ticket - 1);
    this.currentDraftOffer = generateDraftOffer({
      rng: this.rng.fork(`draft:${this.draftCountThisShift}:0`),
      powerManager: this.powerManager,
      tier: this.shift.tier,
      draftNumber: this.draftCountThisShift,
      onlyRare: this.draftOnlyRare,
      town: this.town,
    });
    this.audio.playDraftCardFlip();
    const ev = { tier: this.shift.tier, deliveryNumber: this.shift.deliveries };
    this.events.emit('draft:open', ev);
    this.powerManager.dispatch('draft:open', ev, this.makePowerCtx());
    this.setState('Draft');
    this.ui.showDraft(
      this.currentDraftOffer,
      this.powerManager,
      this.draftRerollsRemaining,
      null
    );
  }

  private handleDraftPick(powerId: string, replaceSlotIndex?: number): void {
    if (!this.currentDraftOffer) return;
    if (replaceSlotIndex === -1) {
      // Cancelled slot replacement dialog
      this.ui.showDraft(this.currentDraftOffer, this.powerManager, this.draftRerollsRemaining, null);
      return;
    }

    const def = this.powerManager.registry.get(powerId);
    if (!def) return;

    if (replaceSlotIndex === undefined && this.powerManager.needsActiveSlotReplacement(powerId)) {
      this.ui.showDraft(this.currentDraftOffer, this.powerManager, this.draftRerollsRemaining, def);
      return;
    }

    const res = this.powerManager.acquire(powerId, this.makePowerCtx(), replaceSlotIndex);
    if (res.ok) {
      this.audio.playShopPurchase();
      this.syncPowerFlags();
      this.notePairs(powerId, res.stacks);
      this.events.emit('draft:pick', { powerId, stacks: res.stacks });
      this.ui.hud.showPopup(`${def.icon} ${t(def.name).toUpperCase()}!`, '#ffcc00');
      this.currentDraftOffer = null;
      this.setState('Driving');
      this.saveShift();
    }
  }

  private handleDraftReroll(): void {
    if (!this.currentDraftOffer || this.draftRerollsRemaining <= 0) return;
    this.draftRerollsRemaining -= 1;
    this.audio.playDraftCardFlip();
    this.currentDraftOffer = generateDraftOffer({
      rng: this.rng.fork(`draft:${this.draftCountThisShift}:r${this.draftRerollsRemaining}`),
      powerManager: this.powerManager,
      tier: this.shift.tier,
      draftNumber: this.draftCountThisShift,
      onlyRare: this.draftOnlyRare,
      town: this.town,
    });
    this.ui.showDraft(this.currentDraftOffer, this.powerManager, this.draftRerollsRemaining, null);
  }

  private handleDraftSkip(): void {
    this.audio.playClick();
    this.grantTime(BALANCE.draftSkipTimeBonus, 'Draft Skip');
    this.events.emit('draft:skip', { timeBonus: BALANCE.draftSkipTimeBonus });
    this.currentDraftOffer = null;
    this.setState('Driving');
    this.saveShift();
  }

  // --- Break Mode & Garage Shop (§8.5, §8.7) ---
  private handleBreakToggle(): void {
    if (this.state === 'Break') {
      this.beginExitBreak();
      return;
    }
    if (this.state !== 'Driving') return;

    const check = this.shift.breakMode.canStart({
      hasActivePassenger: this.shift.activeFares.length > 0,
      inDraft: false,
      timeRemaining: this.shift.timer.remaining,
    });
    if (!check.allowed) {
      this.ui.hud.showPopup(check.reason ? t(check.reason) : t('CANNOT START BREAK'), '#ff9100');
      return;
    }

    this.shift.breakMode.start();
    this.shift.timer.setFrozen(true);
    this.spawner.clearAll(); // All waiting passengers disappear (§8.5)
    this.garageCooldown = 0;
    this.routeRecomputeTimer = 0;
    this.audio.playClick();
    this.ui.hud.showPopup(t('BREAK MODE — TIMER FROZEN'), '#00e5ff');
    this.events.emit('break:start', {});
    this.setState('Break');
    this.saveShift();
  }

  private beginExitBreak(): void {
    this.shift.breakMode.beginExit();
    // Nobody waits for a countdown with the police behind them
    if (this.police.wanted.phase === 'clear') this.setState('BreakEnding');
    else {
      this.shift.breakMode.reset();
      this.backToWork();
    }
  }

  private backToWork(): void {
    this.shift.timer.setFrozen(!this.shift.firstPickupMade);
    this.audio.playPickupChime();
    this.ui.hud.showPopup(t('BACK TO WORK!'), '#00e676', true);
    this.events.emit('break:end', {});
    this.setState('Driving');
    this.saveShift();
  }

  private updateBreakGarageCheck(realDt: number): void {
    this.stopProgress = 0;
    this.stopLabel = '';
    if (this.garageCooldown > 0) {
      this.garageCooldown -= realDt;
      return;
    }

    const px = this.vehicle.currPosition.x;
    const pz = this.vehicle.currPosition.z;
    for (const g of this.map.garages) {
      const dist = Math.hypot(g.x - px, g.z - pz);
      if (dist <= BALANCE.garageRadius && this.vehicle.speed <= BALANCE.stopSpeedThreshold) {
        if (this.police.wanted.phase !== 'clear') {
          this.garageCooldown = 2.5;
          this.audio.playClick();
          this.ui.hud.showPopup(t('GARAGE CLOSED — LOSE THE POLICE FIRST!'), TROUBLE_RED);
          return;
        }
        this.garageStopTimer += realDt;
        this.stopProgress = Math.min(1, this.garageStopTimer / BALANCE.stopHoldDuration);
        this.stopLabel = t('ENTERING {place}...', { place: g.name.toUpperCase() });
        if (this.garageStopTimer >= BALANCE.stopHoldDuration) {
          this.garageStopTimer = 0;
          this.openShop(g.name);
        }
        return;
      }
    }
    this.garageStopTimer = 0;
  }

  private openShop(garageName: string): void {
    this.currentGarageName = garageName;
    this.pendingShopReplaceOfferId = null;
    this.pendingShopReplacePower = null;
    this.shop.rollSpecialPrice(this.rng);
    this.audio.playPickupChime();
    this.events.emit('shop:open', { garageName });
    this.setState('Shop');
    this.refreshShopScreen();
  }

  private refreshShopScreen(): void {
    this.saveShift(); // Comes after every purchase
    this.ui.showShop({
      garageName: this.currentGarageName,
      shop: this.shop,
      runSeed: this.shift.seed,
      deliveryCount: this.shift.deliveries,
      tier: this.shift.tier,
      wallet: this.shift.wallet,
      condition: this.shift.condition,
      powerManager: this.powerManager,
      town: this.town,
      buildBests: this.storage.buildBests,
      pendingReplaceOfferId: this.pendingShopReplaceOfferId,
      pendingReplacePower: this.pendingShopReplacePower,
    });
  }

  private handleShopBuyOffer(offerId: string, replaceSlotIndex?: number): void {
    if (replaceSlotIndex === -1) {
      this.pendingShopReplaceOfferId = null;
      this.pendingShopReplacePower = null;
      this.refreshShopScreen();
      return;
    }
    const stock = this.shop.getStock({
      runSeed: this.shift.seed,
      deliveryCount: this.shift.deliveries,
      tier: this.shift.tier,
      powerManager: this.powerManager,
      town: this.town,
    });
    const offer = stock.offers.find((o) => o.offerId === offerId);
    if (!offer) return;

    if (
      replaceSlotIndex === undefined &&
      this.powerManager.needsActiveSlotReplacement(offer.power.id)
    ) {
      this.pendingShopReplaceOfferId = offerId;
      this.pendingShopReplacePower = offer.power;
      this.refreshShopScreen();
      return;
    }

    const res = this.shop.buyOffer({
      offerId,
      wallet: this.shift.wallet,
      powerManager: this.powerManager,
      ctx: this.makePowerCtx(),
      replaceSlotIndex,
    });
    if (res.ok) {
      this.shift.itemsBought += 1;
      this.syncPowerFlags();
      this.notePairs(offer.power.id, this.powerManager.getStacks(offer.power.id));
      this.audio.playShopPurchase();
      this.events.emit('shop:purchase', { kind: 'power', cost: res.cost, label: res.label ?? '' });
    }
    this.pendingShopReplaceOfferId = null;
    this.pendingShopReplacePower = null;
    this.refreshShopScreen();
  }

  private handleShopRepair(pct: number): void {
    const res = this.shop.buyRepair({
      amountPct: pct,
      condition: this.shift.condition,
      wallet: this.shift.wallet,
      powerManager: this.powerManager,
    });
    if (res.ok) {
      this.shift.itemsBought += 1;
      this.vehicleStats.perfMult = this.shift.condition.performanceMult;
      this.mendDents(pct);
      this.blood.stains.wash();
      this.audio.playRepairWrench();
      this.events.emit('shop:purchase', { kind: 'repair', cost: res.cost, label: res.label ?? '' });
      this.refreshShopScreen();
    }
  }

  private handleShopCleanse(powerId: string): void {
    const res = this.shop.buyCleanse({
      powerId,
      tier: this.shift.tier,
      wallet: this.shift.wallet,
      powerManager: this.powerManager,
    });
    if (res.ok) {
      this.shift.itemsBought += 1;
      this.audio.playShopPurchase();
      this.events.emit('shop:purchase', { kind: 'cleanse', cost: res.cost, label: res.label ?? '' });
      this.refreshShopScreen();
    }
  }

  private handleShopReroll(): void {
    const res = this.shop.buyReroll({
      runSeed: this.shift.seed,
      deliveryCount: this.shift.deliveries,
      tier: this.shift.tier,
      wallet: this.shift.wallet,
      powerManager: this.powerManager,
      town: this.town,
    });
    if (res.ok) {
      this.audio.playDraftCardFlip();
      this.events.emit('shop:purchase', { kind: 'reroll', cost: res.cost, label: res.label ?? '' });
      this.refreshShopScreen();
    }
  }

  // --- Navigation (§8.4 GPS route for minimap) ---
  private updateNavigation(realDt: number, inBreak: boolean): void {
    this.routeRecomputeTimer -= realDt;
    const px = this.vehicle.currPosition.x;
    const pz = this.vehicle.currPosition.z;

    let goalX: number | null = null;
    let goalZ: number | null = null;

    if (inBreak) {
      let bestD = Infinity;
      for (const g of this.map.garages) {
        const d = Math.hypot(g.x - px, g.z - pz);
        if (d < bestD) {
          bestD = d;
          goalX = g.x;
          goalZ = g.z;
        }
      }
    } else if (this.shift.activeFares.length > 0) {
      const bestFare = this.nearestFare()!;
      goalX = bestFare.destinationX;
      goalZ = bestFare.destinationZ;
    } else if (this.storage.settings.navPointNearestPassenger && this.spawner.waiting.length > 0) {
      let bestD = Infinity;
      for (const wp of this.spawner.waiting) {
        const d = Math.hypot(wp.x - px, wp.z - pz);
        if (d < bestD) {
          bestD = d;
          goalX = wp.x;
          goalZ = wp.z;
        }
      }
    }

    this.goal = goalX === null || goalZ === null ? null : { x: goalX, z: goalZ };
    if (goalX === null || goalZ === null) {
      this.routeWaypoints = [];
      return;
    }

    if (this.routeRecomputeTimer <= 0) {
      this.routeRecomputeTimer = 0.5;
      const route = this.map.graph.findRouteBetweenPoints(px, pz, goalX, goalZ, {
        allowShortcuts: this.powerManager.has('local_knowledge'),
      });
      this.routeWaypoints = route.waypoints;
    }
  }

  /** Where the GPS route leads from here: 0 = straight ahead, positive = to the right. Null without a route. */
  private bearingOfRoute(): number | null {
    const { currPosition: p, forwardDir: f, rightDir: r } = this.vehicle;
    const straight = this.powerManager.has('local_knowledge') ? this.goal : null;
    const ahead =
      straight ??
      this.routeWaypoints.find((w) => Math.hypot(w.x - p.x, w.z - p.z) > 16) ??
      this.routeWaypoints[this.routeWaypoints.length - 1];
    if (!ahead) return null;
    const x = ahead.x - p.x;
    const z = ahead.z - p.z;
    return Math.atan2(x * r.x + z * r.z, x * f.x + z * f.z);
  }

  /** The passenger whose stop is closest, or null with nobody on board. */
  private nearestFare(): ActiveFare | null {
    const { x, z } = this.vehicle.currPosition;
    let nearest: ActiveFare | null = null;
    let best = Infinity;
    for (const fare of this.shift.activeFares) {
      const d = Math.hypot(fare.destinationX - x, fare.destinationZ - z);
      if (d >= best) continue;
      best = d;
      nearest = fare;
    }
    return nearest;
  }

  private finishShift(): void {
    const build = strongestBuild(this.powerManager.getOwnedList());
    const summary: ShiftSummary = {
      seed: this.shift.seed,
      score: this.shift.score,
      walletRemaining: this.shift.wallet.balance,
      cashSpent: this.shift.wallet.totalSpent - this.shift.finesPaid,
      itemsBought: this.shift.itemsBought,
      deliveries: this.shift.deliveries,
      grades: { ...this.shift.grades },
      bestStyleCombo: this.shift.style.bestCombo,
      bestDeliveryCombo: this.shift.bestDeliveryCombo,
      longestDrift: this.vehicle.drift.longestDrift,
      maxAirtime: this.vehicle.drift.maxAirtime,
      distanceDriven: this.vehicle.distanceDriven,
      pedestriansHit: this.shift.pedestriansHit,
      ruleViolations: this.shift.rules.totalViolations,
      timeSurvived: this.shift.timer.elapsed,
      powersTaken: this.powerManager.getOwnedList().map((o) => ({
        id: o.def.id,
        name: o.def.name,
        icon: o.def.icon,
        stacks: o.stacks,
      })),
      build,
      pairsFound: this.pairsFound,
      arrested: this.arrested,
      chases: this.shift.chases,
      chasesEscaped: this.shift.chasesEscaped,
      finesPaid: this.shift.finesPaid,
    };

    const { isNewBest } = this.storage.recordShift({
      score: summary.score,
      deliveries: summary.deliveries,
      seed: summary.seed,
      timeSurvived: summary.timeSurvived,
      mapId: this.activeMapId,
      build,
    });

    this.events.emit('shift:end', {
      score: summary.score,
      deliveries: summary.deliveries,
      seed: summary.seed,
    });

    this.setState('ShiftOver');
    this.ui.showShiftOver(summary, isNewBest, this.storage.highScores, this.activeMapId);
  }

  private maxFares(): number {
    return 1 + ['double_booking', 'folding_seat', 'party_bus'].filter((id) => this.powerManager.has(id)).length;
  }

  private debugSpawnPassenger(type: PassengerTypeId): void {
    const wp = this.spawner.spawnForcedType(
      type,
      this.vehicle.currPosition.x,
      this.vehicle.currPosition.z,
      this.shift.tier,
      this.map,
      this.rng,
      this.powerManager.has('local_knowledge')
    );
    if (wp) {
      this.ui.hud.showPopup(`SPAWNED ${wp.type.emoji} ${wp.type.name.toUpperCase()}`, '#00e676');
    }
  }

  private renderFrame(alpha: number, dt: number, realDt = dt): void {
    const preset = GRAPHICS_PRESETS[this.storage.settings.graphicsPreset];
    const inWorld =
      this.state === 'Driving' ||
      this.state === 'Break' ||
      this.state === 'ShiftIntro' ||
      this.state === 'BreakEnding' ||
      this.state === 'Busted' ||
      this.state === 'ShiftEnding';
    if (this.state === 'Driving' && this.storage.settings.adaptiveResolution && this.adaptive.update(realDt)) {
      this.syncPixelRatio();
    }

    this.loop.pace = this.crashTime.update(inWorld ? realDt : 0);

    // Holds still while the game is paused
    this.rumble.update(inWorld ? dt : 0, this.vehicle.speed, this.vehicle.offRoadShare);

    // Update vehicle visual
    this.vehicleVisual.update(inWorld ? alpha : 1, dt, {
      powers: this.powerManager,
      sense: this.sense,
      shift: this.shift,
      vehicle: this.vehicle,
      stopBearing: this.bearingOfRoute(),
    });
    this.peds.renderFrame(inWorld ? alpha : 1);
    this.traffic.renderFrame(inWorld ? alpha : 1);

    // Camera
    let lightFocusX = this.vehicle.currPosition.x;
    let lightFocusY = this.vehicle.currPosition.y;
    let lightFocusZ = this.vehicle.currPosition.z;

    if (this.state === 'MainMenu') {
      const ang = this.timeSec * 0.14;
      const view = this.map.menuView;
      if (view) {
        const cy = this.map.heightMap.sample(view.x, view.z);
        this.camera.position.set(view.x + Math.sin(ang) * view.radius, cy + view.height, view.z + Math.cos(ang) * view.radius);
        this.camera.lookAt(view.x, cy + 5, view.z);
        lightFocusX = view.x;
        lightFocusY = cy;
        lightFocusZ = view.z;
      } else if (this.activeMapId === 'mikolow') {
        // Scenic slow orbit framing Mikołów's Rynek & Bazylika św. Wojciecha
        const rynek = this.map.landmarks.find(
          (l) => l.style === 'townhall' || l.id.includes('rynek')
        );
        const cx = rynek ? rynek.x : 0;
        const cz = rynek ? rynek.z : 0;
        const cy = this.map.heightMap.sample(cx, cz);
        this.camera.position.set(cx + Math.sin(ang) * 145, cy + 56, cz + Math.cos(ang) * 145);
        this.camera.lookAt(cx, cy + 16, cz);
        lightFocusX = cx;
        lightFocusY = cy;
        lightFocusZ = cz;
      } else {
        // Scenic slow orbit around downtown Raxi Tower on title screen!
        this.camera.position.set(Math.sin(ang) * 140 + 25, 65, Math.cos(ang) * 140 + 45);
        this.camera.lookAt(20, 28, 45);
      }
    } else {
      const inp = this.input.state;
      this.chaseCam.update(
        this.vehicle,
        inWorld ? alpha : 1,
        dt,
        inp.lookBack,
        inp.cameraLeft,
        inp.cameraRight,
        inp.throttle > 0.1 || inp.brake > 0.1,
        this.vehicleVisual.cameraRaise,
        this.powerWorld.cameraRetreat
      );
    }

    // Shadow map follows player (§6.3) or scenic focal point on Main Menu
    const vp = this.vehicle.currPosition;
    this.sunLight.target.position.set(lightFocusX, lightFocusY, lightFocusZ);
    this.sunLight.position.set(...SUN_OFFSET).add(this.sunLight.target.position);
    this.sunLight.target.updateMatrixWorld();

    // After a crash the view opens up again over a second or so, not at once
    const reach = this.state === 'MainMenu' ? 1 : reachAtSpeed(this.vehicle.speed);
    this.reach += (reach - this.reach) * (1 - Math.exp(-2.5 * dt));
    this.fog.near = preset.fogNear * this.reach;
    this.fog.far = preset.fogFar * this.reach;

    // Spatial chunk culling
    this.city.updateVisibility(
      this.camera.position.x,
      this.camera.position.z,
      preset.drawDistance * this.reach,
      preset.shadows ? preset.shadowRange : 0,
      { camera: this.camera, sun: this.sunLight }
    );

    // Props, FX, Garage beams animation
    if (inWorld) {
      this.city.props.update(dt, vp.x, vp.z);
      this.fx.update(dt, this.vehicle, this.shift.condition.condition);
      this.powerWorld.draw(dt, alpha);
      this.taxiFx.update(dt);
      this.crashFx.update(dt, this.traffic.everyone, vp.x, vp.z);
      this.powerFx.update(dt, this.camera.position);
    }
    this.city.update?.(this.timeSec);
    // Garages only open during a break; until then their markers stay in the background
    const inBreakMode = this.state === 'Break';
    for (const marker of this.garageMarkers) {
      marker.update(this.timeSec, vp.x, vp.z, inBreakMode || !inWorld, inWorld ? 1 : 0);
    }

    // Audio engine update
    let maxSlip = 0;
    for (let i = 0; i < this.vehicle.wheels.length; i++) {
      const s = this.vehicle.wheels[i].slipAmount;
      if (s > maxSlip) maxSlip = s;
    }
    // The pedals also work during the countdown: the car is held, but the engine revs
    const inIntro = this.state === 'ShiftIntro';
    const pedalsLive = inIntro || this.state === 'Driving' || this.state === 'Break';
    const throttle = pedalsLive ? this.input.state.throttle : 0;
    const brake = pedalsLive ? this.input.state.brake : 0;
    const reversing = this.vehicle.isReversing && !inIntro;
    this.audio.update(dt, {
      speed: this.vehicle.speed,
      throttle: reversing ? brake : throttle,
      brake: reversing ? throttle : brake,
      reversing,
      neutral: inIntro || this.vehicle.drift.isAirborne,
      slip: maxSlip,
      boosting: this.vehicle.isBoosting,
      drifting: this.vehicle.isDriftMode || this.vehicle.drift.isDrifting,
      condition: this.shift.condition.condition,
      active: inWorld,
    });
    this.showSirens(dt, inWorld);

    // HUD update
    if (inWorld || this.state === 'Resuming') {
      let countdownText: string | null = null;
      if (this.state === 'Resuming') {
        countdownText = String(Math.max(1, Math.ceil((this.resumeTimer / BALANCE.resumeCountdownSeconds) * 3)));
      }
      if (this.state === 'ShiftIntro') {
        countdownText = String(Math.max(1, Math.ceil(this.stateTimer)));
      } else if (this.state === 'BreakEnding') {
        countdownText = t('BACK TO WORK!');
      }

      this.ui.hud.update(
        {
          shift: this.shift,
          powerManager: this.powerManager,
          sense: this.sense,
          speedMs: this.vehicle.speed,
          blinker: this.vehicle.blinker,
          blinkerLit: Math.sin(this.timeSec * 14) > 0,
          boosting: this.vehicle.isBoosting,
          driftMode: this.vehicle.isDriftMode,
          inBreakMode: this.shift.breakMode.active,
          countdownText,
          stopProgress: this.stopProgress,
          stopLabel: this.stopLabel,
          activeEvent: this.shift.difficulty.activeEvent,
          rulesChecklist: this.shift.rules.checklist,
          settings: this.storage.settings,
          map: this.map,
          playerX: vp.x,
          playerZ: vp.z,
          playerYaw: this.vehicle.getYaw(),
          routeWaypoints: this.routeWaypoints,
          waitingPassengers: this.spawner.waiting,
          controlScheme: this.input.lastActiveDevice === 'gamepad' ? 'gamepad' : 'keyboard',
          police: this.police,
        },
        dt
      );
    }

    // Render 3D scene
    this.renderer.render(this.scene, this.camera);

    // Update debug panel
    this.debugPanel.update(
      this.loop.fps,
      this.renderer,
      this.shift.getDebugBalanceReadout()
    );
  }
}
