# Raxi: Implementation Plan

> **Raxi** is a roguelike arcade taxi game. Each run is one **shift**. You start with a basic cab and no powers. You pick up and deliver passengers before the shift timer runs out. After every **3 deliveries** you choose **1 of 3 powers**, like Slay the Spire's card and relic drafts. When the timer reaches zero the shift ends and you get a score.
>
> Driving should feel like **Crazy Taxi + GTA V arcade handling**. The visuals should look like a **2012-era low-poly 3D** game.

This document is the full spec for the implementing agent. Follow the milestones in order. Each milestone ends with a playable build and has acceptance criteria.

---

## 1. Platform decision: **Browser (WebGL2), packaged to a Windows .exe later**

| Option | Pros | Cons |
|---|---|---|
| **Browser: TypeScript + Three.js + Rapier (chosen)** | No install, instant sharing (itch.io / GitHub Pages). Everything is plain code with no editor scene files, which suits AI implementation. The Gamepad API is standard, so controller support is easy later. 2012-level graphics run well in WebGL2. Can be wrapped as a Windows .exe with **Tauri** or **Electron** without code changes. | No built-in editor. Some browser performance overhead (fine for this art style). |
| Godot 4 → Windows exe | Real engine, good tooling | Editor-centric `.tscn`/`.tres` workflow is error-prone for an AI working text-only. Harder to test headlessly. |
| Unity / Unreal | Powerful | Heavy, licensing, binary assets, overkill for the art style |

**Decision:** Build a browser game first. In milestone M9, add a Tauri build target to produce `Raxi.exe` for Windows.

### Tech stack
- **Language:** TypeScript (strict mode)
- **Build/dev:** Vite
- **Rendering:** Three.js (latest stable, WebGL2 renderer)
- **Physics:** `@dimforge/rapier3d-compat` (WASM, deterministic, fast)
- **UI / HUD / menus:** Plain HTML + CSS overlay over the canvas (no React). A small `UIManager` swaps screens.
- **Audio:** Web Audio API, wrapped in an `AudioManager`. `howler.js` is allowed if convenient.
- **Debug tuning:** `lil-gui`, shown only with the `?debug` URL flag
- **Tests:** Vitest for pure logic. Optional Playwright smoke test.
- **Lint/format:** ESLint + Prettier
- **Packaging (M9):** `vite build` → static site. Tauri v2 → Windows `.exe`.

### Performance targets ("not graphically demanding")
- 60 FPS at 1080p on an Intel Iris Xe / GTX 1050-class GPU
- Fewer than **300 draw calls** and fewer than **500k triangles** in view
- Initial load under 5 s, with no large asset downloads (mostly procedural geometry)
- Quality presets: Low (no shadows, 0.75 resolution scale), Medium, High

---

## 2. Project structure

```
raxi/
├─ index.html
├─ package.json / tsconfig.json / vite.config.ts
├─ public/
│  ├─ audio/            # CC0 sfx + music loops
│  └─ textures/         # small atlases (optional, most textures are canvas-generated)
├─ src/
│  ├─ main.ts                 # bootstrap: renderer, physics init, Game
│  ├─ core/
│  │  ├─ Game.ts              # top-level state machine + main loop
│  │  ├─ Loop.ts              # fixed timestep (60 Hz physics) + render interpolation
│  │  ├─ EventBus.ts          # typed pub/sub (GameEvents map)
│  │  ├─ Rng.ts               # seeded RNG (mulberry32 / sfc32)
│  │  └─ config/
│  │     ├─ balance.ts        # ALL gameplay numbers (timer, scoring, difficulty)
│  │     ├─ vehicle.ts        # car tuning presets
│  │     └─ graphics.ts       # quality presets
│  ├─ input/
│  │  ├─ Actions.ts           # action enum + InputState shape
│  │  ├─ InputManager.ts      # merges devices -> InputState each frame
│  │  ├─ KeyboardDevice.ts
│  │  ├─ GamepadDevice.ts     # stub in MVP, implemented in M10
│  │  └─ bindings.ts          # default bindings, (later) rebinding + persistence
│  ├─ physics/
│  │  ├─ PhysicsWorld.ts      # Rapier world wrapper, collision groups, contact events
│  │  └─ collisionGroups.ts
│  ├─ vehicle/
│  │  ├─ ArcadeVehicle.ts     # raycast-wheel arcade car controller
│  │  ├─ VehicleStats.ts      # base stats + modifier stack -> final stats
│  │  ├─ VehicleVisual.ts     # mesh, wheel spin/steer, body roll, lights
│  │  ├─ PowerModels.ts       # loads powers.glb and its four materials
│  │  ├─ parts/               # what the powers bolt onto the taxi: where it goes and how it moves
│  │  └─ DriftDetector.ts     # slip angle, airtime, two-wheel, spins
│  ├─ camera/ChaseCamera.ts
│  ├─ world/
│  │  ├─ mapData.ts           # hand-authored road graph, districts, landmarks
│  │  ├─ RoadGraph.ts         # nodes/edges/lanes, A* pathfinding, nearest-point queries
│  │  ├─ CityBuilder.ts       # deterministic generation of meshes + colliders
│  │  ├─ Terrain.ts           # outskirts heightmap (roads flattened)
│  │  ├─ Chunks.ts            # merged geometry per chunk, culling
│  │  ├─ Props.ts             # instanced lamps, trees, hydrants, benches
│  │  └─ textures/            # canvas texture generators (windows, asphalt, etc.)
│  ├─ traffic/
│  │  ├─ TrafficManager.ts    # spawn/despawn pool around player
│  │  ├─ TrafficCar.ts        # lane following, braking, knocked state
│  │  ├─ TrafficLights.ts
│  │  └─ Pedestrians.ts       # simple walkers, dive-away AI, handed to Casualties.ts when hit
│  ├─ gameplay/
│  │  ├─ Shift.ts             # run state: timer, score, tier, deliveries
│  │  ├─ ShiftTimer.ts
│  │  ├─ PassengerSpawner.ts
│  │  ├─ Passenger.ts         # types, weights, patience
│  │  ├─ Fare.ts              # active ride: route length, par time, live ratings
│  │  ├─ StyleTracker.ts      # style points, combos
│  │  ├─ SafetyTracker.ts     # penalties
│  │  ├─ RulesTracker.ts      # traffic-rule violations: red light, no blinker, speeding, wrong lane
│  │  ├─ CarCondition.ts      # car health 0-100%, damage sources, performance penalty
│  │  ├─ Wallet.ts            # spendable cash (separate from score)
│  │  ├─ BreakMode.ts         # pause-for-shop mode (timer frozen, passengers hidden)
│  │  ├─ Scoring.ts           # pure functions: grade, time bonus, cash
│  │  └─ Difficulty.ts        # tier scaling
│  ├─ shop/
│  │  ├─ Shop.ts              # purchase logic: buy power, repair, cleanse curse, reroll
│  │  ├─ ShopStock.ts         # seeded stock generation, regenerated after every delivery
│  │  └─ Pricing.ts           # pure price functions
│  ├─ powers/
│  │  ├─ PowerTypes.ts        # PowerDef, rarity, tags, hooks
│  │  ├─ powers/              # one file per category: stats.ts, triggers.ts, gear.ts, actives.ts, cursed.ts
│  │  ├─ world/               # what powers do in the street: coins, gates, convoy, ice, bowling ball
│  │  ├─ PowerRegistry.ts
│  │  ├─ PowerManager.ts      # owned powers, stacks, hook dispatch, active slots, counters
│  │  ├─ StatSystem.ts        # StatKey -> (base + Σadd) × Π(mul)
│  │  ├─ PowerOdds.ts         # rarity, synergy and stack weights, shared by draft, shop and Mystery Crate
│  │  └─ Draft.ts             # weighted card offering
│  ├─ ui/
│  │  ├─ UIManager.ts
│  │  ├─ PowerPicture.ts      # a power's picture from the card sheet
│  │  ├─ screens/             # MainMenu, Pause, Draft, Shop, ShiftOver, Settings, HowToPlay, PowerCard
│  │  ├─ hud/                 # Timer, Score, FarePanel, NavArrow, Minimap, Speedo, Popups, Abilities, Veils
│  │  └─ styles.css
│  ├─ audio/AudioManager.ts, EngineSound.ts
│  ├─ fx/                     # tire smoke, sparks, flames, lightning, waves, portals, skid marks, camera shake
│  ├─ save/Storage.ts         # localStorage: highscores, settings
│  └─ debug/                  # debug panel, physics debug draw, cheats
└─ tests/                     # vitest specs for Scoring, StatSystem, Draft, RoadGraph, Rng
```

**Rules for the implementer**
- Keep gameplay logic (scoring, powers, timer, draft, pathfinding) **pure and testable**, with no Three.js imports.
- Keep all tunable numbers in `src/core/config/*`. Do not hard-code magic numbers in systems.
- Systems talk to each other through the typed `EventBus` (e.g. `fare:pickup`, `fare:delivered`, `style:drift`, `safety:collision`, `draft:open`), so powers can hook into anything.
- Use the seeded RNG for anything random in a run (passenger spawns, draft offers). Show the seed on the Shift Over screen.

---

## 3. Core architecture

