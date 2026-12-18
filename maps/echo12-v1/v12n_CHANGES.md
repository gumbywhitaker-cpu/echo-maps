# v12n: Haven town rebuilt with Rust's own buildings (test copy, not live)

Built from v12l (commit 83c20df) by `tools/mapscan/build_v12n.py`.

- Removed the old Wild West town buildings: Haven:Valentain (3764 pieces), Haven:Saloon (1399), Haven:Bar (662), Haven:Sheriff (545).
- Added three vanilla roadside monuments on the 15 m town plateau (E11), all facing the town square to the east:
  - Abandoned Supermarket at (-1295, 15, 195)
  - Oxum's Gas Station at (-1292, 12, 146) (its origin sits 3 m under its forecourt, as on the map's other copy)
  - Warehouse at (-1225, 15, 125)
  These three prefabs already load on the live v12l map.
- Flattened the bare mounds north of the square where the saloon, bar and sheriff stood (highest 50 m): 2,198 height cells (about 7,600 m2) refilled from the ground around them, now 13.6 to 18.9 m. One rock that was buried inside a mound now sits on the new ground.
- Ground under each new building levelled to 15 m with an 8 m blend (largest cut 1.4 m). 4,367 height cells changed in all.
- 2 Haven:Market and 5 Haven:Rocks pieces that sat inside the new building spots were taken out.
- Kept as they were: Raven's villa (all 1,708 pieces, ground untouched), Haven services, cafe, market, rocks, the no-build sphere, all roads and rails.
- Check: no kept piece has ground moved under it by more than 0.3 m.

Not done yet: six free downloaded prefabs (church, graveyard, cafeteria, apartment, house pack, storage house) to be added once their files arrive.
Going live means a new map file name, so a fresh save: only at a wipe.
