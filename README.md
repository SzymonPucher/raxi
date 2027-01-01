# RAXI — Roguelike Arcade Taxi

**Raxi** is a roguelike arcade taxi game combining Crazy Taxi / GTA V arcade handling, a 2012-era low-poly 3D city, and Slay-the-Spire-style power drafting.

## Features
- **Custom Arcade Raycast Vehicle Physics** (`@dimforge/rapier3d-compat` + Three.js): responsive cornering, handbrake drifting, jumps, air control, downforce, and dramatic traffic knockouts.
- **Two real Polish towns to drive in**: Mikołów and Czernica, chosen on the map screen.
- **Static 2.4 × 2.4 km City & Outskirts**: 5 districts (Downtown, Residential, Industrial/Docks, Park & River with 4 bridges, Outskirts heightmap), ring highway with overpass, 16 landmarks, 6 jump ramps, and 4 Raxi Garages.
- **7 Passenger Types**: Regular, Businessman, Thrill-Seeker, **Grandma** (rule-abiding fare with red lights, Z/X blinkers, speed limits, and Perfect Drive bonuses), Tourist, Celebrity, and Late Groom.
- **Police chases**: speed past a patrol car, hit it, or hit someone where it can see you, and it comes after you, ramming you and boxing you in. Every patrol car that sees you then joins in, and they block the road if it takes them too long. Get out of sight and stay hidden to lose them, or pay a fine of $20 to $500 when they have stopped you. Without the money, the shift is over.
- **144 Roguelike Powers**: Stat upgrades, triggers, 18 active abilities (such as Nitro Tank, Hydraulics, Barrel Roll, Bowling Ball, Wormhole, Smoke Screen and Monster Raxi), and 8 Devil's Deal cursed powers whose downsides can be cleansed at garages. Every power you own shows on the taxi. They belong to ten builds that grow stronger with every fitting card, and a notebook keeps the pairs you have found.
- **Shop Break & Car Condition**: Freeze the shift clock when empty (`B`), drive into any of 4 Raxi Garages to repair damage and wash the car, cleanse curses, or buy seeded stock powers. Crashes, powers and the police go on during a break, but it earns nothing, and the garages stay shut while you are wanted.
- **Pedestrians who get run over**: limp bodies that fold over the bonnet, fly over the roof or end up under the wheels, with blood on the road, on the car and on their clothes.
- **Sound**: a four-cylinder taxi engine simulated from its physics, with start-up, six gears, rev limiter and misfires when damaged; tire screech, and full SFX. There is no background music.
- **English and Polish**: the game follows the browser's language at first, and the EN / PL switch on the main menu changes it.
- **Pauses by itself**: leaving the app or the tab pauses the shift, and it goes on after a short countdown. The shift is saved at every drop-off and pause, so the main menu can continue it after the page was closed.
- **How to play**: eight topics with moving pictures, in the main menu and the pause menu, and offered before the very first shift.

## Controls
| Action | Key |
|---|---|
| Drive / Reverse | `W` `S` / `↑` `↓` |
| Steer | `A` `D` / `←` `→` |
| Handbrake (Drift) | `Space` |
| Nitro Boost | `Shift` |
| Active Powers 1 / 2 / 3 | `Q` / `E` / `F` (the third needs a Glovebox) |
| Left / Right Blinker | `Z` / `X` |
| Horn | `H` |
| Shop Break | `B` |
| Look Back | `C` |
| Reset Car | Hold `R` (1 s) |
| Pause | `Esc` / `P` |
| Fullscreen | `F11` |

On touch screens the left thumb steers with the slider and the right thumb stays on one pad: slide from GAS to BRAKE, up to DRIFT or onto the horn (the gas stays down), or over a power to fire it. The blinkers, the reset and fullscreen are under ⋯. Settings has steering sensitivity, auto-gas and vibration for touch.

## Development & Scripts
```bash
npm install
npm run dev        # Dev server (append ?debug for lil-gui tuning & cheats)
npm test           # Vitest unit test suite
npm run lint       # ESLint check
npm run build      # Production static build -> dist/ (deployable to itch.io / GitHub Pages)
```

