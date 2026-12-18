# v12l: deep-scan fixes on v12k

Source: v12k (the file the panel is set to load next; same world as the running v12j plus the elevator IO wiring). v12k is left unchanged.
Built with tools/mapscan/build_v12l.py. RustEdit data blocks (IO, building blocks, custom prefab data), splat, biome, alpha, water and every other path are byte-for-byte the same as v12k.

Fixed
- 229 stacked duplicate prefabs removed (exact copies on top of each other: mostly Event Arena pieces, roadside decor, and a few in the Valentain, Saloon and Sheriff buildings).
- Inland puddle at I18 (about 0.3 m deep, ~6,200 m2 of valley floor at sea level) filled to 0.6 m; ocean topology flags cleared there.
- Water-filled hole at Q8 (1.5 m deep, ~130 m2) filled to 0.6 m.
- Road 14 at I6 ran along the inlet at sea level (0.0 to 0.9 m) and got wet; 18 nodes and the ground within ~12 m of the road lifted to 1.2 m or more, fading out by 22 m.
- 5 mirrored box pieces (cube_tiled_wood and one ladder trigger) set to plain scale; clears the "BoxCollider does not support negative scale" warnings at boot.

Checked, left as is
- 17 side roads (Roads 1 to 18 except 13) end in the open, 70 to 310 m short of the nearest monument.
- Two oil rigs sit ~220 to 240 m outside the map edge (x 2117 and -2143), so they are off the in-game map.
- Pond in the Sewer Branch pit at K7 (2 m deep); Bounty Lake at K14 is only ~0.1 m deep (event area, untouched).
- 29 static wooden doors with zero width (Small Village 24, Villa 5).
- Floating/buried prefabs: all outliers match the same prefabs' offsets in Echo Prime and The Commons, so they are pivot offsets, not misplaced pieces.

Not checked in game: needs a look in RustEdit and a test boot. A different map file name starts a fresh save (wipe).