### 3.1 Game state machine
```
Boot → MainMenu → ShiftIntro (3-2-1) → Driving ⇄ Paused
                                        Driving → Draft (paused world) → Driving
                                        Driving (no passenger on board) → Break (timer frozen, free roam)
                                        Break → Shop (inside a garage zone, world paused) → Break
                                        Break → Driving ("Back to work", 1 s countdown)
                                        Driving → ShiftEnding (car coasts, 2 s) → ShiftOver → MainMenu / Restart
```

### 3.2 Main loop
- Fixed physics step of **1/60 s** using an accumulator, capped at 5 steps per frame.
- Order per step: `Input → Powers(tick) → Vehicle → Traffic → Physics.step → Contacts → Gameplay(Shift/Fare/Trackers) → Timer`.
- Render each frame with interpolated transforms. Update the camera, HUD and FX per render frame.
- While in Draft/Paused/Shop, stop physics and timers. In **Break** physics keeps running but all shift timers are frozen (see 8.5). Keep rendering (blurred/dimmed background).

### 3.3 Collision groups
`PLAYER, TRAFFIC, STATIC_WORLD, PROPS_BREAKABLE, PEDESTRIAN (sensor, reports overlap with PLAYER), ZONE_SENSOR, GROUND`. Pickup/drop-off/garage zones are sensor colliders. Turn on CCD for the player car.

---

## 4. Input (keyboard now, controller-ready)

Gameplay code reads only **actions**, never keys. Each device produces a partial `InputState`. `InputManager` merges them by taking the largest absolute value.

```ts
interface InputState {
  throttle: number;   // 0..1
  brake: number;      // 0..1 (brake, then reverse when nearly stopped)
  steer: number;      // -1..1
  handbrake: boolean;
  boost: boolean;     // nitro, if owned
  ability1: boolean;  // active power slot 1
  ability2: boolean;  // active power slot 2
  ability3: boolean;  // active power slot 3, with a Glovebox
  horn: boolean;
  indicatorLeft: boolean;   // toggles left blinker (edge-triggered)
  indicatorRight: boolean;  // toggles right blinker (edge-triggered)
  shopBreak: boolean;       // start/end Break mode (only without passenger on board)
  lookBack: boolean;
  resetCar: boolean;  // flips upright, costs time
  pause: boolean;
  // menu nav (edge-triggered)
  uiUp, uiDown, uiLeft, uiRight, uiConfirm, uiBack: boolean;
}
```

| Action | Keyboard (default) | Future gamepad (standard mapping) |
|---|---|---|
| Throttle | W / ↑ | RT |
| Brake / reverse | S / ↓ | LT |
| Steer | A D / ← → | Left stick X |
| Handbrake (drift) | Space | A / Cross |
| Boost | Left Shift | B / Circle |
| Ability 1 / 2 | Q / E | X / Y (or LB / RB) |
| Horn | H | L3 |
| Look back | C | R3 |
| Left / right blinker | Z / X | D-pad left / right |
| Start / end shop break | B | D-pad up |
| Reset car | R (hold 1 s) | Back/View (hold) |
| Pause | Esc / P | Start |
| Draft card select | 1 / 2 / 3, or ←/→ + Enter | D-pad + A |

- Keyboard steering is **digital → analog smoothed**: ramp at about 6/s, return to center at about 10/s. Steering ramps faster when reversing direction.
- `GamepadDevice` (M10): poll `navigator.getGamepads()`, apply a dead zone of 0.15 with a radial curve, rumble via `vibrationActuator` on crashes. In M1, create the class as a stub that returns an empty state so the architecture is in place.
- UI screens must be fully navigable with the `ui*` actions (not mouse-only), so gamepad support works automatically.

---

## 5. Vehicle: arcade handling (GTA V-like)

### 5.1 Approach
Use a **custom raycast-wheel controller** on a Rapier dynamic rigid body. It is fully tunable and gives arcade behavior. Rapier's `DynamicRayCastVehicleController` may be used as a base **only if** it meets the feel targets in 5.3.

Chassis: box collider of about 1.9 × 1.4 × 4.4 m, mass 1200 kg, **center of mass lowered** by about 0.4 m, angular damping around 2.

Per wheel (4 wheels), each physics step:
1. **Suspension:** raycast down from the wheel mount (rest length 0.5 m). Spring force `k·compression − c·compressionVelocity`, applied at the mount point.
2. **Longitudinal:** apply engine force at the driven wheels (RWD or AWD, depending on the cab). The force follows a curve that fades out near top speed. Apply brake force against velocity. Below about 1 m/s with the brake held, switch to reverse (top speed 12 m/s).
3. **Lateral grip:** compute the lateral velocity at the contact point. Apply an impulse cancelling `grip × lateralVel` (grip 0..1 per step). With the **handbrake**, cut rear grip to about 35%. The rear slides out and the player drifts.
4. **Steering:** the max steer angle depends on speed, from 35° at 0 km/h down to 8° at 160 km/h, and beyond that it shrinks with the square of the speed. Steering eases toward the target angle.