### Saved shifts and the resolution
`src/save/ShiftSave.ts` keeps the running shift in the browser. It takes all plain numbers, texts and switches of the shift's trackers, so a new field of that kind is saved by itself; anything else, such as a list or a new system, has to be added to `ShiftSave` and to `saveShift` and `restoreShift` in `Game.ts`.

`src/core/AdaptiveResolution.ts` lowers the resolution while the frames are slow and raises it again later. Turn off "Adjust Resolution" in the settings to compare frame rates; the benchmark scripts do that.

### Texts, Polish and the how-to section
English texts stay in the code, inside `t('…')` from `src/i18n`, or `msg('…')` if they are kept in a table and translated later. The English text is the key of its translation: `src/i18n/pl.ts` holds the menus, HUD and messages, `plPowers.ts` the cards and `plHowTo.ts` the how-to section. Values go in as `{name}`. `tests/I18n.test.ts` fails when a text has no translation, when a translation is left over, or when a placeholder, a tag or a card's number differs. The loading screen in `index.html` has its two languages side by side, because it shows before the game's code has loaded.

The how-to section is in `src/ui/howto/`: `topics.ts` has the topics and what to remember (its numbers come from `BALANCE`), the `…Scenes.ts` files draw the moving pictures with the shapes in `Painter.ts`.

### Vehicle models
The taxi and all traffic cars are modelled in Blender 5.x. `blender/build_vehicles.py` builds every car and writes both `blender/vehicles.blend` and the `src/assets/models/vehicles.glb` the game loads:
```bash
blender -b -P blender/build_vehicles.py                            # rebuild all models from the script (overwrites vehicles.blend)
blender -b blender/vehicles.blend -P blender/export_vehicles.py    # export after editing vehicles.blend by hand
```
Without a Blender install, `pip install bpy` and run the same scripts with `python`. Keep the object and material names, because the game uses them to find the lamps, paint and wheels.

### Taxi powers
Every power has a part on the taxi or on the road, modelled in Blender. `blender/build_powers.py` builds them all and writes `blender/powers.blend` and `src/assets/models/powers.glb`. `blender/render_power_cards.py` draws the pictures on the cards, the HUD chips and the ability slots from the same models, into `src/assets/powers/cards.webp`:
```bash
python blender/build_powers.py                                 # rebuild from the scripts (pip install bpy; overwrites powers.blend)
blender -b blender/powers.blend -P blender/export_powers.py    # export after editing powers.blend by hand
python blender/render_power_cards.py                           # all card pictures (about 10 minutes)
python blender/render_power_cards.py disco_ball nitro_tank     # only these
```
- The shapes are in `powers_body.py` (parts of the bodywork and wheels), `powers_shelf.py` (things that stand on the taxi), `powers_combos.py` (parts of the powers that work together), `powers_police.py` (parts of the powers against the police) and `powers_road.py` (coins, gates, ducks and so on). The bodywork parts are fitted to the taxi in `vehicles.blend`, so rebuild them after changing its shape.
- Builds, pairs and the numbers they collect are in `src/powers/builds.ts` and `src/powers/numbers.ts`; `tests/Builds.test.ts` checks them.
- What a power does is in `src/powers/powers/`, and what it does in the street is in `src/powers/world/`. `src/vehicle/parts/` puts the parts on the taxi and moves them. The flames, sparks and waves are drawn in code, in `src/fx/`.
- With `npm run dev` and `?debug` in the address, the panel can give you any power, or eight powers of one build.

