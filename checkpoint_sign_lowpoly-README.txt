Low-poly military checkpoint sign

Files
- checkpoint_sign_lowpoly.3d — the sign model.
- checkpoint_sign_atlas.png — compact 256x256 atlas, assembled from only the needed pieces of the supplied prop_ukazatel texture.

Model: one mesh, 16 vertices, 0 triangles, 13 quads; all polygons use texture slot 0. The 13 quads are 5 plate faces plus the pole's 4 rectangular walls, each wall duplicated with reversed winding (backface-culling insurance; the duplicate costs one hidden quad). Each pole wall maps an axis-aligned UV strip (u 255->64 along Y, v bands 107/80, 80/53, 53/26, 26/0), so the pole texture has no shear artifacts. The pole (120 x 36 units, Z=-18..+18, Z-symmetric so a mirrored placement renders identically) ends at the plate's bottom edge (Y=1500) and never overlaps the plate on screen: the plate face always paints clean at any viewing angle, and the pole hangs below the plate exactly as the in-game reference. The plate's top face and all pole caps are omitted (invisible in-game).
Approximate dimensions: landscape plate 1014 x 500 x 40 units (Y=1500..2000); post 120 x 90 units, 1820 tall (Y=0..1820); overall height 2000 units. The origin is at ground level under the sign center (X=0). The text panel faces -Z (the text reads from the -Z side); the post sits behind the plate (Z=+30..+120, clear of the plate box Z=-20..20), so it never covers the text — from the back side it rises along the plate's rear face, as in the in-game reference.
The post is stretched (vertex Y coordinates only, top at Y=2000) to match the in-game look: the plate sits above player eye level (1503, plate bottom Y=1500) and the post rises along the plate's back to Y=1820, as in the reference screenshot.
Target: the software Quantum renderer (texel = UV-byte * size >> 8, v=0 is the top of the texture). Text orientation was verified against that pipeline: the plate top maps to V=108 (the first text row), so the panel reads upright in-game.

Packed atlas layout (all 256x256 pixels are assigned):
- V=0..107: rusty stand/post texture, rotated 90 degrees to pack tightly.
- V=108..235: only the middle "СТОП! ВОЕННЫЙ БЛОКПОСТ ПРИГОТОВИТЬ ДОКУМЕНТЫ!" panel, enlarged with nearest-neighbour sampling to preserve its 2:1 proportions.
- V=236..255: the orange/rust border strip for the plate edges.
The unrelated upper "ВЕДЁТСЯ ОГОНЬ" and lower "МИНЫ! MINES!" sections are excluded. Assign checkpoint_sign_atlas.png to slot 0.
