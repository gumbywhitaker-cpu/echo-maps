# v12m: wooden chapel in Haven town

v12m is v12l plus one new building: a wooden chapel for the town.

The old Valentain church from the Wild West map never made it into our maps (none of its walls, floors or roof are in v12i to v12l), so this is a new church, not a restore.

- **Where:** E11, on the flat ground between the Coffee Shop and the Valentain station. Centre (-1213.3, 14.05, 119.0), long side along yaw 41.9 like the rest of Valentain. Front doors face north-east.
- **Built from:** vanilla Rust prefabs only, 117 pieces in the category `Haven:Church`: the big wooden barn shell with its interior (`wooden_building_f` + `_int`), barn doors at both ends, 13 rows of pews (8 chairs a row, centre aisle), a rug runner, an altar table with lit candles, a wooden cross behind the altar, two lantern posts and a tall cross out front. Every prefab ID is already used elsewhere in the live map.
- **Ground:** the pad under the chapel was levelled to 14.05 m (it was 14.01 to 14.95 m) and blended back over 6 m. 409 height cells changed. Nothing else changed: all other prefabs, paths, splat, biome, topology and water are byte-identical to v12l.
- **Not checked in game:** nobody has looked at it in the client yet. Chair facing comes from how chairs face tables elsewhere in the map; the cross pieces are scaled building pillars and may need a nudge.

Built with `tools/mapscan/build_v12m.py v12l.map v12m.map`.

Going live needs a new map file name, so it starts a fresh save (a wipe).