### Police
Patrol cars drive along with the traffic until they see something. `src/core/config/police.ts` has everything worth tuning: what starts a chase, fines, how far they see, how long they search, how many of them turn up and how they drive.
- `src/police/Wanted.ts` knows whether the taxi is being chased or searched for, `crimes.ts` keeps the ticket. `Eyes.ts` decides who can see the taxi: walls, hills and smoke are in the way.
- `src/police/Police.ts` decides who joins a chase, sends more patrol cars into the streets near by, puts up road blocks and notices when the taxi has been stopped. `Unit.ts` is what one police car wants to do, `Pursuit.ts` how it drives. On a chase the cars are ordinary bodies in the physics, so they can be pushed aside, flipped and wrecked.
- During a break everything goes on except the shift clock and the earnings. A ghost taxi is invisible to them, and none of the powers ends a chase at once.
- `src/fx/Beacons.ts` draws the blue light, `src/audio/Sirens.ts` computes the sirens.
- With `?debug` in the address, the panel can call the police.

### Driving off-road
On grass, soil and fields the taxi has half its top speed and half its acceleration (`offRoadMult` in `src/core/config/vehicle.ts`), less if only some of its wheels are there. Streets, pavements, squares, car parks, yards and drives count as road. `src/world/PavedGround.ts` reads that off the ground meshes when a map is built, so new paving counts by itself if its mesh goes through `markPaved` or its surface is one of the `PAVINGS` (`blender/mikolow_streets/pictures.py` for Mikołów, `src/world/town/buildTown.ts` for Czernica).

Off-road the taxi's body also rattles on its springs and the view shakes lightly (`src/vehicle/Rumble.ts`). This is only drawn and does not change how the taxi drives. The setting "Camera Shake" turns off the shaking view, not the rattling body.

### People and onewheel riders
Everyone on foot, on benches and on a onewheel is modelled, rigged and animated in Blender. `blender/build_people.py` builds the 20 people and the board (shapes in `peoplekit.py`, movements in `people_motion.py`) and writes `blender/people.blend` and `src/assets/models/people.glb`:
```bash
python blender/build_people.py                               # rebuild from the scripts (pip install bpy pillow; overwrites people.blend)
blender -b blender/people.blend -P blender/export_people.py  # export after editing people.blend by hand
```
All people share two skeletons, `man` and `woman`, with the same movements. Parts with the material `Skin`, `Hair`, `Top` or `Bottom` get their colours in the game; who wears what is in `src/people/cast.ts`. `src/people/Crowd.ts` moves and draws everyone. `scripts/people-shots.mjs` takes pictures of the models and of each movement.

### Running people over
Whoever the taxi hits goes limp and is moved by the physics from then on. There are no movements or models to make for it: joints, weights and shapes are worked out from the Blender people.
- `src/people/Ragdoll.ts` is the body, eleven parts on joints that bend like a person's. `src/traffic/Casualties.ts` works out what hits it, how hard, and what that does to it; how hard a blow has to be to draw blood or to tear a limb off is set at its top.
- `src/vehicle/TaxiShell.ts` is the outline of the taxi as bodies feel it, including the Bulldozer Bumper and the Padded Bumper. Measure it again when the shape of the taxi or of these two changes. The taxi itself only loses the speed that throws the person and is lifted by what its wheels roll over, so it handles as always.
- `src/fx/Blood.ts` puts blood in the air (`BloodDrops.ts`), on the road and on walls (`BloodDecals.ts`) and on the taxi (`TaxiStains.ts`). A garage repair washes the taxi.
- `src/audio/bodySounds.ts` computes the sounds; there are no recordings.
- `node scripts/run-over-shots.mjs http://localhost:5173/ shots.jpg 50 side` takes a row of pictures of one hit, here at 50 km/h, seen from the side.

### Garages and markers
`blender/build_garage.py` builds the garage and the signs that float over passengers, destinations and garages. It writes `blender/garage.blend` and `src/assets/models/garage.glb`:
```bash
python blender/build_garage.py                                 # rebuild from the script (pip install bpy; overwrites garage.blend)
blender -b blender/garage.blend -P blender/export_garage.py    # export after editing garage.blend by hand
```
`src/world/Garages.ts` puts the garages on the map, lays their floors on the terrain and holds the wall colours. `src/fx/StopMarker.ts` draws the markers: the sign, the light on the ground (as wide as the area where stopping counts) and the beam. The garages are called GARAGE; authorized accounts can switch the name to TANI ARMANI in the Restricted settings.

