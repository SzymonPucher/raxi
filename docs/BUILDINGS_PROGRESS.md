# Mikołów buildings from Google Maps: progress log

Goal: restyle the filler buildings of at least 30 Mikołów streets to match what the
real street looks like, using Google Maps satellite and Street View as a visual
reference only (no imagery, traced footprints or sampled pixels go into the repo).

Status: **30 of 30 done** (24 per-street profiles here plus 6 Street View modules on main).

## How it works

- Observations live in `src/world/maps/mikolowStreetProfiles.ts`, one entry per street:
  roof shapes (hipped / gable / flat weights), roof and facade palettes, storey ranges.
- `src/world/maps/mikolowStreetStyler.ts` finds each filler building's nearest street
  (within 45 m) and restyles it deterministically from that street's profile.
  Positions and footprints are unchanged, so collisions and roads are unaffected.
- `CityBuilder` box houses now support `roofStyle`: proper four-slope hipped roofs
  on rectangular houses and flat-roof "cube" houses.

## How to add a street

1. Find where the game puts that street's filler houses. The game's road names don't
   always sit on the real street, so don't trust a name search in Maps. Instead,
   group `createMikolowMapDefinition().customBuildings` by `NearestStreetIndex`
   and convert positions with `lat = 50.1704 - z / 111320`,
   `lon = 18.9039 + x / (111320 * cos(50.1704°))` (x = east, z = south, metres).
2. Open `https://www.google.com/maps/@<lat>,<lon>,250m/data=!3m1!1e3` (satellite).
   At 150-300 m, roof ridges are clear enough to tell hipped from gabled roofs.
   Note roof shapes, roof colours, building types and storeys.
3. Add a profile entry, run `npx vitest run tests/MikolowStreetProfiles.test.ts`,
   and add the street to the table below.

## Streets done

| # | Street | Houses* | Notes |
|---|--------|---------|-------|
| 1 | ul. Strzechy | | hipped roofs, charcoal + claret tiles |
| 2 | ul. Długa | 80 | hipped-led, claret + charcoal (re-checked close up) |
| 3 | ul. Jodłowa | | steep gables, dark grey |
| 4 | ul. Brzoskwiniowa | 28 | gabled terrace + hipped detached, no flat cubes (re-checked, corrected) |
| 5 | ul. Słoneczna | | gable-led, charcoal/claret, light grey |
| 6 | ul. Wschodnia | | hipped, mostly dark grey |
| 7 | ul. Kolonia Wojewódzka | | dense pre-war colony, red gables |
| 8 | ul. Wiśniowa | | hipped/gable, grey + claret |
| 9 | ul. Marii Skłodowskiej-Curie | | gables, grey and red |
| 10 | ul. Rafała Wojaczka | 15 | terraced gabled rows, claret/maroon (re-checked, recoloured) |
| 11 | ul. Orzechowa | 17 | hipped, grey, one terracotta (re-checked) |
| 12 | ul. Mikołowska | 123 | townhouses, blocks, tenements, 1970s hipped houses |
| 13 | ul. Konstytucji 3 Maja | 79 | hipped claret/grey, two flat-roof new builds |
| 14 | ul. Młyńska | 72 | hipped pyramid houses + flat-roof blocks |
| 15 | ul. Pułkownika Władysława Kiełbasy | 69 | dense hipped estate, dark grey |
| 16 | ul. Krakowska | 66 | tenements, Słowackiego blocks, hipped houses |
| 17 | ul. Plebiscytowa | 68 | semi-rural, mixed roofs, workshop halls |
| 18 | ul. Podleska | 64 | prefab blocks + older houses |
| 19 | ul. Krótka | 49 | gable/hipped even, dark grey |
| 20 | ul. Żwirki i Wigury | 47 | small blocks, school, hipped houses, factory hall |
| 21 | ul. Jana Kochanowskiego | 45 | prefab slab estate |
| 22 | ul. Przyjaciół | 43 | 1970s "kostka" houses, pyramid roofs |
| 23 | ul. Jana Bluszcza | 42 | terraced row, hipped houses, blocks |
| 24 | ul. Stara Droga | 40 | gable/hipped, more claret and red to the west |

\* Filler buildings in the game nearest to that street, for the streets checked in the latest pass.

## Already improved on main (Street View modules)

ul. Karola Miarki & ks. Józefa Szafranka · ul. Konstantego Prusa & ul. Kolejowa ·
ul. Pszczyńska · Rynek & ul. Jana Pawła II · ul. Stefana Okrzei · ul. Świętego Wojciecha.
Filler houses that overlap those Street View buildings are removed
by `overlapsStreetViewBuilding` in `src/world/maps/streets/`.

## Next candidates (beyond 30)

Centre of each street's game houses as lat,lon (houses in brackets):

ul. Stroma 50.17445,18.91069 (40) · ul. Rotmistrza Witolda Pileckiego 50.16512,18.91503 (38) ·
ul. Ludwika Waryńskiego 50.17641,18.90380 (38) · ul. Poprzeczna 50.17841,18.91290 (37) ·
ul. Katowicka 50.17465,18.90630 (36) · ul. Osiedle Grunwaldzkie 50.16760,18.91059 (34) ·
ul. Wyzwolenia 50.17549,18.89574 (34) · ul. Mikołaja Kopernika 50.16247,18.89243 (32) ·
ul. Wojciecha Rybickiego 50.16314,18.89453 (32) · ul. Nowa 50.16519,18.91385 (31) ·
ul. Cmentarna 50.16620,18.91337 (30)

Seen in passing but not yet profiled: Stroma (red and grey, gable/hipped mix like Krótka),
Poprzeczna (like Plebiscytowa), Kopernika and Rybickiego (like Przyjaciół: square hipped houses).
