# Credits & Licenses

## Game & Procedural Assets
- **RAXI** — Original game code, procedural 3D low-poly city geometry, Blender-modelled vehicles, taxi powers, landmarks, main square and streets, procedural canvas textures, and Web Audio API procedural SFX & engine synthesizer created for this project.

## Map Data
- **Czernica** — streets, buildings and addresses © OpenStreetMap contributors, available under the Open Database License (ODbL, https://www.openstreetmap.org/copyright), taken from the Overture Maps release of 2026-12-16 (overturemaps.org). Ground heights: Terrain Tiles on AWS (Mapzen, with data from SRTM and EU-DEM, produced using Copernicus data). Models, textures and colours were made for this project.
- **Modelled streets of Mikołów** (`blender/mikolow_streets/`) — building outlines, house numbers and land use © OpenStreetMap contributors, ODbL, from the same Overture Maps release. Models, textures and colours were made for this project; Google Street View served as a visual reference only.

## Open-Source Libraries
- **Three.js** — MIT License (3D WebGL2 rendering)
- **@dimforge/rapier3d-compat** — Apache-2.0 License (WASM 3D rigid-body physics)
- **lil-gui** — MIT License (Debug tuning panel enabled via `?debug`)
- **Vite** — MIT License (Dev server & production bundler)
- **Vitest** — MIT License (Unit test framework)
- **Tauri v2** — MIT / Apache-2.0 License (Windows `.exe` desktop wrapper configuration)

## Audio & Fonts
- Web Audio plays procedural effects and local audio clips.
- The six vehicle impacts in `audio/collisions.wav` were generated with OpenAI Sound, then edited and mixed for RAXI.
- The taxi's engine and starter motor are simulated by the scripts in `audio/engine/`. No recordings of real cars are used.
- UI uses local system geometric/arcade font stacks (no external network requests required).