### Main square (Mikołów)
Rynek, ul. Jana Pawła II and ul. Krakowska are car-free, as in the real town. `blender/build_main_square.py` builds their paving, fountain, lamps, benches, trees, cafés and shopfronts. It writes `blender/main_square.blend`, `src/assets/models/main_square.glb` and the pictures in `src/assets/textures`:
```bash
python blender/build_main_square.py                                    # rebuild from the script (pip install bpy pillow; overwrites main_square.blend)
blender -b blender/main_square.blend -P blender/export_main_square.py  # export after editing main_square.blend by hand
```
The outline of the car-free zone and the lines people walk along are in `src/world/maps/mikolowPedestrianZone.json`; the streets left out of the road network are listed in `mikolowPedestrianZone.ts`. Rebuild the model after changing the outline.

### Modelled streets (Mikołów)
Seven streets are modelled house by house after Google Street View: ul. Stolarska, Dąbrowskiego, Okrzei, Krótka, Kwietna, Cieszyńska and Beskidzka, with their pavements, fences, gardens, trees and car parks. So is the place where every shift starts: the railway station, the bus station at Plac 800-lecia, ul. Kolejowa with its car parks, the railway with its viaduct, and ul. Prusa with its three roundabouts. The Python scripts in `blender/mikolow_streets/` build them (`pip install bpy numpy shapely pillow`):
```bash
python blender/mikolow_streets/build.py          # all streets: mikolow_streets.blend and the files in src/assets/mikolow (about 90 s)
python blender/mikolow_streets/build.py krotka   # only one of them, for a quick look (dworzec: the surroundings of the station)
python blender/mikolow_streets/export.py         # the game files again, after editing mikolow_streets.blend by hand
python blender/mikolow_streets/pictures.py       # the textures, after changing pictures.py; build again afterwards
```
- Each street has its own file with a table of its houses: storeys, walls, roof, windows, fence and plants. ul. Kwietna is in `krotka.py`. What a table leaves open follows what is typical for that street.
- `houses.py`, `fences.py`, `kit.py` (trees, lamps, signs) and `cars.py` (parked cars) hold the building blocks, `pictures.py` the textures, `roadside.py` what stands along the two main roads.
- `dworzec.py` lays out the square between the two stations. Its other parts are in the files that begin with `dworzec_`: the houses, the station building (`hall`), the white wall, the yard, the railway (`rail`), the roundabouts (`rondos`) and what lies further out (`around`). `floor.py` lays paving, beds and lawns side by side, `earthwork.py` heaps up embankments, `kit_station.py` holds bus shelters, benches and the like.
- Two addresses are modelled whole, with the car in the drive, fences, paving and plants: ul. Dąbrowskiego 16/3 (`dabrowskiego_16_3.py`, its car in `car_copper.py`) and ul. Okrzei 35 (`okrzei_35.py`, `okrzei_35_garden.py`). To add another, measure in metres along and in front of the house (`Axes` in `garden.py`), cut its windows with `openings.py`, and leave the old house out of its street (`without`).
- `map_data.json` holds the outlines of the buildings and their house numbers (`fetch_map_data.py` downloads them again), `game_map.json` the ground and the roads of the game. After changing the Mikołów map, run `npx tsx blender/mikolow_streets/export_game_map.ts` and build again.
- The wheeled bins that `loose_bins()` puts beside the pavements can be knocked over. They take the place of the hydrants, cones and boxes that the game scatters elsewhere.
- In the game, `src/world/streets/` draws the streets. `replaced.ts` takes out the generated houses, fences and trees that they stand in for. Where a place brings its whole ground along (`repaved` in the file), the game leaves out its own roads, pavements and roundabout islands. Where it heaps up earth (`banks`), the taxi drives on it, also over the railway viaduct. The list of what throws shadows is made for the sun's fixed place (`SUN_OFFSET` in `src/core/config/graphics.ts`).

