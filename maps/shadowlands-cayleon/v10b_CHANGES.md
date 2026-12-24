# Cayleon v10b: villa doors and window bars put back (TEST COPY, not live)

Source: Cayleon_Shadowlands_v10.map (live since the 23 Dec wipe). Built with tools/mapscan/build_v10b.py.
Only change: 50 prefabs added (25 per villa copy). Every existing prefab, every terrain/splat/biome/topology layer, the RustEdit data and all 36 paths are byte-for-byte the same as v10. The Merged Outpost overlay is untouched.

Why: the v10_villa_clean copies dropped 100 pieces that the v12l Villa had. Among them were all its doors and window bars, so the doorways and windows stand open.
Added back from v12l's Villa, placed with the exact fit between the two copies (misfit < 1 mm):
- 8 door.hinged.industrial_a_g, 5 door.hinged.wood.static, 1 door.hinged.security.blue: each lands in an existing empty doorway frame (0.01 to 0.06 m).
- 11 wall.window.bars.metal at the window openings.
Raven's villa (by the beach club, about 183, 2148): position and floor height unchanged.

Not put back (deployables the clean copy removed, can be added on request): heaters, lights, switches, beds, furnaces, recyclers, generator, solar panels, phone, computer, boxes, rugs, invisible chairs, card reader and door manipulator for the security door.
Not checked in game. A different map file name starts a fresh save (wipe).
