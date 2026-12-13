Low-poly military checkpoint sign

Files
- checkpoint_sign_lowpoly.3d — the sign model.
- checkpoint_sign_atlas.png — compact 256x256 atlas, assembled from only the needed pieces of the supplied prop_ukazatel texture.

Model: one mesh, 40 vertices, 0 triangles, 29 quads; all polygons use texture slot 0. Reference geometry restored: the plate sits at Y=1500..2000 (X=+/-507, Z=+/-20) and the pole (120 x 90 units, X=+/-60, Z=-100..-10) rises behind the plate to Y=1820 - about the middle of the plate face - exactly as the in-game reference: it crosses the back face up to the middle and never reaches the text. The text face is cut into 5 horizontal strips and the pole walls into 5 vertical segments so the engine depth-sorts them correctly: the pole can never paint over the text at any viewing angle. The plate top face and pole caps are omitted (invisible in-game).
Approximate dimensions: landscape plate 1014 x 500 x 40 units (Y=1500..2000); post 120 x 90 units, 1820 tall (Y=0..1820); overall height 2000 units. The origin is at ground level under the sign center (X=0). The text panel faces -Z (the text reads from the -Z side); the post sits behind the plate (Z=+30..+120, clear of the plate box Z=-20..20), so it never covers the text — from the back side it rises along the plate's rear face, as in the in-game reference.
The post is stretched (vertex Y coordinates only, top at Y=2000) to match the in-game look: the plate sits above player eye level (1503, plate bottom Y=1500) and the post rises along the plate's back to Y=1820, as in the reference screenshot.
Target: the software Quantum renderer (texel = UV-byte * size >> 8, v=0 is the top of the texture). Text orientation was verified against that pipeline: the plate top maps to V=108 (the first text row), so the panel reads upright in-game.

Packed atlas layout (all 256x256 pixels are assigned):
- V=0..107: rusty stand/post texture, rotated 90 degrees to pack tightly.
- V=108..235: only the middle "СТОП! ВОЕННЫЙ БЛОКПОСТ ПРИГОТОВИТЬ ДОКУМЕНТЫ!" panel, enlarged with nearest-neighbour sampling to preserve its 2:1 proportions.
- V=236..255: the orange/rust border strip for the plate edges.
The unrelated upper "ВЕДЁТСЯ ОГОНЬ" and lower "МИНЫ! MINES!" sections are excluded. Assign checkpoint_sign_atlas.png to slot 0.