### Czernica map
Czernica (powiat wrocławski), with the neighbouring Jeszkowice as far as ul. Truskawkowa, is built from open map data and a street-by-street survey. The Python scripts in `blender/czernica/` place a repeatable Blender kit (windows, doors, fences, trees, lamps, signs, parked cars) and model the landmarks. They need `bpy`, `numpy`, `scipy`, `shapely` and `pillow`:
```bash
cd blender/czernica
python textures.py      # ground, wall, leaf and sign textures
python build_kit.py     # the kit: kit.blend and src/assets/czernica/kit.pack
python build_town.py    # streets, houses, placements and the driving graph (about 90 s)
```
- `map_data.json` holds the streets, buildings, addresses and terrain (`fetch_map_data.py` downloads them again); `corrections.py` adds what has been built or pulled down since.
- `survey.json` and the tables in `houses.py` hold what was seen in the streets: wall and roof colours, storeys, roof shapes and trees.
- Three addresses are modelled whole, down to fences, paving and plants: Jana Pawła II 3 (`place_house.py`), Wrocławska 96 (`place_wroclawska.py`) and Centrum Ogrodnicze at Główna 2 (`place_garden_centre.py`). To add another, write a `place_*.py` with the tools in `placekit.py` and import it in `places.py`.
- `node scripts/town-shots.mjs http://localhost:4173/ shots all` takes pictures from fixed viewpoints, to compare with the real streets.

### Taxi engine sound
The engine is not a recording of a car. `audio/engine/` simulates the gas flowing through a 2.5 l four-cylinder engine (the taxi is shaped like a Mazda 6), its intake and its exhaust. It writes short loops at a row of engine speeds, for pulling, coasting and misfiring, plus the starter motor:
```bash
pip install numpy scipy numba soundfile
python audio/engine/build_engine_sounds.py   # writes audio/taxi_engine.flac and src/audio/engineLoops.json (about 90 s)
```
- `engine.py` holds the engine: bore, stroke, valve timing, pipe lengths and silencers. `gas.py` solves the flow. `sound.py` turns the flow into what is heard behind the car, and mixes in valves, injectors and belts.
- In the game, `src/audio/Drivetrain.ts` works out engine speed, load and gear from how the taxi moves. `src/audio/EngineLoops.ts` cross-fades the loops and keeps them in step with the crankshaft.
- `ENGINE_VOLUME` in `src/audio/EngineSound.ts` sets how loud the engine is next to the other sounds.

### Performance benchmarks
Both scripts drive a seeded shift with scripted input in headless Chromium (Playwright) against a running `npm run preview` (default `http://localhost:4173/`):
```bash
node scripts/bench.mjs [url] [mikolow] [seconds]                       # real-time loop: average FPS, draw calls, triangles
node scripts/bench-frames.mjs [url] [mikolow] [frames]                 # deterministic per-frame CPU cost (1 fixed step + 1 render)
SYNC=1 node scripts/bench-frames.mjs [url] [mikolow] [frames]          # same, waiting for the GPU each frame (1280x720)
node scripts/bench-speed.mjs [url] [mikolow] [160,100,160] [4]         # frame cost at several speeds, main thread slowed down 4 times like on a phone
```
`BREAKDOWN=1` adds a per-subsystem ms/frame breakdown to `bench.mjs`. Playwright must be resolvable (e.g. `NODE_PATH=$(npm root -g)` with a global install).

### Restricted Settings (Google Sign-In)
The **Restricted** section inside Settings uses Google Identity Services. The default OAuth 2.0 Web Client ID can be overridden via `VITE_GOOGLE_CLIENT_ID` (in `.env.local` or GitHub Actions `vars.VITE_GOOGLE_CLIENT_ID`). Make sure your Google Cloud OAuth client includes your app origins under **Authorized JavaScript origins** (e.g. `https://szymonpucher.github.io` and `http://localhost:5173`).

## Windows `.exe` Packaging (Tauri v2)
Tauri v2 config is provided in `src-tauri/`. With Rust + Cargo installed:
```bash
npm install -D @tauri-apps/cli
npx tauri build
```
