# Cayleon v10c: repaired TEST copy (not live)

Built from Cayleon_Shadowlands_v10.map (live since the 23 Dec wipe) by `tools/mapscan/make_v10c.sh PACK_DIR`, which runs `build_v10c.py`, then `move_club.py`, then `cabin_roofs.py`.
Before/after check: `v10c_check.txt` (made by `check_v10c.py`). Every change is listed in `v10c_changes.json`, so any of it can be undone.
Pictures: `beach_club_move_before_after.png` (walk paths and side cuts), `cabin_roofs_3d_before_after.png`, `raven_villa_3d_before_after.png` (plain 3D view of Raven's villa) and `v10c_before_after.png` (top-down ground plus side cuts).

## Changed
1. **Raven's villa roof and window trims (both villa copies):** 113 per copy were slivers of Rust's developer test cliff (test_cliff_1) squashed flat. These are the likely "white squares". Each one is now a thin black_cube in the same spot and at the same angle. The size is estimated from the villa's own window frames (test cliff read as about 24 m x 15 m). GUESS on size and colour.
2. **Ground under both villas:** a single level pad, 0.3 m under each villa's lowest floor, with a smooth edge up to 10 m wide that never stands steeper than 40 degrees above the ground beside it. Inside each pool's four walls the ground stays as it was. Checked against all 206 floors, foundations, steps and stairs in each villa: none has ground above its surface. The only pieces touching the new ground are the four pool walls, on their outside faces. The terrace floors 1.5 m up still stand on their foundations above the pad. GUESS: the villa pack's own terrain file isn't available.
3. **Villa pool plants:** 2 per copy moved up onto the pool floor (they were 3 to 5 m underground).
4. **Beach club:** ground lowered by up to 0.67 m in 42 small spots where it touched the club floor (superseded by item 9).
5. **Raven's villa roof end caps (both copies):** every roof slot carried both end-cap models, so caps showed in the middle of the roof too. That's a likely cause of the "square" roof ends. I kept caps only at the two ends of each roof side, which removes 10 per villa. The end that already had a single cap keeps it, and the far end gets the opposite cap. A reasoned GUESS.
6. **One floating cliff rock** at (81, 14, -1348) moved down to its type's usual depth. I sorted all 1,609 cliff rocks against their own type's usual depth and the highest ground within 8 m. Only this one was clearly floating; the rest sit on slopes and edges as normal.
7. **Cabin village (WheatleyMF Small Village v1.4):** removed the room floating about 30 m up at (502, 44, 682), which had nothing under it (also floating in v12l). That's 134 pieces and 7 RustEdit entities. The monument records were renumbered to match.

Raven's villa position and floor height: unchanged.

8. **Beach club (Katalaner Beach Club v1.0.0, free on Codefling):** matched against the original pack. The map's copy fits the pack exactly (within 2 mm). It already held 621 of the pack's 631 pieces: its 103 building blocks are stored as fixed wooden meshes and its furniture as RustEdit entities. 9 of the 10 missing pieces are back at the pack's own spots: 2 palm trees, 4 grass patches, a hay stack and 2 junk piles. The 10th, a tall palm at about (147, 2203), stands where the pack expects beach but this map has sea 7 m deep, so it was left out. The pack file isn't in this repo, because its licence forbids passing it on. Build with: `build_v10c.py v10.map out.map <path>/beach-club-1.0.0.prefab`.
   The tall palm is back since item 9 (its spot is now beach).

9. **Beach club lowered to the water (Nick's choice, 24 Dec):** the pack's own height file (82x82, signed 16-bit, metres = value x 1000 / 32766, fitted in all 8 orientations on its ground props: one clear best fit) shows the club is built for sea level. Its rowboat floats at the water line and its boardwalk meets the shore at 0 m. On the map it stood about 9.7 m up on the island top, with its beach side facing inland. All 595 club pieces, its 35 RustEdit fittings and its monument record were turned 180 degrees about (183.8, 2193.7), moved 16 m north and lowered 9.67 m, so the pack's sea level is the map's and its beach faces the west bay. The club's 18 wooden foundations stand 1.1 m above the sand, exactly as in the pack.
   Ground (`move_club.py`): within 10 m of a club piece, and on the pack's beach and sea, the ground follows the pack's height file; the pack's deep sea becomes at least 3.5 m deep and the existing sea floor is never dug deeper. Elsewhere the island rises back at 28 degrees at most, so the club sits in a cove cut into the island's west side. Nothing within 4 m of Raven's villa changed, so every villa door keeps its ground. Up to 15.6 m cut; the pack's beach raises the bay floor by up to 5.7 m where it builds the shore. Paint: pack sand and grass in the cove, sand below 1.5 m and rock on steep cuts around it; topology Beach/Ocean set there.
   24 rocks and 4 walkway pieces nearby kept the same height above the new ground.
   **Walk test (`walk_check.py`, steps up to 0.5 m or slopes under 40 degrees, rocks and walls block):** from the villa's north side to the club deck 31 m, steepest 29 degrees; to the club's water edge 18 m, steepest 29 degrees. On the live map the club's water edge can't be reached on foot at all (island cliffs). Paths are drawn on `beach_club_move_before_after.png`.
10. **Cabin village roofs (8 cabins, `cabin_roofs.py`):** the roofs were twig-grade building meshes (the stick-frame look). All 170 roof pieces are now the matching wooden pieces, same spot, angle and scale. No duplicates and no roof slot with both end caps, so none were removed. No cabin moved. One twig stair (block.stair.ushape.twig) is left as is.

## Not changed, on purpose
- **Merged Outpost overlay:** byte-identical (Nick bought it).
- **The two black-post builds at E26/F26 (-1750, -1350) and AC12/AD12 (1750, 650):** kept. Each is a full custom monument, with 8 sliding blast doors, neon signs, wall lamps, computer cabinets, a no-build sphere and a monument marker, so they look deliberate. Nothing in echo-maps history says what they're for.
- **386 unnamed pieces every ~30 m along 10 roads:** kept (no name for them).
- **Helheim village:** 4,996 of 4,997 pieces; its 523 mirrored pieces come with the pack.
- **Other cliff rocks:** left alone. The earlier count of 214 compared them with the ground right under their centre; checked properly, they sit on slopes and edges.
- **Roads and rail:** all nodes are on the ground and inside the map. 14 side roads end with no monument within 120 m (normal for Rust, left as is). River 1 runs up to 15.7 m under the ground near (101, -1403); not changed.

Switching the live server to this file starts a fresh save (wipe). That is Nick's call.