Arcade assists (all tunable):
- **Downforce** proportional to v² up to 160 km/h and constant beyond, which keeps the car planted at high speed.
- **Anti-roll torque** and a strong **self-righting torque** when roll exceeds 50°. If the car stays upside down for more than 2 s, auto-reset it (with a safety penalty).
- **Air control:** while airborne, small pitch and yaw torque from steer/throttle. Gravity × 1.6 while airborne for snappy jumps.
- **Drift assist:** while drifting, add a small yaw stabilization so drifts are controllable and long (Crazy Taxi / GTA feel). Throttle during a drift keeps it going.
- **Collision response:** Rapier alone decides how everyone bounces off. `Crashes` measures each blow (how many m/s it changes the speed of either side) and that number drives everything else:
  - below 1.5 m/s it is a scratch: sparks and noise. Only a full second of scraping costs as much as the gentlest crash; the hardest that counts is 12 m/s.
  - traffic uses each vehicle's listed mass. A straight hit pushes a car down the road, a hit near either end spins it, and tyres resist sideways skids. A sliding wreck can take other cars with it. Up to three of them pay as wrecks ("PILE-UP").
  - bodywork dents where it was hit (the taxi's goes out again with repairs), glass and panels fly, and the hardest hits cost a wheel and hold the picture for a third of a second. Turning off Camera Shake turns that and the kick of the camera off.
  - cars that the taxi only passes closely keep driving, which makes them near misses.

### 5.2 Base stats (starting cab: "Yellow Classic")
| Stat | Value |
|---|---|
| Top speed | 210 km/h; never above 600 km/h with all bonuses |
| 0–100 km/h | 5 s |
| 0–200 km/h | 15 s |
| Braking 100→0 | ~2.5 s |
| Grip | 0.85 |
| Handbrake rear grip | 0.35 |
| Nitro | +200% engine force, +63 km/h top speed |
| Rocket | +400% engine force, +190 km/h top speed |
| Short boosts (Flint Tires, Windsock, Time Gates) | +40% engine force, +31.5 km/h top speed |

These stats go through `StatSystem`, so powers can modify them. Boosts are shares of the base taxi that are added after all other bonuses (`boosts` in `src/core/config/vehicle.ts`), so they are worth the same on every taxi. Only the strongest one counts at a time.

### 5.3 Feel acceptance criteria (M1)
- Car never feels "floaty". It lands from a 3 m ramp without bouncing more than once.
- A 90° turn at 60 km/h without braking works with steering only.
- Handbrake at 80 km/h + steer produces a controllable drift lasting 2 s or more, with recovery by counter-steering or releasing.
- Car doesn't flip on curbs or in normal cornering. It only flips in big crashes or bad landings.
- From any normal speed, a 180° handbrake turn is possible.
- At 100 km/h a straight rear-end hit pushes a sedan forward and slows the taxi sharply. A glancing hit against a car or wall leaves the driver enough speed to steer away.

### 5.4 Visual feedback
Body roll and pitch on the visual mesh (exaggerated, not physical), wheel spin and steer, brake lights, tire smoke while slipping, skid marks (pooled decal ribbons), sparks on wall scrapes, FOV kick and speed lines while boosting.

### 5.5 Camera (`ChaseCamera`)
- Spring-damped follow behind and above the car (about 6.5 m back, 2.5 m up). Looks a little ahead of the car along its velocity.
- FOV goes from 65° to 80° with speed. Small shake on impacts and landings.
- Raycast from the car to the camera and pull the camera in to avoid clipping into buildings.
- Smoothly swing behind the velocity direction while reversing (> 2 s). Look-back key flips the camera instantly.

---

## 6. World: city + surroundings

### 6.1 Layout (static map, the same every run)
The map stays the same in every run so players learn routes and shortcuts, as in Crazy Taxi. Runs vary through passengers, powers and difficulty.

- **Total area:** about 2.4 × 2.4 km. **City core:** about 1.2 × 1.2 km in the center.
- **Grid basis:** blocks of about 90 m with 14 m roads (2 lanes per direction on avenues, 1 per direction on streets). Break the grid on purpose with a diagonal river, a park, curved coastal roads and a few diagonal boulevards, so it doesn't feel like a spreadsheet.

| District | Location | Character | Gameplay features |
|---|---|---|---|
| **Downtown** | center | 40–150 m towers, plazas, wide avenues | Dense traffic, landmark towers for orientation, underground parking ramp shortcut |
| **Residential** | west & north | 2–3 floor houses, trees, narrow streets, cul-de-sacs | Pedestrians, low speed limits, back alleys as shortcuts |
| **Industrial / Docks** | east, on the coast | Warehouses, containers, cranes, rail line | Jump ramps (container stacks, loading docks), open lots for drifting |
| **Park & River** | diagonal through the city | River with 4 bridges, central park with paths | Off-road shortcuts through the park, one raised drawbridge jump |
| **Outskirts** | outside the ring highway | Gentle hills (heightmap), country roads, gas station, farm, quarry, lookout hill, small airfield | Long high-value fares, big jumps in the quarry, high-speed highway |

- A **ring highway** circles the city core with 6 on/off ramps and one overpass (the only multi-level road piece, to keep complexity down).
- **Map edge:** ocean on the east and south, mountains on the north and west, plus invisible walls. Fog hides the edge.
- **Landmarks** (named destinations with distinctive simple models, also used for orientation): Raxi Tower, Central Station, City Hospital, Stadium, Shopping Mall, Harbor Bar, University, City Hall, Lighthouse, Hilltop Lookout, Airfield, Farm Market, Quarry, Beach Club, Police HQ, Cinema. Generic addresses fill the rest.

### 6.2 Data and generation
- `mapData.ts`: **hand-authored** road graph (nodes with positions, edges with lane counts, road type and speed limit), district polygons, landmark positions and footprints, ramp placements.
- `CityBuilder.ts`: generates buildings per block **deterministically with a fixed map seed**. Footprints are subdivided lots. Heights come from district rules. Window textures come from a canvas-generated atlas, plus simple rooftop clutter.
- Roads: generated meshes from the graph (asphalt strips, lane markings via texture, intersection patches, sidewalks raised 15 cm with a beveled curb collider so cars can mount them).
- Outskirts terrain: low-res heightmap mesh (about 128×128) with roads carved and flattened. Use a Rapier heightfield collider.
- Colliders: one cuboid per building (or a compound for L-shapes), trimesh only for roads and ramps. Breakable props (lamps, hydrants, fences, cones, newspaper stands) are light dynamic bodies that wake on hit, are pooled, and reset when far away.

### 6.3 Rendering approach (2012 look)
- Low-poly geometry, **vertex colors + small textures**, flat/Lambert or simple Phong materials, one directional sun with a shadow map (2048, follows the player, about 150 m range), hemisphere ambient light, **distance fog**.
- **Merge static geometry per 200 m chunk** (`BufferGeometryUtils.mergeGeometries`) to keep draw calls low. Use frustum culling per chunk. Use `InstancedMesh` for trees, lamps, props and traffic car bodies where possible.
- Cheap extras on High quality only: FXAA, vignette.
- **Lighting:** fixed bright daytime lighting for the whole shift (no day-night cycle). Sky, sun angle and fog color are constant.

### 6.4 Art direction
Bright, saturated, slightly cartoony (Crazy Taxi meets Kenney-style low poly). Yellow cab as the hero color. Districts get distinct palettes: Downtown cool blues and greys, Residential warm pastels, Docks rust and orange, Outskirts greens and ochre. CC0 assets (e.g. Kenney City / Car kits, glTF) **may** be added later through a `ModelLibrary` abstraction, but the MVP must work fully with procedural geometry.

---

## 7. Traffic & pedestrians

### 7.1 Traffic
- Pool of **30–40 cars** (density scales with difficulty tier). Spawn 120–250 m from the player, off-screen, on lanes. Despawn when more than 300 m away.
- Each car follows lane splines from the road graph, keeps a target speed equal to the speed limit, and brakes for the car ahead (forward raycast). Cars stop at **traffic lights** (simple 4-phase timers at major intersections) and pick random turns at intersections.
- Cars are **kinematic** while driving normally. When hit by the player above a small impulse, they switch to **dynamic** ("knocked"), tumble physically, and despawn after 10 s out of view.
- They react to the horn (and the "Loud Horn" power) by swerving to the side.
- Vehicle types (visual only plus a mass variation): sedan, hatchback, van, bus (heavy), truck (heavy), police car (cosmetic in the MVP).

### 7.2 Pedestrians
- Simple low-poly people (about 150 triangles each, instanced/pooled) walking along sidewalks near the player (max about 60).
- **Pedestrians can be run over.** Their AI still tries to **dive out of the way** when a car approaches fast, but dives are not guaranteed (crowded sidewalks, high speed, off-road driving), so hitting one is avoidable but possible.
- **Run over (realistic, with gore):** when the player car touches a pedestrian at 5 km/h or more, the person goes limp and the physics takes over. The bumper sweeps their legs away and they fold over the bonnet, go over the roof at speed, fall off to the side or end up under the wheels. They bleed on the road, on the car and into their clothes, and stay where they come to rest. In very fast hits a lower leg or arm comes off. Effects on the player:
  - **Car damage:** −3% car condition (see 8.6), multiplied by `stat(car.damageTaken)`.
  - **Speed:** the car loses the momentum that a person of 75 kg takes away, about 6% of its speed. It is never thrown off course.
  - **Bumps:** wheels climb over whoever lies on the road.
  - **Safety:** penalty 0.50 (see 9.5), breaks the style combo, passenger shouts.
- Bystanders within 24 m stop and stare or hurry away. Traffic brakes for people on the road and steers around them.
- Pedestrians respawn elsewhere after 20 s. Bodies stay until the taxi is 170 m away.
- Ghost Cab passes through pedestrians. Traffic cars never run anyone over.
- Waiting passengers are special pedestrians with a marker above them (see 8.2). They can be run over too: that fare is lost and the normal damage applies.

---

## 8. Core gameplay loop

### 8.1 Shift flow
1. A shift starts with a 3-2-1 countdown. Timer starts at **90 s**, score at 0, no powers, starting cab.
2. Passengers wait around the city. The player drives to one and stops in their pickup ring.
3. **Pickup →** the timer gets a pickup bonus, the destination is shown, and the ride starts.
4. Drive to the destination following the **nav arrow**. Speed, style and safety are tracked live.
5. **Delivery →** the passenger rates the ride, you earn **cash** (added to both your spendable **wallet** and your **score**) and a **delivery time bonus**.
6. After deliveries 1, 3, 5, 7 and 9, and then after every third **→** **Power Draft** (pause, choose 1 of 3).
7. The timer counts down the whole time (even while carrying a passenger). At 0 → **Shift Over**.
8. When no passenger is on board, the player may start a **shop break** to freeze the timer and visit a garage (see 8.5).

### 8.2 Passengers
- Always keep **6–10 waiting passengers** within about 300 m of the player, at sidewalk spawn points from the road graph. Waiting passengers expire after 60 s and respawn elsewhere.
- **Marker color shows trip length** (like Crazy Taxi): 🟢 short (< 500 m), 🟡 medium (500–1200 m), 🔴 long (> 1200 m, often to the outskirts). This lets the player choose between risk and reward.
- **Passenger types** set what they care about through rating weights `(speed, style, safety)`, shown as icons on the marker and fare panel:

| Type | Weights (spd/sty/saf) | Notes | Spawn weight |
|---|---|---|---|
| Regular | 0.4 / 0.3 / 0.3 | baseline | 40% |
| Businessman | 0.7 / 0.1 / 0.2 | tight par time, good tips | 15% |
| Thrill-seeker | 0.3 / 0.6 / 0.1 | loves drifts & jumps | 15% |
| Grandma | 0.05 / 0.0 / 0.95 | **rule-abiding fare**, see 8.2a | 10% |
| Tourist | 0.1 / 0.4 / 0.5 | wants a scenic, fun but safe ride, light rule strictness (0.3) | 12% |
| Celebrity (rare) | 0.35 / 0.35 / 0.3 | 3× cash, appears from tier 2 | 3% |
| Late Groom (rare) | 1.0 / 0 / 0 | very tight par, huge time bonus | 5% |

- **Patience:** each fare has a hard limit of `2.5 × parTime`. If it runs out, the passenger leaves (no delivery bonus, does **not** count toward the 3-delivery draft counter, small cash penalty).
### 8.2a Grandma: the "drive by the book" fare
Grandma rewards **driving legally and calmly**. Going fast gets you nothing, and rule-breaking is punished harshly.
- **Lots of time:** `parTime × 2.5`, patience `× 4`, and the pickup time bonus `× 1.5`. At normal city speed limits the delivery should net about **+10–15 s** (a 600 m trip).
- **Speed is irrelevant:** speed rating weight is only 0.05. The time bonus uses `timeQ = safetyRating` (rules and accidents), not the speed rating. Driving faster than the limit is itself a violation.
- **Perfect Drive:** zero violations and zero accidents → delivery time bonus `× 1.5` and tip `× 2`, with a "PERFECT DRIVE" stamp.
- **Big penalties** (applied to the safety rating, see 9.5 for the full table, all values `× 1` for Grandma and scaled by each passenger's `ruleStrictness`):
  - running a red light: **0.35**
  - changing lane without a blinker: **0.20**
  - any accident (traffic / wall hit): collision penalties `× 2.5`
  - pedestrian run over: ends Perfect Drive and applies `× 2.5` as well
- The fare panel for Grandma shows a rules checklist (lights, blinkers, speed, accidents) next to the three bars, and Grandma's speech bubbles react to each violation ("You didn't signal!").
- Each passenger type has `ruleStrictness` (0..1) that scales rule penalties: Grandma 1.0, Tourist 0.3, all others 0.

- Passengers react in speech bubbles ("WOO!", "Slow down!", "I'm late!") as feedback. Use gibberish voice blips, no voice acting.

### 8.3 Pickup / drop-off
- Pickup ring: radius 6 m. The player must be inside with speed **< 3 m/s for 0.4 s** (the "Quick Hands" power raises the speed threshold).
- Drop-off zone: radius 8 m at the destination, same stopping rule. A tall light beam marks the destination, visible from far away.
- Passenger boarding and exiting is a 0.5 s animation (the passenger slides into the car) with no control lock beyond the stop requirement.

### 8.4 Navigation
- **Big 3D arrow** floating above the car (Crazy Taxi style). It points along the **shortest route** (A* on the road graph) toward the next waypoint, not straight at the target. Recompute the route every 0.5 s, or when the player leaves it by more than 30 m.
- **Minimap** in the bottom-left: a canvas 2D render of the road graph rotated with the player, showing the route line, passengers (colored dots) and the destination.
- With no fare: the arrow points to the nearest waiting passenger (toggleable). In Break mode it points to the nearest garage.

### 8.5 Shop break and garages
**Starting a break:** press `shopBreak` (B) while **no passenger is on board** (also unavailable during a draft or the last 5 s of the shift). Starting a break:
- **Freezes the shift timer** and everything tied to it (ability cooldowns, event timers, combo window, patience).
- **All waiting passengers disappear** (fade out). No new ones spawn during the break. Traffic and pedestrians keep running, so the player can drive around freely.
- Shows a "BREAK" banner. Safety and rule penalties are not tracked, and crashes cost no time, but **car damage still applies** (running people over included).
- The nav arrow, minimap and light beams point to the nearest **Raxi Garage**.

**Garages:** 4 locations (Downtown, Docks, Residential, Outskirts), each with a tall beam, minimap icon and a drivable bay. Stopping inside the zone (speed < 3 m/s for 0.4 s) opens the **Shop screen** (world paused). Leaving the screen returns to free roam in Break mode.

**Ending a break:** press `shopBreak` again (or choose **Back to work** in the shop). A 1 s countdown runs, the timer resumes, and waiting passengers respawn around the player. A break can be started again at any time without a cost, but the stock does not change (see 8.7), so nothing can be exploited by repeated visits.

### 8.6 Car condition (damage)
- `CarCondition` is 0–100% and starts at 100% each shift.
- Damage sources (all `× stat(car.damageTaken)`): **pedestrian run over −3%**, traffic or wall hit −2% to −15% by impulse, hard landing −3%, flip/reset −10%.
- Performance penalty below 50%: `perfMult = lerp(0.55, 1.0, condition / 50)` applied to top speed and acceleration. Visual feedback: light smoke below 60%, dark smoke below 30%, sputtering engine sound, and a condition bar on the HUD.
- Condition never reaches "game over": at 0% the car just stays at 55% performance. The only way to restore it is **Repair** in a garage.

### 8.7 Shop contents
The shop stock is **generated from the run seed and the delivery counter and regenerated after every completed delivery** (no regeneration for abandoned or expired fares). Visiting the same garage twice between deliveries shows identical stock. All garages share the same stock.

| Item | Details |
|---|---|
| **Power offers (3)** | Random powers using draft rarity weights (no cursed ones), the same leaning towards owned builds as the draft, never a maxed-out one. Every power bought makes the next one 25% dearer. Price by rarity: Common **80**, Uncommon **150**, Rare **300**, Legendary **550** (±15% seeded variation, `× (1 + 0.05 · tier)`). Buying fills an owned stack or an active slot (replace dialog if both are full). |
| **Black market (0–1)** | 40% chance of one extra Legendary or Rare at +25% price. |
| **Repair** (always) | `1.0 × missing condition %` cash. Buttons: Repair 25%, Repair to full. |
| **Cleanse** (only if a cursed power is owned) | Removes the **downside** of one cursed power and keeps the upside. Price **200** (+50 per tier). One entry per owned cursed power. |
| **Reroll stock** | 40 cash, +40 for each use until the next delivery. |

- All prices go through `Pricing.ts` and `stat(shop.priceMult)` / `stat(shop.repairMult)`. All numbers live in `balance.ts`.
- The shop shows wallet, car condition, owned powers and a tooltip comparing before/after for stats.
- Shop purchases are tracked on the Shift Over screen (cash spent, items bought).

---

## 9. Timer, scoring and ratings (all values in `balance.ts`)

Definitions: `L` = route length in metres (A* on the road graph from pickup to destination, computed once at pickup). `tier = floor(totalDeliveries / 3)`. `decay = 0.95 ^ tier` up to tier 4, and `× 0.9` for every tier after that.

### 9.1 Pickup time bonus
```
pickupBonus = 1.04 · (4 + 0.02 · L) · decay · stat(timer.pickupMult)      // 600 m ≈ 17 s
```

### 9.2 Par time and live ratings (each 0..1)
```
vPar   = 15 m/s + 0.75 · tier                       // expected average speed
parTime = 1.04 · (5 + L / vPar)
speedRating  = clamp((1.5·parTime − tActual) / parTime, 0, 1)   // 1 at ≤0.5×par, 0 at ≥1.5×par
styleRating  = clamp(stylePoints / (0.4 · L), 0, 1)
safetyRating = clamp(1 − Σpenalties · stat(safety.penaltyMult), 0, 1)
quality Q    = wSpeed·speedRating + wStyle·styleRating + wSafety·safetyRating
grade: S ≥ 0.90, A ≥ 0.75, B ≥ 0.55, C ≥ 0.35, else D
```
The fare panel shows all three as live bars, so the player knows what to do (e.g. carrying Grandma: the safety bar visibly drops on every bump).

### 9.3 Delivery rewards
```
deliveryTimeBonus = 1.04 · 0.025 · L · (0.4 + 1.2·Q) · decay · stat(timer.deliveryMult)   // 600 m, Q=.9 ≈ 23 s
baseFare = 5 + 0.02 · L
tip      = baseFare · Q · (grade == S ? 1.5 : 1.0)
cash     = (baseFare + tip) · comboMult · typeMult · stat(score.cashMult)
score   += cash         // score = total cash earned in the shift (never decreases)
wallet  += cash         // spendable money for the shop (decreases when buying)
```
Grandma modifiers: tip uses `Q` as defined above (safety-dominated), `timeBonus` uses `timeQ = safetyRating` instead of `Q`, and Perfect Drive applies the multipliers from 8.2a.

**Delivery combo:** if the next passenger is picked up within 8 s of a delivery, `comboMult` goes up by +0.25 (max ×3). It resets otherwise.

### 9.4 Style points (`StyleTracker`)
| Event | Points |
|---|---|
| Drift (slip angle > 15°, speed > 10 m/s) | 12 / s × speed factor |
| Airtime (> 0.3 s) | 25 / s + clean landing bonus 20 |
| Near miss (traffic within 1.2 m at > 15 m/s relative) | 15 |
| Two wheels / big jump / 360 spin in air | 40 / 50 / 80 |
| Oncoming lane driving | 4 / s |
| Smashing a breakable prop | 3 |

Consecutive style events within 2 s chain a **style combo** (×1.1 per link, max ×3). A collision breaks it. Show popups ("DRIFT +36", "NEAR MISS x4").

### 9.5 Safety penalties (`SafetyTracker`)
| Event | Penalty |
|---|---|
| Hit traffic car | 0.05 + impulse-scaled up to 0.25 |
| Hit wall/building | 0.03 – 0.20 by impulse |
| Pedestrian run over | 0.50 |
| Pedestrian close scare (swerve dive, < 1 m) | 0.10 |
| Hard landing (> 2 m drop) | 0.05 |
| Flip / reset | 0.40 |
| Going over 1.6× speed limit in Residential | 0.02 / s |

**Traffic rule violations (`RulesTracker`)** use the same safety rating, scaled by the passenger's `ruleStrictness` (Grandma 1.0, Tourist 0.3, others 0):

| Violation | How it is detected | Penalty × strictness |
|---|---|---|
| Running a red light | Crossing the stop line of a signal while it is red (and not already inside the junction when it turned) | 0.35 |
| Lane change without blinker | Car center crosses a lane boundary on the road graph and the matching blinker (`indicatorLeft/Right`) has not been on for at least 0.8 s before the crossing | 0.20 |
| Driving in the oncoming lane | Over 1 s in an opposing-direction lane | 0.15 + 0.05 / s |
| Speeding | Over 1.15× the road speed limit for more than 1 s | 0.05 / s |

Accidents for strict passengers: collision and run-over penalties are multiplied by `1 + 1.5 · ruleStrictness` (so ×2.5 for Grandma).

Blinker behavior: toggles with Z/X, auto-cancels after the lane change or turn is completed, or after 6 s. Blinkers are visible on the car, play a ticking sound and show on the HUD. Turns at intersections do not require a blinker, but taking a turn **with** a blinker is a small style bonus (+5).

Style and safety pull against each other **on purpose**. The passenger type decides which one pays.

### 9.6 Difficulty scaling (`Difficulty.ts`)
Per tier: `decay` lowers time bonuses (this guarantees a run eventually ends), `vPar` rises, traffic density goes up 10%, more long-trip passengers, rare passengers unlock from tier 2, and "events" start at tier 3 (Rush Hour: double traffic for 60 s; Rain: grip −15%, style ×1.3; Road Works: blocked roads). Each power taken effectively raises the player's power level to compensate.

### 9.7 Target balance (tune through playtesting)
- Novice: shift lasts 4–6 min, 1–2 drafts.
- Skilled: 10–15 min, 5–8 drafts.
- Exceptional build: 20+ min. Hard cap through decay. No infinite runs.
- `?debug` shows a live balance readout: net time gained per fare and average fare cycle.

### 9.8 Shift Over screen
Final score, high score (localStorage, top 10 with date and seed), deliveries, grade distribution (S/A/B/C/D counts), best combo, longest drift, max airtime, distance driven, powers taken (icons), the name of the build and new pairs, cash spent and items bought, pedestrians run over, rule violations, time survived. Buttons: **New Shift**, **Main Menu**.

---

## 10. Powers (roguelike drafting)

### 10.1 Data model
```ts
type Rarity = 'common' | 'uncommon' | 'rare' | 'legendary' | 'cursed';
type Tag = 'speed' | 'style' | 'safety' | 'time' | 'cash' | 'chaos' | 'handling';

interface PowerDef {
  id: string;
  name: string;
  description: string;          // with {value} placeholders scaled by stacks
  rarity: Rarity;
  tags: Tag[];
  maxStacks: number;            // 1 = unique
  icon: string;                 // emoji or atlas key for MVP
  minTier?: number;             // can't appear before this tier
  statMods?: StatMod[];         // { stat: StatKey, add?: number, mul?: number } per stack
  liveMods?(sense, stacks, counter): StatMod[] | null;    // bonuses that come and go with the situation
  badge?(counter): string | null;                         // text of the power's counter on the HUD
  softenCrash?(ctx, crash, stacks): CrashRelief | null;   // take the sting out of a crash
  curse?: {                     // cursed powers only: the DOWNSIDE, kept separate from the upside
    description: string;
    statMods?: StatMod[];
    hooks?: PowerDef['hooks'];
  };                            // a garage 'Cleanse' disables `curse` and keeps the rest
  builds?: BuildId[];           // families it belongs to, the main one first
  role?: 'fuel' | 'booster' | 'payoff' | 'tool';
  keywords?: NumberId[];        // numbers it names; they show on the HUD while it is owned
  starter?: boolean;            // can open a build in the first draft
  atDropoff?(view, stacks): number;                       // factor on the cash of a delivery
  hooks?: Partial<{ [E in keyof GameEvents]: (ctx: PowerCtx, ev: GameEvents[E], stacks: number) => void }>;
  active?: {                    // occupies an ability slot (max 2, or 3 with a Glovebox)
    cooldown: number; duration: number;
    onActivate(ctx: PowerCtx): void | false;   // false: nothing to use it on, stays ready
    onTick?(ctx: PowerCtx, dt: number): void;
    onEnd?(ctx: PowerCtx): void;
  };
}
```
- `StatSystem`: `final = (base + Σadd) × Π(1 + mul)`. Recompute when powers change. Every system reads stats from here (vehicle, timer, scoring, spawner, draft).
- `PowerCtx` exposes a safe API: `addTime(s)`, `addCash(n)` (wallet + score), `repairCar(pct)`, `addStyle(n)`, `showPopup(text)`, `pushTrafficAround(radius, force)`, `setGhost(bool)`, `setWorldPace(x)`, `counter(key)`, `playSound(name)`, `rng`. `sense` tells a power how the taxi is being driven, and `world` lets it act on the street (`layCoins(n)`, `freezeTraffic(radius, s)`, `wormhole(m)`).
- `StatKey` (initial set): `car.topSpeed, car.accel, car.grip, car.handbrakeGrip, car.steer, car.mass, timer.pickupMult, timer.deliveryMult, timer.drainRate, score.cashMult, score.tipMult, style.mult, safety.penaltyMult, passenger.patienceMult, pickup.maxSpeed, pickup.radius, draft.choices, draft.rerolls, ability.cooldownMult, traffic.density, car.damageTaken, shop.priceMult, shop.repairMult`.

### 10.2 Draft rules (`Draft.ts`, `PowerOdds.ts`)
- Triggered after deliveries 1, 3, 5, 7 and 9, and then after every third one. The game is paused and the HUD hidden. Show 3 cards with rarity frames, the icons of their builds and the current stack count if already owned.
- **Town:** every shift deals the cards of five of the nine main builds and one of the two side builds. Powers without a build are always around.
- Rarity weights by tier: Common 60 / Uncommon 28 / Rare 10 / Legendary 2. Shift +3% from Common toward higher rarities per tier.
- **First draft:** a fork. Starter cards of three different builds, one of them an **active** ability if there is one.
- **Later drafts:** one card always belongs to the strongest build on the taxi and does something for it, the last one can be anything, and those in between lean towards builds that are already owned. From four cards of a build on, its legendary is four times as likely.
- Never offer two copies of the same card in one draft or a maxed-out card.
- The card says why it fits ("Goes with your Bison Horns"). The game never prints a list of builds; names appear once the player has found them.
- Options: **Reroll** (1 free per shift, more from powers) and **Skip** (+10 s timer instead).
- Cursed cards appear as an occasional 4th "Devil's Deal" card from tier 2, and in every draft with a Black Cat: high power with a real downside.
- Max 2 active ability slots, 3 with a Glovebox. When they are full, the player picks which one to replace.

### 10.3 Builds and powers (`builds.ts`, `numbers.ts`)
Nine main builds and two side builds. Seven of them collect a number that shows on the HUD as soon as a power on the taxi names it. **Fuel** raises the number, a **booster** makes it stronger, a **payoff** turns it into cash, time or speed, and a **tool** just helps. Payoffs multiply each other at the drop-off (`atDropoff`).

| Number | Rises | Falls | By itself |
|---|---|---|---|
| Heat (0–10) | 1 a second in a drift | 1 every 4 s outside one, 2 per crash | +1% acceleration each |
| Miles | 1 a second in the air | at the drop-off | $1 each, up to $30 |
| Nerve (0–10) | 1 per near miss | a crash clears it | +1% cash each |
| Scrap | 1 per wrecked car | never | nothing |
| Momentum (0–10) | 1 a second above 80 km/h, 2 in a fast corner | 2 a second below 40 km/h, 5 per crash | +1% top speed and acceleration each |
| Charge | 1 per ability used on this ride | at the drop-off | +1% cash each, up to 20% |
| Wrap | 1 per pickup | 1 per crash, which it takes; at the drop-off | +2 s each at the drop-off, up to 20 s |

Rules that keep it in balance:
- One power gives at most 30 s between two drop-offs (`powerTimeCap`), and a little less with every tier.
- At a drop-off, all time above 3:00 is paid out at $1 a second.
- Hitting people never pays, and cyclists never count as wrecks.
- Driving fast stays hard. No number and no speed power makes the steering easier; only cards that say so do. A bend at 120 km/h or more with at least 12 m/s² sideways (the tires hold about 19) for 0.6 s counts as a fast corner (`CornerWatch.ts`) and earns style.

**🔥 Sideways**

| Power | Rarity | Effect | Role, other builds |
|---|---|---|---|
| Sticky Tires | common | +12% tire grip per stack. | fuel, Flat Out |
| Show-Off | common | Style points +20% per stack. | fuel, Air Raxi, Close Shave |
| Drift King | uncommon | While you drift, abilities reload twice as fast and the clock gains 0.05 s per Heat every second. | payoff, Button Masher |
| Barn Door Spoiler | common | +7% steering per stack, and up to +15% grip the faster you go. | fuel, Flat Out |
| Rainbow Tires | common | Heat builds 25% faster per stack, and drifting earns +40% style. | fuel |
| Flint Tires | uncommon | End a drift for a boost of 0.2 s per Heat. | payoff, Flat Out |
| Disco Ball | rare | Style combos last three times longer and climb to ×5. Heat and Momentum fade three times slower. | booster, Air Raxi, Close Shave, Flat Out |
| Burnt Rubber | uncommon | Every second of drifting pays $1 for each 2 Heat. | payoff |
| Hot Rims | uncommon | Heat never cools while a passenger is on board, and goes up to 15. | booster |
| Slide-In Service | rare | Drift through a stop and it counts, at any speed. +1 s for every 4 Heat. | payoff, Full House |
| Meltdown | legendary | With 10 Heat or more the taxi burns: +50% cash, +10% speed and acceleration, and the cars in your way are wrecked. | payoff |
| Daredevil License | cursed | Style points ×2 and style weight +0.3 for all passengers. **Curse:** Safety rating is always 0. | fuel, Air Raxi, Devil's Garage |

**🪽 Air Raxi**

| Power | Rarity | Effect | Role, other builds |
|---|---|---|---|
| Roll Cage | uncommon | Never flips. Auto-righting is instant & free. −30% car damage taken. | booster, Wrecking Crew |
| Frequent Flyer | uncommon | The clock stands still while you are in the air. | payoff |
| Stunt Show | rare | Each jump makes Miles and style count ×1.5 for 5 s. Miles up to ×2, style up to ×3. | booster |
| Moon Springs | rare | Half the gravity in the air, and landings never hurt. | booster |
| Trampoline Tires | common | A clean landing throws you up once more, 35% as high (55% with a second stack). | fuel |
| Air Miles | uncommon | +3% cash for every Mile on this ride, up to +100%. | payoff |
| Landing Party | rare | A landing after 1 s in the air wrecks the cars around you. The longer the flight, the wider the blast. | payoff, Wrecking Crew |
| First Class | legendary | Fly over a stop and it counts, for +30% cash. | payoff |
| Hydraulics | uncommon, ability | Active: Hop 4 m into the air anywhere! 6 s cooldown. | fuel, Button Masher |
| Barrel Roll | uncommon, ability | Active: roll sideways, untouchable. Every car you roll past is a near miss. 5 s cooldown. | fuel, Close Shave, Button Masher |
| Pocket Ramp | uncommon, ability | Active: throws a ramp onto the road ahead. 9 s cooldown. | fuel, Button Masher |

**😬 Close Shave**

| Power | Rarity | Effect | Role, other builds |
|---|---|---|---|
| Rush Hour Hero | uncommon | A near miss gives +0.3 s, and 0.1 s more for each Nerve you have. | payoff |
| Dashcam Channel | uncommon | A near miss pays $1, and $1 more for every 2 Nerve. | payoff |
| Windsock | uncommon | Tuck in behind a car for 1.2 s, then slingshot past it with a 1.5 s boost. | fuel, Flat Out |
| Wrong-Way License | uncommon | In the oncoming lane: +15% speed and acceleration, $1 a second, and near misses give 2 Nerve. | fuel, Flat Out |
| Rush Hour FM | common | +20% traffic per stack. | fuel, Wrecking Crew |
| Nerves of Steel | uncommon | A crash takes only half your Nerve, and it goes up to 15. | booster |
| Danger Money | uncommon | +5% cash for each Nerve you arrive with. | payoff |
| Matador Cape | rare | Every second car you narrowly miss swerves and wrecks itself. | payoff, Wrecking Crew |
| Bullet Dodge | legendary | With 10 Nerve every near miss slows the world and the clock for a second. | payoff |
| Vampire Cab | cursed | Every near miss gives +1.2 s and repairs 1% of the car. **Curse:** Pickups give 40% less time. | payoff, Devil's Garage |

**🔩 Wrecking Crew**

| Power | Rarity | Effect | Role, other builds |
|---|---|---|---|
| Bulldozer Bumper | uncommon | +60% car mass, and the engine keeps its pull. Traffic flies away without slowing you, −50% traffic hit penalty. | fuel |
| Duct Tape | common | Damage slows you down 50% less per stack, and every delivery tapes 3% back together. | tool |
| Crash Test Dummy | uncommon | Every wreck pays $1 more, and another $1 for every 40 Scrap, up to $4. | payoff |
| Bison Horns | uncommon | Ram cars at 70 km/h or more: no damage, no penalty, and your combo lives on. | fuel |
| Pinball Bumpers | uncommon | Walls bounce you back without damage or penalty, and shake 1 Scrap loose. | fuel |
| Spring Fist | uncommon | Punches the car you are about to hit out of the way. Reloads in 6 s, and 1 s sooner with every wreck. | fuel |
| Kopciuch Stove | uncommon | Burns whatever you smash, cars too: +8% speed and acceleration for 6 s, up to 3 at once. | payoff, Flat Out |
| Tesla Coil | rare | Every 4 s lightning wrecks the nearest car within 16 m. Every 25 Scrap makes it 0.25 s faster, down to 3 s. | fuel |
| Scrap Dealer | uncommon | +1% cash for every Scrap, up to +100%. | payoff |
| Spare Parts | common | Every 3rd wreck gives +2 s and fixes 2% of the car. | payoff |
| Domino Effect | rare | A car you wreck also wrecks the next car it hits. | booster |
| Wrecking Ball | rare | A ball on a chain swings out behind you in every drift and wrecks what it meets. | fuel, Sideways |
| Shockwave | rare, ability | Active: Blast all traffic within 25 m away (+30 style per car). 18 s cooldown. | fuel, Button Masher |
| Yoink Magnet | rare, ability | Active: flings the car ahead over your roof for $5 and style. 8 s cooldown. | fuel, Button Masher |
| Bowling Ball | rare, ability | Active: rolls a giant ball down the road. $3 per car, and $25 more for a strike of 4. 15 s cooldown. | fuel, Button Masher |
| Deep Freeze | rare, ability | Active: freezes all traffic within 90 m for 5 s. Smash the ice for $3 each. 22 s cooldown. | fuel, Button Masher |
| Rocket Booster | legendary, ability | Active: 2.5 s of rocket, +190 km/h top speed and 5× the standard acceleration. Everything flies out of the way and nothing hurts. 26 s cooldown. | payoff, Flat Out, Button Masher |
| Monster Raxi | legendary, ability | Active: 8 s on giant wheels. Flatten cars for $3 and style each. 28 s cooldown. | payoff, Button Masher |

**💨 Flat Out**

| Power | Rarity | Effect | Role, other builds |
|---|---|---|---|
| Turbocharger | common | +30 km/h top speed & +30% acceleration per stack. | fuel |
| Quick Hands | common | Rolling pickups & drop-offs at up to 8 m/s. | booster, Full House |
| Time Bank | rare | Seconds delivered under par time are added to your timer at 50%. | payoff |
| Drag Chute | common | Braking above 60 km/h is 90% stronger. The parachute helps. | tool |
| Hamster Drive | uncommon | +2% speed and acceleration for each Momentum. | payoff |
| Ejector Seat | rare | Drop off at any speed. Your passenger takes the parachute. | booster, Full House |
| Tractor Beam | rare | Pick up at any speed, from up to 14 m away. | booster, Full House |
| Time Gates | rare | Two gates on the way to every stop: +2 s, a short boost and 3 Momentum each. | fuel |
| Tailwind | uncommon | Every boost lasts 50% longer and gives 1 Momentum. A small boost during Nitro or the Rocket makes that one burn longer. | booster |
| Fotoradar | uncommon | A speed camera catches your fastest moment on every stretch above 100 km/h. It pays $1 for every 10 km/h over 100, 10% more for each Momentum, and double in a fast corner. | payoff |
| Sound Barrier | rare | At 10 Momentum the clock runs 40% slower for as long as you keep it. | payoff |
| Nitro Tank | uncommon, ability | Active: Nitro boost (+63 km/h top speed, 3× the standard acceleration) — usually lasts 3 s, or sometimes randomly 1–5 s. 12 s cooldown. | fuel, Button Masher |
| Wormhole | legendary, ability | Active: jump 150 m ahead along your route. 22 s cooldown. | payoff, Button Masher |
| Glass Cannon Engine | cursed | +25% top speed & acceleration. **Curse:** Every crash costs 2 s of timer and +50% car damage taken. | fuel, Devil's Garage |
| Brick on the Pedal | cursed | +20% top speed and +40% acceleration. **Curse:** The throttle is stuck. Brake to stop! | fuel, Devil's Garage |

**🔘 Button Masher**

| Power | Rarity | Effect | Role, other builds |
|---|---|---|---|
| Jump Leads | common | Ability cooldowns −12% per stack. | fuel, Air Raxi |
| Fireworks Rack | uncommon | An S grade sets them off: +6 s, and every ability is ready again. | payoff, White Gloves |
| Newton's Cradle | rare | Using an ability has a 35% chance to make all of them ready again. | booster |
| Egg Timer | common | Every ability you use gives +1 s per stack. | payoff |
| Static Cling | uncommon | +6% cash for every ability used on this ride, up to +200%. | payoff |
| Spare Battery | uncommon | Every ability stores a second use. | booster |
| Glovebox | rare | Room for a third ability. | booster |
| Echo Chamber | legendary | Every ability goes off twice. | payoff |
| Ghost Cab | rare, ability | Active: 4 s phase through traffic, props & pedestrians with zero damage. 25 s cooldown. | fuel, Close Shave |
| Borrowed Siren | uncommon, ability | Active: 6 s of blue lights. Everyone pulls over and stops. 18 s cooldown. | fuel |

**🫧 White Gloves**

| Power | Rarity | Effect | Role, other builds |
|---|---|---|---|
| Smooth Operator | common | Safety penalties −20% per stack, and a ride without a crash is rated 8% better. | booster |
| Air Freshener | common | A ride without a crash gives +4 s per stack. | payoff |
| Tip Jar | common | Passenger tips +25% per stack. | payoff, Fat Wallet |
| Loud Horn | common | Horn (H) makes traffic ahead swerve aside strongly. | tool |
| Celebrity Chauffeur | legendary | Celebrities spawn 5× more often and always pay ×4 cash. | payoff, Full House |
| CB Radio | common | Truckers clear the road for you: 20% less traffic per stack. | tool |
| Bubble Wrap | uncommon | +1 Wrap at every pickup. A Wrap that pops also fixes 2% of the car. | fuel |
| Five-Star Rating | uncommon | Each A or S grade in a row adds a star worth +8% cash, up to ten. A lower grade costs two. | payoff |
| Garden Gnome | uncommon | Fixes 1% of the car every 2.5 s, and adds 1 Wrap every 20 s. | fuel, Wrecking Crew |
| Duck Squad | rare | Every delivery adds a duck to your convoy, worth +4% cash, up to 8. A crash loses the last one. | payoff |
| Extra Layer | common | +1 Wrap at every pickup per stack. | fuel |
| Sealed Delivery | uncommon | +12% cash for every Wrap still on at the drop-off, for up to 12. | payoff |
| Green Wave | uncommon | +2% speed and acceleration for every 8 s without a crash, up to +24%. | payoff, Flat Out |
| Packing Peanuts | rare | Wrap stays on after the drop-off. | booster |
| Airbag Cannon | rare | When a Wrap pops, it blasts the cars around you away. Each one is a wreck. | payoff, Wrecking Crew |

**💵 Fat Wallet**

| Power | Rarity | Effect | Role, other builds |
|---|---|---|---|
| Mechanic's Discount | uncommon | Shop prices −15% and garage repairs −25% per stack. | tool |
| Midas Meter | legendary | Every 3rd delivery pays TRIPLE cash and TRIPLE time bonus. | payoff, Full House |
| Piggy Bank | common | Every delivery pays 5% interest on your wallet per stack (up to $15 each). | payoff |
| Rooftop Billboard | common | Ads pay $1 for every 80 m you drive, per stack. | fuel, Flat Out |
| Coin Trail | common | Every pickup lays 10 coins along your route, $1 each (+5 coins per stack). Get them all for +3 s. | fuel |
| One-Armed Bandit | uncommon | Every delivery pulls the lever: win cash, time, a repair, or the $100 jackpot. | fuel |
| Mini Raxi | legendary | A tiny taxi follows you with fares of its own: every delivery pays 35% again. | payoff, Full House |
| Money Clip | uncommon | +1% cash for every $15 in your wallet, up to +60%. | payoff |
| Coin Magnet | uncommon | Coins fly to you, and each is worth $1 more for every $200 in your wallet, up to $5. | booster |
| Money to Burn | uncommon | +1% speed and acceleration for every $40 in your wallet, up to +20%. | payoff, Flat Out |
| Time Is Money | rare | When the clock runs out, your wallet pays for more: $4 a second at first, a quarter dearer for every 10 s bought. | payoff |
| Loan Shark | cursed | $250 in your wallet, right now. **Curse:** The shark bites off 20% of every delivery. | fuel, Devil's Garage |
| Fake Mustache | cursed | +35% cash from every delivery. **Curse:** No license! Passing a police car above 70 km/h costs a $12 fine. | payoff, Devil's Garage |

**👥 Full House**

| Power | Rarity | Effect | Role, other builds |
|---|---|---|---|
| Chain Reaction | uncommon | The delivery combo climbs to ×3 instead of ×2, and lasts 15 s between rides instead of 8 s. | booster |
| Double Booking | uncommon | Room for a second passenger. | fuel |
| Foam Finger | common | Points at your next stop. Pick up and drop off from 3 m further away per stack. | fuel |
| Holiday Luggage | uncommon | Rides over 1.2 km: +5 s when you pick them up and +50% cash when you deliver. | payoff |
| Folding Seat | uncommon | +1 seat. | fuel |
| Group Ticket | uncommon | +12% cash for every other passenger on board at a drop-off. | payoff |
| Carpool Lane | rare | The clock runs 5% slower for each passenger on board. | payoff |
| Party Bus | legendary | +1 seat, and one stop picks up everyone waiting nearby. | payoff |

**😈 Devil's Garage**

| Power | Rarity | Effect | Role, other builds |
|---|---|---|---|
| Black Cat | uncommon | Every draft comes with a Devil's Deal. | fuel |
| Fine Print | uncommon | Your curses only bite half as hard. | booster |
| Devil's Tail | rare | +8% cash and +2% speed and acceleration for every curse you carry. | payoff |
| Lone Wolf | cursed | Pickup & delivery time bonuses +30%. **Curse:** Minimap is disabled for the rest of the shift. | fuel |

**⏰ Last Call**

| Power | Rarity | Effect | Role, other builds |
|---|---|---|---|
| Second Shift | rare | First time the timer hits 0, restore +20 s (consumed). | booster |
| Last Orders Bell | uncommon | Under 20 s on the clock: +20% top speed, +30% acceleration and +50% cash. | payoff |
| Wind-Up Key | uncommon | The shift clock runs 7% slower per stack. | fuel |
| Photo Finish | uncommon | A drop-off with less than 10 s left pays double and gives +8 s. | payoff |
| Overtime | rare | Under 20 s the clock runs at half speed. | booster |
| Borrowed Time | legendary | At every drop-off, all time above 45 s is paid out: $3 a second. | payoff |
| Flux Capacitor | legendary, ability | Active: for 4 s the world and the clock run at 40%, but your taxi does not. 30 s cooldown. | payoff, Button Masher, Close Shave |
| Snooze Button | rare, ability | Active: the shift clock stops for 5 s. 32 s cooldown. | fuel, Button Masher |
| Ticking Bomb | cursed | +60% cash from every delivery. **Curse:** Every ride is on a fuse. A quarter over par time it blows: −15% condition, −5 s. | payoff, Devil's Garage, Flat Out |

**Without a build**

| Power | Rarity | Effect | Role, other builds |
|---|---|---|---|
| Generous Meter | common | +12% pickup time bonus per stack. | tool |
| Lucky Charm | uncommon | Power drafts offer 4 cards instead of 3. | tool |
| Local Knowledge | uncommon | Full speed off-road, and the arrow shows the straight way across. | tool |
| Padded Bumper | uncommon | Hitting a pedestrian damages the car 75% less. | tool |
| Coffee Thermos | common | +8 s right now, and +1 s on every delivery per stack. | tool |
| Storm Umbrella | uncommon | Rain, rush hour and road works pay +60% cash, and rain is no longer slippery. | tool |
| Fuzzy Dice | uncommon | Every draft comes with a free reroll. | tool |
| Golden Ticket | rare | Your next 3 drafts hold nothing but rare and legendary cards. | tool |
| Mystery Crate | rare | Opens at once: two random powers. No refunds. | tool |
| Club Jacket | uncommon | +4% cash for every power of the build you own most of. | payoff |

### 10.4 Pairs
`PAIRS` in `builds.ts` lists powers that do something together that none of them can do alone. The first time they meet on the taxi, the game shows the name and writes it into the notebook.

| Pair | Powers | Together |
|---|---|---|
| Eternal Flame | Hot Rims + Drift King | Heat never drops during a ride, so every drift gives back up to 0.75 s a second. |
| Swing Dance | Wrecking Ball + Hot Rims | The ball swings in every drift, and drifting is all you do. |
| Moon Landing | Hydraulics + Moon Springs + Trampoline Tires | One hop becomes a long flight and a second one. |
| Meteor | Landing Party + Hydraulics | A wrecking blast on demand, wider with every second of flight. |
| Traffic Jam Session | Rush Hour FM + Rush Hour Hero | More cars to miss, and each miss buys time. |
| Ice in the Veins | Nerves of Steel + Danger Money | 15 Nerve pays +75% on every fare, and one crash takes only half of it. |
| Look, No Hands | Matador Cape + Scrap Dealer | Collect Scrap without touching a car. |
| Chain Lightning | Tesla Coil + Domino Effect + Spare Parts | Lightning wrecks cars in twos, and every third wreck gives 2 s. |
| Bull in a Coal Shop | Bison Horns + Kopciuch Stove | Every rammed car burns: +24% speed after three. |
| No Brakes | Tractor Beam + Ejector Seat + Hamster Drive | No stop ever breaks the Momentum. |
| Slipstream Special | Tailwind + Windsock + Nitro Tank | Every slipstream makes the running boost longer. |
| Time Warp | Sound Barrier + Disco Ball | Momentum survives a corner, so the clock stays slow. |
| Rolling Thunder | Newton's Cradle + Spare Battery + Barrel Roll | Rolls back to back, each past another car. |
| Double Strike | Echo Chamber + Bowling Ball | Two balls and two chances of a $25 strike. |
| Handle with Care | Packing Peanuts + Extra Layer + Sealed Delivery | Wrap grows with every pickup and pays every fare. |
| Crash Test | Airbag Cannon + Bubble Wrap + Scrap Dealer | Crashing on purpose earns Scrap and costs no rating. |
| Compound Interest | Money Clip + Piggy Bank | Saving pays interest and raises every fare. |
| Gold Rush | Coin Trail + Coin Magnet | Coins come to you, worth up to $5 each. |
| Night Bus | Folding Seat + Group Ticket + Chain Reaction | Every extra passenger pays, and the combo never ends. |
| Slide Show | Slide-In Service + Double Booking | Slide past two stops in one drift. |
| Bad Luck Club | Black Cat + Devil's Tail | A curse in every draft, and each one makes you faster and richer. |
| Closing Time | Overtime + Last Orders Bell + Photo Finish | The last 20 seconds last twice as long and pay the most. |

### 10.5 Looks
Every power shows on the taxi: bolted to the bodywork, on the wheels, or standing on the boot, the roof or the bonnet, with racks for the overflow. A second or third stack adds to the part. Numbers show as well: the rims glow with Heat, Scrap piles up on the roof, and Wrap covers the taxi. The parts are Blender models (see "Taxi powers" in the README), and the pictures on cards, HUD chips and ability slots are rendered from the same models. Effects such as flames, lightning and shockwaves are drawn in code in `src/fx/`.

### 10.6 Extensibility
Adding a power = adding one `PowerDef` object to a file in `src/powers/powers/`. The registry auto-collects it. Cursed powers must define upside and `curse` separately so that Cleanse works. The `?debug` panel can give any power for testing. Until it has a model and a picture, a new power shows its emoji.

---

## 11. UI / HUD

**HUD layout (1080p reference, scales with viewport):**
- **Top center:** shift timer (huge, flashes red with ticking audio under 10 s). Floating "+16 s" on bonuses. Under it the numbers of the builds, and the name of a pair when it comes together.
- **Top right:** score, wallet (spendable cash) and combo multiplier. Draft progress "●●○ next power".
- **Under the speedometer:** car condition bar (flashes under 30%), blinker indicators.
- **Break mode:** frozen timer with a "BREAK" banner, garage arrow and a "B: back to work" hint.
- **Top left:** current fare panel: passenger portrait/emoji, type, destination name, distance remaining, three live rating bars (speed/style/safety) with weight icons, patience bar.
- **Above car (3D):** nav arrow. Destination beam in world.
- **Center:** style popups and combo counter, grade stamp on delivery ("S!").
- **Bottom left:** minimap. **Bottom right:** speedometer (km/h) + ability slots with cooldown sweeps and key hints (Q/E/F/Shift). On touch screens the Q and E buttons show the same pictures and cooldowns.
- **Owned powers:** a row of small pictures with stack count and live counter (ducks in tow, stars, seconds on the fuse).

**Screens:** Main Menu (New Shift, How to Play, Settings, High Scores), Pause (Resume, Restart, Settings, Quit), Draft, Shop, Shift Over, Notebook (pairs found so far, blank pages for the others, best score with each build), Settings (master/music/sfx volume, graphics preset, resolution scale, camera shake toggle, speed units, show controls). Key rebinding comes in M10. Every screen can be navigated with the keyboard via the `ui*` actions.

**Style:** bold arcade fonts (one free web font, e.g. "Bungee" or "Russo One", bundled locally), yellow/black taxi palette, punchy CSS animations.

---

## 12. Audio
- **Engine:** synthesized or looped sample with pitch and gain driven by RPM (a fake gearbox with 5 gears gives the rise-and-drop pitch). Separate layer for boost.
- **SFX:** pedestrian hits (body against metal, thuds, bones, scraping), blinker tick, shop purchase, repair wrench, engine sputter when damaged, tire screech (volume = slip amount), impacts (3 intensities), horn, landing thump, near-miss whoosh, pickup chime, delivery cash register, grade stamp, timer tick, draft card flip, UI clicks.
- **Music:** 2–3 upbeat CC0 loops (punk/funk vibe like Crazy Taxi). Intensity layer when the timer is under 15 s.
- Sources: CC0 only (Kenney, OpenGameArt, freesound CC0). Keep credits in `CREDITS.md`.

---

## 13. Persistence
`localStorage` key `raxi.v1`: `{ settings, highScores[10], stats: { shifts, totalDeliveries, bestScore }, bindings, pairs, buildBests }`. Version the schema and handle migration and corrupt data safely.

---

## 14. Debug & testing
- `?debug` flag: lil-gui tuning panel (vehicle params live, balance constants), FPS / draw calls / triangles (`renderer.info`), Rapier debug render toggle, road graph overlay, cheats (`+time`, `+cash`, `set condition`, `start break`, `rule overlay`, `give power`, `spawn passenger type`, `teleport to landmark`, `set tier`), fixed seed input.
- **Unit tests (Vitest):** `Scoring` (grades, bonuses, edge cases), `StatSystem` (add/mul stacking), `Draft` (no duplicates, guarantees, weighting, seeded determinism), `RoadGraph` (A* correctness, route length), `ShiftTimer`, `RulesTracker`, `CarCondition`, `Pricing`/`ShopStock` (seeded determinism, regeneration after delivery), `Wallet` (never negative), `Rng` determinism, `PowerManager` hook dispatch.
- **Smoke test (optional, Playwright):** load the page, start a shift, simulate throttle for 3 s, assert the car moved and the timer decreased, with no console errors.
- Run `npm run build` and the tests at the end of each milestone. No TypeScript errors allowed.

---

## 15. Milestones (implement in order)

| # | Milestone | Scope | Acceptance criteria |
|---|---|---|---|
| **M0** | Setup | Vite + TS + Three + Rapier + ESLint/Prettier + Vitest. Loop, EventBus, Rng, InputManager (keyboard + gamepad stub), debug flag. | `npm run dev` shows a lit test scene. `npm test` passes. `npm run build` succeeds. |
| **M1** | Driving sandbox | Flat ground, ramps, walls, cones. ArcadeVehicle, VehicleVisual, ChaseCamera, tire smoke/skids, debug tuning panel. | All feel criteria in §5.3. 60 FPS. |
| **M2** | City | mapData road graph, CityBuilder, all 5 districts, ring highway, river + bridges, outskirts terrain, landmarks, props, chunk merging, fog, quality presets. | Drive around the whole map without falling through or getting stuck. Draw calls and frame time within budget. Load under 5 s. |
| **M3** | Core loop (first playable) | Shift state machine, timer, passenger spawner (Regular type only), pickup/drop-off, A* routing, nav arrow, minimap, base scoring (speed only), Wallet, HUD timer/score/wallet, Shift Over screen, main menu, pause, high scores. | Full shift playable start→end. Timer bonuses follow the formulas. High score persists. |
| **M4** | Traffic & pedestrians | Traffic pool, lane following, traffic lights, knocked state, horn reaction. Pedestrians with dive-away AI who can be run over (damage hook into `CarCondition`). Breakable props. | 35 traffic cars at 60 FPS. No traffic pile-ups that block intersections forever (add a stuck timeout → despawn). |
| **M5** | Ratings | StyleTracker, SafetyTracker, RulesTracker (red lights, blinkers with Z/X, speeding, wrong lane), all passenger types incl. the Grandma rule-abiding fare (8.2a), weights, patience, grades, combos, popups, speech bubbles, full fare panel. | Each passenger type is clearly rewarded for different driving. A slow, legal Grandma ride nets more time and cash than a fast, sloppy one. Values visible in the debug readout. |
| **M6** | Powers & roguelike | StatSystem, PowerManager, all 32 powers, Draft screen, reroll/skip, active slots, difficulty tiers, events (Rush Hour, Rain, Road Works). | Every power works and is covered by a debug `give` test. Drafts are deterministic per seed. Runs end within the target balance (§9.7). |
| **M7** | Shop & garage | CarCondition and damage sources, BreakMode (timer freeze, passengers fade out), 4 garages with zones/beams/minimap icons, Shop screen (power offers, black market, repair, cleanse, reroll), seeded stock regenerated per delivery, `curse` split for cursed powers, Padded Bumper and Mechanic's Discount. | Break cannot start with a passenger on board. Timer is provably frozen in Break (unit test). Stock identical on repeat visits and changes after each delivery. Repair, cleanse and purchases work with the wallet. Damage from hitting pedestrians can be repaired. |
| **M8** | Polish | Audio (engine, sfx, music), particles, camera shake, menu animations, How to Play, settings, CREDITS.md. | Feels like a finished arcade game. No console errors. Settings persist. |
| **M9** | Packaging | Production build (static, relative paths) deployable to itch.io / GitHub Pages. Tauri v2 config producing a Windows `.exe` (fullscreen toggle, F11). | `npm run build` → playable `dist/`. `npm run tauri build` → working `Raxi.exe`. |
| **M10** | Later / optional | Gamepad support (implement `GamepadDevice`, rumble, button prompts swap), key rebinding UI, meta progression (unlock cabs: Minivan = safety, Muscle Cab = speed, Tuk-tuk = handling, plus unlockable powers in the pool), daily seed challenge. | — |

---

## 16. Out of scope for MVP
Multiplayer, online leaderboards, realistic damage models, story mode, open-world missions beyond fares, mobile/touch controls.

## 17. Open questions for the product owner (defaults assumed if unanswered)
1. **Meta progression between shifts?** Default: none in the MVP ("fresh slate" each shift). Unlockable cabs and powers in M10.
2. **Running people over:** pedestrians are run over realistically, with blood and gore, which damages the car and gives a big safety penalty. This needs an age rating for adults if the game is ever sold in a store.
3. **Score = total cash earned.** The wallet is separate: spending in garages does not reduce the score.
4. **Shop break has no cost** by default (it only freezes the clock and removes passengers). If it feels too safe in playtests, add a cooldown or require visiting a garage to finish the break.
