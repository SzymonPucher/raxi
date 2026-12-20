# Mikołów buildings from Google Maps: progress log

Goal: restyle the filler buildings of at least 30 Mikołów streets to match what the
real street looks like, using Google Maps satellite and Street View as a visual
reference only (no imagery, traced footprints or sampled pixels go into the repo).

## How it works

- Observations live in `src/world/maps/mikolowStreetProfiles.ts`, one entry per street:
  roof shapes (hipped / gable / flat weights), roof and facade palettes, storey ranges.
- `src/world/maps/mikolowStreetStyler.ts` finds each filler building's nearest street
  (within 45 m) and restyles it deterministically from that street's profile.
  Positions and footprints are unchanged, so collisions and roads are unaffected.
- `CityBuilder` box houses now support `roofStyle`: proper four-slope hipped roofs
  on rectangular houses and flat-roof "cube" houses.

## How to resume

1. Pick the next street from "To do" below; its approximate centre is listed.
2. Open `https://www.google.com/maps/@<lat>,<lon>,350m/data=!3m1!1e3` (satellite) and,
   where needed, Street View. Note roof shapes, roof colours, facade colours, storeys.
3. Add a profile entry, run `npx vitest run tests/MikolowStreetProfiles.test.ts`, commit,
   and tick the street off here.

## Streets done

Count: 11 by this session, plus 6 already on main = 17 of 30.

| # | Street | Notes |
|---|--------|-------|
| 1 | ul. Strzechy | hipped roofs, charcoal + claret tiles |
| 2 | ul. Długa | hipped/gable mix, claret + charcoal |
| 3 | ul. Jodłowa | steep gables, dark grey |
| 4 | ul. Brzoskwiniowa | newer gabled houses, a few flat cubes |
| 5 | ul. Słoneczna | gable-led, charcoal/claret, light grey |
| 6 | ul. Wschodnia | hipped, mostly dark grey |
| 7 | ul. Kolonia Wojewódzka | dense pre-war colony, red gables |
| 8 | ul. Wiśniowa | hipped/gable, grey + claret |
| 9 | ul. Marii Skłodowskiej-Curie | gables, grey and red |
| 10 | ul. Rafała Wojaczka | terraced rows, red gables |
| 11 | ul. Orzechowa | hipped, grey tiles |

## Already improved on main (by another session, Street View modules)

ul. Karola Miarki & ks. Józefa Szafranka · ul. Konstantego Prusa & ul. Kolejowa ·
ul. Pszczyńska · Rynek & ul. Jana Pawła II · ul. Stefana Okrzei · ul. Świętego Wojciecha.
These are skipped here. Filler houses that overlap those Street View buildings are removed
by `overlapsStreetViewBuilding` in `src/world/maps/streets/`.

## To do (approximate centre lat,lon)

ul. Mikołowska 50.17033,18.90334 · ul. Konstytucji 3 Maja 50.16548,18.89546 ·
ul. Młyńska 50.16384,18.90143 · ul. Pułkownika Władysława Kiełbasy 50.16246,18.89860 ·
ul. Krakowska 50.16601,18.90917 · ul. Plebiscytowa 50.17867,18.91231 ·
ul. Podleska 50.17266,18.91496 · ul. Krótka 50.17567,18.91093 ·
ul. Żwirki i Wigury 50.16889,18.89423 · ul. Jana Kochanowskiego 50.17036,18.91366 ·
ul. Przyjaciół 50.16218,18.89640 · ul. Jana Bluszcza 50.16449,18.90785 ·
ul. Stara Droga 50.16194,18.89343 · ul. Stroma 50.17463,18.91011 ·
ul. Rotmistrza Witolda Pileckiego 50.16502,18.91544 · ul. Ludwika Waryńskiego 50.17751,18.90465 ·
ul. Poprzeczna 50.17767,18.91495 · ul. Katowicka 50.17641,18.90844 ·
ul. Osiedle Grunwaldzkie 50.16727,18.91016 · ul. Wyzwolenia 50.17508,18.89508 ·
ul. Mikołaja Kopernika 50.16291,18.89299 · ul. Wojciecha Rybickiego 50.16340,18.89469 ·
ul. Nowa 50.16491,18.91400 · ul. Cmentarna 50.16606,18.91393
